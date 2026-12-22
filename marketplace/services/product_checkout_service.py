from collections import defaultdict
from decimal import Decimal
from uuid import UUID
from accounts.models import PlatformNotification

from accounts.services.notification_service import create_notification
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.models import CustomUser

from marketplace.models import (
    ProductListing,
    ProductCartItem,
    ProductCheckout,
    ProductOrder,
    ProductOrderItem,
    StockMovement,
)


def validate_customer(customer):

    if (

        not customer.is_authenticated

        or not customer.is_active

        or customer.role not in [

            CustomUser.Role.FARMER,

            CustomUser.Role.BUYER

        ]

    ):

        raise ValidationError(
            "Only farmers and buyers can purchase products."
        )


def build_quote(items, products):

    if not items:

        raise ValidationError(
            "Your shopping cart is empty."
        )

    quote = []

    for item in items:

        product = products.get(item.product_id)

        if product is None:

            raise ValidationError(
                "A product is no longer available."
            )

        if (

            product.status != ProductListing.Status.ACTIVE

            or not product.seller.is_active
            or product.is_admin_suspended
            or product.seller.role != CustomUser.Role.SELLER

            or not hasattr(
                product.seller,
                "seller_profile"
            )

        ):

            raise ValidationError(

                f"{product.product_name} is unavailable."

            )

        if (

            item.quantity <= 0

            or item.quantity > product.stock_quantity

        ):

            raise ValidationError(

                f"Insufficient stock for {product.product_name}."

            )

        quote.append({

            "cart_item_id": item.pk,

            "product_id": product.pk,

            "product_name": product.product_name,

            "package_size": product.package_size,

            "seller_id": product.seller_id,

            "quantity": item.quantity,

            "unit_price": format(
                product.price_per_unit,
                ".2f"
            )

        })

    return quote


def prepare_product_checkout(customer):

    validate_customer(customer)

    items = list(

        ProductCartItem.objects.filter(

            customer=customer

        ).order_by("pk")

    )

    products = {

        product.pk: product

        for product in ProductListing.objects.filter(

            pk__in=[item.product_id for item in items]

        ).select_related("seller")

    }

    quote = build_quote(items, products)

    total_amount = sum(

        (

            Decimal(row["unit_price"]) * row["quantity"]

            for row in quote

        ),

        Decimal("0.00")

    )

    return {

        "quote": quote,

        "total_amount": total_amount,

        "total_products": len(quote),

        "total_packages": sum(

            row["quantity"] for row in quote

        )

    }


@transaction.atomic
def place_product_checkout(

    customer,

    request_token,

    expected_quote,

    fulfillment_method,

    delivery_address=""

):

    validate_customer(customer)

    customer = CustomUser.objects.select_for_update().get(

        pk=customer.pk

    )

    validate_customer(customer)

    try:

        request_token = UUID(str(request_token))

    except (ValueError, TypeError, AttributeError):

        raise ValidationError(
            "Invalid checkout token."
        )

    existing_checkout = ProductCheckout.objects.filter(

        customer=customer,

        request_token=request_token

    ).first()

    if existing_checkout:

        return existing_checkout

    if fulfillment_method not in ProductCheckout.Fulfillment.values:

        raise ValidationError(
            "Invalid fulfillment method."
        )

    delivery_address = str(
        delivery_address or ""
    ).strip()

    if fulfillment_method == ProductCheckout.Fulfillment.DELIVERY:

        if not 10 <= len(delivery_address) <= 500:

            raise ValidationError(

                "Please enter a complete delivery address."

            )

    else:

        delivery_address = ""

    items = list(

        ProductCartItem.objects.select_for_update().filter(

            customer=customer

        ).order_by("pk")

    )

    products = {

        product.pk: product

        for product in ProductListing.objects.select_for_update().filter(

            pk__in=[item.product_id for item in items]

        ).order_by("pk")

    }

    current_quote = build_quote(items, products)

    if current_quote != expected_quote:

        raise ValidationError(

            "Your cart or product prices have changed. "
            "Please review your checkout again."

        )

    grouped_products = defaultdict(list)

    total_amount = Decimal("0.00")

    for item in items:

        product = products[item.product_id]

        grouped_products[product.seller_id].append(item)

        total_amount += (

            product.price_per_unit * item.quantity

        )

    checkout = ProductCheckout.objects.create(

        customer=customer,

        request_token=request_token,

        fulfillment_method=fulfillment_method,

        delivery_address=delivery_address,

        total_amount=total_amount

    )

    for seller_id, seller_items in grouped_products.items():

        seller = products[
            seller_items[0].product_id
        ].seller

        order_total = sum(

            (

                products[item.product_id].price_per_unit

                * item.quantity

                for item in seller_items

            ),

            Decimal("0.00")

        )

        order = ProductOrder.objects.create(

            checkout=checkout,

            seller=seller,

            seller_business_name=(
                seller.seller_profile.business_name
            ),

            total_amount=order_total,

            status=ProductOrder.Status.PLACED

        )

        for item in seller_items:

            product = products[item.product_id]

            stock_before = product.stock_quantity

            stock_after = stock_before - item.quantity

            new_status = (

                ProductListing.Status.SOLD_OUT

                if stock_after == 0

                else ProductListing.Status.ACTIVE

            )

            updated = ProductListing.objects.filter(

                pk=product.pk,

                stock_quantity=stock_before,

                price_per_unit=product.price_per_unit,

                status=ProductListing.Status.ACTIVE,

                is_admin_suspended=False,

                seller__is_active=True,

                seller__role=CustomUser.Role.SELLER

            ).update(

                stock_quantity=stock_after,

                status=new_status,

                updated_at=timezone.now()

            )

            if updated != 1:

                raise ValidationError(

                    "Product availability changed. "
                    "Please try again."

                )

            ProductOrderItem.objects.create(

                order=order,

                product=product,

                product_name=product.product_name,

                sku=product.sku,

                package_size=product.package_size,

                quantity=item.quantity,

                price_per_unit=product.price_per_unit

            )

            StockMovement.objects.create(

                product=product,

                performed_by=customer,

                movement_type=StockMovement.MovementType.REMOVE,

                quantity=item.quantity,

                stock_before=stock_before,

                stock_after=stock_after,

                reason=f"Product order {order.order_number}"

            )
            create_notification(

            recipient=seller,

            event_type=PlatformNotification.EventType.PRODUCT_ORDER,

            title="New Product Order",

            message=f"New agricultural product order {order.order_number} has been placed.",

            destination=PlatformNotification.Destination.SELLER_ORDERS,

            event_key=f"product_order:{order.pk}:placed"

        )

    ProductCartItem.objects.filter(

        customer=customer,

        pk__in=[item.pk for item in items]

    ).delete()

    return checkout
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from accounts.models import PlatformNotification

from accounts.services.notification_service import create_notification
from accounts.models import CustomUser

from marketplace.models import (
    ProductOrder,
    ProductListing,
    StockMovement,
)


ALLOWED_TRANSITIONS = {

    ProductOrder.Status.PLACED: [

        ProductOrder.Status.CONFIRMED,

        ProductOrder.Status.CANCELLED

    ],

    ProductOrder.Status.CONFIRMED: [

        ProductOrder.Status.READY,

        ProductOrder.Status.CANCELLED

    ],

    ProductOrder.Status.READY: [

        ProductOrder.Status.COMPLETED,

        ProductOrder.Status.CANCELLED

    ],

    ProductOrder.Status.COMPLETED: [],

    ProductOrder.Status.CANCELLED: []

}


def get_allowed_order_actions(order):

    return [

        {

            "value": status.value,

            "label": status.label

        }

        for status in ALLOWED_TRANSITIONS.get(

            order.status,

            []

        )

    ]

def notify_product_order_status(order):

    event_details = {

        ProductOrder.Status.CONFIRMED: (

            "Product Order Confirmed",

            f"Your product order {order.order_number} has been confirmed by the seller."

        ),

        ProductOrder.Status.READY: (

            "Product Order Ready",

            f"Your product order {order.order_number} is ready."

        ),

        ProductOrder.Status.COMPLETED: (

            "Product Order Completed",

            f"Your product order {order.order_number} has been marked as completed."

        ),

        ProductOrder.Status.CANCELLED: (

            "Product Order Cancelled",

            f"Your product order {order.order_number} has been cancelled."

        )

    }

    title, message = event_details[order.status]

    return create_notification(

        recipient=order.checkout.customer,

        event_type=PlatformNotification.EventType.PRODUCT_ORDER,

        title=title,

        message=message,

        destination=PlatformNotification.Destination.PRODUCT_ORDERS,

        event_key=(

            f"product_order:{order.pk}:{order.status}"

        )

    )
@transaction.atomic
def change_product_order_status(

    seller,

    order_id,

    new_status

):

    if (

        not seller.is_active

        or seller.role != CustomUser.Role.SELLER

    ):

        raise ValidationError(
            "Only sellers can manage product orders."
        )

    order = ProductOrder.objects.select_for_update().filter(

        pk=order_id,

        seller=seller

    ).first()

    if order is None:

        raise ValidationError(
            "Order not found."
        )

    if order.status == new_status:

        return order

    allowed_statuses = ALLOWED_TRANSITIONS.get(

        order.status,

        []

    )

    if new_status not in allowed_statuses:

        raise ValidationError(

            "This order status change is not allowed."

        )

    old_status = order.status

    changed_at = timezone.now()

    timestamp_fields = {

        ProductOrder.Status.CONFIRMED:
            "confirmed_at",

        ProductOrder.Status.READY:
            "ready_at",

        ProductOrder.Status.COMPLETED:
            "completed_at",

        ProductOrder.Status.CANCELLED:
            "cancelled_at"

    }

    update_values = {

        "status": new_status,

        "updated_at": changed_at,

        timestamp_fields[new_status]: changed_at

    }

    if new_status == ProductOrder.Status.CANCELLED:

        update_values["cancelled_from_status"] = old_status

    updated = ProductOrder.objects.filter(

        pk=order.pk,

        seller=seller,

        status=old_status

    ).update(

        **update_values

    )

    if updated != 1:

        raise ValidationError(

            "Order status has changed. Please try again."

        )

    if new_status == ProductOrder.Status.CANCELLED:

        order_items = list(

            order.items.all().order_by("product_id")

        )

        products = {

            product.pk: product

            for product in ProductListing.objects.select_for_update().filter(

                pk__in=[

                    item.product_id

                    for item in order_items

                ],

                seller=seller

            ).order_by("pk")

        }

        for item in order_items:

            product = products.get(item.product_id)

            if product is None:

                raise ValidationError(

                    "Unable to restore product inventory."

                )

            stock_before = product.stock_quantity

            stock_after = stock_before + item.quantity

            if stock_after > 2147483647:

                raise ValidationError(

                    "Restored stock exceeds the allowed limit."

                )

            new_product_status = product.status

            if product.status == ProductListing.Status.SOLD_OUT:

                new_product_status = ProductListing.Status.INACTIVE

            updated_product = ProductListing.objects.filter(

                pk=product.pk,

                stock_quantity=stock_before,

                status=product.status

            ).update(

                stock_quantity=stock_after,

                status=new_product_status,

                updated_at=timezone.now()

            )

            if updated_product != 1:

                raise ValidationError(

                    "Inventory changed. Please try again."

                )

            StockMovement.objects.create(

                product=product,

                performed_by=seller,

                movement_type=StockMovement.MovementType.ADD,

                quantity=item.quantity,

                stock_before=stock_before,

                stock_after=stock_after,

                reason=f"Cancelled order {order.order_number}"

            )

    order.refresh_from_db()

    notify_product_order_status(order)

    return order
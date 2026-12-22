from django.db import transaction

from django.core.exceptions import (
    ValidationError,
    PermissionDenied
)

from django.utils import timezone

from accounts.models import CustomUser

from marketplace.models import (
    ProductListing,
    ProductCartItem
)


MAX_QUANTITY = 2_147_483_647


def validate_customer(customer):

    if (

        not customer.is_authenticated

        or not customer.is_active

        or customer.role not in [

            CustomUser.Role.FARMER,

            CustomUser.Role.BUYER

        ]

    ):

        raise PermissionDenied


def validate_quantity(quantity):

    if (

        not isinstance(quantity, int)

        or isinstance(quantity, bool)

        or quantity < 1

        or quantity > MAX_QUANTITY

    ):

        raise ValidationError(

            "Enter a valid positive quantity."

        )


def get_available_product(product_id):

    product = ProductListing.objects.filter(

        pk=product_id,

        status=ProductListing.Status.ACTIVE,

        stock_quantity__gt=0,

        seller__is_active=True,

        seller__role=CustomUser.Role.SELLER,

        seller__seller_profile__isnull=False,
        is_admin_suspended=False,

    ).first()

    if product is None:

        raise ValidationError(

            "This product is currently unavailable."

        )

    return product


@transaction.atomic
def add_to_product_cart(

    customer,

    product_id,

    quantity=1

):

    validate_customer(customer)

    validate_quantity(quantity)

    CustomUser.objects.select_for_update().get(
        pk=customer.pk
    )

    product = get_available_product(product_id)

    item = ProductCartItem.objects.select_for_update().filter(

        customer=customer,

        product=product

    ).first()

    previous_quantity = item.quantity if item else 0

    new_quantity = previous_quantity + quantity

    if new_quantity > product.stock_quantity:

        raise ValidationError(

            f"Only {product.stock_quantity} packages are available."

        )

    if item is None:

        item = ProductCartItem.objects.create(

            customer=customer,

            product=product,

            quantity=new_quantity

        )

    else:

        item.quantity = new_quantity

        item.save(

            update_fields=[

                "quantity",

                "updated_at"

            ]

        )

    return item


@transaction.atomic
def update_cart_quantity(

    customer,

    item_id,

    quantity

):

    validate_customer(customer)

    validate_quantity(quantity)

    CustomUser.objects.select_for_update().get(
        pk=customer.pk
    )

    item = ProductCartItem.objects.select_for_update().filter(

        pk=item_id,

        customer=customer

    ).first()

    if item is None:

        raise ValidationError(

            "Cart item not found."

        )

    product = get_available_product(
        item.product_id
    )

    if quantity > product.stock_quantity:

        raise ValidationError(

            f"Only {product.stock_quantity} packages are available."

        )

    item.quantity = quantity

    item.save(

        update_fields=[

            "quantity",

            "updated_at"

        ]

    )

    return item


@transaction.atomic
def remove_cart_item(customer, item_id):

    validate_customer(customer)

    CustomUser.objects.select_for_update().get(
        pk=customer.pk
    )

    deleted, _ = ProductCartItem.objects.filter(

        pk=item_id,

        customer=customer

    ).delete()

    if not deleted:

        raise ValidationError(

            "Cart item not found."

        )
    
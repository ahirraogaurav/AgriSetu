from django.db import transaction

from django.core.exceptions import (
    ValidationError,
    PermissionDenied
)

from django.utils import timezone

from accounts.models import CustomUser

from marketplace.models import (
    ProductListing,
    StockMovement
)


MAX_STOCK = 2_147_483_647


@transaction.atomic
def record_opening_stock(product):

    product = ProductListing.objects.select_for_update().get(
        pk=product.pk
    )

    if product.stock_quantity == 0:

        return None

    if product.stock_movements.exists():

        return None

    return StockMovement.objects.create(

        product=product,

        performed_by=product.seller,

        movement_type=StockMovement.MovementType.OPENING,

        quantity=product.stock_quantity,

        stock_before=0,

        stock_after=product.stock_quantity,

        reason="Opening inventory balance"

    )


@transaction.atomic
def adjust_stock(

    seller,

    product_id,

    movement_type,

    quantity,

    reason

):

    if seller.role != CustomUser.Role.SELLER:

        raise PermissionDenied

    if (

        not isinstance(quantity, int)

        or isinstance(quantity, bool)

        or quantity < 1

    ):

        raise ValidationError(
            "Quantity must be a positive whole number."
        )

    if movement_type not in [

        StockMovement.MovementType.ADD,

        StockMovement.MovementType.REMOVE

    ]:

        raise ValidationError(
            "Invalid stock movement type."
        )

    reason = str(reason or "").strip()

    if not reason or len(reason) > 250:

        raise ValidationError(

            "Enter a reason of up to 250 characters."

        )

    product = ProductListing.objects.select_for_update().filter(

        pk=product_id,

        seller=seller

    ).first()

    if product is None:

        raise ValidationError(
            "Product not found."
        )

    old_stock = product.stock_quantity

    old_status = product.status

    if movement_type == StockMovement.MovementType.ADD:

        new_stock = old_stock + quantity

    else:

        if quantity > old_stock:

            raise ValidationError(

                "Cannot remove more than the available stock."

            )

        new_stock = old_stock - quantity

    if new_stock > MAX_STOCK:

        raise ValidationError(
            "Stock quantity is too large."
        )

    new_status = old_status

    if (

        new_stock == 0

        and old_status == ProductListing.Status.ACTIVE

    ):

        new_status = ProductListing.Status.SOLD_OUT

    elif (

        new_stock > 0

        and old_status == ProductListing.Status.SOLD_OUT

    ):

        new_status = ProductListing.Status.INACTIVE

    # Verify the previous stock and status have not changed.

    updated = ProductListing.objects.filter(

        pk=product.pk,

        seller=seller,

        stock_quantity=old_stock,

        status=old_status

    ).update(

        stock_quantity=new_stock,

        status=new_status,

        updated_at=timezone.now()

    )

    if updated != 1:

        raise ValidationError(

            "Stock changed recently. Refresh and try again."

        )

    movement = StockMovement.objects.create(

        product=product,

        performed_by=seller,

        movement_type=movement_type,

        quantity=quantity,

        stock_before=old_stock,

        stock_after=new_stock,

        reason=reason

    )

    return movement
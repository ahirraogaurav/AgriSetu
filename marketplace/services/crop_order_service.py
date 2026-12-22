from django.core.exceptions import ValidationError

from django.db import transaction

from django.db.models import F, Case, When, Value

from django.utils import timezone
from accounts.models import PlatformNotification

from accounts.services.notification_service import create_notification
from accounts.models import CustomUser

from marketplace.models import (

    CropListing,

    CropRequest,

    CropOrder

)

def notify_crop_order_event(order, recipient, event):

    event_details = {

        "confirmed": (

            "New Crop Order Confirmed",

            f"The buyer has confirmed crop order #{order.pk}."

        ),

        "ready": (

            "Crop Order Ready for Collection",

            f"Your crop order #{order.pk} is ready for collection."

        ),

        "completed": (

            "Crop Order Completed",

            f"Crop order #{order.pk} has been completed successfully."

        ),

        "cancelled": (

            "Crop Order Cancelled",

            f"Crop order #{order.pk} has been cancelled."

        )

    }

    title, message = event_details[event]

    return create_notification(

        recipient=recipient,

        event_type=PlatformNotification.EventType.CROP_ORDER,

        title=title,

        message=message,

        destination=PlatformNotification.Destination.CROP_ORDERS,

        event_key=f"crop_order:{order.pk}:{event}"

    )
@transaction.atomic
def place_crop_order(buyer, request_id):

    if buyer.role != CustomUser.Role.BUYER:

        raise ValidationError(

            "Only buyers can confirm crop orders."

        )

    purchase_request = CropRequest.objects.filter(

        pk=request_id,

        buyer=buyer

    ).first()

    if purchase_request is None:

        raise ValidationError(

            "Purchase request not found."

        )

    updated = CropRequest.objects.filter(

        pk=request_id,

        buyer=buyer,

        status=CropRequest.Status.ACCEPTED

    ).update(

        status=CropRequest.Status.ORDERED,

        updated_at=timezone.now()

    )

    if not updated:

        raise ValidationError(

            "Only accepted requests can be converted into orders."

        )

    order = CropOrder.objects.create(

        purchase_request=purchase_request,

        status=CropOrder.Status.CONFIRMED

    )

    notify_crop_order_event(

        order,

        purchase_request.listing.farmer,

        "confirmed"

    )

    return order


@transaction.atomic
def mark_order_ready(farmer, order_id):

    if farmer.role != CustomUser.Role.FARMER:

        raise ValidationError("Farmer access required.")

    now = timezone.now()

    updated = CropOrder.objects.filter(

        pk=order_id,

        purchase_request__listing__farmer=farmer,

        status=CropOrder.Status.CONFIRMED

    ).update(

        status=CropOrder.Status.READY,

        ready_at=now,

        updated_at=now

    )

    if not updated:

        raise ValidationError(

            "This order cannot be marked ready."

        )
    order = CropOrder.objects.select_related(

        "purchase_request__buyer"

    ).get(

        pk=order_id,

        purchase_request__listing__farmer=farmer

    )

    notify_crop_order_event(

        order,

        order.purchase_request.buyer,

        "ready"

    )


@transaction.atomic
def complete_crop_order(buyer, order_id):

    if buyer.role != CustomUser.Role.BUYER:

        raise ValidationError("Buyer access required.")

    now = timezone.now()

    updated = CropOrder.objects.filter(

        pk=order_id,

        purchase_request__buyer=buyer,

        status=CropOrder.Status.READY

    ).update(

        status=CropOrder.Status.COMPLETED,

        completed_at=now,

        updated_at=now

    )

    if not updated:

        raise ValidationError(

            "Only orders ready for collection can be completed."

        )
    order = CropOrder.objects.select_related(

        "purchase_request__listing__farmer"

    ).get(

        pk=order_id,

        purchase_request__buyer=buyer

    )

    notify_crop_order_event(

        order,

        order.purchase_request.listing.farmer,

        "completed"

    )


@transaction.atomic
def cancel_crop_order(user, order_id):

    orders = CropOrder.objects.filter(

        pk=order_id

    ).select_related(

        "purchase_request"

    )

    if user.role == CustomUser.Role.BUYER:

        orders = orders.filter(

            purchase_request__buyer=user

        )

    elif user.role == CustomUser.Role.FARMER:

        orders = orders.filter(

            purchase_request__listing__farmer=user

        )

    else:

        raise ValidationError(

            "Order cancellation is not permitted."

        )

    order = orders.first()

    if order is None:

        raise ValidationError("Order not found.")

    now = timezone.now()

    updated = CropOrder.objects.filter(

        pk=order.pk,

        status=CropOrder.Status.CONFIRMED

    ).update(

        status=CropOrder.Status.CANCELLED,

        cancelled_at=now,

        updated_at=now

    )

    if not updated:

        raise ValidationError(

            "Only confirmed orders can be cancelled."

        )

    purchase_request = order.purchase_request

    CropListing.objects.filter(

        pk=purchase_request.listing_id

    ).update(

        quantity_kg=F("quantity_kg") + purchase_request.quantity_kg,

        status=Case(

            When(

                status=CropListing.Status.SOLD_OUT,

                then=Value(CropListing.Status.INACTIVE)

            ),

            default=F("status")

        ),

        updated_at=now

    )
    if user.role == CustomUser.Role.BUYER:

        recipient = purchase_request.listing.farmer

    else:

        recipient = purchase_request.buyer

    notify_crop_order_event(

        order,

        recipient,

        "cancelled"

    )
from django.core.exceptions import ValidationError
from accounts.models import PlatformNotification

from accounts.services.notification_service import create_notification
from django.db import transaction

from django.db.models import F, Case, When, Value

from django.utils import timezone

from accounts.models import CustomUser

from marketplace.models import CropListing, CropRequest

def notify_crop_request_event(crop_request, event):

    event_details = {

        "created": (

            "New Crop Purchase Request",

            f"New crop purchase request #{crop_request.pk} received."

        ),

        "accepted": (

            "Crop Request Accepted",

            f"Your crop purchase request #{crop_request.pk} has been accepted."

        ),

        "rejected": (

            "Crop Request Rejected",

            f"Your crop purchase request #{crop_request.pk} has been rejected."

        ),

        "cancelled": (

            "Crop Request Cancelled",

            f"Crop purchase request #{crop_request.pk} has been cancelled by the buyer."

        )

    }

    title, message = event_details[event]

    if event in ["created", "cancelled"]:

        recipient = crop_request.listing.farmer

        destination = PlatformNotification.Destination.FARMER_REQUESTS

    else:

        recipient = crop_request.buyer

        destination = PlatformNotification.Destination.BUYER_REQUESTS

    return create_notification(

        recipient=recipient,

        event_type=PlatformNotification.EventType.CROP_REQUEST,

        title=title,

        message=message,

        destination=destination,

        event_key=f"crop_request:{crop_request.pk}:{event}"

    )
@transaction.atomic
def create_crop_request(

    buyer,

    listing_id,

    quantity,

    message="",

    expected_price=None

):

    if buyer.role != CustomUser.Role.BUYER:

        raise ValidationError(

            "Only buyers can submit purchase requests."

        )

    # First, retrieve the crop listing

    listing = CropListing.objects.select_for_update().filter(

    pk=listing_id,

    status=CropListing.Status.ACTIVE,

    quantity_kg__gt=0,

    is_admin_suspended=False,

    farmer__is_active=True,

    farmer__role=CustomUser.Role.FARMER

).first()

    # Check listing availability

    if listing is None:

        raise ValidationError(

            "This crop listing is no longer available."

        )

    # Check whether the quoted price has changed

    if expected_price is not None:

        if expected_price != listing.price_per_kg:

            raise ValidationError(

                "The crop price has changed. "

                "Reload the page to review the updated price."

            )

    # Prepare the purchase request

    crop_request = CropRequest(

        listing=listing,

        buyer=buyer,

        crop_name=listing.crop_name,

        quantity_kg=quantity,

        price_per_kg=listing.price_per_kg,

        message=message,

        status=CropRequest.Status.PENDING

    )

    crop_request.full_clean()

    # Verify available quantity

    if crop_request.quantity_kg > listing.quantity_kg:

        raise ValidationError(

            "Requested quantity exceeds available stock."

        )

    crop_request.save()

    notify_crop_request_event(

        crop_request,

        "created"

    )

    return crop_request

@transaction.atomic
def accept_crop_request(farmer, request_id):

    if farmer.role != CustomUser.Role.FARMER:

        raise ValidationError("Farmer access required.")

    crop_request = CropRequest.objects.filter(

        pk=request_id,

        listing__farmer=farmer

    ).first()

    if crop_request is None:

        raise ValidationError(

            "Purchase request not found."

        )

    now = timezone.now()

    updated_request = CropRequest.objects.filter(

        pk=crop_request.pk,

        status=CropRequest.Status.PENDING

    ).update(

        status=CropRequest.Status.ACCEPTED,

        responded_at=now,

        updated_at=now

    )

    if not updated_request:

        raise ValidationError(

            "This request has already been processed."

        )

    updated_listing = CropListing.objects.filter(

        pk=crop_request.listing_id,

        farmer=farmer,

        crop_name=crop_request.crop_name,

        price_per_kg=crop_request.price_per_kg,

        status=CropListing.Status.ACTIVE,

quantity_kg__gte=crop_request.quantity_kg,

is_admin_suspended=False,

farmer__is_active=True,

farmer__role=CustomUser.Role.FARMER

    ).update(

        quantity_kg=F("quantity_kg") - crop_request.quantity_kg,

        status=Case(

            When(

                quantity_kg=crop_request.quantity_kg,

                then=Value(CropListing.Status.SOLD_OUT)

            ),

            default=Value(CropListing.Status.ACTIVE)

        ),

        updated_at=now

    )

    if not updated_listing:

        raise ValidationError(

            "The crop, price or available stock has changed. "
            "Reject this request and ask the buyer to submit a new one."

        )

    crop_request.refresh_from_db()

    notify_crop_request_event(

        crop_request,

        "accepted"

    )

    return crop_request


@transaction.atomic
def reject_crop_request(farmer, request_id):

    if farmer.role != CustomUser.Role.FARMER:

        raise ValidationError("Farmer access required.")

    updated = CropRequest.objects.filter(

        pk=request_id,

        listing__farmer=farmer,

        status=CropRequest.Status.PENDING

    ).update(

        status=CropRequest.Status.REJECTED,

        responded_at=timezone.now(),

        updated_at=timezone.now()

    )

    if not updated:

        raise ValidationError(

            "Purchase request cannot be rejected."

        )
    crop_request = CropRequest.objects.get(

        pk=request_id,

        listing__farmer=farmer

    )

    notify_crop_request_event(

        crop_request,

        "rejected"

    )


@transaction.atomic
def cancel_crop_request(buyer, request_id):

    if buyer.role != CustomUser.Role.BUYER:

        raise ValidationError("Buyer access required.")

    crop_request = CropRequest.objects.filter(

        pk=request_id,

        buyer=buyer

    ).first()

    if crop_request is None:

        raise ValidationError(

            "Purchase request not found."

        )

    if crop_request.status not in [

        CropRequest.Status.PENDING,

        CropRequest.Status.ACCEPTED

    ]:

        raise ValidationError(

            "This request cannot be cancelled."

        )

    previous_status = crop_request.status

    updated = CropRequest.objects.filter(

        pk=crop_request.pk,

        status=previous_status

    ).update(

        status=CropRequest.Status.CANCELLED,

        updated_at=timezone.now()

    )

    if not updated:

        raise ValidationError(

            "The request status has changed. Please try again."

        )

    if previous_status == CropRequest.Status.ACCEPTED:

        CropListing.objects.filter(

            pk=crop_request.listing_id

        ).update(

            quantity_kg=F("quantity_kg") + crop_request.quantity_kg,

            status=Case(

                When(

                    status=CropListing.Status.SOLD_OUT,

                    then=Value(CropListing.Status.INACTIVE)

                ),

                default=F("status")

            ),

            updated_at=timezone.now()

        )
    crop_request.refresh_from_db()

    notify_crop_request_event(

        crop_request,

        "cancelled"

    )
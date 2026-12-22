from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)

from django.db import transaction

from django.utils import timezone

from marketplace.models import (
    CropListing,
    ProductListing,
)

from administration.models import ListingModerationLog


LISTING_MODELS = {

    ListingModerationLog.ListingType.CROP:
        CropListing,

    ListingModerationLog.ListingType.PRODUCT:
        ProductListing,

}


@transaction.atomic
def moderate_listing(
    admin_user,
    listing_type,
    listing_id,
    action,
    reason
):

    if not (

        admin_user.is_authenticated

        and admin_user.is_active

        and admin_user.is_staff

        and admin_user.is_superuser

    ):

        raise PermissionDenied(
            "Administrator access required."
        )


    model = LISTING_MODELS.get(listing_type)

    if model is None:

        raise ValidationError(
            "Invalid listing type."
        )


    if action not in ["suspend", "restore"]:

        raise ValidationError(
            "Invalid moderation action."
        )


    if not isinstance(reason, str):

        raise ValidationError(
            "Invalid moderation reason."
        )

    reason = reason.strip()

    if not reason or len(reason) > 300:

        raise ValidationError(

            "Enter a moderation reason of up to "
            "300 characters."

        )


    listing = model.objects.select_for_update().filter(

        pk=listing_id

    ).first()


    if listing is None:

        raise ValidationError(
            "Listing not found."
        )


    previous_status = listing.status

    previous_suspension = listing.is_admin_suspended

    new_suspension = action == "suspend"


    # Avoid duplicate moderation events.

    if previous_suspension == new_suspension:

        return listing


    new_status = previous_status


    # Suspended active listings become inactive.

    if (

        new_suspension

        and previous_status == model.Status.ACTIVE

    ):

        new_status = model.Status.INACTIVE


    updated = model.objects.filter(

        pk=listing.pk,

        status=previous_status,

        is_admin_suspended=previous_suspension

    ).update(

        is_admin_suspended=new_suspension,

        status=new_status,

        updated_at=timezone.now()

    )


    if not updated:

        raise ValidationError(

            "The listing has changed. "
            "Please refresh and try again."

        )


    listing_name = (

        listing.crop_name

        if listing_type == ListingModerationLog.ListingType.CROP

        else listing.product_name

    )


    ListingModerationLog.objects.create(

        actor=admin_user,

        actor_username=admin_user.username,

        listing_type=listing_type,

        listing_id=listing.pk,

        listing_name=listing_name,

        action=(

            ListingModerationLog.Action.SUSPENDED

            if new_suspension

            else ListingModerationLog.Action.RESTORED

        ),

        reason=reason,

        previous_status=previous_status,

        resulting_status=new_status

    )


    listing.refresh_from_db()

    return listing
from accounts.models import CustomUser

from .models import CropListing


def get_available_crop_listings():

    return CropListing.objects.filter(

        status=CropListing.Status.ACTIVE,

        quantity_kg__gt=0,

        is_admin_suspended=False,

        farmer__is_active=True,

        farmer__role=CustomUser.Role.FARMER

    )
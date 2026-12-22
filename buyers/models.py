from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError
from django.conf import settings
from django.db import models
from accounts.models import CustomUser


class BuyerProfile(models.Model):

    user = models.OneToOneField(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="buyer_profile",

        limit_choices_to={
            "role": CustomUser.Role.BUYER
        }

    )

    state = models.CharField(
        max_length=100,
        blank=True
    )

    district = models.CharField(
        max_length=100,
        blank=True
    )

    village = models.CharField(
        max_length=100,
        blank=True
    )

    interested_crops = models.CharField(
        max_length=250,
        blank=True
    )

    business_name = models.CharField(
        max_length=150,
        blank=True
    )

    business_address = models.TextField(
        max_length=500,
        blank=True
    )

    description = models.TextField(
        max_length=1000,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def clean(self):

        if self.user_id:

            if self.user.role != CustomUser.Role.BUYER:

                raise ValidationError({
                    "user": "Only buyers can create buyer profiles."
                })

    def __str__(self):

        return f"{self.user.username} - Buyer Profile"

class SavedCrop(models.Model):

    buyer = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="saved_crop_listings",

        limit_choices_to={

            "role": "buyer"

        }

    )

    listing = models.ForeignKey(

        "marketplace.CropListing",

        on_delete=models.CASCADE,

        related_name="saved_by_buyers"

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )


    class Meta:

        ordering = ["-created_at", "-pk"]

        constraints = [

            models.UniqueConstraint(

                fields=["buyer", "listing"],

                name="unique_buyer_saved_crop"

            )

        ]

        indexes = [

            models.Index(

                fields=["buyer", "-created_at"],

                name="saved_crop_buyer_created_idx"

            )

        ]


    def __str__(self):

        return f"{self.buyer.username} - {self.listing.crop_name}"
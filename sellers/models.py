from django.db import models

from django.conf import settings

from django.core.exceptions import ValidationError

from accounts.models import CustomUser


class SellerProfile(models.Model):

    class BusinessType(models.TextChoices):

        RETAILER = "retailer", "Retailer"

        WHOLESALER = "wholesaler", "Wholesaler"

        DISTRIBUTOR = "distributor", "Distributor"

        MANUFACTURER = "manufacturer", "Manufacturer"

        OTHER = "other", "Other"


    user = models.OneToOneField(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="seller_profile",

        limit_choices_to={

            "role": CustomUser.Role.SELLER

        }

    )

    business_name = models.CharField(
        max_length=150
    )

    business_type = models.CharField(

        max_length=30,

        choices=BusinessType.choices

    )

    contact_phone = models.CharField(

        max_length=20,

        blank=True

    )

    state = models.CharField(
        max_length=100
    )

    district = models.CharField(
        max_length=100
    )

    village = models.CharField(
        max_length=100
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

            if self.user.role != CustomUser.Role.SELLER:

                raise ValidationError({

                    "user": "Only sellers can create business profiles."

                })


    def __str__(self):

        return self.business_name

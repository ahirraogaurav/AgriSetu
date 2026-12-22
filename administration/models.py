from django.conf import settings

from django.db import models


class AdminAuditLog(models.Model):

    class Action(models.TextChoices):

        USER_ACTIVATED = "user_activated", "User Activated"

        USER_DEACTIVATED = "user_deactivated", "User Deactivated"

        USERNAME_REMINDER_REQUESTED = (
            "username_reminder",
            "Username Reminder Requested"
        )

        PASSWORD_RESET_REQUESTED = (
            "password_reset",
            "Password Reset Requested"
        )

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="administration_audit_actions"
    )

    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="administration_audit_targets"
    )

    actor_username = models.CharField(
        max_length=150
    )

    target_username = models.CharField(
        max_length=150
    )

    action = models.CharField(
        max_length=30,
        choices=Action.choices
    )

    reason = models.CharField(
        max_length=300
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = ["-created_at", "-pk"]

    def __str__(self):

        return (
            f"{self.actor_username}: "
            f"{self.get_action_display()} - "
            f"{self.target_username}"
        )

class ListingModerationLog(models.Model):

    class ListingType(models.TextChoices):

        CROP = "crop", "Crop Listing"

        PRODUCT = "product", "Product Listing"

    class Action(models.TextChoices):

        SUSPENDED = "suspended", "Listing Suspended"

        RESTORED = "restored", "Listing Restored"


    actor = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.SET_NULL,

        null=True,

        related_name="listing_moderation_actions"

    )

    actor_username = models.CharField(

        max_length=150

    )

    listing_type = models.CharField(

        max_length=20,

        choices=ListingType.choices

    )

    listing_id = models.PositiveBigIntegerField()

    listing_name = models.CharField(

        max_length=150

    )

    action = models.CharField(

        max_length=20,

        choices=Action.choices

    )

    reason = models.CharField(

        max_length=300

    )

    previous_status = models.CharField(

        max_length=20

    )

    resulting_status = models.CharField(

        max_length=20

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    class Meta:

        ordering = ["-created_at", "-pk"]

        indexes = [

            models.Index(

                fields=["listing_type", "listing_id"],

                name="admin_listing_log_idx"

            )

        ]

    def __str__(self):

        return (

            f"{self.get_action_display()} - "

            f"{self.listing_name}"

        )
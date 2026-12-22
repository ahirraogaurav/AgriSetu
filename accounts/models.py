from django.db import models
from django.contrib.auth.models import AbstractUser, UserManager
from django.conf import settings
from django.db.models.functions import Lower, Trim, Length
import uuid

from django.conf import settings
from django.db.models.lookups import GreaterThan
class CustomUserManager(UserManager):

    def create_superuser(
        self,
        username,
        email=None,
        password=None,
        **extra_fields
    ):

        extra_fields.setdefault("role", "admin")

        if extra_fields["role"] != "admin":
            raise ValueError("Superuser must have the admin role.")

        return super().create_superuser(
            username,
            email,
            password,
            **extra_fields
        )


class CustomUser(AbstractUser):

    class Role(models.TextChoices):

        FARMER = "farmer", "Farmer"

        SELLER = "seller", "Seller"

        BUYER = "buyer", "Buyer / Exporter"

        ADMIN = "admin", "Administrator"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.FARMER
    )
    unread_auto_refresh = models.BooleanField(
    default=False
    )
    seller_default_low_stock_threshold = models.PositiveIntegerField(
    default=5
    )
    email = models.EmailField(

        max_length=254,

        blank=False

    )

    phone = models.CharField(
        max_length=15,
        blank=True
    )

    profile_image = models.ImageField(
        upload_to="profiles/%Y/%m/",
        blank=True,
        null=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )
    verified_email = models.EmailField(

        max_length=254,

        blank=True,

        default="",

        editable=False

    )

    email_verified_at = models.DateTimeField(

        null=True,

        blank=True,

        editable=False

    )

    @property
    def is_email_verified(self):

        return bool(

            self.email_verified_at

            and self.email.strip()

            and self.verified_email == self.email.strip()

        )

    objects = CustomUserManager()
    class Meta(AbstractUser.Meta):

        constraints = [

            models.UniqueConstraint(

                Lower(Trim("email")),

                name="accounts_unique_normalized_email"

            ),

            models.CheckConstraint(

                condition=GreaterThan(

                    Length(Trim("email")),

                    models.Value(0)

                ),

                name="accounts_email_required"

            )

        ]

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
class PlatformNotification(models.Model):

    class EventType(models.TextChoices):
        FARM_ACTIVITY = (

            "farm_activity",

            "Farm Activity Reminder"

        )

        CONNECTION_REQUEST = (
            "connection_request",
            "Connection Request"
        )

        CONNECTION_ACCEPTED = (
            "connection_accepted",
            "Connection Accepted"
        )

        GROUP_INVITATION = (
            "group_invitation",
            "Group Invitation"
        )

        GROUP_MEMBERSHIP = (
            "group_membership",
            "Group Membership"
        )

        CROP_REQUEST = (
            "crop_request",
            "Crop Request"
        )

        CROP_ORDER = (
            "crop_order",
            "Crop Order"
        )

        PRODUCT_ORDER = (
            "product_order",
            "Product Order"
        )

        SYSTEM = (
            "system",
            "System Notification"
        )
        SUPPORT_TICKET = (

            "support_ticket",

            "Support Ticket"

        )


    class Destination(models.TextChoices):
        FARM_CALENDAR = (

            "farm_calendar",

            "Smart Farm Calendar"

        )

        NONE = "none", "No Destination"

        CONNECTIONS = "connections", "Connections"

        GROUPS = "groups", "Community Groups"

        FARMER_REQUESTS = "farmer_requests", "Buyer Requests"

        BUYER_REQUESTS = "buyer_requests", "Purchase Requests"

        CROP_ORDERS = "crop_orders", "Crop Orders"

        PRODUCT_ORDERS = "product_orders", "Product Orders"

        SELLER_ORDERS = "seller_orders", "Seller Orders"

        SUPPORT_TICKETS = "support_tickets", "Support Tickets"


    recipient = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="platform_notifications"

    )
    SUPPORT_TICKETS = (

        "support_tickets",

        "Support Tickets"

    )

    event_type = models.CharField(

        max_length=30,

        choices=EventType.choices

    )

    title = models.CharField(

        max_length=120

    )

    message = models.CharField(

        max_length=500

    )

    destination = models.CharField(

        max_length=30,

        choices=Destination.choices,

        default=Destination.NONE

    )

    event_key = models.CharField(

        max_length=160,

        blank=True,

        default=""

    )

    read_at = models.DateTimeField(

        null=True,

        blank=True

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    class Meta:

        ordering = ["-created_at", "-pk"]

        indexes = [

            models.Index(

                fields=[

                    "recipient",

                    "read_at",

                    "-created_at"

                ],

                name="platform_notification_idx"

            )

        ]

        constraints = [

            models.UniqueConstraint(

                fields=["recipient", "event_key"],

                condition=~models.Q(event_key=""),

                name="unique_notification_event"

            )

        ]

    @property
    def is_read(self):

        return self.read_at is not None

    def __str__(self):

        return f"{self.recipient_id}: {self.title}"

class AccountRecoveryBucket(models.Model):

    class Scope(models.TextChoices):

        IP = "ip", "IP Address"

        EMAIL = "email", "Email Address"

    scope = models.CharField(

        max_length=10,

        choices=Scope.choices

    )

    subject = models.CharField(

        max_length=64

    )

    window_start = models.DateTimeField()

    request_count = models.PositiveIntegerField(

        default=0

    )

    class Meta:

        constraints = [

            models.UniqueConstraint(

                fields=[

                    "scope",

                    "subject",

                    "window_start"

                ],

                name="unique_account_recovery_window"

            )

        ]

        indexes = [

            models.Index(

                fields=["window_start"],

                name="account_recovery_window_idx"

            )

        ]

    def __str__(self):

        return f"{self.scope}: {self.request_count}"
class EmailVerificationChallenge(models.Model):

    user = models.OneToOneField(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="email_verification_challenge"

    )

    email = models.EmailField(

        max_length=254

    )

    token_digest = models.CharField(

        max_length=64

    )

    expires_at = models.DateTimeField()

    updated_at = models.DateTimeField(

        auto_now=True

    )

    def __str__(self):

        return f"Email verification for user {self.user_id}"

class EmailChangeChallenge(models.Model):

    user = models.OneToOneField(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="pending_email_change"

    )

    request_id = models.UUIDField(

        default=uuid.uuid4,

        unique=True,

        editable=False

    )

    old_email = models.EmailField(

        max_length=254

    )

    new_email = models.EmailField(

        max_length=254

    )

    old_token_digest = models.CharField(

        max_length=64

    )

    new_token_digest = models.CharField(

        max_length=64

    )

    cancel_token_digest = models.CharField(

        max_length=64

    )

    password_auth_hash = models.CharField(

        max_length=64

    )

    old_approved_at = models.DateTimeField(

        null=True,

        blank=True

    )

    new_verified_at = models.DateTimeField(

        null=True,

        blank=True

    )

    expires_at = models.DateTimeField()

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )

    class Meta:

        indexes = [

            models.Index(

                fields=["expires_at"],

                name="email_change_expiry_idx"

            )

        ]

    def __str__(self):

        return f"Email change request for user {self.user_id}"
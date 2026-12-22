import uuid

from django.conf import settings
from django.db import models


class SupportTicket(models.Model):

    class Category(models.TextChoices):

        ACCOUNT = "account", "Account and Login"

        MARKETPLACE = "marketplace", "Marketplace"

        ORDERS = "orders", "Orders and Purchases"

        COMMUNITY = "community", "Community"

        AI_TOOLS = "ai_tools", "AI Agricultural Tools"

        AI_ASSISTANT = "ai_assistant", "AI Assistant"

        TECHNICAL = "technical", "Technical Issue"

        OTHER = "other", "Other"


    class Status(models.TextChoices):

        OPEN = "open", "Open"

        IN_PROGRESS = "in_progress", "In Progress"

        RESOLVED = "resolved", "Resolved"

        CLOSED = "closed", "Closed"


    reference = models.UUIDField(

        default=uuid.uuid4,

        unique=True,

        editable=False

    )

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="support_tickets",

        null=True,

        blank=True

    )

    contact_name = models.CharField(

        max_length=150

    )

    contact_email = models.EmailField(

        max_length=254

    )

    category = models.CharField(

        max_length=30,

        choices=Category.choices,

        default=Category.OTHER

    )

    subject = models.CharField(

        max_length=200

    )

    message = models.TextField(

        max_length=5000

    )

    status = models.CharField(

        max_length=20,

        choices=Status.choices,

        default=Status.OPEN

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )

    resolved_at = models.DateTimeField(

        null=True,

        blank=True

    )

    closed_at = models.DateTimeField(

        null=True,

        blank=True

    )


    class Meta:

        ordering = ["-updated_at", "-pk"]

        indexes = [

            models.Index(

                fields=["user", "status"]

            ),

            models.Index(

                fields=["status", "-created_at"]

            )

        ]


    @property
    def ticket_number(self):

        return f"AGR-S-{self.pk:06d}"


    @property
    def is_guest_ticket(self):

        return self.user_id is None


    @property
    def can_reply(self):

        return self.status in [

            self.Status.OPEN,

            self.Status.IN_PROGRESS

        ]


    def __str__(self):

        return f"{self.ticket_number} - {self.subject}"


class SupportReply(models.Model):

    ticket = models.ForeignKey(

        SupportTicket,

        on_delete=models.CASCADE,

        related_name="replies"

    )

    author = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.SET_NULL,

        related_name="support_replies",

        null=True,

        blank=True

    )

    message = models.TextField(

        max_length=5000

    )

    is_staff_reply = models.BooleanField(

        default=False

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )


    class Meta:

        ordering = ["created_at", "pk"]


    def __str__(self):

        return f"Reply to {self.ticket.ticket_number}"

class SupportRateBucket(models.Model):

    class Scope(models.TextChoices):

        CREATE_IP = "create_ip", "Ticket Creation IP"

        CREATE_USER = "create_user", "Ticket Creation User"

        REPLY_IP = "reply_ip", "Support Reply IP"

        REPLY_USER = "reply_user", "Support Reply User"


    scope = models.CharField(

        max_length=20,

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

                name="unique_support_rate_window"

            )

        ]

        indexes = [

            models.Index(fields=["window_start"])

        ]
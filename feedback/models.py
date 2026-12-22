import uuid

from django.conf import settings

from django.core.validators import (
    MinValueValidator,
    MaxValueValidator
)

from django.db import models


class UserFeedback(models.Model):

    class FeedbackType(models.TextChoices):

        FEEDBACK = "feedback", "General Feedback"

        SUGGESTION = "suggestion", "Feature Suggestion"


    class Category(models.TextChoices):

        GENERAL = "general", "General Experience"

        MARKETPLACE = "marketplace", "Agricultural Marketplace"

        AI_TOOLS = "ai_tools", "AI Agricultural Tools"

        AI_ASSISTANT = "ai_assistant", "AI Assistant"

        COMMUNITY = "community", "Community"

        SUPPORT = "support", "Customer Support"

        DESIGN = "design", "Website Design and Usability"

        OTHER = "other", "Other"


    class Status(models.TextChoices):

        SUBMITTED = "submitted", "Submitted"

        REVIEWED = "reviewed", "Reviewed"


    reference = models.UUIDField(

        default=uuid.uuid4,

        unique=True,

        editable=False

    )

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="feedback_submissions"

    )

    feedback_type = models.CharField(

        max_length=20,

        choices=FeedbackType.choices,

        default=FeedbackType.FEEDBACK

    )

    category = models.CharField(

        max_length=30,

        choices=Category.choices,

        default=Category.GENERAL

    )

    rating = models.PositiveSmallIntegerField(

        null=True,

        blank=True,

        validators=[

            MinValueValidator(1),

            MaxValueValidator(5)

        ]

    )

    subject = models.CharField(

        max_length=200

    )

    message = models.TextField(

        max_length=3000

    )

    status = models.CharField(

        max_length=20,

        choices=Status.choices,

        default=Status.SUBMITTED

    )

    reviewed_by = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.SET_NULL,

        related_name="reviewed_feedback",

        null=True,

        blank=True

    )

    reviewed_at = models.DateTimeField(

        null=True,

        blank=True

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )


    class Meta:

        ordering = ["-created_at", "-pk"]

        indexes = [

            models.Index(

                fields=["user", "-created_at"]

            ),

            models.Index(

                fields=["status", "-created_at"]

            )

        ]

        constraints = [

            models.CheckConstraint(

                condition=(

                    models.Q(rating__isnull=True)

                    | models.Q(

                        rating__gte=1,

                        rating__lte=5

                    )

                ),

                name="valid_user_feedback_rating"

            )

        ]


    @property
    def feedback_number(self):

        return f"AGR-F-{self.pk:06d}"


    def __str__(self):

        return f"{self.feedback_number} - {self.subject}"
from django.conf import settings

from django.db import models


class AIConversation(models.Model):

    class Language(models.TextChoices):

        AUTO = "auto", "Automatic"

        ENGLISH = "en", "English"

        HINDI = "hi", "Hindi"

        MARATHI = "mr", "Marathi"

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="ai_conversations"

    )

    title = models.CharField(

        max_length=120,

        default="New Conversation"

    )

    language = models.CharField(

        max_length=10,

        choices=Language.choices,

        default=Language.AUTO

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )

    class Meta:

        ordering = ["-updated_at", "-pk"]

        indexes = [

            models.Index(

                fields=["user", "-updated_at"],

                name="ai_chat_user_updated_idx"

            )

        ]

    def __str__(self):

        return f"{self.title} ({self.user_id})"


class AIMessage(models.Model):

    class Role(models.TextChoices):

        USER = "user", "User"

        ASSISTANT = "assistant", "AI Assistant"

    conversation = models.ForeignKey(

        AIConversation,

        on_delete=models.CASCADE,

        related_name="messages"

    )

    role = models.CharField(

        max_length=20,

        choices=Role.choices

    )

    content = models.TextField()

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    class Meta:

        ordering = ["id"]

        indexes = [

            models.Index(

                fields=["conversation", "id"],

                name="ai_message_chat_idx"

            )

        ]

        constraints = [

            models.CheckConstraint(

                condition=models.Q(

                    role__in=["user", "assistant"]

                ),

                name="valid_ai_message_role"

            )

        ]

    def __str__(self):

        return (

            f"{self.get_role_display()} - "

            f"Conversation {self.conversation_id}"

        )

class AIUsageBucket(models.Model):

    class Scope(models.TextChoices):

        USER_MINUTE = "user_minute", "User Minute"

        USER_DAY = "user_day", "User Day"

        GLOBAL_MINUTE = "global_minute", "Global Minute"

        GLOBAL_DAY = "global_day", "Global Day"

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

                name="unique_ai_usage_window"

            )

        ]

        indexes = [

            models.Index(

                fields=["window_start"],

                name="ai_usage_window_idx"

            )

        ]

    def __str__(self):

        return (

            f"{self.scope}: "

            f"{self.subject} - "

            f"{self.request_count}"

        )
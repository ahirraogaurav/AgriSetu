from types import SimpleNamespace

from unittest.mock import patch

from django.conf import settings
from accounts.test_utils import (
    mark_test_users_verified,
    mark_test_user_verified,
)
from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)

from django.test import (
    TestCase,
    Client,
    override_settings,
)

from django.urls import reverse

from accounts.models import CustomUser

from assistant.models import (
    AIConversation,
    AIMessage,
)

from assistant.services.chat_service import (
    create_conversation,
    send_message,
    require_assistant_user,
)

from assistant.services.formatting_service import (
    format_ai_response,
)

from assistant.services.rate_limit_service import (
    AIRateLimitError,
)


@override_settings(

    GROQ_USER_MINUTE_LIMIT=100,

    GROQ_USER_DAILY_LIMIT=100,

    GROQ_GLOBAL_MINUTE_LIMIT=100,

    GROQ_GLOBAL_DAILY_LIMIT=100,

)
class AIAssistantTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.farmer = CustomUser.objects.create_user(

            username="assistant_farmer",

            email="assistant_farmer@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.FARMER

        )

        cls.buyer = CustomUser.objects.create_user(

            username="assistant_buyer",

            email="assistant_buyer@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.BUYER

        )

        cls.seller = CustomUser.objects.create_user(

            username="assistant_seller",

            email="assistant_seller@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.SELLER

        )

        cls.conversation = AIConversation.objects.create(

            user=cls.farmer,

            title="New Conversation"

        )
        mark_test_users_verified()


    # ==========================================
    # AUTHENTICATION AND ROLE ACCESS
    # ==========================================

    def test_login_required(self):

        response = self.client.get(

            reverse("assistant:home")

        )

        self.assertEqual(response.status_code, 302)


    def test_all_three_roles_can_access_assistant(self):

        for user in [

            self.farmer,

            self.buyer,

            self.seller

        ]:

            self.client.force_login(user)

            response = self.client.get(

                reverse("assistant:home")

            )

            self.assertEqual(response.status_code, 200)


    def test_home_does_not_create_conversation(self):

        self.client.force_login(self.farmer)

        original_count = AIConversation.objects.count()

        self.client.get(

            reverse("assistant:home")

        )

        self.assertEqual(

            AIConversation.objects.count(),

            original_count

        )


    def test_invalid_role_denied(self):

        user = SimpleNamespace(

            is_authenticated=True,

            is_active=True,

            role="unsupported"

        )

        with self.assertRaises(PermissionDenied):

            require_assistant_user(user)


    # ==========================================
    # CONVERSATION CREATION
    # ==========================================

    def test_create_conversation(self):

        self.client.force_login(self.buyer)

        response = self.client.post(

            reverse("assistant:create_chat"),

            {

                "language": "mr"

            }

        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(

            AIConversation.objects.filter(

                user=self.buyer,

                language="mr"

            ).exists()

        )


    def test_invalid_language_rejected(self):

        with self.assertRaises(ValidationError):

            create_conversation(

                user=self.farmer,

                language="invalid"

            )


    def test_create_requires_post(self):

        self.client.force_login(self.farmer)

        response = self.client.get(

            reverse("assistant:create_chat")

        )

        self.assertEqual(response.status_code, 405)


    # ==========================================
    # CONVERSATION PRIVACY
    # ==========================================

    def test_owner_can_view_conversation(self):

        self.client.force_login(self.farmer)

        response = self.client.get(

            reverse(

                "assistant:conversation_detail",

                args=[self.conversation.pk]

            )

        )

        self.assertEqual(response.status_code, 200)


    def test_outsider_cannot_view_conversation(self):

        self.client.force_login(self.buyer)

        response = self.client.get(

            reverse(

                "assistant:conversation_detail",

                args=[self.conversation.pk]

            )

        )

        self.assertEqual(response.status_code, 404)


    @patch("assistant.services.chat_service.generate_ai_reply")
    def test_outsider_cannot_send_message(self, mock_reply):

        self.client.force_login(self.buyer)

        response = self.client.post(

            reverse(

                "assistant:send_message",

                args=[self.conversation.pk]

            ),

            {

                "content": "Unauthorized question"

            }

        )

        self.assertEqual(response.status_code, 404)

        mock_reply.assert_not_called()


    def test_send_requires_post(self):

        self.client.force_login(self.farmer)

        response = self.client.get(

            reverse(

                "assistant:send_message",

                args=[self.conversation.pk]

            )

        )

        self.assertEqual(response.status_code, 405)


    # ==========================================
    # AI MESSAGING
    # ==========================================

    @patch("assistant.services.chat_service.generate_ai_reply")
    def test_ajax_send_message(self, mock_reply):

        mock_reply.return_value = "**Crop rotation advice**"

        self.client.force_login(self.farmer)

        response = self.client.post(

            reverse(

                "assistant:send_message",

                args=[self.conversation.pk]

            ),

            {

                "content": "Explain crop rotation"

            },

            HTTP_X_REQUESTED_WITH="XMLHttpRequest"

        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertTrue(data["success"])

        self.assertIn(

            "<strong>Crop rotation advice</strong>",

            data["assistant_message"]["formatted_content"]

        )

        self.assertEqual(

            self.conversation.messages.count(),

            2

        )

        self.conversation.refresh_from_db()

        self.assertEqual(

            self.conversation.title,

            "Explain crop rotation"

        )


    @patch("assistant.services.chat_service.generate_ai_reply")
    def test_blank_message_rejected(self, mock_reply):

        with self.assertRaises(ValidationError):

            send_message(

                self.farmer,

                self.conversation.pk,

                "   "

            )

        mock_reply.assert_not_called()


    @patch("assistant.services.chat_service.generate_ai_reply")
    def test_long_message_rejected(self, mock_reply):

        content = "a" * (

            settings.GROQ_MAX_USER_MESSAGE_LENGTH + 1

        )

        with self.assertRaises(ValidationError):

            send_message(

                self.farmer,

                self.conversation.pk,

                content

            )

        mock_reply.assert_not_called()


    @patch("assistant.services.chat_service.generate_ai_reply")
    def test_conversation_history_used(self, mock_reply):

        mock_reply.return_value = "Agricultural advice"

        send_message(

            self.farmer,

            self.conversation.pk,

            "First question"

        )

        send_message(

            self.farmer,

            self.conversation.pk,

            "Second question"

        )

        history = mock_reply.call_args.kwargs["history"]

        self.assertEqual(len(history), 2)

        self.assertEqual(history[0].content, "First question")

        self.assertEqual(history[1].content, "Agricultural advice")

        self.assertEqual(

            self.conversation.messages.count(),

            4

        )


    @patch("assistant.services.chat_service.generate_ai_reply")
    def test_api_failure_does_not_save_messages(self, mock_reply):

        mock_reply.side_effect = ValidationError(

            "AI Assistant unavailable."

        )

        with self.assertRaises(ValidationError):

            send_message(

                self.farmer,

                self.conversation.pk,

                "Test question"

            )

        self.assertEqual(

            self.conversation.messages.count(),

            0

        )


    # ==========================================
    # RENAME CONVERSATION
    # ==========================================

    def test_rename_own_conversation(self):

        self.client.force_login(self.farmer)

        response = self.client.post(

            reverse(

                "assistant:rename_chat",

                args=[self.conversation.pk]

            ),

            {

                "title": "Crop Planning"

            }

        )

        self.assertEqual(response.status_code, 302)

        self.conversation.refresh_from_db()

        self.assertEqual(

            self.conversation.title,

            "Crop Planning"

        )


    def test_cannot_rename_other_conversation(self):

        self.client.force_login(self.buyer)

        response = self.client.post(

            reverse(

                "assistant:rename_chat",

                args=[self.conversation.pk]

            ),

            {

                "title": "Unauthorized Rename"

            }

        )

        self.assertEqual(response.status_code, 404)


    # ==========================================
    # DELETE CONVERSATION
    # ==========================================

    def test_delete_own_conversation(self):

        AIMessage.objects.create(

            conversation=self.conversation,

            role=AIMessage.Role.USER,

            content="Test message"

        )

        conversation_id = self.conversation.pk

        self.client.force_login(self.farmer)

        response = self.client.post(

            reverse(

                "assistant:delete_chat",

                args=[conversation_id]

            )

        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(

            AIConversation.objects.filter(

                pk=conversation_id

            ).exists()

        )

        self.assertFalse(

            AIMessage.objects.filter(

                conversation_id=conversation_id

            ).exists()

        )


    def test_cannot_delete_other_conversation(self):

        self.client.force_login(self.buyer)

        response = self.client.post(

            reverse(

                "assistant:delete_chat",

                args=[self.conversation.pk]

            )

        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(

            AIConversation.objects.filter(

                pk=self.conversation.pk

            ).exists()

        )


    # ==========================================
    # LANGUAGE SETTINGS
    # ==========================================

    def test_change_conversation_language(self):

        self.client.force_login(self.farmer)

        response = self.client.post(

            reverse(

                "assistant:change_language",

                args=[self.conversation.pk]

            ),

            {

                "language": "mr"

            }

        )

        self.assertEqual(response.status_code, 302)

        self.conversation.refresh_from_db()

        self.assertEqual(

            self.conversation.language,

            AIConversation.Language.MARATHI

        )


    def test_cannot_change_other_users_language(self):

        self.client.force_login(self.buyer)

        response = self.client.post(

            reverse(

                "assistant:change_language",

                args=[self.conversation.pk]

            ),

            {

                "language": "hi"

            }

        )

        self.assertEqual(response.status_code, 404)


    # ==========================================
    # SEARCH PRIVACY
    # ==========================================

    def test_search_is_private(self):

        AIMessage.objects.create(

            conversation=self.conversation,

            role=AIMessage.Role.USER,

            content="Explain irrigation"

        )

        other_conversation = AIConversation.objects.create(

            user=self.buyer,

            title="Irrigation Advice"

        )

        self.client.force_login(self.farmer)

        response = self.client.get(

            reverse("assistant:home"),

            {

                "q": "irrigation"

            }

        )

        self.assertEqual(response.status_code, 200)

        visible_ids = [

            item.pk

            for item in response.context["conversation_page"]

        ]

        self.assertIn(

            self.conversation.pk,

            visible_ids

        )

        self.assertNotIn(

            other_conversation.pk,

            visible_ids

        )


    # ==========================================
    # CSRF PROTECTION
    # ==========================================

    def test_send_requires_csrf(self):

        client = Client(enforce_csrf_checks=True)

        client.force_login(self.farmer)

        response = client.post(

            reverse(

                "assistant:send_message",

                args=[self.conversation.pk]

            ),

            {

                "content": "Test question"

            }

        )

        self.assertEqual(response.status_code, 403)


    # ==========================================
    # RATE LIMIT RESPONSE
    # ==========================================

    def test_rate_limit_returns_429(self):

        self.client.force_login(self.farmer)

        with patch(

            "assistant.services.chat_service.reserve_ai_request",

            side_effect=AIRateLimitError(

                "Daily usage limit reached."

            )

        ):

            with patch(

                "assistant.services.chat_service.generate_ai_reply"

            ) as mock_reply:

                response = self.client.post(

                    reverse(

                        "assistant:send_message",

                        args=[self.conversation.pk]

                    ),

                    {

                        "content": "Test question"

                    },

                    HTTP_X_REQUESTED_WITH="XMLHttpRequest"

                )

                self.assertEqual(response.status_code, 429)

                self.assertFalse(response.json()["success"])

                mock_reply.assert_not_called()


    # ==========================================
    # MARKDOWN AND HTML SECURITY
    # ==========================================

    def test_ai_response_formatting_is_safe(self):

        result = format_ai_response(

            "**Crop Advice**\n\n"

            "<script>alert(1)</script>\n\n"

            "<img src=x onerror=alert(1)>\n\n"

            "<a href='javascript:alert(1)'>Click</a>"

        )

        self.assertIn(

            "<strong>Crop Advice</strong>",

            result

        )

        self.assertNotIn("<script", result)

        self.assertNotIn("<img", result)

        self.assertNotIn("<a ", result)

        self.assertNotIn("onerror=", result)
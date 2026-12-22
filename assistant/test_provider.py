from types import SimpleNamespace
from unittest.mock import patch

from django.test import (
    SimpleTestCase,
    TestCase,
    override_settings
)

from django.urls import reverse
from django.utils import timezone

from groq import GroqError

from accounts.models import CustomUser

from assistant.models import (
    AIConversation,
    AIMessage
)

from assistant.services.chat_service import (
    generate_ai_reply,
    create_conversation
)

from assistant.services.rate_limit_service import (
    AIRateLimitError,
    AIServiceUnavailableError
)


class MockGroqRateLimitError(GroqError):

    status_code = 429


@override_settings(

    GROQ_API_KEY="test-api-key",

    GROQ_MODEL="test-model",

    GROQ_TIMEOUT=30,

    GROQ_MAX_COMPLETION_TOKENS=100

)
class AssistantProviderTests(SimpleTestCase):

    def setUp(self):

        self.user = SimpleNamespace(

            role=CustomUser.Role.FARMER

        )

        self.conversation = SimpleNamespace(

            language=AIConversation.Language.ENGLISH

        )


    def generate_reply(self):

        return generate_ai_reply(

            user=self.user,

            conversation=self.conversation,

            history=[],

            question="How can I improve soil health?"

        )


    @patch("assistant.services.chat_service.Groq")
    def test_successful_provider_response(self, mock_groq):

        mock_groq.return_value.chat.completions.create.return_value = (
            SimpleNamespace(

                choices=[

                    SimpleNamespace(

                        message=SimpleNamespace(

                            content="  Improve soil health using suitable practices.  "

                        )

                    )

                ]

            )
        )

        result = self.generate_reply()

        self.assertEqual(

            result,

            "Improve soil health using suitable practices."

        )

        mock_groq.return_value.chat.completions.create.assert_called_once()


    @override_settings(GROQ_API_KEY="")
    @patch("assistant.services.chat_service.Groq")
    def test_missing_api_configuration(self, mock_groq):

        with self.assertRaises(AIServiceUnavailableError):

            self.generate_reply()

        mock_groq.assert_not_called()


    @patch("assistant.services.chat_service.Groq")
    def test_provider_returns_no_choices(self, mock_groq):

        mock_groq.return_value.chat.completions.create.return_value = (
            SimpleNamespace(
                choices=[]
            )
        )

        with self.assertRaises(AIServiceUnavailableError):

            self.generate_reply()


    @patch("assistant.services.chat_service.Groq")
    def test_provider_returns_empty_content(self, mock_groq):

        for content in ["", "   ", None]:

            with self.subTest(content=content):

                mock_groq.return_value.chat.completions.create.return_value = (
                    SimpleNamespace(

                        choices=[

                            SimpleNamespace(

                                message=SimpleNamespace(
                                    content=content
                                )

                            )

                        ]

                    )
                )

                with self.assertRaises(AIServiceUnavailableError):

                    self.generate_reply()


    @patch("assistant.services.chat_service.Groq")
    def test_provider_rate_limit_error(self, mock_groq):

        mock_groq.return_value.chat.completions.create.side_effect = (
            MockGroqRateLimitError("Test provider rate limit")
        )

        with self.assertRaises(AIRateLimitError):

            self.generate_reply()


    @patch("assistant.services.chat_service.Groq")
    def test_provider_service_failure(self, mock_groq):

        mock_groq.return_value.chat.completions.create.side_effect = (
            GroqError("Internal provider error")
        )

        with self.assertRaises(AIServiceUnavailableError) as error:

            self.generate_reply()

        self.assertNotIn(

            "Internal provider error",

            str(error.exception)

        )


class AssistantProviderResponseTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        email = "assistantprovider@agrisetu.test"

        cls.user = CustomUser.objects.create_user(

            username="assistant_provider_test",

            email=email,

            password="TestPassword@12345",

            role=CustomUser.Role.FARMER,

            verified_email=email,

            email_verified_at=timezone.now()

        )

        cls.conversation = create_conversation(
            cls.user
        )


    def setUp(self):

        self.client.force_login(self.user)


    @patch(
        "assistant.services.chat_service.generate_ai_reply",
        side_effect=AIServiceUnavailableError(
            "AI Assistant is temporarily unavailable."
        )
    )
    def test_service_unavailable_response(self, mock_reply):

        response = self.client.post(

            reverse(

                "assistant:send_message",

                args=[self.conversation.pk]

            ),

            {
                "content": "Tell me about soil health."
            },

            HTTP_X_REQUESTED_WITH="XMLHttpRequest"

        )

        self.assertEqual(
            response.status_code,
            503
        )

        self.assertFalse(
            response.json()["success"]
        )

        self.assertFalse(

            AIMessage.objects.filter(

                conversation=self.conversation

            ).exists()

        )


    @patch(
        "assistant.services.chat_service.generate_ai_reply",
        side_effect=AIRateLimitError(
            "Please try again after some time."
        )
    )
    def test_provider_rate_limit_response(self, mock_reply):

        response = self.client.post(

            reverse(

                "assistant:send_message",

                args=[self.conversation.pk]

            ),

            {
                "content": "Tell me about crop planning."
            },

            HTTP_X_REQUESTED_WITH="XMLHttpRequest"

        )

        self.assertEqual(
            response.status_code,
            429
        )

        self.assertFalse(
            response.json()["success"]
        )

        self.assertFalse(

            AIMessage.objects.filter(

                conversation=self.conversation

            ).exists()

        )
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser

from assistant.models import AIConversation

from assistant.services.chat_service import (
    create_conversation
)


class AssistantPrivacyTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        email = "assistantprivacy@agrisetu.test"

        cls.user = CustomUser.objects.create_user(

            username="assistant_privacy_test",

            email=email,

            password="TestPassword@12345",

            role=CustomUser.Role.FARMER,

            verified_email=email,

            email_verified_at=timezone.now()

        )

        cls.conversation = create_conversation(

            cls.user,

            AIConversation.Language.ENGLISH

        )


    def setUp(self):

        self.client.force_login(self.user)


    def assert_private_cache_headers(self, response):

        cache_control = response.headers.get(

            "Cache-Control",

            ""

        )

        self.assertIn(
            "no-store",
            cache_control
        )

        self.assertIn(
            "private",
            cache_control
        )


    def test_assistant_home_not_cached(self):

        response = self.client.get(

            reverse("assistant:home")

        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assert_private_cache_headers(
            response
        )


    def test_conversation_detail_not_cached(self):

        response = self.client.get(

            reverse(

                "assistant:conversation_detail",

                args=[self.conversation.pk]

            )

        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assert_private_cache_headers(
            response
        )


    def test_ai_privacy_notice_displayed(self):

        response = self.client.get(

            reverse(

                "assistant:conversation_detail",

                args=[self.conversation.pk]

            )

        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertContains(

            response,

            "external AI provider"

        )

        self.assertContains(

            response,

            "sensitive personal information"

        )


    def test_send_method_error_not_cached(self):

        response = self.client.get(

            reverse(

                "assistant:send_message",

                args=[self.conversation.pk]

            )

        )

        self.assertEqual(
            response.status_code,
            405
        )

        self.assert_private_cache_headers(
            response
        )
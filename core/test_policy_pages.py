from django.contrib.auth import get_user_model

from django.test import TestCase, override_settings

from django.urls import reverse


User = get_user_model()


@override_settings(EMAIL_VERIFICATION_REQUIRED=True)
class PolicyPageTests(TestCase):

    routes = [

        ("core:privacy_policy", "core/privacy_policy.html"),

        (
            "core:terms_and_conditions",
            "core/terms_and_conditions.html"
        ),

        ("core:ai_disclaimer", "core/ai_disclaimer.html")

    ]

    def test_policy_pages_are_public(self):

        for route, template in self.routes:

            with self.subTest(route=route):

                response = self.client.get(reverse(route))

                self.assertEqual(response.status_code, 200)

                self.assertTemplateUsed(response, template)

    def test_unverified_user_can_access_policies(self):

        user = User.objects.create_user(

            username="policy_test_user",

            email="policy@example.com",

            password="TestPolicy!7291",

            role="farmer"

        )

        self.client.force_login(user)

        for route, _ in self.routes:

            with self.subTest(route=route):

                response = self.client.get(reverse(route))

                self.assertEqual(response.status_code, 200)

    def test_policy_pages_reject_post(self):

        for route, _ in self.routes:

            with self.subTest(route=route):

                response = self.client.post(reverse(route))

                self.assertEqual(response.status_code, 405)

    def test_homepage_contains_policy_links(self):

        response = self.client.get(

            reverse("core:home")

        )

        for route, _ in self.routes:

            self.assertContains(

                response,

                reverse(route)

            )

    def test_registration_contains_policy_links(self):

        response = self.client.get(

            reverse("accounts:register")

        )

        self.assertContains(

            response,

            reverse("core:privacy_policy")

        )

        self.assertContains(

            response,

            reverse("core:terms_and_conditions")

        )
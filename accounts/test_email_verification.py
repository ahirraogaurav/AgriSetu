import re

from datetime import timedelta
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import EmailVerificationChallenge
from accounts.verification_service import hash_verification_token


User = get_user_model()


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    ACCOUNT_RECOVERY_BASE_URL="https://testserver",
    EMAIL_VERIFICATION_REQUIRED=True,
    EMAIL_VERIFICATION_TIMEOUT=1800,
    ACCOUNT_RECOVERY_IP_LIMIT=10,
    ACCOUNT_RECOVERY_EMAIL_LIMIT=3,
    ACCOUNT_RECOVERY_WINDOW_MINUTES=15,
)
class EmailVerificationTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = User.objects.create_user(
            username="verification_farmer",
            email="farmer@example.com",
            password="FarmTest@2026!",
            role="farmer"
        )

        cls.other = User.objects.create_user(
            username="verification_buyer",
            email="buyer@example.com",
            password="BuyerTest@2026!",
            role="buyer"
        )

        cls.admin = User.objects.create_superuser(
            username="verification_admin",
            email="admin@example.com",
            password="AdminTest@2026!"
        )

        cls.admin.verified_email = cls.admin.email
        cls.admin.email_verified_at = timezone.now()

        cls.admin.save(
            update_fields=[
                "verified_email",
                "email_verified_at"
            ]
        )

    def setUp(self):

        mail.outbox.clear()

    def request_link(self):

        self.client.force_login(self.user)

        response = self.client.post(
            reverse("accounts:resend_verification")
        )

        self.assertEqual(response.status_code, 302)

        return self.latest_link()

    def latest_link(self):

        self.assertGreater(len(mail.outbox), 0)

        match = re.search(
            r"https://testserver[^\s]+",
            mail.outbox[-1].body
        )

        self.assertIsNotNone(match)

        return urlsplit(match.group(0)).path

    def test_unverified_user_dashboard_blocked(self):

        self.client.force_login(self.user)

        response = self.client.get(
            reverse("farmers:dashboard")
        )

        self.assertRedirects(
            response,
            reverse("accounts:verify_email"),
            fetch_redirect_response=False
        )

    def test_unverified_post_blocked(self):

        self.client.force_login(self.user)

        response = self.client.post(
            reverse("accounts:dashboard")
        )

        self.assertEqual(response.status_code, 403)

    def test_verified_user_dashboard_allowed(self):

        self.user.verified_email = self.user.email
        self.user.email_verified_at = timezone.now()

        self.user.save(
            update_fields=[
                "verified_email",
                "email_verified_at"
            ]
        )

        self.client.force_login(self.user)

        response = self.client.get(
            reverse("accounts:dashboard")
        )

        self.assertRedirects(
            response,
            reverse("farmers:dashboard"),
            fetch_redirect_response=False
        )

    def test_verification_token_stored_as_hash(self):

        path = self.request_link()

        token = path.rstrip("/").split("/")[-1]

        challenge = EmailVerificationChallenge.objects.get(
            user=self.user
        )

        self.assertEqual(
            challenge.token_digest,
            hash_verification_token(token)
        )

        self.assertNotEqual(
            challenge.token_digest,
            token
        )

    def test_opening_link_does_not_verify_email(self):

        path = self.request_link()

        response = self.client.get(
            path,
            follow=True
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response["Referrer-Policy"],
            "same-origin"
        )

        self.user.refresh_from_db()

        self.assertFalse(
            self.user.is_email_verified
        )

    def test_email_verification_success_and_token_reuse(self):

        path = self.request_link()

        self.client.get(path, follow=True)

        response = self.client.post(
            reverse("accounts:verify_email_confirm")
        )

        self.assertRedirects(
            response,
            reverse("accounts:verify_email_complete")
        )

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.is_email_verified
        )

        self.assertFalse(

            EmailVerificationChallenge.objects.filter(
                user=self.user
            ).exists()

        )

        verified_at = self.user.email_verified_at

        self.client.get(path, follow=True)

        self.client.post(
            reverse("accounts:verify_email_confirm")
        )

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.email_verified_at,
            verified_at
        )

    def test_wrong_account_cannot_verify_email(self):

        path = self.request_link()

        self.client.force_login(self.other)

        self.client.get(path, follow=True)

        self.client.post(
            reverse("accounts:verify_email_confirm")
        )

        self.user.refresh_from_db()
        self.other.refresh_from_db()

        self.assertFalse(self.user.is_email_verified)

        self.assertFalse(self.other.is_email_verified)

    def test_expired_verification_link(self):

        path = self.request_link()

        EmailVerificationChallenge.objects.filter(

            user=self.user

        ).update(

            expires_at=timezone.now() - timedelta(seconds=1)

        )

        self.client.get(path, follow=True)

        self.client.post(
            reverse("accounts:verify_email_confirm")
        )

        self.user.refresh_from_db()

        self.assertFalse(self.user.is_email_verified)

    def test_resend_invalidates_old_link(self):

        old_path = self.request_link()

        self.client.post(
            reverse("accounts:resend_verification")
        )

        new_path = self.latest_link()

        self.assertNotEqual(old_path, new_path)

        self.client.get(old_path, follow=True)

        self.client.post(
            reverse("accounts:verify_email_confirm")
        )

        self.user.refresh_from_db()

        self.assertFalse(self.user.is_email_verified)

        self.client.get(new_path, follow=True)

        self.client.post(
            reverse("accounts:verify_email_confirm")
        )

        self.user.refresh_from_db()

        self.assertTrue(self.user.is_email_verified)

    def test_email_correction_requires_correct_password(self):

        self.client.force_login(self.user)

        self.client.post(

            reverse("accounts:change_email"),

            {
                "new_email": "new@example.com",
                "current_password": "wrong-password",
            }

        )

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.email,
            "farmer@example.com"
        )

        self.assertEqual(len(mail.outbox), 0)

    def test_email_correction_rejects_existing_email(self):

        self.client.force_login(self.user)

        self.client.post(

            reverse("accounts:change_email"),

            {
                "new_email": self.other.email,
                "current_password": "FarmTest@2026!",
            }

        )

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.email,
            "farmer@example.com"
        )

        self.assertEqual(len(mail.outbox), 0)

    def test_email_correction_sends_new_verification(self):

        self.client.force_login(self.user)

        response = self.client.post(

            reverse("accounts:change_email"),

            {
                "new_email": "corrected@example.com",
                "current_password": "FarmTest@2026!",
            }

        )

        self.assertEqual(response.status_code, 302)

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.email,
            "corrected@example.com"
        )

        self.assertFalse(self.user.is_email_verified)

        self.assertEqual(

            mail.outbox[0].to,

            ["corrected@example.com"]

        )

    def test_unverified_account_recovery_blocked(self):

        self.client.post(

            reverse("accounts:forgot_username"),

            {"email": self.user.email}

        )

        self.client.post(

            reverse("accounts:forgot_password"),

            {
                "username": self.user.username,
                "email": self.user.email,
            }

        )

        self.assertEqual(len(mail.outbox), 0)

    def test_admin_cannot_recover_unverified_account(self):

        self.client.force_login(self.admin)

        response = self.client.post(

            reverse(

                "administration:send_account_recovery",

                kwargs={"pk": self.user.pk}

            ),

            {
                "action": "password",
                "reason": "Testing recovery security",
            }

        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(len(mail.outbox), 0)

    def test_verification_confirmation_requires_csrf(self):

        path = self.request_link()

        client = Client(enforce_csrf_checks=True)

        client.force_login(self.user)

        client.get(path, follow=True)

        response = client.post(

            reverse("accounts:verify_email_confirm")

        )

        self.assertEqual(response.status_code, 403)

        self.user.refresh_from_db()

        self.assertFalse(self.user.is_email_verified)
import re

from datetime import timedelta
from smtplib import SMTPException
from unittest.mock import patch
from urllib.parse import urlsplit
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import EmailChangeChallenge

from accounts.test_utils import mark_test_users_verified

from accounts.verification_service import hash_verification_token


User = get_user_model()


@override_settings(
    EMAIL_VERIFICATION_REQUIRED=True,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    ACCOUNT_RECOVERY_BASE_URL="https://agrisetu.example.com",
    EMAIL_CHANGE_TIMEOUT=1800,
    ACCOUNT_RECOVERY_EMAIL_LIMIT=3,
    ACCOUNT_RECOVERY_IP_LIMIT=10,
    ACCOUNT_RECOVERY_WINDOW_MINUTES=15
)
class VerifiedEmailChangeTests(TestCase):

    PASSWORD = "AgriSetu!Secure-5839"

    OLD_EMAIL = "farmer@example.com"

    NEW_EMAIL = "newfarmer@example.com"

    @classmethod
    def setUpTestData(cls):

        cls.farmer = User.objects.create_user(

            username="email_change_farmer",

            email=cls.OLD_EMAIL,

            password=cls.PASSWORD,

            role="farmer"

        )

        cls.other_user = User.objects.create_user(

            username="email_change_buyer",

            email="buyer@example.com",

            password=cls.PASSWORD,

            role="buyer"

        )

        mark_test_users_verified()

    def setUp(self):

        self.url = reverse(

            "accounts:verified_email_change"

        )

        self.confirm_url = reverse(

            "accounts:verified_email_change_confirm"

        )

        self.cancel_url = reverse(

            "accounts:verified_email_change_cancel"

        )

        self.client.force_login(self.farmer)

    def request_change(self, **overrides):

        data = {

            "new_email": self.NEW_EMAIL,

            "current_password": self.PASSWORD

        }

        data.update(overrides)

        return self.client.post(self.url, data)

    def get_challenge(self):

        return EmailChangeChallenge.objects.get(

            user=self.farmer

        )

    def get_link(self, action):

        for message in reversed(mail.outbox):

            links = re.findall(

                r"https?://[^\s]+",

                message.body

            )

            for link in links:

                if f"/{action}/" in link:

                    return urlsplit(link).path

        self.fail(f"No email link found for {action}")

    def confirm_link(self, action, client=None):

        client = client or self.client

        response = client.get(

            self.get_link(action)

        )

        self.assertEqual(response.status_code, 302)

        response = client.get(self.confirm_url)

        self.assertEqual(response.status_code, 200)

        confirmation = client.session[

            "verified_email_change_confirmation"

        ]

        return client.post(

            self.confirm_url,

            {

                "confirmation_id": confirmation["confirmation_id"]

            }

        )

    def test_login_required(self):

        self.client.logout()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)

        self.assertIn(

            reverse("accounts:login"),

            response.url

        )

    def test_email_change_page_opens(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(

            response,

            "accounts/verified_email_change.html"

        )

    def test_request_sends_two_emails(self):

        response = self.request_change()

        self.assertEqual(response.status_code, 302)

        self.assertEqual(len(mail.outbox), 2)

        self.assertEqual(

            mail.outbox[0].to,

            [self.OLD_EMAIL]

        )

        self.assertEqual(

            mail.outbox[1].to,

            [self.NEW_EMAIL]

        )

    def test_wrong_password_rejected(self):

        response = self.request_change(

            current_password="IncorrectPassword"

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(len(mail.outbox), 0)

        self.assertFalse(

            EmailChangeChallenge.objects.exists()

        )

    def test_existing_email_rejected(self):

        response = self.request_change(

            new_email="BUYER@example.com"

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(len(mail.outbox), 0)

        self.assertFalse(

            EmailChangeChallenge.objects.exists()

        )

    def test_same_email_rejected(self):

        response = self.request_change(

            new_email=self.OLD_EMAIL.upper()

        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(

            EmailChangeChallenge.objects.exists()

        )

    def test_old_email_remains_until_confirmation(self):

        self.request_change()

        self.farmer.refresh_from_db()

        self.assertEqual(

            self.farmer.email,

            self.OLD_EMAIL

        )

        self.assertTrue(

            self.farmer.is_email_verified

        )

    def test_opening_link_does_not_confirm(self):

        self.request_change()

        self.client.get(

            self.get_link("approve-old")

        )

        self.client.get(self.confirm_url)

        challenge = self.get_challenge()

        self.assertIsNone(challenge.old_approved_at)

        self.assertIsNone(challenge.new_verified_at)

    def test_old_email_approval_only(self):

        self.request_change()

        self.confirm_link("approve-old")

        challenge = self.get_challenge()

        self.assertIsNotNone(

            challenge.old_approved_at

        )

        self.assertIsNone(

            challenge.new_verified_at

        )

        self.farmer.refresh_from_db()

        self.assertEqual(

            self.farmer.email,

            self.OLD_EMAIL

        )

    def test_new_email_verification_only(self):

        self.request_change()

        self.confirm_link("verify-new")

        challenge = self.get_challenge()

        self.assertIsNotNone(

            challenge.new_verified_at

        )

        self.assertIsNone(

            challenge.old_approved_at

        )

        self.farmer.refresh_from_db()

        self.assertEqual(

            self.farmer.email,

            self.OLD_EMAIL

        )

    def test_both_confirmations_change_email(self):

        self.request_change()

        self.confirm_link("approve-old")

        self.confirm_link("verify-new")

        self.farmer.refresh_from_db()

        self.assertEqual(

            self.farmer.email,

            self.NEW_EMAIL

        )

        self.assertEqual(

            self.farmer.verified_email,

            self.NEW_EMAIL

        )

        self.assertTrue(

            self.farmer.is_email_verified

        )

        self.assertFalse(

            EmailChangeChallenge.objects.exists()

        )

    def test_confirmations_can_be_completed_in_reverse_order(self):

        self.request_change()

        self.confirm_link("verify-new")

        self.confirm_link("approve-old")

        self.farmer.refresh_from_db()

        self.assertEqual(

            self.farmer.email,

            self.NEW_EMAIL

        )

    def test_expired_link_rejected(self):

        self.request_change()

        EmailChangeChallenge.objects.filter(

            user=self.farmer

        ).update(

            expires_at=timezone.now() - timedelta(seconds=1)

        )

        self.client.get(

            self.get_link("approve-old")

        )

        response = self.client.get(self.confirm_url)

        self.assertEqual(response.status_code, 302)

        self.farmer.refresh_from_db()

        self.assertEqual(

            self.farmer.email,

            self.OLD_EMAIL

        )

    def test_confirmation_token_cannot_be_reused(self):

        self.request_change()

        self.confirm_link("approve-old")

        self.client.get(

            self.get_link("approve-old")

        )

        response = self.client.get(self.confirm_url)

        self.assertEqual(response.status_code, 302)

    def test_other_account_cannot_approve(self):

        self.request_change()

        other_client = Client()

        other_client.force_login(self.other_user)

        other_client.get(

            self.get_link("approve-old")

        )

        response = other_client.get(self.confirm_url)

        self.assertEqual(response.status_code, 302)

        self.assertIsNone(

            self.get_challenge().old_approved_at

        )

    def test_cancel_using_email_link(self):

        self.request_change()

        self.confirm_link("cancel")

        self.assertFalse(

            EmailChangeChallenge.objects.exists()

        )

        self.farmer.refresh_from_db()

        self.assertEqual(

            self.farmer.email,

            self.OLD_EMAIL

        )

    def test_cancel_from_account_settings(self):

        self.request_change()

        challenge = self.get_challenge()

        response = self.client.post(

            self.cancel_url,

            {

                "request_id": str(challenge.request_id)

            }

        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(

            EmailChangeChallenge.objects.exists()

        )

    def test_other_account_cannot_cancel_request(self):

        self.request_change()

        challenge = self.get_challenge()

        other_client = Client()

        other_client.force_login(self.other_user)

        other_client.post(

            self.cancel_url,

            {

                "request_id": str(challenge.request_id)

            }

        )

        self.assertTrue(

            EmailChangeChallenge.objects.filter(

                pk=challenge.pk

            ).exists()

        )

    def test_cancel_requires_post(self):

        response = self.client.get(self.cancel_url)

        self.assertEqual(response.status_code, 405)

    def test_request_requires_csrf(self):

        csrf_client = Client(enforce_csrf_checks=True)

        csrf_client.force_login(self.farmer)

        response = csrf_client.post(

            self.url,

            {

                "new_email": self.NEW_EMAIL,

                "current_password": self.PASSWORD

            }

        )

        self.assertEqual(response.status_code, 403)

    def test_confirmation_requires_csrf(self):

        self.request_change()

        csrf_client = Client(enforce_csrf_checks=True)

        csrf_client.force_login(self.farmer)

        csrf_client.get(

            self.get_link("approve-old")

        )

        csrf_client.get(self.confirm_url)

        confirmation = csrf_client.session[

            "verified_email_change_confirmation"

        ]

        response = csrf_client.post(

            self.confirm_url,

            {

                "confirmation_id": confirmation["confirmation_id"]

            }

        )

        self.assertEqual(response.status_code, 403)

        self.assertIsNone(

            self.get_challenge().old_approved_at

        )

    def test_tokens_stored_as_hashes(self):

        self.request_change()

        challenge = self.get_challenge()

        old_token = self.get_link(

            "approve-old"

        ).strip("/").split("/")[-1]

        new_token = self.get_link(

            "verify-new"

        ).strip("/").split("/")[-1]

        self.assertEqual(

            challenge.old_token_digest,

            hash_verification_token(old_token)

        )

        self.assertEqual(

            challenge.new_token_digest,

            hash_verification_token(new_token)

        )

        self.assertNotEqual(old_token, new_token)

    def test_password_change_invalidates_pending_request(self):

        self.request_change()

        self.farmer.refresh_from_db()

        self.farmer.set_password(

            "NewAgriSetu!Password938"

        )

        self.farmer.save(

            update_fields=["password"]

        )

        self.client.force_login(self.farmer)

        self.client.get(

            self.get_link("approve-old")

        )

        response = self.client.get(self.confirm_url)

        self.assertEqual(response.status_code, 302)

    def test_duplicate_email_rechecked_at_completion(self):

        self.request_change()

        self.confirm_link("approve-old")

        self.other_user.email = self.NEW_EMAIL

        self.other_user.save(

            update_fields=["email"]

        )

        self.confirm_link("verify-new")

        self.farmer.refresh_from_db()

        self.assertEqual(

            self.farmer.email,

            self.OLD_EMAIL

        )

        self.assertFalse(

            EmailChangeChallenge.objects.exists()

        )

    def test_old_links_invalidated_when_new_request_created(self):

        self.request_change()

        old_link = self.get_link("approve-old")

        self.request_change(

            new_email="anotherfarmer@example.com"

        )

        self.client.get(old_link)

        response = self.client.get(self.confirm_url)

        self.assertEqual(response.status_code, 302)

        self.assertIsNone(

            self.get_challenge().old_approved_at

        )

    def test_email_change_rate_limit(self):

        for _ in range(3):

            response = self.request_change(

                current_password="WrongPassword"

            )

            self.assertEqual(response.status_code, 200)

        response = self.request_change()

        self.assertEqual(response.status_code, 429)

        self.assertFalse(

            EmailChangeChallenge.objects.exists()

        )

    @patch(

        "accounts.email_change_service.send_mail",

        side_effect=[1, SMTPException("Email delivery failed")]

    )
    def test_email_delivery_failure_cancels_request(self, mock_mail):

        response = self.request_change()

        self.assertEqual(response.status_code, 200)

        self.assertFalse(

            EmailChangeChallenge.objects.exists()

        )

        self.farmer.refresh_from_db()

        self.assertEqual(

            self.farmer.email,

            self.OLD_EMAIL

        )

    def test_recipient_rate_limit(self):

        for _ in range(3):

            response = self.request_change()

            self.assertEqual(response.status_code, 302)

        other_client = Client()

        other_client.force_login(self.other_user)

        response = other_client.post(

            self.url,

            {

                "new_email": self.NEW_EMAIL,

                "current_password": self.PASSWORD

            }

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(len(mail.outbox), 6)

        self.assertFalse(

            EmailChangeChallenge.objects.filter(

                user=self.other_user

            ).exists()

        )

    def test_cancellation_requires_csrf(self):

        self.request_change()

        challenge = self.get_challenge()

        csrf_client = Client(enforce_csrf_checks=True)

        csrf_client.force_login(self.farmer)

        response = csrf_client.post(

            self.cancel_url,

            {

                "request_id": str(challenge.request_id)

            }

        )

        self.assertEqual(response.status_code, 403)

        self.assertTrue(

            EmailChangeChallenge.objects.filter(

                pk=challenge.pk

            ).exists()

        )

    def test_wrong_token_action_rejected(self):

        self.request_change()

        old_link = self.get_link("approve-old")

        invalid_link = old_link.replace(

            "/approve-old/",

            "/verify-new/"

        )

        self.client.get(invalid_link)

        response = self.client.get(self.confirm_url)

        self.assertEqual(response.status_code, 302)

        challenge = self.get_challenge()

        self.assertIsNone(challenge.new_verified_at)

        self.assertIsNone(challenge.old_approved_at)

    def test_outdated_confirmation_page_rejected(self):

        self.request_change()

        self.client.get(

            self.get_link("approve-old")

        )

        self.client.get(self.confirm_url)

        old_confirmation = self.client.session[

            "verified_email_change_confirmation"

        ]["confirmation_id"]

        self.client.get(

            self.get_link("verify-new")

        )

        self.client.get(self.confirm_url)

        response = self.client.post(

            self.confirm_url,

            {

                "confirmation_id": old_confirmation

            }

        )

        self.assertEqual(response.status_code, 302)

        challenge = self.get_challenge()

        self.assertIsNone(challenge.old_approved_at)

        self.assertIsNone(challenge.new_verified_at)

    def test_old_password_reset_token_invalidated(self):

        self.farmer.refresh_from_db()

        token = default_token_generator.make_token(

            self.farmer

        )

        self.assertTrue(

            default_token_generator.check_token(

                self.farmer,

                token

            )

        )

        self.request_change()

        self.confirm_link("approve-old")

        self.confirm_link("verify-new")

        self.farmer.refresh_from_db()

        self.assertFalse(

            default_token_generator.check_token(

                self.farmer,

                token

            )

        )

    def test_logged_out_user_can_sign_in_to_confirm(self):

        self.request_change()

        link = self.get_link("approve-old")

        self.client.logout()

        self.client.get(link)

        response = self.client.get(self.confirm_url)

        self.assertEqual(response.status_code, 302)

        self.assertIn(

            reverse("accounts:login"),

            response.url

        )

        logged_in = self.client.login(

            username=self.farmer.username,

            password=self.PASSWORD

        )

        self.assertTrue(logged_in)

        response = self.client.get(self.confirm_url)

        self.assertEqual(response.status_code, 200)

    def test_unverified_account_cannot_change_verified_email(self):

        self.farmer.email_verified_at = None

        self.farmer.verified_email = ""

        self.farmer.save(

            update_fields=[

                "email_verified_at",

                "verified_email"

            ]

        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)

        response = self.request_change()

        self.assertEqual(response.status_code, 403)

    def test_invalid_cancel_request_id(self):

        response = self.client.post(

            self.cancel_url,

            {

                "request_id": "invalid-request"

            }

        )

        self.assertEqual(response.status_code, 400)

    def test_all_roles_can_access_email_change(self):

        seller = User.objects.create_user(

            username="email_change_seller",

            email="seller@example.com",

            password=self.PASSWORD,

            role="seller"

        )

        admin = User.objects.create_superuser(

            username="email_change_admin",

            email="admin@example.com",

            password=self.PASSWORD,

            role="admin"

        )

        mark_test_users_verified()

        for user in [

            self.farmer,

            self.other_user,

            seller,

            admin

        ]:

            with self.subTest(role=user.role):

                self.client.force_login(user)

                response = self.client.get(self.url)

                self.assertEqual(response.status_code, 200)
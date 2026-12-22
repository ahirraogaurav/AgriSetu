import re

from datetime import timedelta

from unittest.mock import patch

from urllib.parse import urlsplit

from django.contrib.auth import get_user_model

from django.contrib.auth.tokens import default_token_generator

from django.contrib.messages import get_messages

from django.core import mail

from django.test import TestCase, Client, override_settings

from django.urls import reverse, resolve

from django.utils.encoding import force_bytes, force_str

from django.utils.http import (
    urlsafe_base64_encode,
    urlsafe_base64_decode,
)

from administration.models import AdminAuditLog


User = get_user_model()


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    ACCOUNT_RECOVERY_BASE_URL="https://testserver",
    ACCOUNT_RECOVERY_IP_LIMIT=10,
    ACCOUNT_RECOVERY_EMAIL_LIMIT=3,
    ACCOUNT_RECOVERY_WINDOW_MINUTES=15,
    PASSWORD_RESET_TIMEOUT=1800,
    ALLOWED_HOSTS=["testserver", "untrusted.example"],
)
class AccountRecoveryTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.farmer = User.objects.create_user(
            username="recovery_farmer",
            email="farmer@example.com",
            password="FarmTest@2026!",
            role="farmer"
        )

        cls.buyer = User.objects.create_user(
            username="recovery_buyer",
            email="buyer@example.com",
            password="BuyerTest@2026!",
            role="buyer"
        )

        cls.seller = User.objects.create_user(
            username="recovery_seller",
            email="seller@example.com",
            password="SellerTest@2026!",
            role="seller"
        )

        cls.admin = User.objects.create_superuser(
            username="recovery_admin",
            email="admin@example.com",
            password="AdminTest@2026!"
        )

        cls.other_admin = User.objects.create_superuser(
            username="other_recovery_admin",
            email="otheradmin@example.com",
            password="AdminTest@2026!"
        )
        from django.utils import timezone

        for user in [

            cls.farmer,

            cls.buyer,

            cls.seller,

            cls.admin,

            cls.other_admin,

        ]:

            user.verified_email = user.email

            user.email_verified_at = timezone.now()

            user.save(

                update_fields=[

                    "verified_email",

                    "email_verified_at",

                ]

            )

    def setUp(self):

        mail.outbox.clear()

    def request_reset(self, user):

        return self.client.post(

            reverse("accounts:forgot_password"),

            {
                "username": user.username,
                "email": user.email,
            }

        )

    def get_reset_path(self):

        self.assertEqual(len(mail.outbox), 1)

        match = re.search(
            r"https://testserver[^\s]+",
            mail.outbox[0].body
        )

        self.assertIsNotNone(match)

        return urlsplit(match.group(0)).path

    def admin_recovery(self, user, action, reason="User requested account recovery"):

        return self.client.post(

            reverse(
                "administration:send_account_recovery",
                kwargs={"pk": user.pk}
            ),

            {
                "action": action,
                "reason": reason,
            }

        )

    # USERNAME RECOVERY

    def test_username_recovery(self):

        response = self.client.post(

            reverse("accounts:forgot_username"),

            {"email": self.seller.email}

        )

        self.assertRedirects(
            response,
            reverse("accounts:recovery_sent")
        )

        self.assertEqual(len(mail.outbox), 1)

        self.assertEqual(
            mail.outbox[0].to,
            [self.seller.email]
        )

        self.assertIn(
            self.seller.username,
            mail.outbox[0].body
        )

    def test_username_recovery_only_returns_matching_account(self):

        self.client.post(

            reverse("accounts:forgot_username"),

            {"email": self.farmer.email}

        )

        self.assertEqual(len(mail.outbox), 1)

        self.assertIn(

            self.farmer.username,

            mail.outbox[0].body

        )

        self.assertNotIn(

            self.buyer.username,

            mail.outbox[0].body

        )

    def test_unknown_email_recovery(self):

        response = self.client.post(

            reverse("accounts:forgot_username"),

            {"email": "unknown@example.com"}

        )

        self.assertRedirects(
            response,
            reverse("accounts:recovery_sent")
        )

        self.assertEqual(len(mail.outbox), 0)

    # PASSWORD RECOVERY

    def test_password_reset_email(self):

        response = self.request_reset(self.farmer)

        self.assertRedirects(
            response,
            reverse("accounts:recovery_sent")
        )

        path = self.get_reset_path()

        match = resolve(path)

        user_id = force_str(
            urlsafe_base64_decode(match.kwargs["uidb64"])
        )

        self.assertEqual(user_id, str(self.farmer.pk))

        self.assertTrue(
            default_token_generator.check_token(
                self.farmer,
                match.kwargs["token"]
            )
        )

        self.assertEqual(
            mail.outbox[0].to,
            [self.farmer.email]
        )

    def test_wrong_email_cannot_reset_password(self):

        response = self.client.post(

            reverse("accounts:forgot_password"),

            {
                "username": self.farmer.username,
                "email": "wrong@example.com",
            }

        )

        self.assertRedirects(
            response,
            reverse("accounts:recovery_sent")
        )

        self.assertEqual(len(mail.outbox), 0)

    def test_inactive_user_cannot_request_password_reset(self):

        self.farmer.is_active = False

        self.farmer.save(
            update_fields=["is_active"]
        )

        self.request_reset(self.farmer)

        self.assertEqual(len(mail.outbox), 0)

    def test_unusable_password_cannot_be_reset(self):

        self.farmer.set_unusable_password()

        self.farmer.save(
            update_fields=["password"]
        )

        self.request_reset(self.farmer)

        self.assertEqual(len(mail.outbox), 0)

    def test_password_reset_and_token_reuse(self):

        self.request_reset(self.farmer)

        reset_path = self.get_reset_path()

        response = self.client.get(
            reset_path,
            follow=True
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(response.context["validlink"])

        uid = urlsafe_base64_encode(
            force_bytes(self.farmer.pk)
        )

        new_password = "FieldHarvest@9384!"

        response = self.client.post(

            reverse(

                "accounts:password_reset_confirm",

                kwargs={
                    "uidb64": uid,
                    "token": "set-password",
                }

            ),

            {
                "new_password1": new_password,
                "new_password2": new_password,
            }

        )

        self.assertRedirects(
            response,
            reverse("accounts:password_reset_complete")
        )

        self.farmer.refresh_from_db()

        self.assertTrue(
            self.farmer.check_password(new_password)
        )

        self.assertFalse(
            self.farmer.check_password("FarmTest@2026!")
        )

        self.buyer.refresh_from_db()

        self.assertTrue(
            self.buyer.check_password("BuyerTest@2026!")
        )

        response = self.client.get(reset_path)

        self.assertFalse(response.context["validlink"])

    def test_expired_password_reset_token(self):

        past = (

            default_token_generator._now()

            - timedelta(hours=1)

        )

        with patch.object(
            default_token_generator,
            "_now",
            return_value=past
        ):

            token = default_token_generator.make_token(
                self.farmer
            )

        response = self.client.get(

            reverse(

                "accounts:password_reset_confirm",

                kwargs={

                    "uidb64": urlsafe_base64_encode(
                        force_bytes(self.farmer.pk)
                    ),

                    "token": token,

                }

            )

        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(response.context["validlink"])

    def test_reset_denied_after_account_deactivation(self):

        self.request_reset(self.farmer)

        reset_path = self.get_reset_path()

        self.farmer.is_active = False

        self.farmer.save(
            update_fields=["is_active"]
        )

        response = self.client.get(
            reset_path,
            follow=True
        )

        self.assertFalse(response.context["validlink"])

    # SECURITY AND RATE LIMITS

    def test_recovery_email_rate_limit(self):

        for _ in range(4):

            self.client.post(

                reverse("accounts:forgot_username"),

                {"email": self.seller.email}

            )

        self.assertEqual(len(mail.outbox), 3)

    def test_shared_recovery_rate_limit(self):

        for _ in range(3):

            self.client.post(

                reverse("accounts:forgot_username"),

                {"email": self.farmer.email}

            )

        self.request_reset(self.farmer)

        self.assertEqual(len(mail.outbox), 3)

    def test_reset_link_uses_configured_domain(self):

        self.client.post(

            reverse("accounts:forgot_password"),

            {
                "username": self.farmer.username,
                "email": self.farmer.email,
            },

            HTTP_HOST="untrusted.example"

        )

        self.get_reset_path()

        self.assertNotIn(
            "untrusted.example",
            mail.outbox[0].body
        )

    def test_recovery_requires_csrf(self):

        client = Client(enforce_csrf_checks=True)

        response = client.post(

            reverse("accounts:forgot_password"),

            {
                "username": self.farmer.username,
                "email": self.farmer.email,
            }

        )

        self.assertEqual(response.status_code, 403)

        self.assertEqual(len(mail.outbox), 0)

    # ADMIN ACCOUNT RECOVERY

    def test_admin_can_send_username_reminder(self):

        self.client.force_login(self.admin)

        response = self.admin_recovery(
            self.farmer,
            "username"
        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(len(mail.outbox), 1)

        self.assertIn(
            self.farmer.username,
            mail.outbox[0].body
        )

        self.assertNotIn(
            self.buyer.username,
            mail.outbox[0].body
        )

        self.assertTrue(

            AdminAuditLog.objects.filter(

                actor=self.admin,

                target_user=self.farmer,

                action="username_reminder"

            ).exists()

        )

        self.assertTrue(

            any(
                "submitted" in str(message)
                for message in get_messages(response.wsgi_request)
            )

        )

    def test_admin_can_send_password_reset(self):

        self.client.force_login(self.admin)

        response = self.admin_recovery(
            self.seller,
            "password"
        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(len(mail.outbox), 1)

        self.assertEqual(
            mail.outbox[0].to,
            [self.seller.email]
        )

        self.assertTrue(

            AdminAuditLog.objects.filter(

                actor=self.admin,

                target_user=self.seller,

                action="password_reset"

            ).exists()

        )

    def test_ordinary_user_cannot_use_admin_recovery(self):

        self.client.force_login(self.farmer)

        response = self.admin_recovery(
            self.buyer,
            "password"
        )

        self.assertEqual(response.status_code, 403)

        self.assertEqual(len(mail.outbox), 0)

    def test_admin_cannot_recover_another_admin(self):

        self.client.force_login(self.admin)

        response = self.admin_recovery(
            self.other_admin,
            "password"
        )

        self.assertIn(
            response.status_code,
            [403, 404]
        )

        self.assertEqual(len(mail.outbox), 0)

    def test_admin_recovery_requires_reason(self):

        self.client.force_login(self.admin)

        self.admin_recovery(
            self.seller,
            "password",
            reason=""
        )

        self.assertEqual(len(mail.outbox), 0)

        self.assertEqual(
            AdminAuditLog.objects.count(),
            0
        )

    def test_admin_recovery_requires_post(self):

        self.client.force_login(self.admin)

        response = self.client.get(

            reverse(

                "administration:send_account_recovery",

                kwargs={"pk": self.farmer.pk}

            )

        )

        self.assertEqual(response.status_code, 405)

        self.assertEqual(len(mail.outbox), 0)

    def test_admin_recovery_requires_csrf(self):

        client = Client(enforce_csrf_checks=True)

        client.force_login(self.admin)

        response = client.post(

            reverse(

                "administration:send_account_recovery",

                kwargs={"pk": self.farmer.pk}

            ),

            {
                "action": "password",
                "reason": "Recovery requested",
            }

        )

        self.assertEqual(response.status_code, 403)

        self.assertEqual(len(mail.outbox), 0)
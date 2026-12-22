from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from unittest.mock import patch

from accounts.recovery_rate_limit import recovery_window_start
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.test_utils import mark_test_users_verified


User = get_user_model()


@override_settings(
    EMAIL_VERIFICATION_REQUIRED=True,
    ACCOUNT_RECOVERY_IP_LIMIT=10,
    ACCOUNT_RECOVERY_EMAIL_LIMIT=3,
    ACCOUNT_RECOVERY_WINDOW_MINUTES=15
)
class AccountPasswordChangeTests(TestCase):

    OLD_PASSWORD = "AgriOld!Pwd-9673"

    NEW_PASSWORD = "FieldHarvest!9384-Green"

    @classmethod
    def setUpTestData(cls):

        cls.farmer = User.objects.create_user(
            username="password_farmer",
            email="farmer@example.com",
            password=cls.OLD_PASSWORD,
            role="farmer"
        )

        cls.buyer = User.objects.create_user(
            username="password_buyer",
            email="buyer@example.com",
            password=cls.OLD_PASSWORD,
            role="buyer"
        )

        cls.seller = User.objects.create_user(
            username="password_seller",
            email="seller@example.com",
            password=cls.OLD_PASSWORD,
            role="seller"
        )

        cls.admin = User.objects.create_superuser(
            username="password_admin",
            email="admin@example.com",
            password=cls.OLD_PASSWORD,
            role="admin"
        )

        mark_test_users_verified()

    def setUp(self):

        self.url = reverse("accounts:change_password")

    def submit_password(self, **overrides):

        data = {
            "old_password": self.OLD_PASSWORD,
            "new_password1": self.NEW_PASSWORD,
            "new_password2": self.NEW_PASSWORD
        }

        data.update(overrides)

        return self.client.post(self.url, data)

    def test_login_required(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)

        self.assertIn(
            reverse("accounts:login"),
            response.url
        )

    def test_all_roles_can_open_password_page(self):

        for user in [
            self.farmer,
            self.buyer,
            self.seller,
            self.admin
        ]:

            with self.subTest(role=user.role):

                self.client.force_login(user)

                response = self.client.get(self.url)

                self.assertEqual(response.status_code, 200)

                self.assertTemplateUsed(
                    response,
                    "accounts/change_password.html"
                )

    def test_successful_password_change(self):

        self.client.force_login(self.farmer)

        response = self.submit_password()

        self.assertRedirects(
            response,
            self.url,
            fetch_redirect_response=False
        )

        self.farmer.refresh_from_db()

        self.assertTrue(
            self.farmer.check_password(self.NEW_PASSWORD)
        )

        self.assertFalse(
            self.farmer.check_password(self.OLD_PASSWORD)
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_wrong_current_password(self):

        self.client.force_login(self.farmer)

        response = self.submit_password(
            old_password="WrongPassword123!"
        )

        self.assertEqual(response.status_code, 200)

        self.farmer.refresh_from_db()

        self.assertTrue(
            self.farmer.check_password(self.OLD_PASSWORD)
        )

    def test_password_mismatch(self):

        self.client.force_login(self.farmer)

        response = self.submit_password(
            new_password2="DifferentPassword123!"
        )

        self.assertEqual(response.status_code, 200)

        self.farmer.refresh_from_db()

        self.assertTrue(
            self.farmer.check_password(self.OLD_PASSWORD)
        )

    def test_weak_password_rejected(self):

        self.client.force_login(self.farmer)

        response = self.submit_password(
            new_password1="12345678",
            new_password2="12345678"
        )

        self.assertEqual(response.status_code, 200)

        self.farmer.refresh_from_db()

        self.assertTrue(
            self.farmer.check_password(self.OLD_PASSWORD)
        )

    def test_other_sessions_invalidated(self):

        self.client.force_login(self.farmer)

        other_client = Client()

        other_client.force_login(self.farmer)

        response = self.submit_password()

        self.assertEqual(response.status_code, 302)

        current_response = self.client.get(self.url)

        self.assertEqual(current_response.status_code, 200)

        other_response = other_client.get(self.url)

        self.assertEqual(other_response.status_code, 302)

        self.assertIn(
            reverse("accounts:login"),
            other_response.url
        )

    def test_unverified_account_blocked(self):

        self.farmer.email_verified_at = None

        self.farmer.verified_email = ""

        self.farmer.save(
            update_fields=[
                "email_verified_at",
                "verified_email"
            ]
        )

        self.client.force_login(self.farmer)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)

        self.assertIn(
            "/accounts/verify-email/",
            response.url
        )

        response = self.submit_password()

        self.assertEqual(response.status_code, 403)

    def test_password_change_requires_csrf(self):

        csrf_client = Client(enforce_csrf_checks=True)

        csrf_client.force_login(self.farmer)

        response = csrf_client.post(
            self.url,
            {
                "old_password": self.OLD_PASSWORD,
                "new_password1": self.NEW_PASSWORD,
                "new_password2": self.NEW_PASSWORD
            }
        )

        self.assertEqual(response.status_code, 403)

    def test_password_change_rate_limit(self):

        self.client.force_login(self.farmer)

        fixed_window = recovery_window_start()

        with patch(

            "accounts.recovery_rate_limit.recovery_window_start",

            return_value=fixed_window

        ):

            for _ in range(3):

                response = self.submit_password(

                    old_password="IncorrectPassword!"

                )

                self.assertEqual(response.status_code, 200)

            response = self.submit_password()

            self.assertEqual(response.status_code, 429)

        self.farmer.refresh_from_db()

        self.assertTrue(

            self.farmer.check_password(self.OLD_PASSWORD)

        )

    def test_cannot_change_another_users_password(self):

        self.client.force_login(self.farmer)

        response = self.submit_password(
            user_id=self.buyer.pk
        )

        self.assertEqual(response.status_code, 302)

        self.buyer.refresh_from_db()

        self.farmer.refresh_from_db()

        self.assertTrue(
            self.buyer.check_password(self.OLD_PASSWORD)
        )

        self.assertTrue(
            self.farmer.check_password(self.NEW_PASSWORD)
        )

    def test_admin_can_change_own_password(self):

        self.client.force_login(self.admin)

        response = self.submit_password()

        self.assertEqual(response.status_code, 302)

        self.admin.refresh_from_db()

        self.assertTrue(
            self.admin.check_password(self.NEW_PASSWORD)
        )

    def test_old_password_reset_token_invalidated(self):

        self.client.force_login(self.farmer)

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

        response = self.submit_password()

        self.assertEqual(response.status_code, 302)

        self.farmer.refresh_from_db()

        self.assertFalse(
            default_token_generator.check_token(
                self.farmer,
                token
            )
        )
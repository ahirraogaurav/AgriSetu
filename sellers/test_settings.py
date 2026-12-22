from decimal import Decimal

from django.test import TestCase, Client

from django.urls import reverse

from django.utils import timezone

from accounts.models import CustomUser

from marketplace.models import ProductListing

from marketplace.forms import ProductListingForm


class SellerSettingsTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        def create_account(username, role):

            email = f"{username}@agrisetu.test"

            return CustomUser.objects.create_user(

                username=username,

                email=email,

                password="TestPassword@12345",

                role=role,

                verified_email=email,

                email_verified_at=timezone.now()

            )

        cls.seller = create_account(

            "settings_seller",

            CustomUser.Role.SELLER

        )

        cls.other_seller = create_account(

            "other_settings_seller",

            CustomUser.Role.SELLER

        )

        cls.buyer = create_account(

            "settings_buyer",

            CustomUser.Role.BUYER

        )

        cls.farmer = create_account(

            "settings_farmer",

            CustomUser.Role.FARMER

        )

        cls.product = ProductListing.objects.create(

            seller=cls.seller,

            product_name="Test Agricultural Product",

            sku="SETTINGS-001",

            category=ProductListing.Category.OTHER,

            package_size="10 kg bag",

            price_per_unit=Decimal("500.00"),

            stock_quantity=50,

            low_stock_threshold=8

        )

    def setUp(self):

        self.url = reverse("sellers:settings")

        self.client.force_login(self.seller)


    def test_default_preferences(self):

        self.assertFalse(
            self.seller.unread_auto_refresh
        )

        self.assertEqual(

            self.seller.seller_default_low_stock_threshold,

            5

        )


    def test_settings_dashboard(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(

            response,

            "sellers/settings.html"

        )

        self.assertContains(response, "Account Settings")

        self.assertContains(response, "Business Settings")

        self.assertContains(response, "Inventory Preferences")

        self.assertContains(response, "Security")


    def test_anonymous_access(self):

        self.client.logout()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)


    def test_buyer_access_denied(self):

        self.client.force_login(self.buyer)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)


    def test_farmer_access_denied(self):

        self.client.force_login(self.farmer)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)


    def test_enable_notification_refresh(self):

        response = self.client.post(

            self.url,

            {

                "preference_type": "notifications",

                "unread_auto_refresh": "on"

            }

        )

        self.assertRedirects(response, self.url)

        self.seller.refresh_from_db()

        self.assertTrue(
            self.seller.unread_auto_refresh
        )


    def test_disable_notification_refresh(self):

        self.seller.unread_auto_refresh = True

        self.seller.save(

            update_fields=["unread_auto_refresh"]

        )

        response = self.client.post(

            self.url,

            {

                "preference_type": "notifications"

            }

        )

        self.assertRedirects(response, self.url)

        self.seller.refresh_from_db()

        self.assertFalse(
            self.seller.unread_auto_refresh
        )


    def test_notification_setting_persists(self):

        self.client.post(

            self.url,

            {

                "preference_type": "notifications",

                "unread_auto_refresh": "on"

            }

        )

        self.client.logout()

        self.client.force_login(self.seller)

        response = self.client.get(self.url)

        self.assertContains(

            response,

            'data-unread-auto-refresh="true"'

        )


    def test_disabled_notification_attribute(self):

        response = self.client.get(self.url)

        self.assertContains(

            response,

            'data-unread-auto-refresh="false"'

        )


    def test_update_business_preferences(self):

        response = self.client.post(

            self.url,

            {

                "preference_type": "business",

                "seller_default_low_stock_threshold": 15

            }

        )

        self.assertRedirects(response, self.url)

        self.seller.refresh_from_db()

        self.assertEqual(

            self.seller.seller_default_low_stock_threshold,

            15

        )


    def test_zero_threshold_allowed(self):

        response = self.client.post(

            self.url,

            {

                "preference_type": "business",

                "seller_default_low_stock_threshold": 0

            }

        )

        self.assertRedirects(response, self.url)

        self.seller.refresh_from_db()

        self.assertEqual(

            self.seller.seller_default_low_stock_threshold,

            0

        )


    def test_invalid_thresholds(self):

        for threshold in [

            -1,

            "invalid",

            "",

            "1.5",

            2147483648

        ]:

            with self.subTest(threshold=threshold):

                response = self.client.post(

                    self.url,

                    {

                        "preference_type": "business",

                        "seller_default_low_stock_threshold": threshold

                    }

                )

                self.assertEqual(

                    response.status_code,

                    200

                )

                self.assertTrue(

                    response.context["business_form"].errors

                )

                self.seller.refresh_from_db()

                self.assertEqual(

                    self.seller.seller_default_low_stock_threshold,

                    5

                )


    def test_new_product_uses_default_threshold(self):

        self.seller.seller_default_low_stock_threshold = 15

        self.seller.save(

            update_fields=[

                "seller_default_low_stock_threshold"

            ]

        )

        form = ProductListingForm(

            seller=self.seller

        )

        self.assertEqual(

            form["low_stock_threshold"].value(),

            15

        )


    def test_existing_product_threshold_unchanged(self):

        self.client.post(

            self.url,

            {

                "preference_type": "business",

                "seller_default_low_stock_threshold": 20

            }

        )

        self.seller.refresh_from_db()

        self.product.refresh_from_db()

        self.assertEqual(

            self.product.low_stock_threshold,

            8

        )

        form = ProductListingForm(

            seller=self.seller,

            instance=self.product

        )

        self.assertEqual(

            form["low_stock_threshold"].value(),

            8

        )


    def test_custom_product_threshold_allowed(self):

        form = ProductListingForm(

            data={

                "product_name": "Custom Threshold Product",

                "sku": "CUSTOM-001",

                "category": ProductListing.Category.OTHER,

                "brand": "Test Brand",

                "package_size": "5 kg bag",

                "price_per_unit": "250.00",

                "stock_quantity": 100,

                "low_stock_threshold": 25,

                "description": "Test product"

            },

            seller=self.seller

        )

        self.assertTrue(

            form.is_valid(),

            form.errors

        )

        product = form.save()

        self.assertEqual(

            product.low_stock_threshold,

            25

        )


    def test_settings_are_private(self):

        self.client.post(

            self.url,

            {

                "preference_type": "business",

                "seller_default_low_stock_threshold": 30,

                "user_id": self.other_seller.pk

            }

        )

        self.seller.refresh_from_db()

        self.other_seller.refresh_from_db()

        self.assertEqual(

            self.seller.seller_default_low_stock_threshold,

            30

        )

        self.assertEqual(

            self.other_seller.seller_default_low_stock_threshold,

            5

        )


    def test_business_preferences_preserve_notifications(self):

        self.seller.unread_auto_refresh = True

        self.seller.save(

            update_fields=["unread_auto_refresh"]

        )

        self.client.post(

            self.url,

            {

                "preference_type": "business",

                "seller_default_low_stock_threshold": 12

            }

        )

        self.seller.refresh_from_db()

        self.assertTrue(

            self.seller.unread_auto_refresh

        )


    def test_notification_preferences_preserve_threshold(self):

        self.seller.seller_default_low_stock_threshold = 20

        self.seller.save(

            update_fields=[

                "seller_default_low_stock_threshold"

            ]

        )

        self.client.post(

            self.url,

            {

                "preference_type": "notifications",

                "unread_auto_refresh": "on"

            }

        )

        self.seller.refresh_from_db()

        self.assertEqual(

            self.seller.seller_default_low_stock_threshold,

            20

        )


    def test_invalid_preference_type(self):

        response = self.client.post(

            self.url,

            {

                "preference_type": "invalid"

            }

        )

        self.assertEqual(response.status_code, 400)


    def test_unauthorized_preference_update(self):

        self.client.force_login(self.buyer)

        response = self.client.post(

            self.url,

            {

                "preference_type": "business",

                "seller_default_low_stock_threshold": 50

            }

        )

        self.assertEqual(response.status_code, 403)


    def test_csrf_protection(self):

        csrf_client = Client(

            enforce_csrf_checks=True

        )

        csrf_client.force_login(self.seller)

        for data in [

            {

                "preference_type": "notifications",

                "unread_auto_refresh": "on"

            },

            {

                "preference_type": "business",

                "seller_default_low_stock_threshold": 50

            }

        ]:

            response = csrf_client.post(

                self.url,

                data

            )

            self.assertEqual(response.status_code, 403)


    def test_settings_page_not_cached(self):

        response = self.client.get(self.url)

        self.assertIn(

            "no-store",

            response.headers.get("Cache-Control", "")

        )
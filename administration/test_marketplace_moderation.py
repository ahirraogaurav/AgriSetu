from decimal import Decimal

from django.core.exceptions import (
    PermissionDenied,
    ValidationError
)
from accounts.test_utils import (
    mark_test_users_verified,
    mark_test_user_verified,
)

from django.db import IntegrityError, transaction

from django.test import TestCase, Client

from django.urls import reverse

from accounts.models import CustomUser

from marketplace.models import (
    CropListing,
    ProductListing
)

from administration.models import ListingModerationLog

from administration.services.listing_moderation_service import (
    moderate_listing
)


class MarketplaceModerationTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = CustomUser.objects.create_superuser(
            username="moderation_admin",
            email="moderation_admin@example.com",
            password="TestPassword123!"
        )

        cls.farmer = CustomUser.objects.create_user(
            username="test_farmer",
            email="test_farmer@example.com",
            password="TestPassword123!",
            role=CustomUser.Role.FARMER
        )

        cls.seller = CustomUser.objects.create_user(
            username="test_seller",
            email="test_seller@example.com",
            password="TestPassword123!",
            role=CustomUser.Role.SELLER
        )

        cls.crop = CropListing.objects.create(
            farmer=cls.farmer,
            crop_name="Tomato",
            category=CropListing.Category.VEGETABLES,
            quantity_kg=Decimal("100.00"),
            price_per_kg=Decimal("25.00"),
            state="Maharashtra",
            district="Pune",
            village="Test Village",
            status=CropListing.Status.ACTIVE
        )

        cls.product = ProductListing.objects.create(
            seller=cls.seller,
            product_name="Urea Fertilizer",
            sku="TEST-UREA-001",
            category=ProductListing.Category.FERTILIZERS,
            brand="Test Brand",
            package_size="50 kg",
            stock_quantity=100,
            price_per_unit=Decimal("300.00"),
            status=ProductListing.Status.ACTIVE
        )
        mark_test_users_verified()


    def suspend_crop(self):

        return moderate_listing(
            admin_user=self.admin,
            listing_type="crop",
            listing_id=self.crop.pk,
            action="suspend",
            reason="Test moderation"
        )


    def test_admin_can_suspend_crop(self):

        self.suspend_crop()

        self.crop.refresh_from_db()

        self.assertTrue(
            self.crop.is_admin_suspended
        )

        self.assertEqual(
            self.crop.status,
            CropListing.Status.INACTIVE
        )


    def test_admin_can_suspend_product(self):

        moderate_listing(
            admin_user=self.admin,
            listing_type="product",
            listing_id=self.product.pk,
            action="suspend",
            reason="Test moderation"
        )

        self.product.refresh_from_db()

        self.assertTrue(
            self.product.is_admin_suspended
        )

        self.assertEqual(
            self.product.status,
            ProductListing.Status.INACTIVE
        )

        self.assertEqual(
            self.product.stock_quantity,
            100
        )


    def test_suspension_preserves_crop_stock(self):

        self.suspend_crop()

        self.crop.refresh_from_db()

        self.assertEqual(
            self.crop.quantity_kg,
            Decimal("100.00")
        )

        self.assertEqual(
            self.crop.price_per_kg,
            Decimal("25.00")
        )


    def test_suspended_crop_cannot_publish(self):

        self.suspend_crop()

        self.crop.refresh_from_db()

        self.assertFalse(
            self.crop.can_publish
        )


    def test_database_prevents_suspended_activation(self):

        self.suspend_crop()

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                CropListing.objects.filter(
                    pk=self.crop.pk
                ).update(
                    status=CropListing.Status.ACTIVE
                )


    def test_restore_does_not_automatically_publish(self):

        self.suspend_crop()

        moderate_listing(
            admin_user=self.admin,
            listing_type="crop",
            listing_id=self.crop.pk,
            action="restore",
            reason="Issue resolved"
        )

        self.crop.refresh_from_db()

        self.assertFalse(
            self.crop.is_admin_suspended
        )

        self.assertEqual(
            self.crop.status,
            CropListing.Status.INACTIVE
        )

        self.assertTrue(
            self.crop.can_publish
        )


    def test_moderation_history_created(self):

        self.suspend_crop()

        self.assertTrue(

            ListingModerationLog.objects.filter(
                listing_type="crop",
                listing_id=self.crop.pk,
                actor=self.admin,
                reason="Test moderation"
            ).exists()

        )


    def test_duplicate_suspension_not_logged_twice(self):

        self.suspend_crop()

        self.suspend_crop()

        self.assertEqual(

            ListingModerationLog.objects.filter(
                listing_type="crop",
                listing_id=self.crop.pk
            ).count(),

            1

        )


    def test_farmer_cannot_suspend_listing(self):

        with self.assertRaises(
            (PermissionDenied, ValidationError)
        ):

            moderate_listing(
                admin_user=self.farmer,
                listing_type="crop",
                listing_id=self.crop.pk,
                action="suspend",
                reason="Unauthorized action"
            )

        self.crop.refresh_from_db()

        self.assertFalse(
            self.crop.is_admin_suspended
        )


    def test_ordinary_user_cannot_open_admin_listing(self):

        self.client.force_login(self.farmer)

        response = self.client.get(

            reverse(
                "administration:marketplace_listing_detail",
                args=["crop", self.crop.pk]
            )

        )

        self.assertEqual(
            response.status_code,
            403
        )


    def test_moderation_requires_post(self):

        self.client.force_login(self.admin)

        response = self.client.get(

            reverse(
                "administration:marketplace_listing_moderation",
                args=["crop", self.crop.pk]
            )

        )

        self.assertEqual(
            response.status_code,
            405
        )


    def test_moderation_requires_csrf(self):

        client = Client(
            enforce_csrf_checks=True
        )

        client.force_login(self.admin)

        response = client.post(

            reverse(
                "administration:marketplace_listing_moderation",
                args=["crop", self.crop.pk]
            ),

            {
                "action": "suspend",
                "reason": "Test moderation"
            }

        )

        self.assertEqual(
            response.status_code,
            403
        )

        self.crop.refresh_from_db()

        self.assertFalse(
            self.crop.is_admin_suspended
        )
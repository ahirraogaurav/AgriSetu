from decimal import Decimal

from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser
from marketplace.models import CropListing

from .models import SavedCrop


class SavedCropTests(TestCase):

    @classmethod
    def create_account(cls, username, role):

        user = CustomUser.objects.create_user(

            username=username,

            email=f"{username}@example.com",

            password="AgriSetuTest123!",

            role=role

        )

        user.verified_email = user.email.strip()

        user.email_verified_at = timezone.now()

        user.save(

            update_fields=[

                "verified_email",

                "email_verified_at"

            ]

        )

        assert user.is_email_verified

        return user


    @classmethod
    def setUpTestData(cls):

        cls.buyer = cls.create_account(

            "wishlist_buyer",

            CustomUser.Role.BUYER

        )

        cls.other_buyer = cls.create_account(

            "other_wishlist_buyer",

            CustomUser.Role.BUYER

        )

        cls.farmer = cls.create_account(

            "wishlist_farmer",

            CustomUser.Role.FARMER

        )

        cls.listing = CropListing.objects.create(

            farmer=cls.farmer,

            crop_name="Tomato",

            category=CropListing.Category.VEGETABLES,

            variety="Hybrid Tomato",

            quantity_kg=Decimal("500.00"),

            price_per_kg=Decimal("25.00"),

            state="Maharashtra",

            district="Nashik",

            village="Sinnar",

            status=CropListing.Status.ACTIVE

        )


    def setUp(self):

        self.client.force_login(self.buyer)

        self.saved_url = reverse("buyers:saved_crops")

        self.save_url = reverse(

            "buyers:save_crop",

            args=[self.listing.pk]

        )

        self.remove_url = reverse(

            "buyers:remove_saved_crop",

            args=[self.listing.pk]

        )


    # 1. Saved Crops page opens successfully.

    def test_saved_crops_page(self):

        response = self.client.get(self.saved_url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(

            response,

            "buyers/saved_crops.html"

        )


    # 2. Buyer can save a crop.

    def test_buyer_can_save_crop(self):

        response = self.client.post(self.save_url)

        self.assertRedirects(

            response,

            self.saved_url,

            fetch_redirect_response=False

        )

        self.assertTrue(

            SavedCrop.objects.filter(

                buyer=self.buyer,

                listing=self.listing

            ).exists()

        )


    # 3. Duplicate saved crops are prevented.

    def test_duplicate_saved_crop(self):

        self.client.post(self.save_url)

        self.client.post(self.save_url)

        self.assertEqual(

            SavedCrop.objects.filter(

                buyer=self.buyer,

                listing=self.listing

            ).count(),

            1

        )


    # 4. Buyer can remove a saved crop.

    def test_remove_saved_crop(self):

        SavedCrop.objects.create(

            buyer=self.buyer,

            listing=self.listing

        )

        response = self.client.post(self.remove_url)

        self.assertEqual(response.status_code, 302)

        self.assertFalse(

            SavedCrop.objects.filter(

                buyer=self.buyer,

                listing=self.listing

            ).exists()

        )


    # 5. Farmers cannot access buyer wishlist.

    def test_farmer_cannot_access_wishlist(self):

        self.client.force_login(self.farmer)

        response = self.client.get(self.saved_url)

        self.assertEqual(response.status_code, 403)


    # 6. Farmers cannot save crops.

    def test_farmer_cannot_save_crop(self):

        self.client.force_login(self.farmer)

        response = self.client.post(self.save_url)

        self.assertEqual(response.status_code, 403)

        self.assertFalse(

            SavedCrop.objects.filter(

                buyer=self.farmer

            ).exists()

        )


    # 7. Anonymous users cannot access wishlist.

    def test_anonymous_access(self):

        self.client.logout()

        response = self.client.get(self.saved_url)

        self.assertEqual(response.status_code, 302)


    # 8. Buyer cannot see another buyer's saved crops.

    def test_saved_crops_are_private(self):

        SavedCrop.objects.create(

            buyer=self.other_buyer,

            listing=self.listing

        )

        response = self.client.get(self.saved_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.context["saved_total"],

            0

        )


    # 9. Buyer cannot remove another buyer's saved crop.

    def test_cannot_remove_other_buyers_crop(self):

        SavedCrop.objects.create(

            buyer=self.other_buyer,

            listing=self.listing

        )

        self.client.post(self.remove_url)

        self.assertTrue(

            SavedCrop.objects.filter(

                buyer=self.other_buyer,

                listing=self.listing

            ).exists()

        )


    # 10. GET requests cannot save crops.

    def test_save_requires_post(self):

        response = self.client.get(self.save_url)

        self.assertEqual(response.status_code, 405)

        self.assertFalse(

            SavedCrop.objects.filter(

                buyer=self.buyer

            ).exists()

        )


    # 11. GET requests cannot remove crops.

    def test_remove_requires_post(self):

        SavedCrop.objects.create(

            buyer=self.buyer,

            listing=self.listing

        )

        response = self.client.get(self.remove_url)

        self.assertEqual(response.status_code, 405)

        self.assertTrue(

            SavedCrop.objects.filter(

                buyer=self.buyer,

                listing=self.listing

            ).exists()

        )


    # 12. Unavailable crops cannot be newly saved.

    def test_cannot_save_unavailable_crop(self):

        CropListing.objects.filter(

            pk=self.listing.pk

        ).update(

            status=CropListing.Status.SOLD_OUT,

            quantity_kg=Decimal("0.00")

        )

        response = self.client.post(self.save_url)

        self.assertEqual(response.status_code, 404)

        self.assertFalse(

            SavedCrop.objects.filter(

                buyer=self.buyer

            ).exists()

        )


    # 13. Previously saved unavailable crop hides details.

    def test_unavailable_saved_crop(self):

        SavedCrop.objects.create(

            buyer=self.buyer,

            listing=self.listing

        )

        CropListing.objects.filter(

            pk=self.listing.pk

        ).update(

            status=CropListing.Status.SOLD_OUT,

            quantity_kg=Decimal("0.00")

        )

        response = self.client.get(self.saved_url)

        self.assertEqual(response.status_code, 200)

        self.assertContains(

            response,

            "Unavailable Listing"

        )

        item = response.context["page_obj"][0]

        self.assertIsNone(item.available_listing)


    # 14. Saving requires a valid CSRF token.

    def test_save_requires_csrf_token(self):

        csrf_client = Client(enforce_csrf_checks=True)

        csrf_client.force_login(self.buyer)

        response = csrf_client.post(self.save_url)

        self.assertEqual(response.status_code, 403)

        self.assertFalse(

            SavedCrop.objects.filter(

                buyer=self.buyer

            ).exists()

        )


    # 15. External redirect URLs are rejected.

    def test_external_redirect_is_rejected(self):

        response = self.client.post(

            self.save_url,

            {

                "return_to": "https://example.com"

            }

        )

        self.assertRedirects(

            response,

            self.saved_url,

            fetch_redirect_response=False

        )


    # 16. Marketplace filters remain after saving.

    def test_marketplace_filters_preserved(self):

        return_url = (

            reverse("marketplace:catalogue")

            + "?q=Tomato&sort=price_low"

        )

        response = self.client.post(

            self.save_url,

            {

                "return_to": return_url

            }

        )

        self.assertRedirects(

            response,

            return_url,

            fetch_redirect_response=False

        )


    # 17. Saved crops are deleted when a listing is deleted.

    def test_listing_deletion_removes_saved_crop(self):

        SavedCrop.objects.create(

            buyer=self.buyer,

            listing=self.listing

        )

        self.listing.delete()

        self.assertFalse(

            SavedCrop.objects.filter(

                buyer=self.buyer

            ).exists()

        )
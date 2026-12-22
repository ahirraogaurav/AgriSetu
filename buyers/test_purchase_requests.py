from datetime import timedelta
from decimal import Decimal

from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser
from marketplace.models import CropListing, CropRequest


class PurchaseRequestTests(TestCase):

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

        user.save(update_fields=[
            "verified_email",
            "email_verified_at"
        ])

        return user


    @classmethod
    def create_listing(cls, crop_name, price):

        return CropListing.objects.create(
            farmer=cls.farmer,
            crop_name=crop_name,
            category=CropListing.Category.VEGETABLES,
            quantity_kg=Decimal("500.00"),
            price_per_kg=Decimal(price),
            state="Maharashtra",
            district="Nashik",
            village="Sinnar",
            status=CropListing.Status.ACTIVE
        )


    @classmethod
    def create_request(cls, buyer, listing, quantity, status):

        return CropRequest.objects.create(
            buyer=buyer,
            listing=listing,
            crop_name=listing.crop_name,
            quantity_kg=Decimal(quantity),
            price_per_kg=listing.price_per_kg,
            status=status
        )


    @classmethod
    def setUpTestData(cls):

        cls.buyer = cls.create_account(
            "request_buyer",
            CustomUser.Role.BUYER
        )

        cls.other_buyer = cls.create_account(
            "other_request_buyer",
            CustomUser.Role.BUYER
        )

        cls.farmer = cls.create_account(
            "request_farmer",
            CustomUser.Role.FARMER
        )

        cls.tomato = cls.create_listing(
            "Tomato",
            "25.00"
        )

        cls.onion = cls.create_listing(
            "Onion",
            "30.00"
        )

        cls.pending_request = cls.create_request(
            cls.buyer,
            cls.tomato,
            "100.00",
            CropRequest.Status.PENDING
        )

        cls.rejected_request = cls.create_request(
            cls.buyer,
            cls.onion,
            "200.00",
            CropRequest.Status.REJECTED
        )

        cls.other_request = cls.create_request(
            cls.other_buyer,
            cls.tomato,
            "50.00",
            CropRequest.Status.PENDING
        )

        CropRequest.objects.filter(
            pk=cls.rejected_request.pk
        ).update(
            created_at=timezone.now() - timedelta(days=2)
        )


    def setUp(self):

        self.client.force_login(self.buyer)

        self.list_url = reverse(
            "marketplace:buyer_purchase_requests"
        )

        self.detail_url = reverse(
            "marketplace:buyer_purchase_request_detail",
            args=[self.pending_request.pk]
        )

        self.cancel_url = reverse(
            "marketplace:cancel_purchase_request",
            args=[self.pending_request.pk]
        )


    # 1. Purchase requests page opens successfully.

    def test_purchase_requests_page(self):

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "marketplace/buyer_purchase_requests.html"
        )


    # 2. Requests belonging to other buyers remain private.

    def test_purchase_requests_are_private(self):

        response = self.client.get(self.list_url)

        self.assertEqual(
            response.context["total_requests"],
            2
        )

        request_ids = [
            item.pk
            for item in response.context["page_obj"]
        ]

        self.assertNotIn(
            self.other_request.pk,
            request_ids
        )


    # 3. Filter requests by status.

    def test_status_filter(self):

        response = self.client.get(
            self.list_url,
            {"status": "pending"}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["filtered_count"],
            1
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.pending_request.pk
        )

        self.assertEqual(
            response.context["total_requests"],
            2
        )


    # 4. Search requests by crop name.

    def test_search_by_crop_name(self):

        response = self.client.get(
            self.list_url,
            {"q": "Tomato"}
        )

        self.assertEqual(
            response.context["filtered_count"],
            1
        )

        self.assertEqual(
            response.context["page_obj"][0].crop_name,
            "Tomato"
        )


    # 5. Filter requests by date.

    def test_date_filter(self):

        today = timezone.localdate()

        response = self.client.get(
            self.list_url,
            {
                "date_from": today.isoformat(),
                "date_to": today.isoformat()
            }
        )

        self.assertEqual(
            response.context["filtered_count"],
            1
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.pending_request.pk
        )


    # 6. Sort requests by quantity.

    def test_quantity_sorting(self):

        response = self.client.get(
            self.list_url,
            {"sort": "quantity_high"}
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.rejected_request.pk
        )


    # 7. Invalid date range is rejected.

    def test_invalid_date_range(self):

        response = self.client.get(
            self.list_url,
            {
                "date_from": "2026-12-20",
                "date_to": "2026-12-10"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "date_to",
            response.context["filter_form"].errors
        )

        self.assertEqual(
            response.context["filtered_count"],
            0
        )


    # 8. Buyer can open their own request details.

    def test_request_detail(self):

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["item"].pk,
            self.pending_request.pk
        )

        self.assertTemplateUsed(
            response,
            "marketplace/buyer_purchase_request_detail.html"
        )


    # 9. Buyer cannot read another buyer's request.

    def test_other_buyer_request_detail(self):

        url = reverse(
            "marketplace:buyer_purchase_request_detail",
            args=[self.other_request.pk]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)


    # 10. Farmer cannot access buyer request pages.

    def test_farmer_access_denied(self):

        self.client.force_login(self.farmer)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 403)

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 403)


    # 11. Cancellation preserves selected filters.

    def test_cancellation_preserves_filters(self):

        return_url = self.list_url + "?status=pending"

        response = self.client.post(
            self.cancel_url,
            {"return_to": return_url}
        )

        self.assertRedirects(
            response,
            return_url,
            fetch_redirect_response=False
        )

        self.pending_request.refresh_from_db()

        self.assertEqual(
            self.pending_request.status,
            CropRequest.Status.CANCELLED
        )


    # 12. Cancellation returns to the request detail page.

    def test_cancellation_from_detail(self):

        response = self.client.post(
            self.cancel_url,
            {"return_to": self.detail_url}
        )

        self.assertRedirects(
            response,
            self.detail_url,
            fetch_redirect_response=False
        )

        self.pending_request.refresh_from_db()

        self.assertEqual(
            self.pending_request.status,
            CropRequest.Status.CANCELLED
        )


    # 13. External redirect destinations are rejected.

    def test_external_redirect_rejected(self):

        response = self.client.post(
            self.cancel_url,
            {"return_to": "https://example.com"}
        )

        self.assertRedirects(
            response,
            self.list_url,
            fetch_redirect_response=False
        )


    # 14. Cannot cancel another buyer's request.

    def test_cannot_cancel_other_buyers_request(self):

        url = reverse(
            "marketplace:cancel_purchase_request",
            args=[self.other_request.pk]
        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, 404)

        self.other_request.refresh_from_db()

        self.assertEqual(
            self.other_request.status,
            CropRequest.Status.PENDING
        )


    # 15. GET requests cannot cancel purchase requests.

    def test_cancellation_requires_post(self):

        response = self.client.get(self.cancel_url)

        self.assertEqual(response.status_code, 405)

        self.pending_request.refresh_from_db()

        self.assertEqual(
            self.pending_request.status,
            CropRequest.Status.PENDING
        )


    # 16. Cancellation requires a CSRF token.

    def test_cancellation_requires_csrf_token(self):

        csrf_client = Client(
            enforce_csrf_checks=True
        )

        csrf_client.force_login(self.buyer)

        response = csrf_client.post(self.cancel_url)

        self.assertEqual(response.status_code, 403)

        self.pending_request.refresh_from_db()

        self.assertEqual(
            self.pending_request.status,
            CropRequest.Status.PENDING
        )
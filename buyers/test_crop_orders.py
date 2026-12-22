from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser
from marketplace.models import (
    CropListing,
    CropRequest,
    CropOrder
)


class CropOrderTests(TestCase):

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
    def create_order(
        cls,
        buyer,
        farmer,
        crop,
        quantity,
        status
    ):

        listing = CropListing.objects.create(
            farmer=farmer,
            crop_name=crop,
            category=CropListing.Category.VEGETABLES,
            quantity_kg=Decimal("500.00"),
            price_per_kg=Decimal("25.00"),
            state="Maharashtra",
            district="Nashik",
            village="Sinnar",
            status=CropListing.Status.ACTIVE
        )

        purchase_request = CropRequest.objects.create(
            buyer=buyer,
            listing=listing,
            crop_name=crop,
            quantity_kg=Decimal(quantity),
            price_per_kg=Decimal("25.00"),
            status=CropRequest.Status.ORDERED
        )

        order = CropOrder.objects.create(
            purchase_request=purchase_request,
            status=status
        )

        now = timezone.now()

        if status in [
            CropOrder.Status.READY,
            CropOrder.Status.COMPLETED
        ]:

            order.ready_at = now

        if status == CropOrder.Status.COMPLETED:

            order.completed_at = now

        if status == CropOrder.Status.CANCELLED:

            order.cancelled_at = now

        order.save(update_fields=[
            "ready_at",
            "completed_at",
            "cancelled_at"
        ])

        return order


    @classmethod
    def setUpTestData(cls):

        cls.buyer = cls.create_account(
            "order_buyer",
            CustomUser.Role.BUYER
        )

        cls.other_buyer = cls.create_account(
            "other_order_buyer",
            CustomUser.Role.BUYER
        )

        cls.farmer = cls.create_account(
            "order_farmer",
            CustomUser.Role.FARMER
        )

        cls.other_farmer = cls.create_account(
            "other_order_farmer",
            CustomUser.Role.FARMER
        )

        cls.seller = cls.create_account(
            "order_seller",
            CustomUser.Role.SELLER
        )

        cls.confirmed_order = cls.create_order(
            cls.buyer,
            cls.farmer,
            "Tomato",
            "100.00",
            CropOrder.Status.CONFIRMED
        )

        cls.ready_order = cls.create_order(
            cls.buyer,
            cls.farmer,
            "Onion",
            "200.00",
            CropOrder.Status.READY
        )

        cls.completed_order = cls.create_order(
            cls.buyer,
            cls.farmer,
            "Carrot",
            "50.00",
            CropOrder.Status.COMPLETED
        )

        cls.cancelled_order = cls.create_order(
            cls.buyer,
            cls.farmer,
            "Potato",
            "150.00",
            CropOrder.Status.CANCELLED
        )

        cls.other_order = cls.create_order(
            cls.other_buyer,
            cls.other_farmer,
            "Cabbage",
            "100.00",
            CropOrder.Status.CONFIRMED
        )

        CropOrder.objects.filter(
            pk=cls.completed_order.pk
        ).update(
            created_at=timezone.now() - timedelta(days=2)
        )


    def setUp(self):

        self.client.force_login(self.buyer)

        self.orders_url = reverse(
            "marketplace:my_orders"
        )

        self.detail_url = reverse(
            "marketplace:crop_order_detail",
            args=[self.confirmed_order.pk]
        )

        self.pdf_url = reverse(
            "marketplace:crop_order_summary_download",
            args=[self.confirmed_order.pk]
        )


    # 1. Buyer can see only their own orders.

    def test_buyer_order_list(self):

        response = self.client.get(self.orders_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["total_orders"],
            4
        )

        order_ids = [
            order.pk
            for order in response.context["page_obj"]
        ]

        self.assertNotIn(
            self.other_order.pk,
            order_ids
        )


    # 2. Farmer can see only received orders.

    def test_farmer_order_list(self):

        self.client.force_login(self.farmer)

        response = self.client.get(self.orders_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["total_orders"],
            4
        )

        order_ids = [
            order.pk
            for order in response.context["page_obj"]
        ]

        self.assertNotIn(
            self.other_order.pk,
            order_ids
        )


    # 3. Search by exact order number.

    def test_search_by_order_number(self):

        response = self.client.get(
            self.orders_url,
            {"q": self.confirmed_order.order_number}
        )

        self.assertEqual(
            response.context["filtered_count"],
            1
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.confirmed_order.pk
        )


    # 4. Search by crop name.

    def test_search_by_crop_name(self):

        response = self.client.get(
            self.orders_url,
            {"q": "Onion"}
        )

        self.assertEqual(
            response.context["filtered_count"],
            1
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.ready_order.pk
        )


    # 5. Filter by order status.

    def test_order_status_filter(self):

        response = self.client.get(
            self.orders_url,
            {"status": "completed"}
        )

        self.assertEqual(
            response.context["filtered_count"],
            1
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.completed_order.pk
        )

        self.assertEqual(
            response.context["total_orders"],
            4
        )


    # 6. Filter by order date.

    def test_order_date_filter(self):

        today = timezone.localdate().isoformat()

        response = self.client.get(
            self.orders_url,
            {
                "date_from": today,
                "date_to": today
            }
        )

        self.assertEqual(
            response.context["filtered_count"],
            3
        )


    # 7. Sort orders by quantity.

    def test_order_quantity_sorting(self):

        response = self.client.get(
            self.orders_url,
            {"sort": "quantity_high"}
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.ready_order.pk
        )


    # 8. Invalid date ranges are rejected.

    def test_invalid_date_range(self):

        response = self.client.get(
            self.orders_url,
            {
                "date_from": "2026-12-20",
                "date_to": "2026-12-10"
            }
        )

        self.assertIn(
            "date_to",
            response.context["filter_form"].errors
        )

        self.assertEqual(
            response.context["filtered_count"],
            0
        )


    # 9. Buyer can access confirmed order details.

    def test_buyer_order_detail(self):

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "marketplace/crop_order_detail.html"
        )

        states = [
            step["state"]
            for step in response.context["timeline"]
        ]

        self.assertEqual(
            states,
            ["completed", "pending", "pending"]
        )


    # 10. Farmer can access received order details.

    def test_farmer_order_detail(self):

        self.client.force_login(self.farmer)

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["is_farmer"]
        )


    # 11. Ready order timeline.

    def test_ready_order_timeline(self):

        url = reverse(
            "marketplace:crop_order_detail",
            args=[self.ready_order.pk]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        states = [
            step["state"]
            for step in response.context["timeline"]
        ]

        self.assertEqual(
            states,
            ["completed", "completed", "pending"]
        )


    # 12. Completed order timeline.

    def test_completed_order_timeline(self):

        url = reverse(
            "marketplace:crop_order_detail",
            args=[self.completed_order.pk]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        states = [
            step["state"]
            for step in response.context["timeline"]
        ]

        self.assertEqual(
            states,
            ["completed", "completed", "completed"]
        )


    # 13. Cancelled order timeline.

    def test_cancelled_order_timeline(self):

        url = reverse(
            "marketplace:crop_order_detail",
            args=[self.cancelled_order.pk]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        states = [
            step["state"]
            for step in response.context["timeline"]
        ]

        self.assertEqual(
            states,
            ["completed", "cancelled"]
        )


    # 14. Other buyers and farmers cannot access an order.

    def test_unauthorized_order_detail(self):

        for user in [
            self.other_buyer,
            self.other_farmer
        ]:

            with self.subTest(username=user.username):

                self.client.force_login(user)

                response = self.client.get(
                    self.detail_url
                )

                self.assertEqual(
                    response.status_code,
                    404
                )


    # 15. Sellers cannot access crop order pages.

    def test_seller_access_denied(self):

        self.client.force_login(self.seller)

        for url in [
            self.orders_url,
            self.detail_url,
            self.pdf_url
        ]:

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    403
                )


    # 16. Anonymous users cannot access private order pages.

    def test_anonymous_access(self):

        self.client.logout()

        for url in [
            self.orders_url,
            self.detail_url,
            self.pdf_url
        ]:

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    302
                )


    # 17. Associated buyers and farmers can download PDF.

    def test_authorized_pdf_download(self):

        for user in [
            self.buyer,
            self.farmer
        ]:

            with self.subTest(username=user.username):

                self.client.force_login(user)

                response = self.client.get(
                    self.pdf_url
                )

                try:

                    self.assertEqual(
                        response.status_code,
                        200
                    )

                    self.assertEqual(
                        response["Content-Type"],
                        "application/pdf"
                    )

                    self.assertIn(
                        "attachment",
                        response["Content-Disposition"]
                    )

                    self.assertIn(
                        f"AgriSetu-{self.confirmed_order.order_number}.pdf",
                        response["Content-Disposition"]
                    )

                    pdf_content = b"".join(
                        response.streaming_content
                    )

                    self.assertTrue(
                        pdf_content.startswith(b"%PDF")
                    )

                finally:

                    response.close()


    # 18. Unrelated buyers and farmers cannot download PDF.

    def test_unauthorized_pdf_download(self):

        for user in [
            self.other_buyer,
            self.other_farmer
        ]:

            with self.subTest(username=user.username):

                self.client.force_login(user)

                response = self.client.get(
                    self.pdf_url
                )

                self.assertEqual(
                    response.status_code,
                    404
                )
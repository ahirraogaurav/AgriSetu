from decimal import Decimal
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.test import TestCase, SimpleTestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser

from marketplace.models import (

    ProductListing,
    ProductCheckout,
    ProductOrder,
    ProductOrderItem

)

from marketplace.services.product_order_service import (

    change_product_order_status

)

from marketplace.services.order_tracking_service import (

    get_product_order_timeline

)


class ProductOrderTimelineTests(SimpleTestCase):

    def test_placed_order(self):

        order = ProductOrder(

            status=ProductOrder.Status.PLACED,

            created_at=timezone.now()

        )

        timeline = get_product_order_timeline(order)

        self.assertEqual(len(timeline), 4)

        self.assertEqual(

            [step["state"] for step in timeline],

            ["current", "pending", "pending", "pending"]

        )


    def test_confirmed_order(self):

        order = ProductOrder(

            status=ProductOrder.Status.CONFIRMED,

            created_at=timezone.now(),

            confirmed_at=timezone.now()

        )

        timeline = get_product_order_timeline(order)

        self.assertEqual(

            [step["state"] for step in timeline],

            ["completed", "current", "pending", "pending"]

        )

        self.assertEqual(

            timeline[1]["date"],

            order.confirmed_at

        )


    def test_ready_order(self):

        order = ProductOrder(

            status=ProductOrder.Status.READY,

            created_at=timezone.now(),

            confirmed_at=timezone.now(),

            ready_at=timezone.now()

        )

        timeline = get_product_order_timeline(order)

        self.assertEqual(

            [step["state"] for step in timeline],

            ["completed", "completed", "current", "pending"]

        )


    def test_completed_order(self):

        order = ProductOrder(

            status=ProductOrder.Status.COMPLETED,

            created_at=timezone.now(),

            confirmed_at=timezone.now(),

            ready_at=timezone.now(),

            completed_at=timezone.now()

        )

        timeline = get_product_order_timeline(order)

        self.assertTrue(

            all(

                step["completed"]

                for step in timeline

            )

        )


    def test_cancelled_order_after_confirmation(self):

        order = ProductOrder(

            status=ProductOrder.Status.CANCELLED,

            created_at=timezone.now(),

            confirmed_at=timezone.now(),

            cancelled_at=timezone.now(),

            cancelled_from_status=ProductOrder.Status.CONFIRMED

        )

        timeline = get_product_order_timeline(order)

        self.assertEqual(

            [step["value"] for step in timeline],

            [

                "placed",

                "confirmed",

                "cancelled"

            ]

        )

        self.assertEqual(

            timeline[-1]["state"],

            "cancelled"

        )


    def test_legacy_completed_order(self):

        order = ProductOrder(

            status=ProductOrder.Status.COMPLETED,

            created_at=timezone.now()

        )

        timeline = get_product_order_timeline(order)

        self.assertIsNone(timeline[1]["date"])

        self.assertIsNone(timeline[2]["date"])

        self.assertIsNone(timeline[3]["date"])

        self.assertTrue(timeline[3]["completed"])


    def test_legacy_cancelled_order(self):

        order = ProductOrder(

            status=ProductOrder.Status.CANCELLED,

            created_at=timezone.now()

        )

        timeline = get_product_order_timeline(order)

        self.assertEqual(

            [step["value"] for step in timeline],

            ["placed", "cancelled"]

        )

        self.assertIsNone(timeline[-1]["date"])



class ProductOrderTrackingTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        def create_account(username, role):

            email = f"{username}@agrisetu.test"

            return CustomUser.objects.create_user(

                username=username,

                email=email,

                password="TrackingTest@12345",

                role=role,

                verified_email=email,

                email_verified_at=timezone.now()

            )

        cls.seller = create_account(

            "tracking_seller",

            CustomUser.Role.SELLER

        )

        cls.other_seller = create_account(

            "other_tracking_seller",

            CustomUser.Role.SELLER

        )

        cls.buyer = create_account(

            "tracking_buyer",

            CustomUser.Role.BUYER

        )

        cls.other_buyer = create_account(

            "other_tracking_buyer",

            CustomUser.Role.BUYER

        )

        cls.product = ProductListing.objects.create(

            seller=cls.seller,

            product_name="Test Fertilizer",

            sku="TRACKING-001",

            category=ProductListing.Category.OTHER,

            package_size="10 kg bag",

            price_per_unit=Decimal("250.00"),

            stock_quantity=40,

            status=ProductListing.Status.ACTIVE

        )

        cls.checkout = ProductCheckout.objects.create(

            customer=cls.buyer,

            request_token=uuid4(),

            fulfillment_method=ProductCheckout.Fulfillment.PICKUP,

            total_amount=Decimal("500.00")

        )

        cls.order = ProductOrder.objects.create(

            checkout=cls.checkout,

            seller=cls.seller,

            seller_business_name="Tracking Test Business",

            total_amount=Decimal("500.00")

        )

        ProductOrderItem.objects.create(

            order=cls.order,

            product=cls.product,

            product_name=cls.product.product_name,

            sku=cls.product.sku,

            package_size=cls.product.package_size,

            quantity=2,

            price_per_unit=Decimal("250.00")

        )


    def update_status(self, status):

        return change_product_order_status(

            seller=self.seller,

            order_id=self.order.pk,

            new_status=status

        )


    def test_confirmation_timestamp(self):

        order = self.update_status(

            ProductOrder.Status.CONFIRMED

        )

        self.assertIsNotNone(order.confirmed_at)

        self.assertEqual(

            order.confirmed_at,

            order.updated_at

        )

        self.assertIsNone(order.ready_at)


    def test_ready_timestamp(self):

        confirmed = self.update_status(

            ProductOrder.Status.CONFIRMED

        )

        confirmation_time = confirmed.confirmed_at

        ready = self.update_status(

            ProductOrder.Status.READY

        )

        self.assertIsNotNone(ready.ready_at)

        self.assertEqual(

            ready.confirmed_at,

            confirmation_time

        )

        self.assertGreaterEqual(

            ready.ready_at,

            confirmation_time

        )


    def test_completion_timestamp(self):

        self.update_status(

            ProductOrder.Status.CONFIRMED

        )

        self.update_status(

            ProductOrder.Status.READY

        )

        completed = self.update_status(

            ProductOrder.Status.COMPLETED

        )

        self.assertIsNotNone(completed.confirmed_at)

        self.assertIsNotNone(completed.ready_at)

        self.assertIsNotNone(completed.completed_at)

        self.assertIsNone(completed.cancelled_at)


    def test_cancellation_timestamp_and_previous_status(self):

        self.update_status(

            ProductOrder.Status.CONFIRMED

        )

        cancelled = self.update_status(

            ProductOrder.Status.CANCELLED

        )

        self.assertIsNotNone(cancelled.cancelled_at)

        self.assertEqual(

            cancelled.cancelled_from_status,

            ProductOrder.Status.CONFIRMED

        )

        self.assertIsNotNone(cancelled.confirmed_at)

        self.assertIsNone(cancelled.completed_at)

        self.product.refresh_from_db()

        self.assertEqual(

            self.product.stock_quantity,

            42

        )


    def test_duplicate_status_preserves_timestamp(self):

        first = self.update_status(

            ProductOrder.Status.CONFIRMED

        )

        second = self.update_status(

            ProductOrder.Status.CONFIRMED

        )

        self.assertEqual(

            first.confirmed_at,

            second.confirmed_at

        )

        self.assertEqual(

            first.updated_at,

            second.updated_at

        )


    def test_invalid_transition_preserves_timestamps(self):

        with self.assertRaises(ValidationError):

            self.update_status(

                ProductOrder.Status.COMPLETED

            )

        self.order.refresh_from_db()

        self.assertEqual(

            self.order.status,

            ProductOrder.Status.PLACED

        )

        self.assertIsNone(self.order.completed_at)


    def test_customer_tracking_page(self):

        self.update_status(

            ProductOrder.Status.CONFIRMED

        )

        self.client.force_login(self.buyer)

        response = self.client.get(

            reverse(

                "marketplace:customer_product_order_detail",

                args=[self.order.pk]

            )

        )

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(

            response,

            "components/product_order_timeline.html"

        )

        self.assertContains(response, "Order Confirmed")


    def test_seller_tracking_page(self):

        self.update_status(

            ProductOrder.Status.CONFIRMED

        )

        self.client.force_login(self.seller)

        response = self.client.get(

            reverse(

                "sellers:product_order_detail",

                args=[self.order.pk]

            )

        )

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(

            response,

            "components/product_order_timeline.html"

        )

        self.assertContains(response, "Order Confirmed")


    def test_private_customer_order(self):

        self.client.force_login(self.other_buyer)

        response = self.client.get(

            reverse(

                "marketplace:customer_product_order_detail",

                args=[self.order.pk]

            )

        )

        self.assertEqual(response.status_code, 404)


    def test_private_seller_order(self):

        self.client.force_login(self.other_seller)

        response = self.client.get(

            reverse(

                "sellers:product_order_detail",

                args=[self.order.pk]

            )

        )

        self.assertEqual(response.status_code, 404)


    def test_customer_and_seller_timeline_consistency(self):

        self.update_status(

            ProductOrder.Status.CONFIRMED

        )

        self.update_status(

            ProductOrder.Status.READY

        )

        self.client.force_login(self.buyer)

        customer_response = self.client.get(

            reverse(

                "marketplace:customer_product_order_detail",

                args=[self.order.pk]

            )

        )

        self.client.force_login(self.seller)

        seller_response = self.client.get(

            reverse(

                "sellers:product_order_detail",

                args=[self.order.pk]

            )

        )

        self.assertEqual(

            customer_response.context["progress_steps"],

            seller_response.context["order_timeline"]

        )
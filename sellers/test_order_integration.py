from datetime import timedelta
from decimal import Decimal
from urllib.parse import urlencode
from uuid import uuid4

from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser

from marketplace.models import (
    ProductListing,
    ProductCheckout,
    ProductOrder,
    ProductOrderItem,
    StockMovement
)


class SellerOrderIntegrationTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        def create_account(username, role, **kwargs):

            user = CustomUser.objects.create_user(

                username=username,

                email=f"{username}@example.com",

                password="TestPassword123!",

                role=role,

                **kwargs

            )

            user.verified_email = user.email

            user.email_verified_at = timezone.now()

            user.save(update_fields=[

                "verified_email",

                "email_verified_at"

            ])

            return user

        cls.seller = create_account(

            "order_seller",

            CustomUser.Role.SELLER

        )

        cls.other_seller = create_account(

            "other_order_seller",

            CustomUser.Role.SELLER

        )

        cls.buyer = create_account(

            "order_buyer",

            CustomUser.Role.BUYER,

            first_name="Demo",

            last_name="Buyer"

        )

        def create_product(seller, name, sku):

            return ProductListing.objects.create(

                seller=seller,

                product_name=name,

                sku=sku,

                category="seeds",

                package_size="1 kg",

                price_per_unit=Decimal("100.00"),

                stock_quantity=10,

                low_stock_threshold=5,

                status=ProductListing.Status.ACTIVE

            )

        cls.product_a = create_product(

            cls.seller,

            "Maize Seeds",

            "MAIZE-001"

        )

        cls.product_b = create_product(

            cls.seller,

            "Maize Premium",

            "MAIZE-002"

        )

        cls.product_c = create_product(

            cls.seller,

            "Organic Fertilizer",

            "FERT-001"

        )

        cls.other_product = create_product(

            cls.other_seller,

            "Maize Seeds",

            "OTHER-001"

        )

        def create_order(

            seller,

            status,

            products,

            days_ago=0,

            fulfillment=ProductCheckout.Fulfillment.PICKUP

        ):

            total = sum(

                (

                    product.price_per_unit * quantity

                    for product, quantity in products

                ),

                Decimal("0.00")

            )

            checkout = ProductCheckout.objects.create(

                customer=cls.buyer,

                request_token=uuid4(),

                fulfillment_method=fulfillment,

                delivery_address=(

                    "Pune, Maharashtra"

                    if fulfillment == ProductCheckout.Fulfillment.DELIVERY

                    else ""

                ),

                total_amount=total

            )

            order = ProductOrder.objects.create(

                checkout=checkout,

                seller=seller,

                seller_business_name="Demo Agriculture Store",

                status=status,

                total_amount=total

            )

            for product, quantity in products:

                ProductOrderItem.objects.create(

                    order=order,

                    product=product,

                    product_name=product.product_name,

                    sku=product.sku,

                    package_size=product.package_size,

                    quantity=quantity,

                    price_per_unit=product.price_per_unit

                )

            ProductOrder.objects.filter(pk=order.pk).update(

                created_at=timezone.now() - timedelta(days=days_ago)

            )

            order.refresh_from_db()

            return order

        cls.placed_order = create_order(

            cls.seller,

            ProductOrder.Status.PLACED,

            [

                (cls.product_a, 2),

                (cls.product_b, 3)

            ],

            days_ago=4

        )

        cls.confirmed_order = create_order(

            cls.seller,

            ProductOrder.Status.CONFIRMED,

            [(cls.product_c, 3)],

            days_ago=3

        )

        cls.ready_order = create_order(

            cls.seller,

            ProductOrder.Status.READY,

            [(cls.product_c, 4)],

            days_ago=2,

            fulfillment=ProductCheckout.Fulfillment.DELIVERY

        )

        cls.completed_order = create_order(

            cls.seller,

            ProductOrder.Status.COMPLETED,

            [(cls.product_c, 2)],

            days_ago=1

        )

        cls.cancelled_order = create_order(

            cls.seller,

            ProductOrder.Status.CANCELLED,

            [(cls.product_c, 1)]

        )

        cls.other_order = create_order(

            cls.other_seller,

            ProductOrder.Status.PLACED,

            [(cls.other_product, 9)]

        )

    def setUp(self):

        self.client.force_login(self.seller)

        self.orders_url = reverse(

            "sellers:product_orders"

        )

    def detail_url(self, order):

        return reverse(

            "sellers:product_order_detail",

            args=[order.pk]

        )

    def status_url(self, order):

        return reverse(

            "sellers:update_product_order_status",

            args=[order.pk]

        )

    def pdf_url(self, order):

        return reverse(

            "sellers:download_product_order_summary",

            args=[order.pk]

        )

    # 1. Order list and statistics

    def test_order_statistics(self):

        response = self.client.get(self.orders_url)

        self.assertEqual(response.status_code, 200)

        stats = response.context["stats"]

        self.assertEqual(stats["total"], 5)

        self.assertEqual(stats["placed"], 1)

        self.assertEqual(stats["confirmed"], 1)

        self.assertEqual(stats["ready"], 1)

        self.assertEqual(stats["completed"], 1)

        self.assertEqual(stats["cancelled"], 1)

        self.assertEqual(

            stats["active_value"],

            Decimal("1200.00")

        )

        self.assertEqual(

            stats["completed_value"],

            Decimal("200.00")

        )

        self.assertNotIn(

            self.other_order,

            list(response.context["page_obj"])

        )

    # 2. Search by order number

    def test_search_order_number(self):

        response = self.client.get(

            self.orders_url,

            {"q": self.placed_order.order_number}

        )

        self.assertEqual(

            list(response.context["page_obj"]),

            [self.placed_order]

        )

    # 3. Search by customer

    def test_search_customer_name(self):

        response = self.client.get(

            self.orders_url,

            {"q": "Demo Buyer"}

        )

        self.assertEqual(

            response.context["filtered_count"],

            5

        )

    # 4. Search by SKU

    def test_search_sku(self):

        response = self.client.get(

            self.orders_url,

            {"q": "MAIZE-001"}

        )

        self.assertEqual(

            list(response.context["page_obj"]),

            [self.placed_order]

        )

    # 5. Product search without duplicate orders

    def test_product_search_distinct(self):

        response = self.client.get(

            self.orders_url,

            {"q": "Maize"}

        )

        self.assertEqual(

            response.context["filtered_count"],

            1

        )

        self.assertEqual(

            list(response.context["page_obj"]),

            [self.placed_order]

        )

    # 6. Status filter

    def test_status_filter(self):

        response = self.client.get(

            self.orders_url,

            {"status": "confirmed"}

        )

        self.assertEqual(

            list(response.context["page_obj"]),

            [self.confirmed_order]

        )

    # 7. Collection method filter

    def test_fulfillment_filter(self):

        response = self.client.get(

            self.orders_url,

            {"fulfillment": "delivery"}

        )

        self.assertEqual(

            list(response.context["page_obj"]),

            [self.ready_order]

        )

    # 8. Date filter

    def test_date_filter(self):

        date = timezone.localdate(

            self.ready_order.created_at

        ).isoformat()

        response = self.client.get(

            self.orders_url,

            {

                "date_from": date,

                "date_to": date

            }

        )

        self.assertEqual(

            list(response.context["page_obj"]),

            [self.ready_order]

        )

    # 9. Amount sorting

    def test_amount_sorting(self):

        response = self.client.get(

            self.orders_url,

            {"sort": "amount_high"}

        )

        amounts = [

            order.total_amount

            for order in response.context["page_obj"]

        ]

        self.assertEqual(

            amounts,

            sorted(amounts, reverse=True)

        )

    # 10. Invalid filters

    def test_invalid_filter(self):

        response = self.client.get(

            self.orders_url,

            {"status": "invalid"}

        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(

            response.context["filter_form"].is_valid()

        )

        self.assertEqual(

            response.context["filtered_count"],

            0

        )

    # 11. Order detail

    def test_order_detail(self):

        response = self.client.get(

            self.detail_url(self.placed_order)

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.context["product_count"],

            2

        )

        self.assertEqual(

            response.context["total_packages"],

            5

        )

    # 12. Other seller's order

    def test_other_seller_order_detail(self):

        response = self.client.get(

            self.detail_url(self.other_order)

        )

        self.assertEqual(response.status_code, 404)

    # 13. Buyer access denied

    def test_buyer_access_denied(self):

        self.client.force_login(self.buyer)

        urls = [

            self.orders_url,

            self.detail_url(self.placed_order),

            self.pdf_url(self.placed_order)

        ]

        for url in urls:

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(response.status_code, 403)

    # 14. Anonymous access

    def test_anonymous_access(self):

        self.client.logout()

        response = self.client.get(self.orders_url)

        self.assertEqual(response.status_code, 302)

    # 15. PDF download

    def test_pdf_download(self):

        response = self.client.get(

            self.pdf_url(self.placed_order)

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response["Content-Type"],

            "application/pdf"

        )

        self.assertIn(

            "attachment",

            response["Content-Disposition"]

        )

        content = b"".join(response.streaming_content)

        self.assertTrue(content.startswith(b"%PDF"))

        response.close()

    # 16. Private PDF access

    def test_other_seller_pdf_access(self):

        response = self.client.get(

            self.pdf_url(self.other_order)

        )

        self.assertEqual(response.status_code, 404)

    # 17. Invalid status

    def test_invalid_status_update(self):

        response = self.client.post(

            self.status_url(self.placed_order),

            {"status": "invalid"}

        )

        self.assertEqual(response.status_code, 302)

        self.placed_order.refresh_from_db()

        self.assertEqual(

            self.placed_order.status,

            ProductOrder.Status.PLACED

        )

    # 18. Status change requires POST

    def test_status_update_requires_post(self):

        response = self.client.get(

            self.status_url(self.placed_order)

        )

        self.assertEqual(response.status_code, 405)

    # 19. CSRF protection

    def test_status_update_requires_csrf(self):

        csrf_client = Client(

            enforce_csrf_checks=True

        )

        csrf_client.force_login(self.seller)

        response = csrf_client.post(

            self.status_url(self.placed_order),

            {"status": "confirmed"}

        )

        self.assertEqual(response.status_code, 403)

    # 20. Complete order workflow

    def test_order_status_progression(self):

        for status in [

            ProductOrder.Status.CONFIRMED,

            ProductOrder.Status.READY,

            ProductOrder.Status.COMPLETED

        ]:

            response = self.client.post(

                self.status_url(self.placed_order),

                {"status": status}

            )

            self.assertEqual(response.status_code, 302)

            self.placed_order.refresh_from_db()

            self.assertEqual(

                self.placed_order.status,

                status

            )

    # 21. Cancellation and duplicate protection

    def test_cancellation_restores_stock_once(self):

        for _ in range(2):

            response = self.client.post(

                self.status_url(self.placed_order),

                {"status": "cancelled"}

            )

            self.assertEqual(response.status_code, 302)

        self.placed_order.refresh_from_db()

        self.product_a.refresh_from_db()

        self.product_b.refresh_from_db()

        self.assertEqual(

            self.placed_order.status,

            ProductOrder.Status.CANCELLED

        )

        self.assertEqual(

            self.product_a.stock_quantity,

            12

        )

        self.assertEqual(

            self.product_b.stock_quantity,

            13

        )

        movements = StockMovement.objects.filter(

            reason=f"Cancelled order {self.placed_order.order_number}"

        )

        self.assertEqual(movements.count(), 2)

    # 22. Return filters preserved

    def test_status_return_filters(self):

        return_to = (

            self.orders_url

            + "?status=placed&page=2"

        )

        response = self.client.post(

            self.status_url(self.placed_order),

            {

                "status": "confirmed",

                "return_to": return_to

            }

        )

        expected_url = (

            self.detail_url(self.placed_order)

            + "?"

            + urlencode({"return_to": return_to})

        )

        self.assertRedirects(

            response,

            expected_url,

            fetch_redirect_response=False

        )

    # 23. External redirect protection

    def test_external_return_url_rejected(self):

        response = self.client.post(

            self.status_url(self.placed_order),

            {

                "status": "confirmed",

                "return_to": "https://example.com/"

            }

        )

        expected_url = (

            self.detail_url(self.placed_order)

            + "?"

            + urlencode({

                "return_to": self.orders_url

            })

        )

        self.assertRedirects(

            response,

            expected_url,

            fetch_redirect_response=False

        )

    # 24. Other seller's status update

    def test_other_seller_status_update(self):

        response = self.client.post(

            self.status_url(self.other_order),

            {"status": "confirmed"}

        )

        self.assertEqual(response.status_code, 404)

        self.other_order.refresh_from_db()

        self.assertEqual(

            self.other_order.status,

            ProductOrder.Status.PLACED

        )

    # 25. Completed order cannot be reopened

    def test_completed_order_cannot_change(self):

        response = self.client.post(

            self.status_url(self.completed_order),

            {"status": "confirmed"}

        )

        self.assertEqual(response.status_code, 302)

        self.completed_order.refresh_from_db()

        self.assertEqual(

            self.completed_order.status,

            ProductOrder.Status.COMPLETED

        )
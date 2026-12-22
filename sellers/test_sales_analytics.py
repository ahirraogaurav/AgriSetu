import csv

from io import StringIO
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser

from marketplace.models import (
    ProductListing,
    ProductCheckout,
    ProductOrder,
    ProductOrderItem
)

from sellers.sales_forms import (
    SellerSalesFilterForm,
    get_default_sales_parameters
)

from sellers.sales_service import get_seller_sales_report


class SellerSalesAnalyticsTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        def create_user(username, role):

            user = CustomUser.objects.create_user(

                username=username,

                email=f"{username}@example.com",

                password="TestPassword123!",

                role=role

            )

            user.verified_email = user.email

            user.email_verified_at = timezone.now()

            user.save(update_fields=[

                "verified_email",

                "email_verified_at"

            ])

            return user

        cls.seller = create_user(

            "sales_seller",

            CustomUser.Role.SELLER

        )

        cls.other_seller = create_user(

            "private_sales_seller",

            CustomUser.Role.SELLER

        )

        cls.buyer = create_user(

            "sales_buyer",

            CustomUser.Role.BUYER

        )

        def create_product(seller, name, sku, price):

            return ProductListing.objects.create(

                seller=seller,

                product_name=name,

                sku=sku,

                category="seeds",

                package_size="1 kg",

                price_per_unit=Decimal(price),

                stock_quantity=50,

                low_stock_threshold=5,

                status=ProductListing.Status.ACTIVE

            )

        cls.product_a = create_product(

            cls.seller,

            "Maize Seeds",

            "MAIZE-001",

            "100.00"

        )

        cls.product_b = create_product(

            cls.seller,

            "Organic Fertilizer",

            "FERT-001",

            "200.00"

        )

        cls.other_product = create_product(

            cls.other_seller,

            "Private Seller Product",

            "PRIVATE-001",

            "500.00"

        )

        def create_order(

            seller,

            status,

            products,

            days_ago=0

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

                fulfillment_method=ProductCheckout.Fulfillment.PICKUP,

                total_amount=total

            )

            order = ProductOrder.objects.create(

                checkout=checkout,

                seller=seller,

                seller_business_name="Test Agriculture Store",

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

        cls.completed_order_a = create_order(

            cls.seller,

            ProductOrder.Status.COMPLETED,

            [

                (cls.product_a, 3),

                (cls.product_b, 1)

            ],

            days_ago=5

        )

        cls.completed_order_b = create_order(

            cls.seller,

            ProductOrder.Status.COMPLETED,

            [(cls.product_a, 2)],

            days_ago=3

        )

        cls.placed_order = create_order(

            cls.seller,

            ProductOrder.Status.PLACED,

            [(cls.product_a, 4)]

        )

        cls.confirmed_order = create_order(

            cls.seller,

            ProductOrder.Status.CONFIRMED,

            [(cls.product_b, 1)]

        )

        cls.ready_order = create_order(

            cls.seller,

            ProductOrder.Status.READY,

            [(cls.product_b, 1)]

        )

        cls.cancelled_order = create_order(

            cls.seller,

            ProductOrder.Status.CANCELLED,

            [(cls.product_b, 5)]

        )

        cls.outside_order = create_order(

            cls.seller,

            ProductOrder.Status.COMPLETED,

            [(cls.product_a, 9)],

            days_ago=60

        )

        cls.other_order = create_order(

            cls.other_seller,

            ProductOrder.Status.COMPLETED,

            [(cls.other_product, 10)]

        )

    def setUp(self):

        self.client.force_login(self.seller)

        self.today = timezone.localdate()

        self.date_from = self.today - timedelta(days=29)

        self.parameters = {

            "date_from": self.date_from.isoformat(),

            "date_to": self.today.isoformat()

        }

        self.report_url = reverse(

            "sellers:sales_reports"

        )

        self.csv_url = reverse(

            "sellers:download_sales_csv"

        )

        self.pdf_url = reverse(

            "sellers:download_sales_pdf"

        )

    def get_report(self):

        return get_seller_sales_report(

            self.seller,

            self.date_from,

            self.today

        )

    # 1. Default date range

    def test_default_date_range(self):

        form = SellerSalesFilterForm(

            get_default_sales_parameters()

        )

        self.assertTrue(form.is_valid())

        self.assertEqual(

            form.cleaned_data["date_to"],

            self.today

        )

        self.assertEqual(

            form.cleaned_data["date_from"],

            self.date_from

        )

    # 2. Invalid date order

    def test_invalid_date_range(self):

        form = SellerSalesFilterForm({

            "date_from": self.today.isoformat(),

            "date_to": self.date_from.isoformat()

        })

        self.assertFalse(form.is_valid())

    # 3. Future dates rejected

    def test_future_date_rejected(self):

        form = SellerSalesFilterForm({

            "date_from": self.date_from.isoformat(),

            "date_to": (

                self.today + timedelta(days=1)

            ).isoformat()

        })

        self.assertFalse(form.is_valid())

    # 4. Report period limit

    def test_excessive_date_range(self):

        form = SellerSalesFilterForm({

            "date_from": (

                self.today - timedelta(days=400)

            ).isoformat(),

            "date_to": self.today.isoformat()

        })

        self.assertFalse(form.is_valid())

    # 5. Order statistics and seller isolation

    def test_sales_statistics(self):

        report = self.get_report()

        stats = report["stats"]

        self.assertEqual(stats["total"], 6)

        self.assertEqual(stats["placed"], 1)

        self.assertEqual(stats["confirmed"], 1)

        self.assertEqual(stats["ready"], 1)

        self.assertEqual(stats["completed"], 2)

        self.assertEqual(stats["cancelled"], 1)

        self.assertEqual(

            stats["completed_value"],

            Decimal("700.00")

        )

        self.assertEqual(

            stats["active_value"],

            Decimal("800.00")

        )

    # 6. Completed order calculations

    def test_completed_order_metrics(self):

        report = self.get_report()

        self.assertEqual(

            report["total_packages_sold"],

            6

        )

        self.assertEqual(

            report["total_products_sold"],

            2

        )

        self.assertEqual(

            report["average_order_value"],

            Decimal("350.00")

        )

    # 7. Best selling products

    def test_best_selling_products(self):

        report = self.get_report()

        products = report["top_products"]

        self.assertEqual(len(products), 2)

        self.assertEqual(

            products[0]["product_id"],

            self.product_a.pk

        )

        self.assertEqual(

            products[0]["packages_sold"],

            5

        )

        self.assertEqual(

            products[0]["order_value"],

            Decimal("500.00")

        )

        self.assertEqual(

            products[0]["total_orders"],

            2

        )

    # 8. Product contribution percentage

    def test_product_value_share(self):

        report = self.get_report()

        self.assertEqual(

            report["top_products"][0]["value_share"],

            Decimal("71.4")

        )

        self.assertEqual(

            report["top_products"][1]["value_share"],

            Decimal("28.6")

        )

    # 9. Date range filtering

    def test_date_filtering(self):

        outside_date = timezone.localdate(

            self.outside_order.created_at

        )

        report = get_seller_sales_report(

            self.seller,

            outside_date,

            outside_date

        )

        self.assertEqual(

            report["stats"]["total"],

            1

        )

        self.assertEqual(

            report["stats"]["completed_value"],

            Decimal("900.00")

        )

    # 10. Monthly sales totals

    def test_monthly_sales_totals(self):

        report = self.get_report()

        monthly_total = sum(

            (

                item["completed_value"]

                for item in report["monthly_sales"]

            ),

            Decimal("0.00")

        )

        self.assertEqual(

            monthly_total,

            Decimal("700.00")

        )

        self.assertEqual(

            sum(

                item["total_orders"]

                for item in report["monthly_sales"]

            ),

            6

        )

    # 11. Empty report and monthly chart

    def test_empty_report(self):

        report = get_seller_sales_report(

            self.seller,

            self.today - timedelta(days=200),

            self.today - timedelta(days=100)

        )

        self.assertEqual(

            report["stats"]["total"],

            0

        )

        self.assertEqual(

            report["average_order_value"],

            Decimal("0.00")

        )

        self.assertEqual(report["top_products"], [])

        self.assertGreater(

            len(report["monthly_sales"]),

            1

        )

        self.assertTrue(

            all(

                item["completed_value"] == 0

                for item in report["monthly_sales"]

            )

        )

        self.assertEqual(

            report["max_monthly_value"],

            Decimal("1.00")

        )

        self.assertEqual(report["status_chart_max"], 1)

    # 12. Sales dashboard

    def test_sales_dashboard(self):

        response = self.client.get(

            self.report_url,

            self.parameters

        )

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(

            response,

            "sellers/sales_reports.html"

        )

        self.assertEqual(

            response.context["report"]["stats"]["total"],

            6

        )

        self.assertContains(

            response,

            "Best-Selling Products"

        )

        self.assertNotContains(

            response,

            "Private Seller Product"

        )

    # 13. Invalid dashboard filters

    def test_invalid_dashboard_filters(self):

        response = self.client.get(

            self.report_url,

            {

                "date_from": self.today.isoformat(),

                "date_to": self.date_from.isoformat()

            }

        )

        self.assertEqual(response.status_code, 200)

        self.assertIsNone(

            response.context["report"]

        )

        self.assertFalse(

            response.context["filter_form"].is_valid()

        )

    # 14. CSV report download

    def test_sales_csv_download(self):

        response = self.client.get(

            self.csv_url,

            self.parameters

        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(

            "text/csv",

            response["Content-Type"]

        )

        self.assertIn(

            self.date_from.isoformat(),

            response["Content-Disposition"]

        )

        content = response.content.decode("utf-8-sig")

        rows = list(

            csv.reader(StringIO(content))

        )

        self.assertIn(

            ["Total Orders", "6"],

            rows

        )
        completed_value_row = next(

            row for row in rows

            if len(row) == 2

            and row[0] == "Completed Order Value (INR)"

        )

        self.assertEqual(

            Decimal(completed_value_row[1]),

            Decimal("700.00")

        )

        self.assertNotIn(

            "Private Seller Product",

            content

        )

    # 15. CSV formula injection protection

    def test_csv_formula_protection(self):

        ProductOrderItem.objects.filter(

            order=self.completed_order_a,

            product=self.product_a

        ).update(

            product_name="=1+1"

        )

        response = self.client.get(

            self.csv_url,

            self.parameters

        )

        rows = list(csv.reader(StringIO(

            response.content.decode("utf-8-sig")

        )))

        cells = [

            cell

            for row in rows

            for cell in row

        ]

        self.assertIn("'=1+1", cells)

        self.assertNotIn("=1+1", cells)

    # 16. PDF report download

    def test_sales_pdf_download(self):

        response = self.client.get(

            self.pdf_url,

            self.parameters

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response["Content-Type"],

            "application/pdf"

        )

        self.assertIn(

            ".pdf",

            response["Content-Disposition"]

        )

        content = b"".join(response.streaming_content)

        response.close()

        self.assertTrue(content.startswith(b"%PDF"))

    # 17. Invalid download date range

    def test_invalid_download_filters(self):

        for url in [self.csv_url, self.pdf_url]:

            with self.subTest(url=url):

                response = self.client.get(

                    url,

                    {

                        "date_from": "invalid",

                        "date_to": self.today.isoformat()

                    }

                )

                self.assertEqual(response.status_code, 400)

    # 18. Buyer access denied

    def test_buyer_access_denied(self):

        self.client.force_login(self.buyer)

        for url in [

            self.report_url,

            self.csv_url,

            self.pdf_url

        ]:

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(response.status_code, 403)

    # 19. Authentication required

    def test_anonymous_access(self):

        self.client.logout()

        for url in [

            self.report_url,

            self.csv_url,

            self.pdf_url

        ]:

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(response.status_code, 302)

    # 20. Reports require GET

    def test_reports_require_get(self):

        for url in [

            self.report_url,

            self.csv_url,

            self.pdf_url

        ]:

            with self.subTest(url=url):

                response = self.client.post(url)

                self.assertEqual(response.status_code, 405)
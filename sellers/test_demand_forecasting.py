from datetime import datetime, time, timedelta
from decimal import Decimal
from uuid import uuid4

from django.http import Http404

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

from sellers.demand_data_service import (
    get_product_demand_history,
    get_week_start
)

from sellers.demand_forecast_service import (
    get_product_demand_forecast
)

from sellers.demand_report_service import enrich_demand_report


class SellerDemandForecastTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.current_week = get_week_start(

            timezone.localdate()

        )

        cls.quantities = [

            12, 18, 15, 20,

            17, 25, 22, 28,

            24, 32, 29, 35

        ]

        def create_account(username, role):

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

        cls.seller = create_account(

            "demand_seller",

            CustomUser.Role.SELLER

        )

        cls.other_seller = create_account(

            "other_demand_seller",

            CustomUser.Role.SELLER

        )

        cls.buyer = create_account(

            "demand_buyer",

            CustomUser.Role.BUYER

        )

        def create_product(seller, name, sku):

            return ProductListing.objects.create(

                seller=seller,

                product_name=name,

                sku=sku,

                category="seeds",

                package_size="1 kg",

                price_per_unit=Decimal("100.00"),

                stock_quantity=50,

                low_stock_threshold=5,

                status=ProductListing.Status.ACTIVE

            )

        cls.product = create_product(

            cls.seller,

            "Maize Seeds",

            "DEMAND-001"

        )

        cls.new_product = create_product(

            cls.seller,

            "New Product",

            "NEW-001"

        )

        cls.zero_product = create_product(

            cls.seller,

            "No Orders Product",

            "ZERO-001"

        )

        cls.other_product = create_product(

            cls.other_seller,

            "Private Product",

            "PRIVATE-001"

        )

        def date_to_datetime(value):

            return timezone.make_aware(

                datetime.combine(

                    value,

                    time(hour=12)

                )

            )

        creation_date = (

            cls.current_week

            - timedelta(weeks=13)

            + timedelta(days=1)

        )

        ProductListing.objects.filter(

            pk=cls.product.pk

        ).update(

            created_at=date_to_datetime(creation_date)

        )

        ProductListing.objects.filter(

            pk=cls.zero_product.pk

        ).update(

            created_at=date_to_datetime(

                cls.current_week - timedelta(weeks=40)

            )

        )

        cls.product.refresh_from_db()

        cls.zero_product.refresh_from_db()

        def create_order(

            product,

            quantity,

            order_datetime,

            status=ProductOrder.Status.COMPLETED,

            package_size=None

        ):

            total = product.price_per_unit * quantity

            checkout = ProductCheckout.objects.create(

                customer=cls.buyer,

                request_token=uuid4(),

                fulfillment_method=ProductCheckout.Fulfillment.PICKUP,

                total_amount=total

            )

            order = ProductOrder.objects.create(

                checkout=checkout,

                seller=product.seller,

                seller_business_name="Test Agriculture Store",

                total_amount=total,

                status=status

            )

            ProductOrderItem.objects.create(

                order=order,

                product=product,

                product_name=product.product_name,

                sku=product.sku,

                package_size=(

                    package_size

                    if package_size is not None

                    else product.package_size

                ),

                quantity=quantity,

                price_per_unit=product.price_per_unit

            )

            ProductOrder.objects.filter(

                pk=order.pk

            ).update(

                created_at=order_datetime

            )

            return order

        # Create 12 complete weeks of historical orders

        for index, quantity in enumerate(cls.quantities):

            week = (

                cls.current_week

                - timedelta(weeks=12 - index)

            )

            create_order(

                cls.product,

                quantity,

                date_to_datetime(week)

            )

        # Current week orders

        create_order(

            cls.product,

            10,

            timezone.now(),

            status=ProductOrder.Status.PLACED

        )

        # Cancelled orders must be excluded

        create_order(

            cls.product,

            100,

            date_to_datetime(

                cls.current_week - timedelta(weeks=1)

            ),

            status=ProductOrder.Status.CANCELLED

        )

        # Different package sizes must be excluded

        create_order(

            cls.product,

            50,

            date_to_datetime(

                cls.current_week - timedelta(weeks=2)

            ),

            package_size="2 kg"

        )

        # Partial product creation week must be excluded

        create_order(

            cls.product,

            80,

            date_to_datetime(

                creation_date + timedelta(days=1)

            )

        )

    def setUp(self):

        self.client.force_login(self.seller)

        self.url = reverse(

            "sellers:demand_forecasting"

        )

    def get_history(self):

        return get_product_demand_history(

            self.seller,

            self.product.pk

        )

    def get_forecast(self):

        return get_product_demand_forecast(

            self.seller,

            self.product.pk

        )

    def get_enriched_report(self):

        return enrich_demand_report(

            self.seller,

            self.get_forecast()

        )

    # 1. Complete week history

    def test_complete_week_history(self):

        result = self.get_history()

        self.assertEqual(result["history_weeks"], 12)

        self.assertEqual(result["nonzero_weeks"], 12)

        self.assertTrue(result["sufficient_data"])

    # 2. Correct order quantities

    def test_historical_quantities(self):

        result = self.get_history()

        self.assertEqual(

            [item["packages"] for item in result["history"]],

            self.quantities

        )

        self.assertEqual(result["total_packages"], 277)

        self.assertEqual(result["total_orders"], 12)

    # 3. Creation week excluded

    def test_creation_week_excluded(self):

        result = self.get_history()

        self.assertEqual(

            result["history_start"],

            self.current_week - timedelta(weeks=12)

        )

    # 4. Current incomplete week excluded

    def test_current_week_excluded(self):

        result = self.get_history()

        self.assertEqual(

            result["history_end"],

            self.current_week - timedelta(days=1)

        )

        self.assertEqual(

            result["history"][-1]["packages"],

            35

        )

    # 5. Newly created product

    def test_new_product_history(self):

        result = get_product_demand_history(

            self.seller,

            self.new_product.pk

        )

        self.assertEqual(result["history_weeks"], 0)

        self.assertFalse(result["sufficient_data"])

    # 6. Missing weeks and history limit

    def test_zero_order_weeks(self):

        result = get_product_demand_history(

            self.seller,

            self.zero_product.pk

        )

        self.assertEqual(result["history_weeks"], 26)

        self.assertEqual(result["nonzero_weeks"], 0)

        self.assertEqual(result["total_packages"], 0)

        self.assertFalse(result["sufficient_data"])

        self.assertTrue(

            all(

                item["packages"] == 0

                for item in result["history"]

            )

        )

    # 7. Product ownership

    def test_other_seller_product_history(self):

        with self.assertRaises(Http404):

            get_product_demand_history(

                self.seller,

                self.other_product.pk

            )

    # 8. Forecast model selection

    def test_model_selection(self):

        result = self.get_forecast()

        self.assertTrue(result["forecast_available"])

        self.assertEqual(

            result["selected_model"],

            "moving_average"

        )

        self.assertEqual(

            result["model_scores"]["Naive Forecast"],

            5.0

        )

        self.assertEqual(

            result["model_scores"]["4-Week Moving Average"],

            4.5

        )

    # 9. Historical forecast accuracy

    def test_model_evaluation(self):

        result = self.get_forecast()

        self.assertEqual(result["mae"], 4.38)

        self.assertEqual(result["baseline_mae"], 5.25)

        self.assertEqual(len(result["evaluation"]), 4)

    # 10. Four-week forecast

    def test_forecast_horizon(self):

        result = self.get_forecast()

        self.assertEqual(len(result["forecast"]), 4)

        self.assertEqual(

            result["forecast"][0]["week_start"],

            self.current_week

        )

        self.assertEqual(

            result["forecast"][-1]["week_start"],

            self.current_week + timedelta(weeks=3)

        )

        self.assertAlmostEqual(

            result["total_forecast"],

            124.85,

            places=2

        )

    # 11. Historical demand trend

    def test_demand_trend(self):

        result = self.get_forecast()

        self.assertEqual(

            result["trend"]["direction"],

            "increasing"

        )

        self.assertEqual(

            result["trend"]["percentage_change"],

            30.43

        )

    # 12. Insufficient data protection

    def test_insufficient_forecast(self):

        result = get_product_demand_forecast(

            self.seller,

            self.new_product.pk

        )

        self.assertFalse(result["forecast_available"])

        self.assertEqual(result["forecast"], [])

        self.assertIsNone(result["mae"])

        self.assertIsNone(result["total_forecast"])

    # 13. Restocking calculation

    def test_restock_calculation(self):

        result = self.get_enriched_report()

        restocking = result["restocking"]

        self.assertEqual(

            restocking["current_week_ordered"],

            10

        )

        self.assertEqual(

            restocking["remaining_demand"],

            Decimal("114.85")

        )

        self.assertEqual(

            restocking["required_packages"],

            115

        )

        self.assertEqual(

            restocking["suggested_packages"],

            65

        )

    # 14. Sufficient existing stock

    def test_sufficient_stock(self):

        ProductListing.objects.filter(

            pk=self.product.pk

        ).update(stock_quantity=200)

        result = self.get_enriched_report()

        self.assertEqual(

            result["restocking"]["suggested_packages"],

            0

        )

    # 15. Suspended product

    def test_suspended_product(self):

        ProductListing.objects.filter(

            pk=self.product.pk

        ).update(

            is_admin_suspended=True,

            status=ProductListing.Status.INACTIVE

        )

        result = self.get_enriched_report()

        self.assertFalse(

            result["restocking"]["suggestion_available"]

        )

        self.assertIsNone(

            result["restocking"]["suggested_packages"]

        )

    # 16. Inactive product

    def test_inactive_product(self):

        ProductListing.objects.filter(

            pk=self.product.pk

        ).update(

            status=ProductListing.Status.INACTIVE

        )

        result = self.get_enriched_report()

        self.assertFalse(

            result["restocking"]["suggestion_available"]

        )

    # 17. Out of stock product

    def test_sold_out_product(self):

        ProductListing.objects.filter(

            pk=self.product.pk

        ).update(

            status=ProductListing.Status.SOLD_OUT,

            stock_quantity=0

        )

        result = self.get_enriched_report()

        self.assertTrue(

            result["restocking"]["suggestion_available"]

        )

        self.assertEqual(

            result["restocking"]["suggested_packages"],

            115

        )

    # 18. Demand dashboard

    def test_demand_dashboard(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(

            response,

            "sellers/demand_forecasting.html"

        )

        self.assertIsNone(response.context["report"])

    # 19. Forecast dashboard result

    def test_dashboard_forecast_result(self):

        response = self.client.get(

            self.url,

            {"product": self.product.pk}

        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(

            response.context["report"]["forecast_available"]

        )

        self.assertContains(

            response,

            "4-Week Moving Average"

        )

        self.assertContains(

            response,

            "Restocking Suggestions"

        )

    # 20. Dashboard insufficient data

    def test_dashboard_insufficient_data(self):

        response = self.client.get(

            self.url,

            {"product": self.new_product.pk}

        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(

            response,

            "Insufficient Historical Data"

        )

        self.assertFalse(

            response.context["report"]["forecast_available"]

        )

    # 21. Other seller's product selection

    def test_other_seller_product_rejected(self):

        response = self.client.get(

            self.url,

            {"product": self.other_product.pk}

        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(

            response.context["form"].is_valid()

        )

        self.assertIsNone(response.context["report"])

    # 22. Buyer access denied

    def test_buyer_access_denied(self):

        self.client.force_login(self.buyer)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    # 23. Authentication required

    def test_anonymous_access(self):

        self.client.logout()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)

    # 24. GET method required

    def test_forecast_requires_get(self):

        response = self.client.post(

            self.url,

            {"product": self.product.pk}

        )

        self.assertEqual(response.status_code, 405)
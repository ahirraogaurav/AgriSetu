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

from sellers.recommendation_service import (
    get_product_recommendations
)


class SellerProductRecommendationTests(TestCase):

    @classmethod
    def setUpTestData(cls):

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

            "recommendation_seller",

            CustomUser.Role.SELLER

        )

        cls.other_seller = create_account(

            "other_recommendation_seller",

            CustomUser.Role.SELLER

        )

        cls.empty_seller = create_account(

            "empty_recommendation_seller",

            CustomUser.Role.SELLER

        )

        cls.buyer = create_account(

            "recommendation_buyer",

            CustomUser.Role.BUYER

        )

        def create_product(

            name,

            sku,

            stock,

            seller=None,

            status=ProductListing.Status.ACTIVE,

            suspended=False,

            old=True

        ):

            product = ProductListing.objects.create(

                seller=seller or cls.seller,

                product_name=name,

                sku=sku,

                category="seeds",

                brand="Agri Test Brand",

                package_size="1 kg",

                price_per_unit=Decimal("100.00"),

                stock_quantity=stock,

                low_stock_threshold=5,

                status=status,

                is_admin_suspended=suspended

            )

            if old:

                ProductListing.objects.filter(

                    pk=product.pk

                ).update(

                    created_at=timezone.now() - timedelta(days=70)

                )

                product.refresh_from_db()

            return product

        cls.low_product = create_product(

            "Maize Seeds",

            "LOW-001",

            3

        )

        cls.out_product = create_product(

            "Organic Fertilizer",

            "OUT-001",

            0,

            status=ProductListing.Status.SOLD_OUT

        )

        cls.growing_product = create_product(

            "Wheat Seeds",

            "GROW-001",

            30

        )

        cls.slow_product = create_product(

            "Irrigation Kit",

            "SLOW-001",

            20

        )

        cls.recent_product = create_product(

            "Rice Seeds",

            "RECENT-001",

            15

        )

        cls.new_product = create_product(

            "New Product",

            "NEW-001",

            20,

            old=False

        )

        cls.inactive_product = create_product(

            "Inactive Product",

            "INACTIVE-001",

            2,

            status=ProductListing.Status.INACTIVE

        )

        cls.draft_product = create_product(

            "Draft Product",

            "DRAFT-001",

            2,

            status=ProductListing.Status.DRAFT

        )

        cls.suspended_product = create_product(

            "Suspended Product",

            "SUSPENDED-001",

            2,

            status=ProductListing.Status.INACTIVE,

            suspended=True

        )

        cls.other_product = create_product(

            "Private Seller Product",

            "PRIVATE-001",

            2,

            seller=cls.other_seller

        )

        def create_order(

            product,

            quantity,

            days_ago,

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

                status=status,

                total_amount=total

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

                created_at=timezone.now() - timedelta(days=days_ago)

            )

            return order

        create_order(

            cls.low_product,

            2,

            5

        )

        create_order(

            cls.growing_product,

            15,

            5

        )

        create_order(

            cls.growing_product,

            10,

            35

        )

        create_order(

            cls.recent_product,

            12,

            5

        )

        # Cancelled orders must be excluded

        create_order(

            cls.slow_product,

            100,

            5,

            status=ProductOrder.Status.CANCELLED

        )

        # Current incomplete day must be excluded

        create_order(

            cls.low_product,

            50,

            0

        )

        # Different package size must be excluded

        create_order(

            cls.growing_product,

            200,

            5,

            package_size="2 kg"

        )

    def setUp(self):

        self.client.force_login(self.seller)

        self.url = reverse(

            "sellers:product_recommendations"

        )

    def get_report(self, filters=None):

        return get_product_recommendations(

            self.seller,

            filters=filters

        )

    def get_recommendation(self, product):

        return next(

            item

            for item in self.get_report()["recommendations"]

            if item["product"].pk == product.pk

        )

    # 1. Empty report must return a dictionary

    def test_empty_report(self):

        report = get_product_recommendations(

            self.empty_seller

        )

        self.assertIsInstance(report, dict)

        self.assertEqual(report["recommendations"], [])

        self.assertEqual(report["filtered_count"], 0)

        self.assertEqual(

            report["statistics"]["evaluated_products"],

            0

        )

    # 2. Overall statistics

    def test_recommendation_statistics(self):

        report = self.get_report()

        stats = report["statistics"]

        self.assertEqual(stats["evaluated_products"], 6)

        self.assertEqual(stats["total_recommendations"], 5)

        self.assertEqual(stats["stock_attention"], 2)

        self.assertEqual(stats["growing_products"], 1)

        self.assertEqual(stats["slow_products"], 1)

        self.assertEqual(stats["recent_activity_products"], 1)

    # 3. Low stock recommendation

    def test_low_stock_recommendation(self):

        item = self.get_recommendation(

            self.low_product

        )

        self.assertEqual(item["kind"], "low_stock")

        self.assertEqual(item["priority"], 3)

        self.assertEqual(item["action"], "inventory")

    # 4. Out of stock recommendation

    def test_out_of_stock_recommendation(self):

        item = self.get_recommendation(

            self.out_product

        )

        self.assertEqual(item["kind"], "out_of_stock")

        self.assertEqual(item["priority"], 2)

    # 5. Growing demand recommendation

    def test_growing_demand_recommendation(self):

        item = self.get_recommendation(

            self.growing_product

        )

        self.assertEqual(item["kind"], "growing_demand")

        self.assertEqual(item["growth_percentage"], 50.0)

        self.assertEqual(item["action"], "forecast")

    # 6. Slow movement recommendation

    def test_slow_movement_recommendation(self):

        item = self.get_recommendation(

            self.slow_product

        )

        self.assertEqual(item["kind"], "slow_movement")

        self.assertEqual(item["recent_packages"], 0)

        self.assertEqual(item["action"], "product")

    # 7. Recent order activity

    def test_recent_order_activity(self):

        item = self.get_recommendation(

            self.recent_product

        )

        self.assertEqual(item["kind"], "recent_activity")

        self.assertEqual(item["recent_packages"], 12)

    # 8. New product must not be marked slow

    def test_new_product_not_marked_slow(self):

        product_ids = [

            item["product"].pk

            for item in self.get_report()["recommendations"]

        ]

        self.assertNotIn(

            self.new_product.pk,

            product_ids

        )

    # 9. Product privacy and status exclusions

    def test_excluded_products(self):

        product_ids = [

            item["product"].pk

            for item in self.get_report()["recommendations"]

        ]

        for product in [

            self.other_product,

            self.inactive_product,

            self.suspended_product,

            self.draft_product

        ]:

            with self.subTest(product=product.pk):

                self.assertNotIn(product.pk, product_ids)

    # 10. Date and package size exclusions

    def test_demand_data_exclusions(self):

        low = self.get_recommendation(

            self.low_product

        )

        growing = self.get_recommendation(

            self.growing_product

        )

        self.assertEqual(low["recent_packages"], 2)

        self.assertEqual(growing["recent_packages"], 15)

        self.assertEqual(growing["previous_packages"], 10)

    # 11. Priority sorting

    def test_priority_sorting(self):

        items = self.get_report()["recommendations"]

        priorities = [

            item["priority"]

            for item in items

        ]

        self.assertEqual(

            priorities,

            sorted(priorities, reverse=True)

        )

        self.assertEqual(

            items[0]["product"].pk,

            self.low_product.pk

        )

    # 12. Product search

    def test_product_search(self):

        for search in ["Maize", "LOW-001"]:

            with self.subTest(search=search):

                result = self.get_report({

                    "q": search

                })

                self.assertEqual(result["filtered_count"], 1)

                self.assertEqual(

                    result["recommendations"][0]["product"].pk,

                    self.low_product.pk

                )

        result = self.get_report({

            "q": "Agri Test Brand"

        })

        self.assertEqual(result["filtered_count"], 5)

    # 13. Recommendation type filter

    def test_kind_filter(self):

        result = self.get_report({

            "kind": "growing_demand"

        })

        self.assertEqual(result["filtered_count"], 1)

        self.assertEqual(

            result["recommendations"][0]["product"].pk,

            self.growing_product.pk

        )

        self.assertEqual(

            result["statistics"]["total_recommendations"],

            5

        )

    # 14. Priority filter

    def test_priority_filter(self):

        result = self.get_report({

            "priority": "3"

        })

        self.assertEqual(result["filtered_count"], 1)

        self.assertEqual(

            result["recommendations"][0]["priority"],

            3

        )

    # 15. Stock sorting

    def test_stock_sorting(self):

        result = self.get_report({

            "sort": "stock_low"

        })

        stocks = [

            item["product"].stock_quantity

            for item in result["recommendations"]

        ]

        self.assertEqual(stocks, sorted(stocks))

    # 16. Name sorting

    def test_name_sorting(self):

        result = self.get_report({

            "sort": "name"

        })

        names = [

            item["product"].product_name.casefold()

            for item in result["recommendations"]

        ]

        self.assertEqual(names, sorted(names))

    # 17. Dashboard and quick actions

    def test_recommendation_dashboard(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(

            response,

            "sellers/product_recommendations.html"

        )

        self.assertContains(response, "Adjust Stock")

        self.assertContains(response, "Forecast Demand")

        self.assertContains(response, "Review Listing")

        self.assertNotContains(

            response,

            "Private Seller Product"

        )

    # 18. Invalid recommendation filters

    def test_invalid_filter(self):

        response = self.client.get(

            self.url,

            {"priority": "invalid"}

        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(

            response.context["filter_form"].is_valid()

        )

        self.assertEqual(

            response.context["report"]["filtered_count"],

            0

        )

    # 19. Pagination and filter preservation

    def test_recommendation_pagination(self):

        ProductListing.objects.bulk_create([

            ProductListing(

                seller=self.seller,

                product_name=f"Extra Product {index}",

                sku=f"EXTRA-{index}",

                category="seeds",

                package_size="1 kg",

                price_per_unit=Decimal("100.00"),

                stock_quantity=1,

                low_stock_threshold=5,

                status=ProductListing.Status.ACTIVE

            )

            for index in range(22)

        ])

        response = self.client.get(

            self.url,

            {

                "kind": "low_stock",

                "page": 2

            }

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.context["report"]["filtered_count"],

            23

        )

        self.assertEqual(

            response.context["page_obj"].number,

            2

        )

        self.assertEqual(

            len(response.context["page_obj"].object_list),

            3

        )

        self.assertIn(

            "kind=low_stock",

            response.context["filter_query"]

        )

    # 20. Buyer access denied

    def test_buyer_access_denied(self):

        self.client.force_login(self.buyer)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    # 21. Authentication required

    def test_anonymous_access(self):

        self.client.logout()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)

    # 22. Read-only GET endpoint

    def test_requires_get(self):

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 405)
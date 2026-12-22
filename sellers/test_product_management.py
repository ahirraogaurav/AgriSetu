from decimal import Decimal

from django.test import TestCase, RequestFactory
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser
from marketplace.models import ProductListing

from .product_navigation import redirect_after_product_action


class SellerProductManagementTests(TestCase):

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
    def create_product(
        cls,
        seller,
        name,
        sku,
        category,
        price,
        stock,
        status,
        brand="",
        suspended=False
    ):

        return ProductListing.objects.create(

            seller=seller,

            product_name=name,

            sku=sku,

            category=category,

            brand=brand,

            package_size="1 package",

            price_per_unit=Decimal(price),

            stock_quantity=stock,

            low_stock_threshold=5,

            status=status,

            is_admin_suspended=suspended

        )


    @classmethod
    def setUpTestData(cls):

        cls.seller = cls.create_account(
            "product_seller",
            CustomUser.Role.SELLER
        )

        cls.other_seller = cls.create_account(
            "other_product_seller",
            CustomUser.Role.SELLER
        )

        cls.buyer = cls.create_account(
            "product_test_buyer",
            CustomUser.Role.BUYER
        )

        cls.seeds = cls.create_product(
            seller=cls.seller,
            name="Tomato Seeds",
            sku="SEED-001",
            category=ProductListing.Category.SEEDS,
            price="100.00",
            stock=20,
            status=ProductListing.Status.ACTIVE,
            brand="AgriSeed"
        )

        cls.fertilizer = cls.create_product(
            seller=cls.seller,
            name="Organic Fertilizer",
            sku="FERT-001",
            category=ProductListing.Category.FERTILIZERS,
            price="500.00",
            stock=3,
            status=ProductListing.Status.ACTIVE,
            brand="GrowPlus"
        )

        cls.empty_product = cls.create_product(
            seller=cls.seller,
            name="Onion Seeds",
            sku="SEED-002",
            category=ProductListing.Category.SEEDS,
            price="250.00",
            stock=0,
            status=ProductListing.Status.SOLD_OUT
        )

        cls.suspended_product = cls.create_product(
            seller=cls.seller,
            name="Farming Equipment",
            sku="EQUIP-001",
            category=ProductListing.Category.EQUIPMENT,
            price="1000.00",
            stock=10,
            status=ProductListing.Status.INACTIVE,
            suspended=True
        )

        cls.other_product = cls.create_product(
            seller=cls.other_seller,
            name="Other Seller Seeds",
            sku="OTHER-001",
            category=ProductListing.Category.SEEDS,
            price="50.00",
            stock=50,
            status=ProductListing.Status.ACTIVE
        )


    def setUp(self):

        self.client.force_login(self.seller)

        self.factory = RequestFactory()

        self.products_url = reverse(
            "sellers:my_products"
        )

        self.detail_url = reverse(
            "sellers:product_detail",
            args=[self.seeds.pk]
        )


    # 1. Seller sees only their own products.

    def test_product_list(self):

        response = self.client.get(self.products_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["total_products"],
            4
        )

        product_ids = [
            item.pk
            for item in response.context["page_obj"]
        ]

        self.assertNotIn(
            self.other_product.pk,
            product_ids
        )


    # 2. Seller dashboard statistics are correct.

    def test_dashboard_statistics(self):

        response = self.client.get(
            reverse("sellers:dashboard")
        )

        self.assertEqual(response.status_code, 200)

        statistics = response.context["product_statistics"]

        self.assertEqual(statistics["total_products"], 4)

        self.assertEqual(statistics["active_products"], 2)

        self.assertEqual(statistics["low_stock_products"], 1)

        self.assertEqual(statistics["out_of_stock_products"], 1)

        self.assertEqual(
            response.context["stock_alert_count"],
            2
        )


    # 3. Search by SKU.

    def test_search_by_sku(self):

        response = self.client.get(
            self.products_url,
            {"q": "SEED-001"}
        )

        self.assertEqual(
            response.context["filtered_count"],
            1
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.seeds.pk
        )


    # 4. Search by brand.

    def test_search_by_brand(self):

        response = self.client.get(
            self.products_url,
            {"q": "GrowPlus"}
        )

        self.assertEqual(
            response.context["filtered_count"],
            1
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.fertilizer.pk
        )


    # 5. Category filtering.

    def test_category_filter(self):

        response = self.client.get(
            self.products_url,
            {"category": "seeds"}
        )

        self.assertEqual(
            response.context["filtered_count"],
            2
        )


    # 6. Product status filtering.

    def test_status_filter(self):

        response = self.client.get(
            self.products_url,
            {"status": "active"}
        )

        self.assertEqual(
            response.context["filtered_count"],
            2
        )


    # 7. Low-stock filtering.

    def test_low_stock_filter(self):

        response = self.client.get(
            self.products_url,
            {"stock": "low"}
        )

        self.assertEqual(
            response.context["filtered_count"],
            1
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.fertilizer.pk
        )


    # 8. Out-of-stock filtering.

    def test_out_of_stock_filter(self):

        response = self.client.get(
            self.products_url,
            {"stock": "out"}
        )

        self.assertEqual(
            response.context["filtered_count"],
            1
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.empty_product.pk
        )


    # 9. Stock above threshold filtering.

    def test_healthy_stock_filter(self):

        response = self.client.get(
            self.products_url,
            {"stock": "healthy"}
        )

        self.assertEqual(
            response.context["filtered_count"],
            2
        )


    # 10. Price range filtering.

    def test_price_filter(self):

        response = self.client.get(
            self.products_url,
            {
                "min_price": "200",
                "max_price": "500"
            }
        )

        self.assertEqual(
            response.context["filtered_count"],
            2
        )


    # 11. Price sorting.

    def test_price_sorting(self):

        response = self.client.get(
            self.products_url,
            {"sort": "price_high"}
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.suspended_product.pk
        )


    # 12. Invalid price ranges are rejected.

    def test_invalid_price_range(self):

        response = self.client.get(
            self.products_url,
            {
                "min_price": "1000",
                "max_price": "100"
            }
        )

        self.assertIn(
            "max_price",
            response.context["filter_form"].errors
        )

        self.assertEqual(
            response.context["filtered_count"],
            0
        )


    # 13. Seller can open their own product details.

    def test_product_detail(self):

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["product"].pk,
            self.seeds.pk
        )

        self.assertTemplateUsed(
            response,
            "sellers/product_detail.html"
        )


    # 14. Seller cannot access other sellers' private product pages.

    def test_other_seller_product_detail(self):

        url = reverse(
            "sellers:product_detail",
            args=[self.other_product.pk]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)


    # 15. Buyer cannot access seller management pages.

    def test_buyer_access_denied(self):

        self.client.force_login(self.buyer)

        for url in [
            self.products_url,
            self.detail_url
        ]:

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    403
                )


    # 16. Suspended products do not display a publish button.

    def test_suspended_product_publish_button(self):

        url = reverse(
            "sellers:product_detail",
            args=[self.suspended_product.pk]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Product Suspended"
        )

        publish_url = reverse(
            "sellers:publish_product",
            args=[self.suspended_product.pk]
        )

        self.assertNotContains(
            response,
            publish_url
        )

        self.assertFalse(
            self.suspended_product.can_publish
        )


    # 17. Valid redirect destinations are preserved.

    def test_valid_product_redirects(self):

        for return_url in [

            self.products_url + "?status=active&stock=low",

            self.detail_url

        ]:

            with self.subTest(return_url=return_url):

                request = self.factory.post(
                    self.products_url,
                    {"return_to": return_url}
                )

                response = redirect_after_product_action(
                    request,
                    self.seeds.pk
                )

                self.assertEqual(
                    response.status_code,
                    302
                )

                self.assertEqual(
                    response.url,
                    return_url
                )


    # 18. Unsafe redirect destinations are rejected.

    def test_invalid_product_redirects(self):

        other_detail_url = reverse(
            "sellers:product_detail",
            args=[self.other_product.pk]
        )

        for return_url in [

            "https://example.com",

            "//example.com",

            other_detail_url

        ]:

            with self.subTest(return_url=return_url):

                request = self.factory.post(
                    self.products_url,
                    {"return_to": return_url}
                )

                response = redirect_after_product_action(
                    request,
                    self.seeds.pk
                )

                self.assertEqual(
                    response.url,
                    self.products_url
                )
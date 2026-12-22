import csv
from io import StringIO
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser

from marketplace.models import ProductListing, StockMovement


class InventoryManagementTests(TestCase):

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
    def create_product(cls, seller, name, sku, price, stock):

        return ProductListing.objects.create(

            seller=seller,

            product_name=name,

            sku=sku,

            category=ProductListing.Category.SEEDS,

            package_size="1 package",

            price_per_unit=Decimal(price),

            stock_quantity=stock,

            low_stock_threshold=5,

            status=(

                ProductListing.Status.ACTIVE

                if stock > 0

                else ProductListing.Status.SOLD_OUT

            )

        )


    @classmethod
    def create_movement(
        cls,
        product,
        movement_type,
        quantity,
        before,
        after,
        reason
    ):

        return StockMovement.objects.create(

            product=product,

            performed_by=product.seller,

            movement_type=movement_type,

            quantity=quantity,

            stock_before=before,

            stock_after=after,

            reason=reason

        )


    @classmethod
    def setUpTestData(cls):

        cls.seller = cls.create_account(
            "inventory_seller",
            CustomUser.Role.SELLER
        )

        cls.other_seller = cls.create_account(
            "other_inventory_seller",
            CustomUser.Role.SELLER
        )

        cls.buyer = cls.create_account(
            "inventory_buyer",
            CustomUser.Role.BUYER
        )

        cls.product = cls.create_product(
            cls.seller,
            "Tomato Seeds",
            "INV-001",
            "100.00",
            20
        )

        cls.low_product = cls.create_product(
            cls.seller,
            "Onion Seeds",
            "INV-002",
            "500.00",
            3
        )

        cls.empty_product = cls.create_product(
            cls.seller,
            "Carrot Seeds",
            "INV-003",
            "250.00",
            0
        )

        cls.other_product = cls.create_product(
            cls.other_seller,
            "Private Seller Product",
            "INV-OTHER",
            "100.00",
            9
        )


        cls.create_movement(
            cls.product,
            StockMovement.MovementType.OPENING,
            10,
            0,
            10,
            "Opening stock"
        )

        cls.create_movement(
            cls.product,
            StockMovement.MovementType.ADD,
            10,
            10,
            20,
            "New stock received"
        )

        cls.create_movement(
            cls.low_product,
            StockMovement.MovementType.OPENING,
            8,
            0,
            8,
            "Opening stock"
        )

        cls.create_movement(
            cls.low_product,
            StockMovement.MovementType.REMOVE,
            5,
            8,
            3,
            "Stock removed"
        )

        cls.create_movement(
            cls.empty_product,
            StockMovement.MovementType.OPENING,
            5,
            0,
            5,
            "Opening stock"
        )

        cls.create_movement(
            cls.empty_product,
            StockMovement.MovementType.REMOVE,
            5,
            5,
            0,
            "Stock removed"
        )

        cls.create_movement(
            cls.other_product,
            StockMovement.MovementType.OPENING,
            9,
            0,
            9,
            "Private stock record"
        )


    def setUp(self):

        self.client.force_login(self.seller)

        self.inventory_url = reverse(
            "sellers:inventory"
        )

        self.history_url = reverse(
            "sellers:stock_history"
        )

        self.inventory_export_url = reverse(
            "sellers:export_inventory_csv"
        )

        self.history_export_url = reverse(
            "sellers:export_stock_history_csv"
        )

        self.adjust_url = reverse(
            "sellers:adjust_stock",
            args=[self.product.pk]
        )


    def read_csv(self, response):

        return list(

            csv.DictReader(

                StringIO(

                    response.content.decode("utf-8-sig")

                )

            )

        )


    # 1. Inventory statistics are correct.

    def test_inventory_statistics(self):

        response = self.client.get(self.inventory_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["total_products"], 3
        )

        self.assertEqual(
            response.context["total_packages"], 23
        )

        self.assertEqual(
            response.context["total_stock_value"],
            Decimal("3500.00")
        )

        self.assertEqual(
            response.context["stock_attention_count"], 2
        )


    # 2. Inventory is private to the seller.

    def test_inventory_privacy(self):

        response = self.client.get(self.inventory_url)

        product_ids = [
            product.pk
            for product in response.context["page_obj"]
        ]

        self.assertNotIn(
            self.other_product.pk,
            product_ids
        )


    # 3. Filter products requiring attention.

    def test_attention_filter(self):

        response = self.client.get(
            self.inventory_url,
            {"stock": "attention"}
        )

        self.assertEqual(
            response.context["filtered_count"], 2
        )


    # 4. Filter sufficient stock.

    def test_sufficient_stock_filter(self):

        response = self.client.get(
            self.inventory_url,
            {"stock": "available"}
        )

        self.assertEqual(
            response.context["filtered_count"], 1
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.product.pk
        )


    # 5. Sort inventory by stock value.

    def test_stock_value_sorting(self):

        response = self.client.get(
            self.inventory_url,
            {"sort": "value_high"}
        )

        self.assertEqual(
            response.context["page_obj"][0].pk,
            self.product.pk
        )


    # 6. Adding stock updates the balance and records a movement.

    def test_add_stock(self):

        return_url = self.inventory_url + "?stock=available"

        response = self.client.post(

            self.adjust_url,

            {

                "movement_type": "add",

                "quantity": 4,

                "reason": "New shipment received",

                "return_to": return_url

            }

        )

        self.assertRedirects(

            response,

            return_url,

            fetch_redirect_response=False

        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.stock_quantity, 24
        )

        self.assertTrue(

            StockMovement.objects.filter(

                product=self.product,

                movement_type="add",

                quantity=4,

                stock_before=20,

                stock_after=24

            ).exists()

        )


    # 7. Stock cannot be reduced below zero.

    def test_excess_stock_removal(self):

        response = self.client.post(

            self.adjust_url,

            {

                "movement_type": "remove",

                "quantity": 100,

                "reason": "Excess removal test"

            }

        )

        self.assertEqual(response.status_code, 200)

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.stock_quantity, 20
        )


    # 8. Sellers cannot adjust another seller's stock.

    def test_other_seller_stock_adjustment(self):

        url = reverse(

            "sellers:adjust_stock",

            args=[self.other_product.pk]

        )

        response = self.client.post(

            url,

            {

                "movement_type": "add",

                "quantity": 5,

                "reason": "Unauthorized adjustment"

            }

        )

        self.assertEqual(response.status_code, 404)

        self.other_product.refresh_from_db()

        self.assertEqual(
            self.other_product.stock_quantity, 9
        )


    # 9. Stock history statistics are correct.

    def test_history_statistics(self):

        response = self.client.get(self.history_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["total_movements"], 6
        )

        self.assertEqual(
            response.context["opening_packages"], 23
        )

        self.assertEqual(
            response.context["added_packages"], 10
        )

        self.assertEqual(
            response.context["removed_packages"], 10
        )


    # 10. Filter stock movement type.

    def test_movement_type_filter(self):

        response = self.client.get(

            self.history_url,

            {"movement_type": "remove"}

        )

        self.assertEqual(
            response.context["total_movements"], 2
        )


    # 11. Individual product history.

    def test_product_history(self):

        url = reverse(

            "sellers:product_stock_history",

            args=[self.product.pk]

        )

        response = self.client.get(url)

        self.assertEqual(
            response.context["total_movements"], 2
        )


    # 12. Invalid date range is rejected.

    def test_invalid_history_dates(self):

        response = self.client.get(

            self.history_url,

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
            response.context["total_movements"], 0
        )


    # 13. Another seller's history cannot be opened.

    def test_private_product_history(self):

        url = reverse(

            "sellers:product_stock_history",

            args=[self.other_product.pk]

        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)


    # 14. Inventory CSV contains only the seller's products.

    def test_inventory_csv_export(self):

        response = self.client.get(
            self.inventory_export_url
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "text/csv",
            response["Content-Type"]
        )

        self.assertIn(
            "attachment",
            response["Content-Disposition"]
        )

        rows = self.read_csv(response)

        self.assertEqual(len(rows), 3)

        skus = [row["SKU"] for row in rows]

        self.assertNotIn("INV-OTHER", skus)


    # 15. Inventory CSV respects stock filters.

    def test_filtered_inventory_export(self):

        response = self.client.get(

            self.inventory_export_url,

            {"stock": "low"}

        )

        rows = self.read_csv(response)

        self.assertEqual(len(rows), 1)

        self.assertEqual(
            rows[0]["SKU"], "INV-002"
        )


    # 16. Spreadsheet formula injection is prevented.

    def test_csv_formula_protection(self):

        ProductListing.objects.filter(

            pk=self.product.pk

        ).update(

            product_name="=1+1"

        )

        response = self.client.get(
            self.inventory_export_url
        )

        rows = self.read_csv(response)

        row = next(

            item for item in rows

            if item["SKU"] == self.product.sku

        )

        self.assertEqual(

            row["Product Name"],

            "'=1+1"

        )


    # 17. Stock history export respects filters.

    def test_stock_history_export(self):

        response = self.client.get(

            self.history_export_url,

            {"movement_type": "remove"}

        )

        rows = self.read_csv(response)

        self.assertEqual(len(rows), 2)

        for row in rows:

            self.assertEqual(

                row["Movement Type"],

                "Stock Removed"

            )


    # 18. Export one product's history.

    def test_product_history_export(self):

        url = reverse(

            "sellers:export_product_stock_history_csv",

            args=[self.product.pk]

        )

        response = self.client.get(url)

        rows = self.read_csv(response)

        self.assertEqual(len(rows), 2)

        for row in rows:

            self.assertEqual(

                row["SKU"],

                self.product.sku

            )


    # 19. Another seller's history export is denied.

    def test_unauthorized_history_export(self):

        url = reverse(

            "sellers:export_product_stock_history_csv",

            args=[self.other_product.pk]

        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)


    # 20. Buyers cannot access seller inventory and reports.

    def test_buyer_access_denied(self):

        self.client.force_login(self.buyer)

        for url in [

            self.inventory_url,

            self.history_url,

            self.inventory_export_url,

            self.history_export_url

        ]:

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(

                    response.status_code,

                    403

                )
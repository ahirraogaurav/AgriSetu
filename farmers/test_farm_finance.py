import csv
import io

from datetime import timedelta

from decimal import Decimal

from django.db import IntegrityError, transaction

from django.test import (
    TestCase,
    Client,
    override_settings
)

from django.urls import reverse

from django.utils import timezone

from accounts.models import CustomUser

from farmers.models import (
    CropSeason,
    FarmFinanceRecord
)


@override_settings(

    EMAIL_VERIFICATION_REQUIRED=True,

    PASSWORD_HASHERS=[
        "django.contrib.auth.hashers.MD5PasswordHasher"
    ]

)
class FarmFinanceTests(TestCase):

    @classmethod
    def create_verified_user(cls, username, role):

        user = CustomUser.objects.create_user(

            username=username,

            email=f"{username}@example.test",

            password="TestPassword123!",

            role=role

        )

        CustomUser.objects.filter(

            pk=user.pk

        ).update(

            verified_email=user.email,

            email_verified_at=timezone.now()

        )

        user.refresh_from_db()

        return user


    @classmethod
    def setUpTestData(cls):

        cls.farmer = cls.create_verified_user(

            "finance_farmer",

            CustomUser.Role.FARMER

        )

        cls.other_farmer = cls.create_verified_user(

            "other_finance_farmer",

            CustomUser.Role.FARMER

        )

        cls.buyer = cls.create_verified_user(

            "finance_buyer",

            CustomUser.Role.BUYER

        )

        today = timezone.localdate()

        cls.season = CropSeason.objects.create(

            farmer=cls.farmer,

            crop_name="Wheat",

            season_type="rabi",

            area_acres=Decimal("2.50"),

            sowing_date=today,

            status="growing"

        )

        cls.other_season = CropSeason.objects.create(

            farmer=cls.other_farmer,

            crop_name="Private Onion",

            season_type="rabi",

            area_acres=Decimal("3.00"),

            sowing_date=today,

            status="growing"

        )

        cls.income = FarmFinanceRecord.objects.create(

            farmer=cls.farmer,

            crop_season=cls.season,

            title="Wheat sale",

            transaction_type="income",

            category="crop_sale",

            amount=Decimal("10000.00"),

            transaction_date=today

        )

        cls.expense = FarmFinanceRecord.objects.create(

            farmer=cls.farmer,

            crop_season=cls.season,

            title="Seed purchase",

            transaction_type="expense",

            category="seeds",

            amount=Decimal("2500.00"),

            transaction_date=today

        )

        cls.other_record = FarmFinanceRecord.objects.create(

            farmer=cls.other_farmer,

            crop_season=cls.other_season,

            title="Private finance record",

            transaction_type="expense",

            category="fertilizer",

            amount=Decimal("5000.00"),

            transaction_date=today

        )


    def setUp(self):

        self.client.force_login(self.farmer)

        self.home_url = reverse(
            "farmers:finance_home"
        )

        self.create_url = reverse(
            "farmers:finance_create"
        )

        self.export_url = reverse(
            "farmers:finance_export_csv"
        )

        self.today = timezone.localdate()

        self.valid_data = {

            "title": "Fertilizer purchase",

            "transaction_type": "expense",

            "category": "fertilizer",

            "amount": "1200.00",

            "transaction_date": (
                self.today.isoformat()
            ),

            "crop_season": self.season.pk,

            "notes": "Test financial transaction."

        }


    def test_anonymous_user_requires_login(self):

        self.client.logout()

        response = self.client.get(self.home_url)

        self.assertEqual(response.status_code, 302)


    def test_buyer_cannot_access_finance(self):

        self.client.force_login(self.buyer)

        response = self.client.get(self.home_url)

        self.assertEqual(response.status_code, 403)


    def test_financial_records_are_private(self):

        response = self.client.get(self.home_url)

        self.assertContains(response, "Wheat sale")

        self.assertNotContains(

            response,

            "Private finance record"

        )


    def test_financial_summary_calculations(self):

        response = self.client.get(self.home_url)

        stats = response.context["statistics"]

        self.assertEqual(

            stats["total_income"],

            Decimal("10000.00")

        )

        self.assertEqual(

            stats["total_expenses"],

            Decimal("2500.00")

        )

        self.assertEqual(

            stats["net_income"],

            Decimal("7500.00")

        )


    def test_expense_breakdown(self):

        response = self.client.get(self.home_url)

        breakdown = response.context["expense_breakdown"]

        self.assertEqual(len(breakdown), 1)

        self.assertEqual(

            breakdown[0]["category"],

            "Seeds"

        )

        self.assertEqual(

            breakdown[0]["amount"],

            Decimal("2500.00")

        )


    def test_create_valid_transaction(self):

        response = self.client.post(

            self.create_url,

            self.valid_data

        )

        self.assertRedirects(

            response,

            self.home_url

        )

        self.assertTrue(

            FarmFinanceRecord.objects.filter(

                farmer=self.farmer,

                title="Fertilizer purchase"

            ).exists()

        )


    def test_cannot_create_record_for_another_farmer(self):

        self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "farmer": self.other_farmer.pk

            }

        )

        record = FarmFinanceRecord.objects.get(

            title="Fertilizer purchase"

        )

        self.assertEqual(

            record.farmer,

            self.farmer

        )


    def test_cannot_link_another_farmers_crop(self):

        response = self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "crop_season": self.other_season.pk

            }

        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(

            "crop_season",

            response.context["form"].errors

        )


    def test_zero_and_negative_amounts_rejected(self):

        for amount in ["0", "-100"]:

            with self.subTest(amount=amount):

                response = self.client.post(

                    self.create_url,

                    {

                        **self.valid_data,

                        "amount": amount

                    }

                )

                self.assertIn(

                    "amount",

                    response.context["form"].errors

                )


    def test_invalid_income_category_rejected(self):

        response = self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "transaction_type": "income",

                "category": "fertilizer"

            }

        )

        self.assertIn(

            "category",

            response.context["form"].errors

        )


    def test_future_transaction_date_rejected(self):

        response = self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "transaction_date": (

                    self.today + timedelta(days=1)

                ).isoformat()

            }

        )

        self.assertIn(

            "transaction_date",

            response.context["form"].errors

        )


    def test_month_filter_excludes_previous_month(self):

        previous_month = (

            self.today.replace(day=1)

            - timedelta(days=1)

        )

        FarmFinanceRecord.objects.create(

            farmer=self.farmer,

            title="Old crop sale",

            transaction_type="income",

            category="crop_sale",

            amount=Decimal("500.00"),

            transaction_date=previous_month

        )

        monthly = self.client.get(

            self.home_url,

            {"period": "month"}

        )

        all_time = self.client.get(

            self.home_url,

            {"period": "all"}

        )

        self.assertEqual(

            monthly.context["statistics"]["total_income"],

            Decimal("10000.00")

        )

        self.assertEqual(

            all_time.context["statistics"]["total_income"],

            Decimal("10500.00")

        )


    def test_transaction_filter_preserves_summary_totals(self):

        response = self.client.get(

            self.home_url,

            {

                "period": "month",

                "transaction_type": "expense"

            }

        )

        self.assertEqual(

            response.context["filtered_count"],

            1

        )

        self.assertEqual(

            response.context["statistics"]["net_income"],

            Decimal("7500.00")

        )


    def test_invalid_custom_date_range(self):

        response = self.client.get(

            self.home_url,

            {

                "period": "custom",

                "date_from": self.today.isoformat(),

                "date_to": (

                    self.today - timedelta(days=1)

                ).isoformat()

            }

        )

        self.assertTrue(

            response.context["filter_form"].errors

        )


    def test_invalid_crop_filter_rejected(self):

        response = self.client.get(

            self.home_url,

            {

                "period": "all",

                "crop_season": self.other_season.pk

            }

        )

        self.assertIn(

            "crop_season",

            response.context["filter_form"].errors

        )


    def test_edit_financial_record(self):

        response = self.client.post(

            reverse(

                "farmers:finance_edit",

                args=[self.expense.pk]

            ),

            {

                **self.valid_data,

                "amount": "3000.00"

            }

        )

        self.assertRedirects(

            response,

            self.home_url

        )

        self.expense.refresh_from_db()

        self.assertEqual(

            self.expense.amount,

            Decimal("3000.00")

        )


    def test_cannot_modify_another_farmers_record(self):

        for route in [

            "farmers:finance_edit",

            "farmers:finance_delete"

        ]:

            with self.subTest(route=route):

                url = reverse(

                    route,

                    args=[self.other_record.pk]

                )

                self.assertEqual(

                    self.client.get(url).status_code,

                    404

                )

                self.assertEqual(

                    self.client.post(

                        url,

                        self.valid_data

                    ).status_code,

                    404

                )


    def test_delete_requires_confirmed_post(self):

        url = reverse(

            "farmers:finance_delete",

            args=[self.expense.pk]

        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertTrue(

            FarmFinanceRecord.objects.filter(

                pk=self.expense.pk

            ).exists()

        )

        self.client.post(url)

        self.assertFalse(

            FarmFinanceRecord.objects.filter(

                pk=self.expense.pk

            ).exists()

        )


    def test_delete_crop_preserves_financial_history(self):

        self.season.delete()

        self.expense.refresh_from_db()

        self.assertIsNone(

            self.expense.crop_season_id

        )

        self.assertEqual(

            self.expense.amount,

            Decimal("2500.00")

        )


    def test_database_prevents_invalid_amount(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                FarmFinanceRecord.objects.filter(

                    pk=self.expense.pk

                ).update(

                    amount=Decimal("-100.00")

                )


    def test_database_prevents_invalid_category(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                FarmFinanceRecord.objects.filter(

                    pk=self.expense.pk

                ).update(

                    transaction_type="income"

                )


    def test_csv_contains_only_own_records(self):

        response = self.client.get(

            self.export_url,

            {"period": "all"}

        )

        self.assertEqual(response.status_code, 200)

        content = response.content.decode("utf-8-sig")

        rows = list(csv.reader(io.StringIO(content)))

        self.assertEqual(len(rows), 3)

        self.assertIn("Wheat sale", content)

        self.assertNotIn(

            "Private finance record",

            content

        )


    def test_csv_formula_injection_protection(self):

        FarmFinanceRecord.objects.filter(

            pk=self.income.pk

        ).update(

            title="=SUM(1,2)"

        )

        response = self.client.get(

            self.export_url,

            {"period": "all"}

        )

        rows = list(

            csv.reader(

                io.StringIO(

                    response.content.decode("utf-8-sig")

                )

            )

        )

        titles = [

            row[1]

            for row in rows[1:]

        ]

        self.assertIn(

            "'=SUM(1,2)",

            titles

        )


    def test_csv_respects_transaction_filter(self):

        response = self.client.get(

            self.export_url,

            {

                "period": "all",

                "transaction_type": "expense"

            }

        )

        content = response.content.decode("utf-8-sig")

        self.assertIn("Seed purchase", content)

        self.assertNotIn("Wheat sale", content)


    def test_finance_actions_require_csrf(self):

        client = Client(

            enforce_csrf_checks=True

        )

        client.force_login(self.farmer)

        urls = [

            self.create_url,

            reverse(

                "farmers:finance_edit",

                args=[self.expense.pk]

            ),

            reverse(

                "farmers:finance_delete",

                args=[self.expense.pk]

            )

        ]

        for url in urls:

            with self.subTest(url=url):

                response = client.post(

                    url,

                    self.valid_data

                )

                self.assertEqual(

                    response.status_code,

                    403

                )
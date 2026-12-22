from datetime import timedelta
from decimal import Decimal

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser

from farmers.models import (
    CropSeason,
    FarmFinanceRecord,
    FarmCalendarTask,
    FARM_FINANCE_INCOME_CATEGORIES,
)

from farmers.farm_overview_service import get_farm_overview

from farmers.financial_overview_service import (
    get_financial_overview,
    shift_month,
)


@override_settings(
    EMAIL_VERIFICATION_REQUIRED=True,
    PASSWORD_HASHERS=[
        "django.contrib.auth.hashers.MD5PasswordHasher"
    ]
)
class FarmerOverviewTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.today = timezone.localdate()

        cls.farmer = CustomUser.objects.create_user(

            username="overview_farmer",

            email="overview@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.FARMER,

            verified_email="overview@example.com",

            email_verified_at=timezone.now(),

        )

        cls.other_farmer = CustomUser.objects.create_user(

            username="other_overview_farmer",

            email="other-overview@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.FARMER,

            verified_email="other-overview@example.com",

            email_verified_at=timezone.now(),

        )

        cls.season = CropSeason.objects.create(

            farmer=cls.farmer,

            crop_name="Wheat",

            variety="HD 2967",

            season_type="rabi",

            field_name="Field A",

            area_acres=Decimal("5.00"),

            sowing_date=cls.today,

            expected_harvest_date=(
                cls.today + timedelta(days=20)
            ),

            status=CropSeason.Status.GROWING,

        )


    def create_record(

        self,

        amount,

        transaction_type="income",

        **kwargs

    ):

        category = (

            next(iter(FARM_FINANCE_INCOME_CATEGORIES))

            if transaction_type == "income"

            else FarmFinanceRecord.Category.IRRIGATION

        )

        values = {

            "farmer": self.farmer,

            "crop_season": self.season,

            "title": "Test transaction",

            "transaction_type": transaction_type,

            "category": category,

            "amount": Decimal(str(amount)),

            "transaction_date": self.today,

        }

        values.update(kwargs)

        return FarmFinanceRecord.objects.create(**values)


    def test_empty_financial_overview(self):

        result = get_financial_overview(self.farmer)

        self.assertEqual(

            result["totals"]["income"], Decimal("0.00")

        )

        self.assertEqual(

            result["totals"]["expenses"], Decimal("0.00")

        )

        self.assertEqual(len(result["monthly_chart"]), 6)


    def test_income_expense_calculation(self):

        self.create_record(10000)

        self.create_record(4000, "expense")

        result = get_financial_overview(self.farmer)

        self.assertEqual(

            result["totals"]["income"], Decimal("10000")

        )

        self.assertEqual(

            result["totals"]["expenses"], Decimal("4000")

        )

        self.assertEqual(

            result["totals"]["net_income"], Decimal("6000")

        )


    def test_current_month_summary(self):

        previous_month = shift_month(

            self.today.replace(day=1),

            -1

        )

        self.create_record(5000)

        self.create_record(

            3000,

            transaction_date=previous_month

        )

        result = get_financial_overview(self.farmer)

        self.assertEqual(

            result["totals"]["income"], Decimal("8000")

        )

        self.assertEqual(

            result["current_month"]["income"], Decimal("5000")

        )


    def test_other_farmer_finance_excluded(self):

        self.create_record(1000)

        self.create_record(

            9000,

            farmer=self.other_farmer,

            crop_season=None

        )

        result = get_financial_overview(self.farmer)

        self.assertEqual(

            result["totals"]["income"], Decimal("1000")

        )


    def test_expense_breakdown(self):

        self.create_record(600, "expense")

        self.create_record(

            400,

            "expense",

            category=FarmFinanceRecord.Category.EQUIPMENT

        )

        result = get_financial_overview(self.farmer)

        self.assertEqual(

            len(result["expense_breakdown"]),

            2

        )

        self.assertEqual(

            result["expense_breakdown"][0]["percentage"],

            60

        )


    def test_crop_financial_performance(self):

        self.create_record(12000)

        self.create_record(5000, "expense")

        result = get_financial_overview(self.farmer)

        self.assertEqual(

            result["crop_performance"][0]["net_income"],

            Decimal("7000")

        )


    def test_monthly_chart_contains_six_months(self):

        self.create_record(2000)

        result = get_financial_overview(self.farmer)

        chart = result["monthly_chart"]

        self.assertEqual(len(chart), 6)

        self.assertEqual(

            chart[-1]["income"], Decimal("2000")

        )

        self.assertEqual(chart[-1]["income_percent"], 100)


    def test_farm_activity_overview(self):

        FarmCalendarTask.objects.create(

            farmer=self.farmer,

            crop_season=self.season,

            title="Inspect crop",

            activity_type=(
                FarmCalendarTask.ActivityType.CROP_INSPECTION
            ),

            scheduled_date=self.today,

        )

        overview = get_farm_overview(self.farmer)

        statistics = {

            item["title"]: item["value"]

            for item in overview["statistics"]

        }

        self.assertEqual(

            statistics["Active Crop Seasons"], 1

        )

        self.assertEqual(

            statistics["Today's Activities"], 1

        )


    def test_upcoming_harvest(self):

        overview = get_farm_overview(self.farmer)

        self.assertIn(

            self.season,

            overview["upcoming_harvests"]

        )


    def test_farmer_dashboard_loads(self):

        self.client.force_login(self.farmer)

        response = self.client.get(

            reverse("farmers:dashboard")

        )

        self.assertEqual(response.status_code, 200)
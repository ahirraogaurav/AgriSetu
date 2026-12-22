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

from farmers.models import CropSeason


@override_settings(

    EMAIL_VERIFICATION_REQUIRED=True,

    PASSWORD_HASHERS=[
        "django.contrib.auth.hashers.MD5PasswordHasher"
    ]

)
class CropSeasonTests(TestCase):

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

            "season_farmer",

            CustomUser.Role.FARMER

        )

        cls.other_farmer = cls.create_verified_user(

            "other_season_farmer",

            CustomUser.Role.FARMER

        )

        cls.buyer = cls.create_verified_user(

            "season_buyer",

            CustomUser.Role.BUYER

        )

        today = timezone.localdate()

        cls.season = CropSeason.objects.create(

            farmer=cls.farmer,

            crop_name="Wheat",

            season_type=CropSeason.SeasonType.RABI,

            area_acres=Decimal("2.50"),

            sowing_date=today - timedelta(days=30),

            expected_harvest_date=(
                today + timedelta(days=60)
            ),

            status=CropSeason.Status.GROWING

        )

        cls.other_season = CropSeason.objects.create(

            farmer=cls.other_farmer,

            crop_name="Private Onion",

            season_type=CropSeason.SeasonType.RABI,

            area_acres=Decimal("5.00"),

            sowing_date=today,

            status=CropSeason.Status.GROWING

        )


    def setUp(self):

        self.client.force_login(self.farmer)

        self.today = timezone.localdate()

        self.home_url = reverse(

            "farmers:season_home"

        )

        self.create_url = reverse(

            "farmers:season_create"

        )

        self.valid_data = {

            "crop_name": "Maize",

            "variety": "Test Variety",

            "season_type": "kharif",

            "field_name": "Field 2",

            "area_acres": "1.50",

            "sowing_date": self.today.isoformat(),

            "expected_harvest_date": (

                self.today + timedelta(days=90)

            ).isoformat(),

            "actual_harvest_date": "",

            "status": "growing",

            "notes": "Test crop season."

        }


    def test_anonymous_user_requires_login(self):

        self.client.logout()

        response = self.client.get(self.home_url)

        self.assertEqual(
            response.status_code,
            302
        )


    def test_buyer_cannot_access_crop_seasons(self):

        self.client.force_login(self.buyer)

        response = self.client.get(self.home_url)

        self.assertEqual(
            response.status_code,
            403
        )


    def test_farmer_sees_only_own_seasons(self):

        response = self.client.get(self.home_url)

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertContains(response, "Wheat")

        self.assertNotContains(
            response,
            "Private Onion"
        )


    def test_statistics_include_only_own_crops(self):

        response = self.client.get(self.home_url)

        stats = response.context["statistics"]

        self.assertEqual(
            stats["growing_seasons"],
            1
        )

        self.assertEqual(

            stats["growing_area"],

            Decimal("2.50")

        )


    def test_create_crop_season(self):

        response = self.client.post(

            self.create_url,

            self.valid_data

        )

        season = CropSeason.objects.get(

            farmer=self.farmer,

            crop_name="Maize"

        )

        self.assertRedirects(

            response,

            reverse(
                "farmers:season_detail",
                args=[season.pk]
            )

        )


    def test_cannot_assign_season_to_another_user(self):

        self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "farmer": self.other_farmer.pk

            }

        )

        season = CropSeason.objects.get(

            crop_name="Maize"

        )

        self.assertEqual(

            season.farmer,

            self.farmer

        )


    def test_zero_area_rejected(self):

        response = self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "area_acres": "0"

            }

        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(

            "area_acres",

            response.context["form"].errors

        )


    def test_expected_harvest_before_sowing_rejected(self):

        response = self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "expected_harvest_date": (

                    self.today - timedelta(days=1)

                ).isoformat()

            }

        )

        self.assertIn(

            "expected_harvest_date",

            response.context["form"].errors

        )


    def test_future_sowing_rejected_for_growing_crop(self):

        response = self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "sowing_date": (

                    self.today + timedelta(days=5)

                ).isoformat(),

                "status": "growing"

            }

        )

        self.assertIn(

            "sowing_date",

            response.context["form"].errors

        )


    def test_future_sowing_allowed_for_planned_crop(self):

        response = self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "sowing_date": (

                    self.today + timedelta(days=5)

                ).isoformat(),

                "status": "planned"

            }

        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(

            CropSeason.objects.filter(

                farmer=self.farmer,

                crop_name="Maize",

                status="planned"

            ).exists()

        )


    def test_harvest_date_required_for_harvested_crop(self):

        response = self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "status": "harvested"

            }

        )

        self.assertIn(

            "actual_harvest_date",

            response.context["form"].errors

        )


    def test_actual_harvest_cannot_be_in_future(self):

        response = self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "status": "harvested",

                "actual_harvest_date": (

                    self.today + timedelta(days=1)

                ).isoformat()

            }

        )

        self.assertIn(

            "actual_harvest_date",

            response.context["form"].errors

        )


    def test_actual_harvest_rejected_for_growing_status(self):

        response = self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "actual_harvest_date": (
                    self.today.isoformat()
                )

            }

        )

        self.assertIn(

            "actual_harvest_date",

            response.context["form"].errors

        )


    def test_update_crop_to_harvested(self):

        url = reverse(

            "farmers:season_edit",

            args=[self.season.pk]

        )

        response = self.client.post(

            url,

            {

                **self.valid_data,

                "crop_name": "Wheat",

                "sowing_date": (

                    self.season.sowing_date.isoformat()

                ),

                "status": "harvested",

                "actual_harvest_date": (

                    self.today.isoformat()

                )

            }

        )

        self.assertEqual(response.status_code, 302)

        self.season.refresh_from_db()

        self.assertEqual(

            self.season.status,

            CropSeason.Status.HARVESTED

        )

        self.assertEqual(

            self.season.actual_harvest_date,

            self.today

        )


    def test_harvest_countdown(self):

        response = self.client.get(

            reverse(

                "farmers:season_detail",

                args=[self.season.pk]

            )

        )

        season = response.context["season"]

        self.assertEqual(

            season.days_since_sowing,

            30

        )

        self.assertEqual(

            season.days_until_harvest,

            60

        )


    def test_cannot_access_another_farmers_crop(self):

        routes = [

            "farmers:season_detail",

            "farmers:season_edit",

            "farmers:season_delete"

        ]

        for route in routes:

            with self.subTest(route=route):

                response = self.client.get(

                    reverse(
                        route,
                        args=[self.other_season.pk]
                    )

                )

                self.assertEqual(

                    response.status_code,

                    404

                )


    def test_cannot_modify_another_farmers_crop(self):

        for route in [

            "farmers:season_edit",

            "farmers:season_delete"

        ]:

            with self.subTest(route=route):

                response = self.client.post(

                    reverse(
                        route,
                        args=[self.other_season.pk]
                    ),

                    self.valid_data

                )

                self.assertEqual(

                    response.status_code,

                    404

                )

        self.other_season.refresh_from_db()

        self.assertEqual(

            self.other_season.crop_name,

            "Private Onion"

        )


    def test_delete_requires_confirmed_post(self):

        url = reverse(

            "farmers:season_delete",

            args=[self.season.pk]

        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertTrue(

            CropSeason.objects.filter(
                pk=self.season.pk
            ).exists()

        )

        response = self.client.post(url)

        self.assertRedirects(

            response,

            self.home_url

        )

        self.assertFalse(

            CropSeason.objects.filter(
                pk=self.season.pk
            ).exists()

        )


    def test_search_crop_seasons(self):

        response = self.client.get(

            self.home_url,

            {"q": "Wheat"}

        )

        self.assertEqual(

            response.context["filtered_count"],

            1

        )


    def test_status_filter(self):

        response = self.client.get(

            self.home_url,

            {"status": "harvested"}

        )

        self.assertEqual(

            response.context["filtered_count"],

            0

        )


    def test_database_prevents_negative_area(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                CropSeason.objects.filter(

                    pk=self.season.pk

                ).update(

                    area_acres=Decimal("-1.00")

                )


    def test_database_requires_harvest_date(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                CropSeason.objects.filter(

                    pk=self.season.pk

                ).update(

                    status=CropSeason.Status.HARVESTED

                )


    def test_crop_season_actions_require_csrf(self):

        client = Client(

            enforce_csrf_checks=True

        )

        client.force_login(self.farmer)

        urls = [

            self.create_url,

            reverse(

                "farmers:season_edit",

                args=[self.season.pk]

            ),

            reverse(

                "farmers:season_delete",

                args=[self.season.pk]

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
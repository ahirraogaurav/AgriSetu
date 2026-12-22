from datetime import timedelta

from django.test import (
    TestCase,
    Client,
    override_settings
)

from django.urls import reverse

from django.utils import timezone

from accounts.models import CustomUser

from farmers.models import FarmDiaryEntry


@override_settings(

    EMAIL_VERIFICATION_REQUIRED=True,

    PASSWORD_HASHERS=[
        "django.contrib.auth.hashers.MD5PasswordHasher"
    ]

)
class FarmDiaryTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.farmer = CustomUser.objects.create_user(

            username="diary_farmer",

            email="diaryfarmer@example.test",

            password="TestPassword123!",

            role=CustomUser.Role.FARMER

        )

        cls.other_farmer = CustomUser.objects.create_user(

            username="other_diary_farmer",

            email="otherfarmer@example.test",

            password="TestPassword123!",

            role=CustomUser.Role.FARMER

        )

        cls.buyer = CustomUser.objects.create_user(

            username="diary_buyer",

            email="diarybuyer@example.test",

            password="TestPassword123!",

            role=CustomUser.Role.BUYER

        )

        for user in [
            cls.farmer,
            cls.other_farmer,
            cls.buyer
        ]:

            CustomUser.objects.filter(
                pk=user.pk
            ).update(

                verified_email=user.email,

                email_verified_at=timezone.now()

            )

            user.refresh_from_db()

        cls.entry = FarmDiaryEntry.objects.create(

            farmer=cls.farmer,

            title="Wheat irrigation",

            activity_type=(
                FarmDiaryEntry.ActivityType.IRRIGATION
            ),

            activity_date=timezone.localdate(),

            crop_name="Wheat",

            field_name="Field 1",

            notes="Completed irrigation activity."

        )

        cls.other_entry = FarmDiaryEntry.objects.create(

            farmer=cls.other_farmer,

            title="Private onion record",

            activity_type=(
                FarmDiaryEntry.ActivityType.SOWING
            ),

            activity_date=timezone.localdate(),

            crop_name="Onion"

        )


    def setUp(self):

        self.client.force_login(self.farmer)

        self.home_url = reverse(
            "farmers:diary_home"
        )

        self.create_url = reverse(
            "farmers:diary_create"
        )

        self.valid_data = {

            "title": "New farm observation",

            "activity_type": "observation",

            "activity_date": (
                timezone.localdate().isoformat()
            ),

            "crop_name": "Wheat",

            "field_name": "Field 2",

            "notes": "Observed crop growth."

        }


    def test_anonymous_user_requires_login(self):

        self.client.logout()

        response = self.client.get(self.home_url)

        self.assertEqual(response.status_code, 302)


    def test_buyer_cannot_access_diary(self):

        self.client.force_login(self.buyer)

        response = self.client.get(self.home_url)

        self.assertEqual(response.status_code, 403)


    def test_unverified_farmer_blocked(self):

        CustomUser.objects.filter(
            pk=self.farmer.pk
        ).update(

            verified_email="",

            email_verified_at=None

        )

        response = self.client.get(self.home_url)

        self.assertRedirects(
            response,
            reverse("accounts:verify_email"),
            fetch_redirect_response=False
        )


    def test_farmer_sees_only_own_entries(self):

        response = self.client.get(self.home_url)

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Wheat irrigation"
        )

        self.assertNotContains(
            response,
            "Private onion record"
        )


    def test_statistics_include_only_own_entries(self):

        response = self.client.get(self.home_url)

        statistics = response.context["statistics"]

        self.assertEqual(
            statistics["total_entries"],
            1
        )

        self.assertEqual(
            statistics["irrigation_entries"],
            1
        )


    def test_create_diary_entry(self):

        response = self.client.post(

            self.create_url,

            self.valid_data

        )

        self.assertRedirects(
            response,
            self.home_url
        )

        self.assertTrue(

            FarmDiaryEntry.objects.filter(

                farmer=self.farmer,

                title="New farm observation"

            ).exists()

        )


    def test_cannot_assign_entry_to_another_farmer(self):

        response = self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "farmer": self.other_farmer.pk

            }

        )

        self.assertRedirects(
            response,
            self.home_url
        )

        entry = FarmDiaryEntry.objects.get(

            title="New farm observation"

        )

        self.assertEqual(
            entry.farmer,
            self.farmer
        )


    def test_future_activity_date_rejected(self):

        tomorrow = timezone.localdate() + timedelta(
            days=1
        )

        response = self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "activity_date": tomorrow.isoformat()

            }

        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(

            "activity_date",

            response.context["form"].errors

        )


    def test_invalid_activity_type_rejected(self):

        response = self.client.post(

            self.create_url,

            {

                **self.valid_data,

                "activity_type": "invalid_activity"

            }

        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(

            "activity_type",

            response.context["form"].errors

        )


    def test_edit_own_entry(self):

        url = reverse(

            "farmers:diary_edit",

            args=[self.entry.pk]

        )

        response = self.client.post(

            url,

            {

                **self.valid_data,

                "title": "Updated irrigation record"

            }

        )

        self.assertRedirects(response, self.home_url)

        self.entry.refresh_from_db()

        self.assertEqual(

            self.entry.title,

            "Updated irrigation record"

        )


    def test_cannot_edit_another_farmers_entry(self):

        url = reverse(

            "farmers:diary_edit",

            args=[self.other_entry.pk]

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


    def test_delete_confirmation_does_not_delete(self):

        url = reverse(

            "farmers:diary_delete",

            args=[self.entry.pk]

        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertTrue(

            FarmDiaryEntry.objects.filter(
                pk=self.entry.pk
            ).exists()

        )


    def test_delete_own_entry(self):

        url = reverse(

            "farmers:diary_delete",

            args=[self.entry.pk]

        )

        response = self.client.post(url)

        self.assertRedirects(response, self.home_url)

        self.assertFalse(

            FarmDiaryEntry.objects.filter(
                pk=self.entry.pk
            ).exists()

        )


    def test_cannot_delete_another_farmers_entry(self):

        url = reverse(

            "farmers:diary_delete",

            args=[self.other_entry.pk]

        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, 404)

        self.assertTrue(

            FarmDiaryEntry.objects.filter(
                pk=self.other_entry.pk
            ).exists()

        )


    def test_search_entries(self):

        response = self.client.get(

            self.home_url,

            {"q": "Wheat"}

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.context["filtered_count"],

            1

        )


    def test_activity_filter(self):

        response = self.client.get(

            self.home_url,

            {"activity_type": "sowing"}

        )

        self.assertEqual(

            response.context["filtered_count"],

            0

        )


    def test_invalid_date_range(self):

        today = timezone.localdate()

        yesterday = today - timedelta(days=1)

        response = self.client.get(

            self.home_url,

            {

                "date_from": today.isoformat(),

                "date_to": yesterday.isoformat()

            }

        )

        self.assertTrue(

            response.context[
                "filter_form"
            ].non_field_errors()

        )


    def test_pagination(self):

        FarmDiaryEntry.objects.bulk_create([

            FarmDiaryEntry(

                farmer=self.farmer,

                title=f"Farm record {index}",

                activity_type="observation",

                activity_date=timezone.localdate()

            )

            for index in range(13)

        ])

        response = self.client.get(self.home_url)

        self.assertEqual(

            len(response.context["page_obj"]),

            12

        )

        self.assertEqual(

            response.context[
                "page_obj"
            ].paginator.num_pages,

            2

        )


    def test_diary_actions_require_csrf(self):

        client = Client(
            enforce_csrf_checks=True
        )

        client.force_login(self.farmer)

        urls = [

            self.create_url,

            reverse(
                "farmers:diary_edit",
                args=[self.entry.pk]
            ),

            reverse(
                "farmers:diary_delete",
                args=[self.entry.pk]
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


    def test_private_diary_not_cached(self):

        response = self.client.get(self.home_url)

        self.assertIn(

            "no-store",

            response.headers.get("Cache-Control", "")

        )
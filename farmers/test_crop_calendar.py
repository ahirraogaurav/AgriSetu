from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser, PlatformNotification

from farmers.models import CropSeason, FarmCalendarTask

from farmers.crop_schedule_service import (
    build_crop_schedule,
    create_schedule_preview_token,
    save_crop_schedule,
)

from farmers.calendar_reminder_service import (
    send_due_farm_reminders,
)


@override_settings(
    EMAIL_VERIFICATION_REQUIRED=True,
    PASSWORD_HASHERS=[
        "django.contrib.auth.hashers.MD5PasswordHasher"
    ]
)
class CropCalendarTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.today = timezone.localdate()

        cls.farmer = CustomUser.objects.create_user(
            username="calendar_farmer",
            email="farmer-calendar@example.com",
            password="TestPassword123!",
            role=CustomUser.Role.FARMER,
            verified_email="farmer-calendar@example.com",
            email_verified_at=timezone.now(),
        )

        cls.other_farmer = CustomUser.objects.create_user(
            username="other_calendar_farmer",
            email="other-calendar@example.com",
            password="TestPassword123!",
            role=CustomUser.Role.FARMER,
            verified_email="other-calendar@example.com",
            email_verified_at=timezone.now(),
        )

        cls.season = CropSeason.objects.create(

            farmer=cls.farmer,

            crop_name="Soybean",

            variety="Phule Kalyani",

            season_type="kharif",

            field_name="Field A",

            area_acres=Decimal("5.00"),

            sowing_date=cls.today + timedelta(days=30),

            expected_harvest_date=(
                cls.today + timedelta(days=130)
            ),

            status=CropSeason.Status.PLANNED,

        )


    def setUp(self):

        self.client.force_login(self.farmer)


    def get_preview_token(self):

        return create_schedule_preview_token(

            self.season,

            preparation_days=14,

            reminder_days=1

        )


    def save_schedule(self):

        return save_crop_schedule(

            farmer=self.farmer,

            season_id=self.season.pk,

            preparation_days=14,

            reminder_days=1,

            preview_token=self.get_preview_token()

        )


    def create_due_task(self, **kwargs):

        data = {

            "farmer": self.farmer,

            "crop_season": self.season,

            "title": "Inspect crop nutrient requirements",

            "activity_type": (
                FarmCalendarTask.ActivityType.CROP_INSPECTION
            ),

            "scheduled_date": (
                self.today + timedelta(days=1)
            ),

            "reminder_date": self.today,

        }

        data.update(kwargs)

        return FarmCalendarTask.objects.create(**data)


    # Schedule generation

    def test_schedule_generates_all_events(self):

        schedule = build_crop_schedule(self.season)

        self.assertEqual(len(schedule), 15)

        self.assertEqual(

            sum(item["milestone"] for item in schedule),

            2

        )

        self.assertLess(

            schedule[0]["scheduled_date"],

            self.season.sowing_date

        )

        self.assertEqual(

            schedule[-1]["scheduled_date"],

            self.season.expected_harvest_date

        )


    def test_invalid_harvest_date_rejected(self):

        self.season.expected_harvest_date = (
            self.season.sowing_date
        )

        with self.assertRaises(ValidationError):

            build_crop_schedule(self.season)


    def test_schedule_saves_only_tasks(self):

        created, existing, _ = self.save_schedule()

        self.assertEqual(created, 13)

        self.assertEqual(existing, 0)

        self.assertEqual(

            FarmCalendarTask.objects.filter(
                crop_season=self.season
            ).count(),

            13

        )


    def test_duplicate_schedule_prevented(self):

        self.save_schedule()

        created, existing, _ = self.save_schedule()

        self.assertEqual(created, 0)

        self.assertEqual(existing, 13)


    def test_edited_activity_preserved(self):

        self.save_schedule()

        task = FarmCalendarTask.objects.filter(

            crop_season=self.season,

            generation_key="soil_testing"

        ).get()

        task.title = "Updated soil inspection"

        task.save(update_fields=["title"])

        self.save_schedule()

        task.refresh_from_db()

        self.assertEqual(

            task.title,

            "Updated soil inspection"

        )


    def test_changed_schedule_requires_new_preview(self):

        token = self.get_preview_token()

        self.season.expected_harvest_date += timedelta(days=5)

        self.season.save()

        with self.assertRaises(ValidationError):

            save_crop_schedule(

                farmer=self.farmer,

                season_id=self.season.pk,

                preparation_days=14,

                reminder_days=1,

                preview_token=token

            )


    # Access controls and page tests

    def test_other_farmer_cannot_generate_schedule(self):

        self.client.force_login(self.other_farmer)

        response = self.client.post(

            reverse("farmers:crop_schedule_generate"),

            {

                "crop_season": self.season.pk,

                "preparation_days": 14,

                "reminder_days": 1,

            }

        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(

            "crop_season",

            response.context["form"].errors

        )


    def test_preview_does_not_save_tasks(self):

        response = self.client.post(

            reverse("farmers:crop_schedule_generate"),

            {

                "crop_season": self.season.pk,

                "preparation_days": 14,

                "reminder_days": 1,

            }

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            FarmCalendarTask.objects.count(),

            0

        )

        self.assertTrue(response.context["preview_token"])


    def test_calendar_page_loads(self):

        response = self.client.get(

            reverse("farmers:calendar_home")

        )

        self.assertEqual(response.status_code, 200)


    def test_save_schedule_view(self):

        response = self.client.post(

            reverse("farmers:crop_schedule_generate"),

            {

                "action": "save",

                "crop_season": self.season.pk,

                "preparation_days": 14,

                "reminder_days": 1,

                "preview_token": self.get_preview_token(),

            }

        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(

            FarmCalendarTask.objects.filter(

                crop_season=self.season

            ).count(),

            13

        )


    def test_schedule_requires_csrf(self):

        client = Client(enforce_csrf_checks=True)

        client.force_login(self.farmer)

        response = client.post(

            reverse("farmers:crop_schedule_generate"),

            {

                "crop_season": self.season.pk,

                "preparation_days": 14,

                "reminder_days": 1,

            }

        )

        self.assertEqual(response.status_code, 403)


    # Reminder tests

    def test_due_reminder_sent_once(self):

        self.create_due_task()

        self.assertEqual(

            send_due_farm_reminders(self.today),

            1

        )

        self.assertEqual(

            send_due_farm_reminders(self.today),

            0

        )

        self.assertEqual(

            PlatformNotification.objects.filter(

                recipient=self.farmer,

                event_type=(
                    PlatformNotification.EventType.FARM_ACTIVITY
                )

            ).count(),

            1

        )


    def test_completed_and_cancelled_tasks_skipped(self):

        task = self.create_due_task()

        task.status = FarmCalendarTask.Status.COMPLETED

        task.completed_at = timezone.now()

        task.save()

        self.create_due_task(

            status=FarmCalendarTask.Status.CANCELLED

        )

        self.assertEqual(

            send_due_farm_reminders(self.today),

            0

        )


    def test_expired_activity_skipped(self):

        self.create_due_task(

            scheduled_date=self.today - timedelta(days=1),

            reminder_date=self.today - timedelta(days=2)

        )

        self.assertEqual(

            send_due_farm_reminders(self.today),

            0

        )


    def test_closed_crop_season_skipped(self):

        self.create_due_task()

        self.season.status = CropSeason.Status.CANCELLED

        self.season.save()

        self.assertEqual(

            send_due_farm_reminders(self.today),

            0

        )


    def test_delete_crop_cancels_pending_activity(self):

        task = self.create_due_task()

        response = self.client.post(

            reverse(

                "farmers:season_delete",

                args=[self.season.pk]

            )

        )

        self.assertEqual(response.status_code, 302)

        task.refresh_from_db()

        self.assertEqual(

            task.status,

            FarmCalendarTask.Status.CANCELLED

        )

        self.assertIsNone(task.crop_season_id)
from datetime import timedelta

from django.contrib.auth import get_user_model

from django.db import IntegrityError, transaction

from django.test import Client, TestCase, override_settings

from django.urls import reverse

from django.utils import timezone

from accounts.test_utils import mark_test_users_verified

from .models import UserFeedback

from .services import submit_feedback


User = get_user_model()


@override_settings(
    EMAIL_VERIFICATION_REQUIRED=True,
    FEEDBACK_DAILY_LIMIT=3
)
class FeedbackSystemTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.farmer = User.objects.create_user(
            username="feedback_farmer",
            email="farmer@example.com",
            password="TestFeedback!123",
            role="farmer"
        )

        cls.buyer = User.objects.create_user(
            username="feedback_buyer",
            email="buyer@example.com",
            password="TestFeedback!123",
            role="buyer"
        )

        cls.seller = User.objects.create_user(
            username="feedback_seller",
            email="seller@example.com",
            password="TestFeedback!123",
            role="seller"
        )

        cls.admin = User.objects.create_superuser(
            username="feedback_admin",
            email="admin@example.com",
            password="TestFeedback!123",
            role="admin"
        )

        mark_test_users_verified()

        for user in [
            cls.farmer,
            cls.buyer,
            cls.seller,
            cls.admin
        ]:

            user.refresh_from_db()

    def setUp(self):

        self.url = reverse("feedback:dashboard")

        self.admin_url = reverse("feedback:admin_dashboard")

        self.client.force_login(self.farmer)

    def feedback_data(self, **overrides):

        data = {

            "feedback_type": "feedback",

            "category": "general",

            "rating": 5,

            "subject": "Excellent agricultural platform",

            "message": "AgriSetu is helpful for agricultural activities."

        }

        data.update(overrides)

        return data

    def make_feedback(self, user=None, **overrides):

        return submit_feedback(

            user or self.farmer,

            self.feedback_data(**overrides)

        )

    def review_url(self, feedback):

        return reverse(

            "feedback:admin_review",

            args=[feedback.reference]

        )

    def test_feedback_requires_login(self):

        self.client.logout()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)

    def test_all_customer_roles_can_access_feedback(self):

        for user in [

            self.farmer,

            self.buyer,

            self.seller

        ]:

            with self.subTest(role=user.role):

                self.client.force_login(user)

                response = self.client.get(self.url)

                self.assertEqual(response.status_code, 200)

    def test_submit_feedback(self):

        response = self.client.post(

            self.url,

            self.feedback_data()

        )

        self.assertEqual(response.status_code, 302)

        feedback = UserFeedback.objects.get()

        self.assertEqual(feedback.rating, 5)

        self.assertEqual(feedback.user_id, self.farmer.pk)

    def test_general_feedback_requires_rating(self):

        response = self.client.post(

            self.url,

            self.feedback_data(rating="")

        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(UserFeedback.objects.exists())

    def test_suggestion_without_rating(self):

        response = self.client.post(

            self.url,

            self.feedback_data(

                feedback_type="suggestion",

                rating=""

            )

        )

        self.assertEqual(response.status_code, 302)

        self.assertIsNone(

            UserFeedback.objects.get().rating

        )

    def test_invalid_rating_rejected(self):

        response = self.client.post(

            self.url,

            self.feedback_data(rating=6)

        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(UserFeedback.objects.exists())

    def test_short_feedback_rejected(self):

        response = self.client.post(

            self.url,

            self.feedback_data(message="Hi")

        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(UserFeedback.objects.exists())

    def test_user_cannot_override_owner_or_status(self):

        response = self.client.post(

            self.url,

            self.feedback_data(

                user=self.buyer.pk,

                status="reviewed",

                reviewed_by=self.admin.pk

            )

        )

        self.assertEqual(response.status_code, 302)

        feedback = UserFeedback.objects.get()

        self.assertEqual(feedback.user_id, self.farmer.pk)

        self.assertEqual(

            feedback.status,

            UserFeedback.Status.SUBMITTED

        )

        self.assertIsNone(feedback.reviewed_by_id)

    def test_feedback_history_is_private(self):

        self.make_feedback(

            self.farmer,

            subject="Farmer Private Feedback"

        )

        self.make_feedback(

            self.buyer,

            subject="Buyer Private Feedback"

        )

        response = self.client.get(self.url)

        self.assertContains(response, "Farmer Private Feedback")

        self.assertNotContains(response, "Buyer Private Feedback")

    def test_unverified_user_cannot_submit_feedback(self):

        self.farmer.verified_email = ""

        self.farmer.email_verified_at = None

        self.farmer.save(

            update_fields=["verified_email", "email_verified_at"]

        )

        response = self.client.post(

            self.url,

            self.feedback_data()

        )

        self.assertEqual(response.status_code, 403)

        self.assertFalse(UserFeedback.objects.exists())

    def test_feedback_daily_limit(self):

        for _ in range(3):

            response = self.client.post(

                self.url,

                self.feedback_data()

            )

            self.assertEqual(response.status_code, 302)

        response = self.client.post(

            self.url,

            self.feedback_data()

        )

        self.assertEqual(response.status_code, 429)

        self.assertEqual(UserFeedback.objects.count(), 3)

    def test_old_feedback_not_counted_in_daily_limit(self):

        for _ in range(3):

            self.make_feedback()

        UserFeedback.objects.update(

            created_at=timezone.now() - timedelta(hours=25)

        )

        response = self.client.post(

            self.url,

            self.feedback_data()

        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(UserFeedback.objects.count(), 4)

    def test_normal_user_cannot_access_feedback_management(self):

        response = self.client.get(self.admin_url)

        self.assertEqual(response.status_code, 403)

    def test_admin_analytics_excludes_unrated_suggestions(self):

        self.make_feedback(rating=5)

        self.make_feedback(

            self.buyer,

            rating=3

        )

        self.make_feedback(

            self.seller,

            feedback_type="suggestion",

            rating=None

        )

        self.client.force_login(self.admin)

        response = self.client.get(self.admin_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.context["average_rating"],

            4.0

        )

        self.assertEqual(

            response.context["rated_count"],

            2

        )

        self.assertEqual(

            response.context["total_feedback"],

            3

        )

    def test_admin_analytics_without_ratings(self):

        self.client.force_login(self.admin)

        response = self.client.get(self.admin_url)

        self.assertEqual(response.status_code, 200)

        self.assertIsNone(

            response.context["average_rating"]

        )

        self.assertEqual(

            response.context["rated_count"],

            0

        )

    def test_admin_can_review_feedback(self):

        feedback = self.make_feedback()

        self.client.force_login(self.admin)

        response = self.client.post(

            self.review_url(feedback)

        )

        self.assertEqual(response.status_code, 302)

        feedback.refresh_from_db()

        self.assertEqual(

            feedback.status,

            UserFeedback.Status.REVIEWED

        )

        self.assertEqual(

            feedback.reviewed_by_id,

            self.admin.pk

        )

        self.assertIsNotNone(feedback.reviewed_at)

    def test_duplicate_review_preserves_original_review_time(self):

        feedback = self.make_feedback()

        self.client.force_login(self.admin)

        self.client.post(

            self.review_url(feedback)

        )

        feedback.refresh_from_db()

        first_reviewed_at = feedback.reviewed_at

        self.client.post(

            self.review_url(feedback)

        )

        feedback.refresh_from_db()

        self.assertEqual(

            feedback.reviewed_at,

            first_reviewed_at

        )

    def test_review_requires_post(self):

        feedback = self.make_feedback()

        self.client.force_login(self.admin)

        response = self.client.get(

            self.review_url(feedback)

        )

        self.assertEqual(response.status_code, 405)

    def test_review_requires_csrf(self):

        feedback = self.make_feedback()

        csrf_client = Client(enforce_csrf_checks=True)

        csrf_client.force_login(self.admin)

        response = csrf_client.post(

            self.review_url(feedback)

        )

        self.assertEqual(response.status_code, 403)

    def test_customer_cannot_review_feedback(self):

        feedback = self.make_feedback()

        response = self.client.post(

            self.review_url(feedback)

        )

        self.assertEqual(response.status_code, 403)

        feedback.refresh_from_db()

        self.assertEqual(

            feedback.status,

            UserFeedback.Status.SUBMITTED

        )

    def test_feedback_submission_requires_csrf(self):

        csrf_client = Client(enforce_csrf_checks=True)

        csrf_client.force_login(self.farmer)

        response = csrf_client.post(

            self.url,

            self.feedback_data()

        )

        self.assertEqual(response.status_code, 403)

    def test_database_rejects_invalid_rating(self):

        feedback = self.make_feedback()

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                UserFeedback.objects.filter(

                    pk=feedback.pk

                ).update(rating=6)
from decimal import Decimal

from django.contrib.auth.models import Permission
from django.utils import timezone
from django.test import TestCase, Client
from accounts.test_utils import (
    mark_test_users_verified,
    mark_test_user_verified,
)
from django.urls import reverse

from accounts.models import CustomUser

from administration.models import AdminAuditLog

from marketplace.models import (
    CropListing,
    CropRequest,
    CropOrder
)

from assistant.models import (
    AIConversation,
    AIMessage
)

from community.models import (
    CommunityProfile,
    CommunityGroup,
    CommunityPost,
    CommunityReport,
    GroupMembership
)


class AdministratorSecurityTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = CustomUser.objects.create_superuser(

            username="security_admin",

            email="security_admin@example.com",

            password="TestPassword123!"

        )

        cls.farmer = CustomUser.objects.create_user(

            username="security_farmer",

            email="security_farmer@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.FARMER

        )

        cls.buyer = CustomUser.objects.create_user(

            username="security_buyer",

            email="security_buyer@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.BUYER

        )

        cls.seller = CustomUser.objects.create_user(

            username="security_seller",

            email="security_seller@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.SELLER

        )

        cls.staff = CustomUser.objects.create_user(

            username="security_staff",

            email="security_staff@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.FARMER

        )
        mark_test_users_verified()

        cls.staff.is_staff = True

        cls.staff.save(update_fields=["is_staff"])


        # CROP ORDER FIXTURE

        cls.crop = CropListing.objects.create(

            farmer=cls.farmer,

            crop_name="Test Tomato",

            category=CropListing.Category.VEGETABLES,

            quantity_kg=Decimal("100.00"),

            price_per_kg=Decimal("25.00"),

            state="Maharashtra",

            district="Pune",

            village="Test Village",

            status=CropListing.Status.ACTIVE

        )

        cls.crop_request = CropRequest.objects.create(

            listing=cls.crop,

            buyer=cls.buyer,

            crop_name="Test Tomato",

            quantity_kg=Decimal("10.00"),

            price_per_kg=Decimal("25.00"),

            status=CropRequest.Status.ORDERED

        )

        cls.crop_order = CropOrder.objects.create(

            purchase_request=cls.crop_request,

            status=CropOrder.Status.CONFIRMED

        )


        # PRIVATE AI CONVERSATION

        cls.conversation = AIConversation.objects.create(

            user=cls.farmer,

            title="Private Test Conversation"

        )

        AIMessage.objects.create(

            conversation=cls.conversation,

            role=AIMessage.Role.USER,

            content="PRIVATE_AI_SECURITY_TEST_CONTENT"

        )


        # COMMUNITY FIXTURES

        cls.farmer_profile = CommunityProfile.objects.create(

            user=cls.farmer,

            display_name="Security Farmer",

            is_visible=True

        )

        cls.group = CommunityGroup.objects.create(

            name="Private Security Test Group",

            description="Private group test",

            created_by=cls.farmer_profile

        )

        GroupMembership.objects.create(

            group=cls.group,

            member=cls.farmer_profile,

            status=GroupMembership.Status.ACCEPTED

        )

        cls.public_post = CommunityPost.objects.create(

            author=cls.farmer_profile,

            category=CommunityPost.Category.values[0],

            content="Public security test post",

            status=CommunityPost.Status.PUBLISHED

        )

        cls.private_post = CommunityPost.objects.create(

            author=cls.farmer_profile,

            group=cls.group,

            category=CommunityPost.Category.values[0],

            content="PRIVATE_GROUP_SECURITY_TEST_CONTENT",

            status=CommunityPost.Status.PUBLISHED

        )

        cls.public_report = CommunityReport.objects.create(

            reporter=cls.buyer,

            post=cls.public_post,

            reason=CommunityReport.Reason.SPAM

        )

        cls.private_report = CommunityReport.objects.create(

            reporter=cls.buyer,

            post=cls.private_post,

            reason=CommunityReport.Reason.SPAM

        )


    def admin_pages(self):

        return [

            reverse("administration:dashboard"),

            reverse("administration:users"),

            reverse(

                "administration:user_detail",

                args=[self.buyer.pk]

            ),

            reverse(

                "administration:marketplace_listings",

                args=["crop"]

            ),

            reverse(

                "administration:marketplace_listings",

                args=["product"]

            ),

            reverse(

                "administration:marketplace_listing_detail",

                args=["crop", self.crop.pk]

            ),

            reverse(

                "administration:orders",

                args=["crop"]

            ),

            reverse(

                "administration:orders",

                args=["product"]

            ),

            reverse(

                "administration:order_detail",

                args=["crop", self.crop_order.pk]

            ),

            reverse("administration:ai_analytics"),

            reverse(

                "administration:activity_logs",

                args=["accounts"]

            ),

            reverse(

                "administration:activity_logs",

                args=["marketplace"]

            ),

            reverse(

                "administration:activity_logs",

                args=["community"]

            )

        ]


    def test_superuser_can_access_admin_pages(self):

        self.client.force_login(self.admin)

        for url in self.admin_pages():

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(

                    response.status_code,

                    200

                )


    def test_anonymous_users_redirected(self):

        for url in self.admin_pages():

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(

                    response.status_code,

                    302

                )


    def test_regular_roles_cannot_access_admin_pages(self):

        for user in [

            self.farmer,

            self.buyer,

            self.seller

        ]:

            self.client.force_login(user)

            for url in self.admin_pages():

                with self.subTest(user=user.username, url=url):

                    response = self.client.get(url)

                    self.assertEqual(

                        response.status_code,

                        403

                    )


    def test_staff_without_superuser_cannot_access_admin(self):

        self.client.force_login(self.staff)

        response = self.client.get(

            reverse("administration:dashboard")

        )

        self.assertEqual(

            response.status_code,

            403

        )


    def test_account_status_change_requires_post(self):

        self.client.force_login(self.admin)

        response = self.client.get(

            reverse(

                "administration:change_user_status",

                args=[self.buyer.pk]

            )

        )

        self.assertEqual(

            response.status_code,

            405

        )


    def test_account_status_change_requires_csrf(self):

        client = Client(enforce_csrf_checks=True)

        client.force_login(self.admin)

        response = client.post(

            reverse(

                "administration:change_user_status",

                args=[self.buyer.pk]

            ),

            {

                "action": "deactivate",

                "reason": "Security test"

            }

        )

        self.assertEqual(

            response.status_code,

            403

        )

        self.buyer.refresh_from_db()

        self.assertTrue(self.buyer.is_active)


    def test_nonadmin_cannot_change_user_status(self):

        self.client.force_login(self.farmer)

        response = self.client.post(

            reverse(

                "administration:change_user_status",

                args=[self.buyer.pk]

            ),

            {

                "action": "deactivate",

                "reason": "Unauthorized change"

            }

        )

        self.assertEqual(

            response.status_code,

            403

        )

        self.buyer.refresh_from_db()

        self.assertTrue(self.buyer.is_active)


    def test_admin_can_deactivate_and_reactivate_account(self):

        self.client.force_login(self.admin)

        url = reverse(

            "administration:change_user_status",

            args=[self.buyer.pk]

        )

        response = self.client.post(

            url,

            {

                "action": "deactivate",

                "reason": "Temporary test suspension"

            }

        )

        self.assertEqual(response.status_code, 302)

        self.buyer.refresh_from_db()

        self.assertFalse(self.buyer.is_active)

        response = self.client.post(

            url,

            {

                "action": "activate",

                "reason": "Test suspension removed"

            }

        )

        self.assertEqual(response.status_code, 302)

        self.buyer.refresh_from_db()

        self.assertTrue(self.buyer.is_active)

        self.assertEqual(

            AdminAuditLog.objects.filter(

                actor=self.admin,

                target_user=self.buyer

            ).count(),

            2

        )


    def test_staff_account_is_protected(self):

        self.client.force_login(self.admin)

        self.client.post(

            reverse(

                "administration:change_user_status",

                args=[self.staff.pk]

            ),

            {

                "action": "deactivate",

                "reason": "Attempt to deactivate staff"

            }

        )

        self.staff.refresh_from_db()

        self.assertTrue(self.staff.is_active)


    def test_ai_analytics_does_not_expose_chat_content(self):

        self.client.force_login(self.admin)

        response = self.client.get(

            reverse("administration:ai_analytics")

        )

        self.assertEqual(response.status_code, 200)

        self.assertNotContains(

            response,

            "PRIVATE_AI_SECURITY_TEST_CONTENT"

        )

        self.assertNotContains(

            response,

            "Private Test Conversation"

        )


    def test_public_moderation_permissions(self):

        url = reverse("community:public_report_review")

        self.client.force_login(self.farmer)

        self.assertEqual(

            self.client.get(url).status_code,

            403

        )

        self.client.force_login(self.staff)

        self.assertEqual(

            self.client.get(url).status_code,

            403

        )

        permission = Permission.objects.get(

            content_type__app_label="community",

            codename="change_communityreport"

        )

        self.staff.user_permissions.add(permission)

        self.client.force_login(self.staff)

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(

            response,

            "community/public_report_review.html"

        )

        self.client.force_login(self.admin)

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(

            response,

            "administration/community_reports.html"

        )


    def test_private_group_reports_are_excluded(self):

        self.client.force_login(self.admin)

        url = reverse("community:public_report_review")

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertNotContains(

            response,

            "PRIVATE_GROUP_SECURITY_TEST_CONTENT"

        )

        self.assertEqual(

            response.context["total_reports"],

            1

        )

        response = self.client.post(

            url,

            {

                "report_id": self.private_report.pk,

                "action": "hide"

            }

        )

        self.assertEqual(response.status_code, 404)

        self.private_post.refresh_from_db()

        self.assertEqual(

            self.private_post.status,

            CommunityPost.Status.PUBLISHED

        )

        self.private_report.refresh_from_db()

        self.assertEqual(

            self.private_report.status,

            CommunityReport.Status.PENDING

        )


    def test_admin_can_review_public_report(self):

        self.client.force_login(self.admin)

        response = self.client.post(

            reverse("community:public_report_review"),

            {

                "report_id": self.public_report.pk,

                "action": "hide"

            }

        )

        self.assertEqual(response.status_code, 302)

        self.public_post.refresh_from_db()

        self.public_report.refresh_from_db()

        self.assertEqual(

            self.public_post.status,

            CommunityPost.Status.HIDDEN

        )

        self.assertEqual(

            self.public_report.status,

            CommunityReport.Status.RESOLVED

        )

        self.assertEqual(

            self.public_report.reviewed_by_id,

            self.admin.pk

        )


    def test_invalid_admin_urls_return_404(self):

        self.client.force_login(self.admin)

        urls = [

            reverse(

                "administration:marketplace_listings",

                args=["invalid"]

            ),

            reverse(

                "administration:orders",

                args=["invalid"]

            ),

            reverse(

                "administration:activity_logs",

                args=["invalid"]

            )

        ]

        for url in urls:

            with self.subTest(url=url):

                self.assertEqual(

                    self.client.get(url).status_code,

                    404

                )
    def test_admin_pages_not_cached(self):

        self.client.force_login(self.admin)

        urls = self.admin_pages() + [

            reverse("administration:review_reports")

        ]

        for url in urls:

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(response.status_code, 200)

                cache_control = response.headers.get(
                    "Cache-Control", ""
                )

                self.assertIn("no-store", cache_control)

                self.assertIn("private", cache_control)


    def test_inactive_admin_cannot_access_dashboard(self):

        self.client.force_login(self.admin)

        self.admin.is_active = False

        self.admin.save(update_fields=["is_active"])

        response = self.client.get(

            reverse("administration:dashboard")

        )

        self.assertIn(

            response.status_code,

            [302, 403]

        )

    def test_repeated_account_status_does_not_create_log(self):

        self.client.force_login(self.admin)

        self.buyer.refresh_from_db()

        self.assertTrue(self.buyer.is_active)

        before = AdminAuditLog.objects.filter(

            target_user=self.buyer

        ).count()

        response = self.client.post(

            reverse(

                "administration:change_user_status",

                args=[self.buyer.pk]

            ),

            {

                "action": "activate",

                "reason": "Account already active"

            }

        )

        self.assertEqual(response.status_code, 302)

        self.buyer.refresh_from_db()

        self.assertTrue(self.buyer.is_active)

        self.assertEqual(

            AdminAuditLog.objects.filter(

                target_user=self.buyer

            ).count(),

            before

        )


    def test_invalid_status_form_preserves_account(self):

        self.client.force_login(self.admin)

        before = AdminAuditLog.objects.filter(

            target_user=self.buyer

        ).count()

        invalid_data = [

            {

                "action": "deactivate",

                "reason": ""

            },

            {

                "action": "deactivate",

                "reason": " " * 10

            },

            {

                "action": "invalid",

                "reason": "Invalid action test"

            },

            {

                "action": "deactivate",

                "reason": "A" * 301

            }

        ]

        for data in invalid_data:

            with self.subTest(data=data):

                response = self.client.post(

                    reverse(

                        "administration:change_user_status",

                        args=[self.buyer.pk]

                    ),

                    data

                )

                self.assertEqual(response.status_code, 302)

                self.buyer.refresh_from_db()

                self.assertTrue(self.buyer.is_active)

        self.assertEqual(

            AdminAuditLog.objects.filter(

                target_user=self.buyer

            ).count(),

            before

        )
    def test_admin_user_full_name_search(self):

        self.buyer.first_name = "Example"

        self.buyer.last_name = "Customer"

        self.buyer.save(

            update_fields=["first_name", "last_name"]

        )

        self.client.force_login(self.admin)

        response = self.client.get(

            reverse("administration:users"),

            {"q": "Example Customer"}

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            [user.pk for user in response.context["page_obj"]],

            [self.buyer.pk]

        )


    def test_admin_combined_user_filters(self):

        self.buyer.is_active = False

        self.buyer.save(update_fields=["is_active"])

        self.client.force_login(self.admin)

        response = self.client.get(

            reverse("administration:users"),

            {

                "role": "buyer",

                "status": "inactive",

                "q": self.buyer.username

            }

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            [user.pk for user in response.context["page_obj"]],

            [self.buyer.pk]

        )

    def test_admin_email_verification_filter(self):

        self.farmer.verified_email = self.farmer.email

        self.farmer.email_verified_at = timezone.now()

        self.farmer.save(

            update_fields=[

                "verified_email",

                "email_verified_at"

            ]

        )

        self.buyer.verified_email = "previous@example.com"

        self.buyer.email_verified_at = timezone.now()

        self.buyer.save(

            update_fields=[

                "verified_email",

                "email_verified_at"

            ]

        )

        self.seller.email_verified_at = None

        self.seller.save(

            update_fields=["email_verified_at"]

        )

        self.client.force_login(self.admin)

        for verification, expected, excluded in [

            (

                "verified",

                [self.farmer.pk],

                [self.buyer.pk, self.seller.pk]

            ),

            (

                "unverified",

                [self.buyer.pk, self.seller.pk],

                [self.farmer.pk]

            )

        ]:

            with self.subTest(verification=verification):

                response = self.client.get(

                    reverse("administration:users"),

                    {"verification": verification}

                )

                self.assertEqual(response.status_code, 200)

                user_ids = [

                    user.pk

                    for user in response.context["page_obj"]

                ]

                for pk in expected:

                    self.assertIn(pk, user_ids)

                for pk in excluded:

                    self.assertNotIn(pk, user_ids)
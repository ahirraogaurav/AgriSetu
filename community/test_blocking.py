from datetime import timedelta

from django.test import TestCase, Client

from django.core.exceptions import ValidationError
from community.post_service import posts_accessible_to_user
from django.urls import reverse

from django.utils import timezone
from accounts.test_utils import (
    mark_test_users_verified,
    mark_test_user_verified,
)
from accounts.models import CustomUser

from community.models import (
    CommunityProfile,
    CommunityConnection,
    CommunityBlock
)

from community.block_service import (
    block_user,
    unblock_user,
    is_blocked_between,
    get_blocked_users
)

from community.connection_service import (
    send_connection_request,
    change_connection_status,
    get_connection_controls
)

from community.models import CommunityPost

from community.services import discover_members

from community.post_service import public_posts


class CommunityBlockingTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.farmer = CustomUser.objects.create_user(

            username="blocking_test_farmer",

            email="farmer@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.FARMER

        )

        cls.buyer = CustomUser.objects.create_user(

            username="blocking_test_buyer",

            email="buyer@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.BUYER

        )

        cls.seller = CustomUser.objects.create_user(

            username="blocking_test_seller",

            email="seller@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.SELLER

        )

        cls.farmer_profile, _ = (
            CommunityProfile.objects.update_or_create(

                user=cls.farmer,

                defaults={

                    "display_name": "Test Farmer",

                    "is_visible": True,

                    "allow_connection_requests": True

                }

            )
        )

        cls.buyer_profile, _ = (
            CommunityProfile.objects.update_or_create(

                user=cls.buyer,

                defaults={

                    "display_name": "Test Buyer",

                    "is_visible": True,

                    "allow_connection_requests": True

                }

            )
        )

        cls.seller_profile, _ = (
            CommunityProfile.objects.update_or_create(

                user=cls.seller,

                defaults={

                    "display_name": "Test Seller",

                    "is_visible": True,

                    "allow_connection_requests": True

                }

            )
        )
        mark_test_users_verified()


    def test_block_member(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        self.assertTrue(

            is_blocked_between(
                self.farmer,
                self.buyer
            )

        )

        self.assertTrue(

            is_blocked_between(
                self.buyer,
                self.farmer
            )

        )


    def test_cannot_block_self(self):

        with self.assertRaises(ValidationError):

            block_user(
                self.farmer,
                self.farmer.pk
            )


    def test_duplicate_blocks_prevented(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        block_user(
            self.farmer,
            self.buyer.pk
        )

        self.assertEqual(

            CommunityBlock.objects.filter(

                blocker=self.farmer,

                blocked=self.buyer

            ).count(),

            1

        )


    def test_block_cancels_pending_connection(self):

        connection = send_connection_request(

            self.farmer,

            self.buyer_profile.pk

        )

        block_user(
            self.buyer,
            self.farmer.pk
        )

        connection.refresh_from_db()

        self.assertEqual(

            connection.status,

            CommunityConnection.Status.CANCELLED

        )


    def test_block_removes_accepted_connection(self):

        connection = send_connection_request(

            self.farmer,

            self.buyer_profile.pk

        )

        change_connection_status(

            self.buyer,

            connection.pk,

            "accept"

        )

        block_user(
            self.farmer,
            self.buyer.pk
        )

        connection.refresh_from_db()

        self.assertEqual(

            connection.status,

            CommunityConnection.Status.REMOVED

        )

        unblock_user(
            self.farmer,
            self.buyer.pk
        )

        connection.refresh_from_db()

        self.assertEqual(

            connection.status,

            CommunityConnection.Status.REMOVED

        )


    def test_blocked_users_cannot_connect(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        with self.assertRaises(ValidationError):

            send_connection_request(

                self.buyer,

                self.farmer_profile.pk

            )

        with self.assertRaises(ValidationError):

            send_connection_request(

                self.farmer,

                self.buyer_profile.pk

            )


    def test_blocked_request_cannot_be_accepted(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        low_id, high_id = sorted([

            self.farmer_profile.pk,

            self.buyer_profile.pk

        ])

        # Simulate an outdated pending connection
        # to test the server-side acceptance restriction.

        connection = CommunityConnection.objects.create(

            member_low_id=low_id,

            member_high_id=high_id,

            requested_by=self.buyer_profile,

            status=CommunityConnection.Status.PENDING

        )

        with self.assertRaises(ValidationError):

            change_connection_status(

                self.farmer,

                connection.pk,

                "accept"

            )


    def test_connection_button_disabled(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        controls = get_connection_controls(

            self.buyer,

            self.farmer_profile

        )

        self.assertFalse(
            controls["can_send"]
        )

        self.assertEqual(
            controls["actions"],
            []
        )


    def test_unblock_member(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        unblock_user(
            self.farmer,
            self.buyer.pk
        )

        self.assertFalse(

            is_blocked_between(
                self.farmer,
                self.buyer
            )

        )


    def test_mutual_block_preserved(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        block_user(
            self.buyer,
            self.farmer.pk
        )

        unblock_user(
            self.farmer,
            self.buyer.pk
        )

        self.assertTrue(

            is_blocked_between(
                self.farmer,
                self.buyer
            )

        )


    def test_block_list_is_private(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        block_user(
            self.seller,
            self.farmer.pk
        )

        blocked_users = get_blocked_users(
            self.farmer
        )

        self.assertEqual(
            blocked_users.count(),
            1
        )

        self.assertEqual(

            blocked_users.first().blocked_id,

            self.buyer.pk

        )


    def test_cannot_unblock_another_users_block(self):

        block = block_user(
            self.farmer,
            self.buyer.pk
        )

        self.client.force_login(self.seller)

        response = self.client.post(

            reverse(

                "community:unblock_blocked_member",

                kwargs={"block_id": block.pk}

            )

        )

        self.assertEqual(
            response.status_code,
            404
        )

        self.assertTrue(

            CommunityBlock.objects.filter(
                pk=block.pk
            ).exists()

        )


    def test_block_requires_post(self):

        self.client.force_login(self.farmer)

        response = self.client.get(

            reverse(

                "community:member_block_action",

                kwargs={"pk": self.buyer_profile.pk}

            )

        )

        self.assertEqual(
            response.status_code,
            405
        )


    def test_block_requires_csrf(self):

        client = Client(
            enforce_csrf_checks=True
        )

        client.force_login(self.farmer)

        response = client.post(

            reverse(

                "community:member_block_action",

                kwargs={"pk": self.buyer_profile.pk}

            ),

            {"action": "block"}

        )

        self.assertEqual(
            response.status_code,
            403
        )

        self.assertFalse(

            is_blocked_between(
                self.farmer,
                self.buyer
            )

        )


    def test_reconnection_after_cooldown(self):

        connection = send_connection_request(

            self.farmer,

            self.buyer_profile.pk

        )

        block_user(
            self.farmer,
            self.buyer.pk
        )

        unblock_user(
            self.farmer,
            self.buyer.pk
        )

        with self.assertRaises(ValidationError):

            send_connection_request(

                self.farmer,

                self.buyer_profile.pk

            )

        CommunityConnection.objects.filter(

            pk=connection.pk

        ).update(

            updated_at=timezone.now() - timedelta(days=8)

        )

        connection = send_connection_request(

            self.farmer,

            self.buyer_profile.pk

        )

        self.assertEqual(

            connection.status,

            CommunityConnection.Status.PENDING

        )

    def test_blocked_members_hidden_in_both_directions(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        farmer_members = {
            member["profile_id"]
            for member in discover_members(self.farmer)
        }

        buyer_members = {
            member["profile_id"]
            for member in discover_members(self.buyer)
        }

        self.assertNotIn(
            self.buyer_profile.pk,
            farmer_members
        )

        self.assertNotIn(
            self.farmer_profile.pk,
            buyer_members
        )

        self.assertIn(
            self.seller_profile.pk,
            farmer_members
        )

        self.assertIn(
            self.seller_profile.pk,
            buyer_members
        )


    def test_blocked_members_hidden_from_search(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        results = discover_members(

            self.farmer,

            query="Test Buyer",

            role=CustomUser.Role.BUYER

        )

        self.assertEqual(results, [])


    def test_unrelated_member_discovery_unchanged(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        seller_members = {
            member["profile_id"]
            for member in discover_members(self.seller)
        }

        self.assertIn(
            self.farmer_profile.pk,
            seller_members
        )

        self.assertIn(
            self.buyer_profile.pk,
            seller_members
        )


    def test_public_posts_hide_blocked_authors(self):

        farmer_post = CommunityPost.objects.create(

            author=self.farmer_profile,

            content="Farmer visibility test",

            category=CommunityPost.Category.values[0],

            status=CommunityPost.Status.PUBLISHED

        )

        buyer_post = CommunityPost.objects.create(

            author=self.buyer_profile,

            content="Buyer visibility test",

            category=CommunityPost.Category.values[0],

            status=CommunityPost.Status.PUBLISHED

        )

        block_user(
            self.farmer,
            self.buyer.pk
        )

        farmer_posts = set(
            public_posts(self.farmer)
            .values_list("pk", flat=True)
        )

        buyer_posts = set(
            public_posts(self.buyer)
            .values_list("pk", flat=True)
        )

        seller_posts = set(
            public_posts(self.seller)
            .values_list("pk", flat=True)
        )

        self.assertIn(
            farmer_post.pk,
            farmer_posts
        )

        self.assertNotIn(
            buyer_post.pk,
            farmer_posts
        )

        self.assertIn(
            buyer_post.pk,
            buyer_posts
        )

        self.assertNotIn(
            farmer_post.pk,
            buyer_posts
        )

        self.assertIn(
            farmer_post.pk,
            seller_posts
        )

        self.assertIn(
            buyer_post.pk,
            seller_posts
        )


    def test_feed_page_excludes_blocked_posts(self):

        CommunityPost.objects.create(

            author=self.buyer_profile,

            content="Blocked public feed test",

            category=CommunityPost.Category.values[0],

            status=CommunityPost.Status.PUBLISHED

        )

        CommunityPost.objects.create(

            author=self.seller_profile,

            content="Visible public feed test",

            category=CommunityPost.Category.values[0],

            status=CommunityPost.Status.PUBLISHED

        )

        block_user(
            self.farmer,
            self.buyer.pk
        )

        self.client.force_login(
            self.farmer
        )

        response = self.client.get(

            reverse("community:feed")

        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertContains(
            response,
            "Visible public feed test"
        )

        self.assertNotContains(
            response,
            "Blocked public feed test"
        )


    def test_member_visibility_after_mutual_unblock(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        block_user(
            self.buyer,
            self.farmer.pk
        )

        unblock_user(
            self.farmer,
            self.buyer.pk
        )

        members = {
            member["profile_id"]
            for member in discover_members(self.farmer)
        }

        self.assertNotIn(
            self.buyer_profile.pk,
            members
        )

        unblock_user(
            self.buyer,
            self.farmer.pk
        )

        members = {
            member["profile_id"]
            for member in discover_members(self.farmer)
        }

        self.assertIn(
            self.buyer_profile.pk,
            members
        )
    def test_blocked_member_direct_profile_access(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        for viewer, target in [

            (self.farmer, self.buyer_profile),

            (self.buyer, self.farmer_profile)

        ]:

            with self.subTest(viewer=viewer.username):

                self.client.force_login(viewer)

                response = self.client.get(

                    reverse(
                        "community:member_detail",
                        args=[target.pk]
                    )

                )

                self.assertEqual(
                    response.status_code,
                    404
                )


    def test_blocked_public_post_direct_access(self):

        post = CommunityPost.objects.create(

            author=self.buyer_profile,

            content="Direct post privacy test",

            category=CommunityPost.Category.values[0],

            status=CommunityPost.Status.PUBLISHED

        )

        block_user(
            self.farmer,
            self.buyer.pk
        )

        self.assertFalse(

            posts_accessible_to_user(
                self.farmer
            ).filter(pk=post.pk).exists()

        )

        self.assertTrue(

            posts_accessible_to_user(
                self.seller
            ).filter(pk=post.pk).exists()

        )

        self.assertTrue(

            posts_accessible_to_user(
                self.buyer
            ).filter(pk=post.pk).exists()

        )


    def test_blocked_public_discussion_access(self):

        post = CommunityPost.objects.create(

            author=self.buyer_profile,

            content="Blocked discussion test",

            category=CommunityPost.Category.values[0],

            status=CommunityPost.Status.PUBLISHED

        )

        block_user(
            self.farmer,
            self.buyer.pk
        )

        self.client.force_login(
            self.farmer
        )

        url = reverse(

            "community:post_discussion",

            args=[post.pk]

        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            404
        )

        response = self.client.post(

            url,

            {
                "content": "Blocked comment attempt"
            }

        )

        self.assertEqual(
            response.status_code,
            404
        )


    def test_member_profile_restored_after_unblock(self):

        block_user(
            self.farmer,
            self.buyer.pk
        )

        unblock_user(
            self.farmer,
            self.buyer.pk
        )

        self.client.force_login(
            self.farmer
        )

        response = self.client.get(

            reverse(
                "community:member_detail",
                args=[self.buyer_profile.pk]
            )

        )

        self.assertEqual(
            response.status_code,
            200
        )
from django.test import TestCase
from django.urls import reverse
from django.core.exceptions import ValidationError

from accounts.models import CustomUser
from accounts.test_utils import mark_test_users_verified

from community.models import (
    CommunityProfile,
    CommunityGroup,
    GroupMembership
)

from community.group_service import (
    update_community_group,
    remove_group_member,
    set_group_admin,
    leave_community_group
)


class CommunityGroupPermissionTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = CustomUser.objects.create_user(
            username="group_test_owner",
            email="groupowner@example.com",
            password="TestPassword123!",
            role=CustomUser.Role.FARMER
        )

        cls.member = CustomUser.objects.create_user(
            username="group_test_member",
            email="groupmember@example.com",
            password="TestPassword123!",
            role=CustomUser.Role.FARMER
        )

        cls.outsider = CustomUser.objects.create_user(
            username="group_test_outsider",
            email="groupoutsider@example.com",
            password="TestPassword123!",
            role=CustomUser.Role.BUYER
        )

        mark_test_users_verified()

        for user in [
            cls.owner,
            cls.member,
            cls.outsider
        ]:

            CommunityProfile.objects.update_or_create(

                user=user,

                defaults={
                    "display_name": user.username,
                    "is_visible": True,
                    "allow_connection_requests": True
                }

            )

        cls.owner_profile = cls.owner.community_profile

        cls.member_profile = cls.member.community_profile

        cls.group = CommunityGroup.objects.create(

            name="Test Agricultural Group",

            description="Group permission testing",

            created_by=cls.owner_profile

        )

        cls.owner_membership = GroupMembership.objects.create(

            group=cls.group,

            member=cls.owner_profile,

            status=GroupMembership.Status.ACCEPTED,

            is_admin=True

        )

        cls.member_membership = GroupMembership.objects.create(

            group=cls.group,

            member=cls.member_profile,

            status=GroupMembership.Status.ACCEPTED,

            is_admin=False

        )


    def test_outsider_cannot_access_group(self):

        self.client.force_login(self.outsider)

        response = self.client.get(

            reverse(
                "community:group_detail",
                args=[self.group.pk]
            )

        )

        self.assertEqual(response.status_code, 404)


    def test_member_cannot_manage_group(self):

        with self.assertRaises(ValidationError):

            update_community_group(

                self.member,

                self.group.pk,

                "Unauthorized Group Name"

            )

        self.group.refresh_from_db()

        self.assertEqual(

            self.group.name,

            "Test Agricultural Group"

        )


    def test_member_cannot_promote_self(self):

        with self.assertRaises(ValidationError):

            set_group_admin(

                self.member,

                self.group.pk,

                self.member_membership.pk,

                True

            )

        self.member_membership.refresh_from_db()

        self.assertFalse(

            self.member_membership.is_admin

        )


    def test_group_owner_cannot_be_removed(self):

        with self.assertRaises(ValidationError):

            remove_group_member(

                self.owner,

                self.group.pk,

                self.owner_membership.pk

            )

        self.owner_membership.refresh_from_db()

        self.assertEqual(

            self.owner_membership.status,

            GroupMembership.Status.ACCEPTED

        )


    def test_left_member_cannot_access_group(self):

        leave_community_group(

            self.member,

            self.group.pk

        )

        self.client.force_login(self.member)

        response = self.client.get(

            reverse(
                "community:group_detail",
                args=[self.group.pk]
            )

        )

        self.assertEqual(response.status_code, 404)


    def test_archived_group_cannot_be_accessed(self):

        self.group.is_archived = True

        self.group.save(
            update_fields=["is_archived"]
        )

        self.client.force_login(self.owner)

        response = self.client.get(

            reverse(
                "community:group_detail",
                args=[self.group.pk]
            )

        )

        self.assertEqual(response.status_code, 404)
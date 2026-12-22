from types import SimpleNamespace

from django.test import TestCase, Client

from django.core.exceptions import ValidationError

from django.http import Http404

from django.db import transaction

from django.urls import reverse

from accounts.models import CustomUser, PlatformNotification
from accounts.test_utils import (
    mark_test_users_verified,
    mark_test_user_verified,
)
from accounts.services.notification_service import (

    create_notification,

    get_user_notifications,

    get_unread_notification_count,

    mark_notification_read,

    mark_all_notifications_read

)

from community.models import (

    CommunityProfile,

    CommunityGroup,

    GroupMembership

)

from community.connection_service import (

    send_connection_request,

    change_connection_status

)

from community.group_service import (

    invite_group_member,

    respond_to_group_invitation,

    set_group_admin

)

from marketplace.models import ProductOrder

from marketplace.services.crop_request_service import (

    notify_crop_request_event

)

from marketplace.services.crop_order_service import (

    notify_crop_order_event

)

from marketplace.services.product_order_service import (

    notify_product_order_status

)


class PlatformNotificationTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.farmer = CustomUser.objects.create_user(

            username="notification_farmer",

            email="notificationfarmer@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.FARMER

        )
        

        cls.buyer = CustomUser.objects.create_user(

            username="notification_buyer",

            email="notificationbuyer@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.BUYER

        )

        cls.seller = CustomUser.objects.create_user(

            username="notification_seller",

            email="notificationseller@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.SELLER

        )
        mark_test_users_verified()

        for user in [

            cls.farmer,

            cls.buyer,

            cls.seller

        ]:

            CommunityProfile.objects.update_or_create(

                user=user,

                defaults={

                    "display_name": user.username,

                    "is_visible": True,

                    "allow_connection_requests": True

                }

            )

        cls.farmer_profile = cls.farmer.community_profile

        cls.buyer_profile = cls.buyer.community_profile

        cls.seller_profile = cls.seller.community_profile


    def make_notification(self, recipient, key="test_event"):

        return create_notification(

            recipient=recipient,

            event_type=PlatformNotification.EventType.SYSTEM,

            title="Test Notification",

            message="Notification testing",

            event_key=key

        )


    def test_create_notification(self):

        notification = self.make_notification(self.farmer)

        self.assertEqual(

            notification.recipient_id,

            self.farmer.pk

        )

        self.assertFalse(notification.is_read)

        self.assertEqual(

            get_unread_notification_count(self.farmer),

            1

        )


    def test_duplicate_prevention(self):

        first = self.make_notification(self.farmer)

        second = self.make_notification(self.farmer)

        self.assertEqual(first.pk, second.pk)

        self.assertEqual(

            PlatformNotification.objects.count(),

            1

        )


    def test_duplicate_keys_separate_recipients(self):

        self.make_notification(self.farmer)

        self.make_notification(self.buyer)

        self.assertEqual(

            PlatformNotification.objects.count(),

            2

        )


    def test_invalid_notification_type(self):

        with self.assertRaises(ValidationError):

            create_notification(

                recipient=self.farmer,

                event_type="invalid_type",

                title="Invalid",

                message="Invalid notification"

            )


    def test_invalid_destination(self):

        with self.assertRaises(ValidationError):

            create_notification(

                recipient=self.farmer,

                event_type=PlatformNotification.EventType.SYSTEM,

                title="Test",

                message="Invalid destination",

                destination="https://example.com"

            )


    def test_notification_list_is_private(self):

        self.make_notification(self.farmer)

        self.make_notification(self.buyer)

        notifications = get_user_notifications(

            self.farmer

        )

        self.assertEqual(notifications.count(), 1)

        self.assertEqual(

            notifications.first().recipient_id,

            self.farmer.pk

        )


    def test_mark_notification_read(self):

        notification = self.make_notification(self.farmer)

        mark_notification_read(

            self.farmer,

            notification.pk

        )

        notification.refresh_from_db()

        self.assertTrue(notification.is_read)

        self.assertEqual(

            get_unread_notification_count(self.farmer),

            0

        )


    def test_cannot_read_another_users_notification(self):

        notification = self.make_notification(self.farmer)

        with self.assertRaises(Http404):

            mark_notification_read(

                self.buyer,

                notification.pk

            )

        notification.refresh_from_db()

        self.assertFalse(notification.is_read)


    def test_mark_all_read_only_current_user(self):

        self.make_notification(self.farmer, "event_1")

        self.make_notification(self.farmer, "event_2")

        self.make_notification(self.buyer, "event_3")

        mark_all_notifications_read(self.farmer)

        self.assertEqual(

            get_unread_notification_count(self.farmer),

            0

        )

        self.assertEqual(

            get_unread_notification_count(self.buyer),

            1

        )


    def test_notification_open_requires_post(self):

        notification = self.make_notification(self.farmer)

        self.client.force_login(self.farmer)

        response = self.client.get(

            reverse(

                "accounts:notification_open",

                kwargs={

                    "notification_id": notification.pk

                }

            )

        )

        self.assertEqual(response.status_code, 405)

        notification.refresh_from_db()

        self.assertFalse(notification.is_read)


    def test_notification_open_denies_outsider(self):

        notification = self.make_notification(self.farmer)

        self.client.force_login(self.buyer)

        response = self.client.post(

            reverse(

                "accounts:notification_open",

                kwargs={

                    "notification_id": notification.pk

                }

            )

        )

        self.assertEqual(response.status_code, 404)


    def test_notification_open_requires_csrf(self):

        notification = self.make_notification(self.farmer)

        client = Client(enforce_csrf_checks=True)

        client.force_login(self.farmer)

        response = client.post(

            reverse(

                "accounts:notification_open",

                kwargs={

                    "notification_id": notification.pk

                }

            )

        )

        self.assertEqual(response.status_code, 403)


    def test_unread_count_endpoint(self):

        self.make_notification(self.farmer)

        self.client.force_login(self.farmer)

        response = self.client.get(

            reverse("accounts:notification_unread_count")

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.json()["unread_count"],

            1

        )

        self.client.force_login(self.buyer)

        response = self.client.get(

            reverse("accounts:notification_unread_count")

        )

        self.assertEqual(

            response.json()["unread_count"],

            0

        )


    def test_notification_transaction_rollback(self):

        with self.assertRaises(ValidationError):

            with transaction.atomic():

                self.make_notification(

                    self.farmer,

                    "rollback_test"

                )

                raise ValidationError("Simulated failure")

        self.assertFalse(

            PlatformNotification.objects.filter(

                event_key="rollback_test"

            ).exists()

        )


    def test_connection_request_notification(self):

        send_connection_request(

            self.farmer,

            self.buyer_profile.pk

        )

        self.assertTrue(

            PlatformNotification.objects.filter(

                recipient=self.buyer,

                event_type=PlatformNotification.EventType.CONNECTION_REQUEST

            ).exists()

        )


    def test_connection_acceptance_notification(self):

        connection = send_connection_request(

            self.farmer,

            self.buyer_profile.pk

        )

        change_connection_status(

            self.buyer,

            connection.pk,

            "accept"

        )

        self.assertTrue(

            PlatformNotification.objects.filter(

                recipient=self.farmer,

                event_type=PlatformNotification.EventType.CONNECTION_ACCEPTED

            ).exists()

        )


    def test_group_notifications(self):

        connection = send_connection_request(

            self.farmer,

            self.buyer_profile.pk

        )

        change_connection_status(

            self.buyer,

            connection.pk,

            "accept"

        )

        group = CommunityGroup.objects.create(

            name="Notification Test Group",

            description="Testing community notifications",

            created_by=self.farmer_profile

        )

        GroupMembership.objects.create(

            group=group,

            member=self.farmer_profile,

            status=GroupMembership.Status.ACCEPTED

        )

        membership = invite_group_member(

            self.farmer,

            group.pk,

            self.buyer_profile.pk

        )

        self.assertTrue(

            PlatformNotification.objects.filter(

                recipient=self.buyer,

                event_type=PlatformNotification.EventType.GROUP_INVITATION

            ).exists()

        )

        respond_to_group_invitation(

            self.buyer,

            membership.pk,

            "accept"

        )

        self.assertTrue(

            PlatformNotification.objects.filter(

                recipient=self.farmer,

                title="New Group Member"

            ).exists()

        )

        set_group_admin(

            self.farmer,

            group.pk,

            membership.pk,

            True

        )

        set_group_admin(

            self.farmer,

            group.pk,

            membership.pk,

            True

        )

        self.assertEqual(

            PlatformNotification.objects.filter(

                recipient=self.buyer,

                title="Group Admin Permission Granted"

            ).count(),

            1

        )

        set_group_admin(

            self.farmer,

            group.pk,

            membership.pk,

            False

        )

        self.assertTrue(

            PlatformNotification.objects.filter(

                recipient=self.buyer,

                title="Group Admin Permission Removed"

            ).exists()

        )


    def test_crop_request_notification_recipients(self):

        crop_request = SimpleNamespace(

            pk=999,

            buyer=self.buyer,

            listing=SimpleNamespace(

                farmer=self.farmer

            )

        )

        created = notify_crop_request_event(

            crop_request,

            "created"

        )

        accepted = notify_crop_request_event(

            crop_request,

            "accepted"

        )

        rejected = notify_crop_request_event(

            crop_request,

            "rejected"

        )

        cancelled = notify_crop_request_event(

            crop_request,

            "cancelled"

        )

        self.assertEqual(created.recipient_id, self.farmer.pk)

        self.assertEqual(accepted.recipient_id, self.buyer.pk)

        self.assertEqual(rejected.recipient_id, self.buyer.pk)

        self.assertEqual(cancelled.recipient_id, self.farmer.pk)


    def test_crop_order_notification(self):

        order = SimpleNamespace(pk=999)

        notification = notify_crop_order_event(

            order,

            self.buyer,

            "ready"

        )

        self.assertEqual(

            notification.recipient_id,

            self.buyer.pk

        )

        self.assertEqual(

            notification.destination,

            PlatformNotification.Destination.CROP_ORDERS

        )


    def test_product_order_notification(self):

        order = SimpleNamespace(

            pk=999,

            order_number="TEST-001",

            status=ProductOrder.Status.CONFIRMED,

            checkout=SimpleNamespace(

                customer=self.farmer

            )

        )

        notification = notify_product_order_status(order)

        self.assertEqual(

            notification.recipient_id,

            self.farmer.pk

        )

        self.assertEqual(

            notification.destination,

            PlatformNotification.Destination.PRODUCT_ORDERS

        )
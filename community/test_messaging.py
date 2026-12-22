from django.test import TestCase, Client

from django.core.exceptions import ValidationError

from django.http import Http404

from django.urls import reverse
from accounts.test_utils import (
    mark_test_users_verified,
    mark_test_user_verified,
)
from accounts.models import CustomUser

from community.models import (

    CommunityProfile,

    CommunityConnection,

    CommunityConversation,

    CommunityDirectMessage

)

from community.connection_service import (

    send_connection_request,

    change_connection_status

)

from community.block_service import (

    block_user,

    unblock_user

)

from community.messaging_service import (

    start_private_conversation,

    get_private_conversation,

    get_private_conversations,

    send_direct_message,

    get_conversation_messages,

    can_send_private_message,

    mark_conversation_read,

    delete_direct_message,

    get_unread_message_count

)


class CommunityMessagingTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.farmer = CustomUser.objects.create_user(

            username="message_test_farmer",

            email="messagefarmer@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.FARMER

        )

        cls.buyer = CustomUser.objects.create_user(

            username="message_test_buyer",

            email="messagebuyer@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.BUYER

        )

        cls.seller = CustomUser.objects.create_user(

            username="message_test_seller",

            email="messageseller@example.com",

            password="TestPassword123!",

            role=CustomUser.Role.SELLER

        )
        mark_test_users_verified()

        for user, name in [

            (cls.farmer, "Test Farmer"),

            (cls.buyer, "Test Buyer"),

            (cls.seller, "Test Seller")

        ]:

            CommunityProfile.objects.update_or_create(

                user=user,

                defaults={

                    "display_name": name,

                    "is_visible": True,

                    "allow_connection_requests": True

                }

            )

        cls.farmer_profile = cls.farmer.community_profile

        cls.buyer_profile = cls.buyer.community_profile

        cls.seller_profile = cls.seller.community_profile

        cls.connection = send_connection_request(

            cls.farmer,

            cls.buyer_profile.pk

        )

        change_connection_status(

            cls.buyer,

            cls.connection.pk,

            "accept"

        )

        cls.conversation = start_private_conversation(

            cls.farmer,

            cls.buyer_profile.pk

        )


    def test_conversation_not_duplicated(self):

        conversation = start_private_conversation(

            self.buyer,

            self.farmer_profile.pk

        )

        self.assertEqual(

            conversation.pk,

            self.conversation.pk

        )

        self.assertEqual(

            CommunityConversation.objects.count(),

            1

        )


    def test_cannot_message_without_connection(self):

        with self.assertRaises(ValidationError):

            start_private_conversation(

                self.farmer,

                self.seller_profile.pk

            )


    def test_pending_connection_cannot_start_chat(self):

        send_connection_request(

            self.farmer,

            self.seller_profile.pk

        )

        with self.assertRaises(ValidationError):

            start_private_conversation(

                self.farmer,

                self.seller_profile.pk

            )


    def test_cannot_start_chat_with_self(self):

        with self.assertRaises(ValidationError):

            start_private_conversation(

                self.farmer,

                self.farmer_profile.pk

            )


    def test_send_message(self):

        message = send_direct_message(

            self.farmer,

            self.conversation.pk,

            "Hello, wheat is available."

        )

        self.assertEqual(

            message.sender_id,

            self.farmer_profile.pk

        )

        self.assertEqual(

            message.content,

            "Hello, wheat is available."

        )

        self.assertIsNone(message.read_at)

        self.conversation.refresh_from_db()

        self.assertEqual(

            self.conversation.last_message_at,

            message.created_at

        )


    def test_invalid_message_rejected(self):

        for content in ["", "   ", "A" * 2001]:

            with self.subTest(content_length=len(content)):

                with self.assertRaises(ValidationError):

                    send_direct_message(

                        self.farmer,

                        self.conversation.pk,

                        content

                    )

        self.assertEqual(

            CommunityDirectMessage.objects.count(),

            0

        )


    def test_outsider_cannot_access_conversation(self):

        with self.assertRaises(Http404):

            get_private_conversation(

                self.seller,

                self.conversation.pk

            )

        self.assertFalse(

            get_private_conversations(
                self.seller
            ).exists()

        )


    def test_outsider_cannot_send_message(self):

        with self.assertRaises(Http404):

            send_direct_message(

                self.seller,

                self.conversation.pk,

                "Unauthorized message"

            )


    def test_blocked_user_cannot_send(self):

        block_user(

            self.farmer,

            self.buyer.pk

        )

        self.assertFalse(

            can_send_private_message(

                self.buyer,

                self.conversation.pk

            )

        )

        with self.assertRaises(ValidationError):

            send_direct_message(

                self.buyer,

                self.conversation.pk,

                "Blocked message"

            )

        with self.assertRaises(ValidationError):

            send_direct_message(

                self.farmer,

                self.conversation.pk,

                "Blocked message"

            )


    def test_blocking_enforced_even_with_accepted_connection(self):

        block_user(

            self.farmer,

            self.buyer.pk

        )

        # Simulate an outdated accepted connection.

        CommunityConnection.objects.filter(

            pk=self.connection.pk

        ).update(

            status=CommunityConnection.Status.ACCEPTED

        )

        with self.assertRaises(ValidationError):

            send_direct_message(

                self.buyer,

                self.conversation.pk,

                "This must not be delivered"

            )


    def test_unblock_does_not_restore_messaging(self):

        block_user(

            self.farmer,

            self.buyer.pk

        )

        unblock_user(

            self.farmer,

            self.buyer.pk

        )

        self.assertFalse(

            can_send_private_message(

                self.buyer,

                self.conversation.pk

            )

        )


    def test_chat_history_remains_after_block(self):

        message = send_direct_message(

            self.farmer,

            self.conversation.pk,

            "Previous conversation"

        )

        block_user(

            self.farmer,

            self.buyer.pk

        )

        self.assertTrue(

            get_conversation_messages(

                self.buyer,

                self.conversation.pk

            ).filter(pk=message.pk).exists()

        )


    def test_hidden_profile_cannot_send(self):

        CommunityProfile.objects.filter(

            pk=self.buyer_profile.pk

        ).update(

            is_visible=False

        )

        with self.assertRaises(ValidationError):

            send_direct_message(

                self.farmer,

                self.conversation.pk,

                "Unavailable conversation"

            )


    def test_unread_message_count(self):

        send_direct_message(

            self.farmer,

            self.conversation.pk,

            "Test unread message"

        )

        self.assertEqual(

            get_unread_message_count(self.buyer),

            1

        )

        self.assertEqual(

            get_unread_message_count(self.farmer),

            0

        )

        self.assertEqual(

            get_unread_message_count(self.seller),

            0

        )


    def test_read_only_updates_received_messages(self):

        message = send_direct_message(

            self.farmer,

            self.conversation.pk,

            "Read receipt test"

        )

        mark_conversation_read(

            self.farmer,

            self.conversation.pk,

            message.pk

        )

        message.refresh_from_db()

        self.assertIsNone(message.read_at)

        mark_conversation_read(

            self.buyer,

            self.conversation.pk,

            message.pk

        )

        message.refresh_from_db()

        self.assertIsNotNone(message.read_at)

        self.assertEqual(

            get_unread_message_count(self.buyer),

            0

        )


    def test_read_does_not_mark_newer_message(self):

        first = send_direct_message(

            self.farmer,

            self.conversation.pk,

            "First message"

        )

        second = send_direct_message(

            self.farmer,

            self.conversation.pk,

            "Second message"

        )

        mark_conversation_read(

            self.buyer,

            self.conversation.pk,

            first.pk

        )

        first.refresh_from_db()

        second.refresh_from_db()

        self.assertIsNotNone(first.read_at)

        self.assertIsNone(second.read_at)


    def test_delete_own_message(self):

        message = send_direct_message(

            self.farmer,

            self.conversation.pk,

            "Delete this message"

        )

        delete_direct_message(

            self.farmer,

            self.conversation.pk,

            message.pk

        )

        message.refresh_from_db()

        self.assertIsNotNone(message.deleted_at)

        self.assertFalse(

            get_conversation_messages(

                self.buyer,

                self.conversation.pk

            ).filter(pk=message.pk).exists()

        )

        self.assertEqual(

            get_unread_message_count(self.buyer),

            0

        )


    def test_cannot_delete_another_users_message(self):

        message = send_direct_message(

            self.farmer,

            self.conversation.pk,

            "Protected message"

        )

        with self.assertRaises(Http404):

            delete_direct_message(

                self.buyer,

                self.conversation.pk,

                message.pk

            )

        message.refresh_from_db()

        self.assertIsNone(message.deleted_at)


    def test_ajax_send_message(self):

        self.client.force_login(self.farmer)

        response = self.client.post(

            reverse(

                "community:private_chat_live",

                kwargs={

                    "conversation_id": self.conversation.pk

                }

            ),

            {

                "action": "send",

                "content": "AJAX message test"

            }

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.json()["status"],

            "success"

        )

        self.assertEqual(

            response.json()["messages"][0]["content"],

            "AJAX message test"

        )


    def test_ajax_outsider_access_denied(self):

        self.client.force_login(self.seller)

        url = reverse(

            "community:private_chat_live",

            kwargs={

                "conversation_id": self.conversation.pk

            }

        )

        self.assertEqual(

            self.client.get(url).status_code,

            404

        )

        self.assertEqual(

            self.client.post(

                url,

                {

                    "action": "send",

                    "content": "Unauthorized"

                }

            ).status_code,

            404

        )


    def test_ajax_get_does_not_mark_read(self):

        message = send_direct_message(

            self.farmer,

            self.conversation.pk,

            "Unread message"

        )

        self.client.force_login(self.buyer)

        response = self.client.get(

            reverse(

                "community:private_chat_live",

                kwargs={

                    "conversation_id": self.conversation.pk

                }

            )

        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(

            response.json()["has_unread"]

        )

        message.refresh_from_db()

        self.assertIsNone(message.read_at)


    def test_ajax_send_requires_csrf(self):

        client = Client(

            enforce_csrf_checks=True

        )

        client.force_login(self.farmer)

        response = client.post(

            reverse(

                "community:private_chat_live",

                kwargs={

                    "conversation_id": self.conversation.pk

                }

            ),

            {

                "action": "send",

                "content": "Missing CSRF token"

            }

        )

        self.assertEqual(

            response.status_code,

            403

        )

        self.assertEqual(

            CommunityDirectMessage.objects.count(),

            0

        )


    def test_unread_notification_endpoint(self):

        send_direct_message(

            self.farmer,

            self.conversation.pk,

            "Notification test"

        )

        self.client.force_login(self.buyer)

        response = self.client.get(

            reverse("community:private_unread_count")

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.json()["unread_count"],

            1

        )

        self.client.force_login(self.seller)

        response = self.client.get(

            reverse("community:private_unread_count")

        )

        self.assertEqual(

            response.json()["unread_count"],

            0

        )
    def test_nonexistent_message_read_reference(self):

        message = send_direct_message(

            self.farmer,
            self.conversation.pk,
            "Unread message test"

        )

        with self.assertRaises(ValidationError):

            mark_conversation_read(

                self.buyer,
                self.conversation.pk,
                message.pk + 1000000

            )

        message.refresh_from_db()

        self.assertIsNone(message.read_at)


    def test_cross_conversation_read_reference(self):

        first_message = send_direct_message(

            self.farmer,
            self.conversation.pk,
            "First conversation message"

        )

        connection = send_connection_request(

            self.buyer,
            self.seller_profile.pk

        )

        change_connection_status(

            self.seller,
            connection.pk,
            "accept"

        )

        other_conversation = start_private_conversation(

            self.buyer,
            self.seller_profile.pk

        )

        other_message = send_direct_message(

            self.seller,
            other_conversation.pk,
            "Second conversation message"

        )

        with self.assertRaises(ValidationError):

            mark_conversation_read(

                self.buyer,
                self.conversation.pk,
                other_message.pk

            )

        first_message.refresh_from_db()

        other_message.refresh_from_db()

        self.assertIsNone(first_message.read_at)

        self.assertIsNone(other_message.read_at)


    def test_boolean_message_read_reference_rejected(self):

        message = send_direct_message(

            self.farmer,
            self.conversation.pk,
            "Boolean reference test"

        )

        with self.assertRaises(ValidationError):

            mark_conversation_read(

                self.buyer,
                self.conversation.pk,
                True

            )

        message.refresh_from_db()

        self.assertIsNone(message.read_at)


    def test_private_messaging_pages_not_cached(self):

        self.client.force_login(self.buyer)

        urls = [

            reverse(
                "community:private_inbox"
            ),

            reverse(
                "community:private_conversation",
                args=[self.conversation.pk]
            ),

            reverse(
                "community:private_chat_live",
                args=[self.conversation.pk]
            )

        ]

        for url in urls:

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    200
                )

                cache_control = response.headers.get(
                    "Cache-Control",
                    ""
                )

                self.assertIn(
                    "no-store",
                    cache_control
                )

                self.assertIn(
                    "private",
                    cache_control
                )


    def test_ajax_invalid_read_reference(self):

        message = send_direct_message(

            self.farmer,
            self.conversation.pk,
            "AJAX unread message test"

        )

        self.client.force_login(self.buyer)

        response = self.client.post(

            reverse(
                "community:private_chat_live",
                args=[self.conversation.pk]
            ),

            {

                "action": "read",

                "through_message_id": message.pk + 1000000

            }

        )

        self.assertEqual(
            response.status_code,
            400
        )

        self.assertEqual(
            response.json()["status"],
            "error"
        )

        message.refresh_from_db()

        self.assertIsNone(message.read_at)
from django.contrib.auth import get_user_model

from django.test import Client, TestCase, override_settings

from django.urls import reverse

from accounts.test_utils import mark_test_users_verified

from .models import SupportTicket, SupportReply

from .services import create_support_ticket

from accounts.models import PlatformNotification
User = get_user_model()


@override_settings(
    EMAIL_VERIFICATION_REQUIRED=True,
    SUPPORT_RATE_WINDOW_MINUTES=60,
    SUPPORT_CREATE_USER_LIMIT=5,
    SUPPORT_CREATE_IP_LIMIT=10,
    SUPPORT_REPLY_USER_LIMIT=30,
    SUPPORT_REPLY_IP_LIMIT=60
)
class SupportSystemTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.farmer = User.objects.create_user(
            username="support_farmer",
            email="farmer@example.com",
            password="TestPassword!9283",
            role="farmer"
        )

        cls.buyer = User.objects.create_user(
            username="support_buyer",
            email="buyer@example.com",
            password="TestPassword!9283",
            role="buyer"
        )

        cls.seller = User.objects.create_user(
            username="support_seller",
            email="seller@example.com",
            password="TestPassword!9283",
            role="seller"
        )

        cls.admin = User.objects.create_superuser(
            username="support_admin",
            email="admin@example.com",
            password="TestPassword!9283",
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

        self.contact_url = reverse("support:contact")

        self.create_url = reverse("support:create_ticket")

        self.dashboard_url = reverse("support:dashboard")

        self.admin_url = reverse("support:admin_dashboard")

    def ticket_data(self, subject="Crop listing problem"):

        return {

            "category": "marketplace",

            "subject": subject,

            "message": "I need help updating a crop listing."

        }

    def make_ticket(self, user=None, subject="Crop listing problem"):

        return create_support_ticket(

            user=user or self.farmer,

            data=self.ticket_data(subject)

        )

    def guest_data(self):

        return {

            **self.ticket_data(),

            "contact_name": "Guest Visitor",

            "contact_email": "guest@example.com"

        }

    def detail_url(self, ticket):

        return reverse(

            "support:ticket_detail",

            args=[ticket.reference]

        )

    def reply_url(self, ticket):

        return reverse(

            "support:ticket_reply",

            args=[ticket.reference]

        )

    def admin_reply_url(self, ticket):

        return reverse(

            "support:admin_ticket_reply",

            args=[ticket.reference]

        )

    def status_url(self, ticket):

        return reverse(

            "support:admin_ticket_status",

            args=[ticket.reference]

        )

    def test_guest_can_submit_contact_form(self):

        response = self.client.post(

            self.contact_url,

            self.guest_data()

        )

        self.assertEqual(response.status_code, 302)

        ticket = SupportTicket.objects.get()

        self.assertTrue(ticket.is_guest_ticket)

        self.assertEqual(

            ticket.status,

            SupportTicket.Status.OPEN

        )

    def test_guest_email_does_not_link_existing_account(self):

        data = self.guest_data()

        data["contact_email"] = self.farmer.email

        self.client.post(self.contact_url, data)

        ticket = SupportTicket.objects.get()

        self.assertIsNone(ticket.user_id)

    def test_unverified_user_can_contact_support(self):

        self.farmer.email_verified_at = None

        self.farmer.verified_email = ""

        self.farmer.save(

            update_fields=["email_verified_at", "verified_email"]

        )

        self.client.force_login(self.farmer)

        response = self.client.post(

            self.contact_url,

            self.guest_data()

        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(

            SupportTicket.objects.get().is_guest_ticket

        )

    def test_registered_user_can_create_ticket(self):

        self.client.force_login(self.farmer)

        response = self.client.post(

            self.create_url,

            self.ticket_data()

        )

        self.assertEqual(response.status_code, 302)

        ticket = SupportTicket.objects.get()

        self.assertEqual(ticket.user_id, self.farmer.pk)

    def test_private_ticket_creation_requires_login(self):

        response = self.client.get(self.create_url)

        self.assertEqual(response.status_code, 302)

        self.assertIn(

            reverse("accounts:login"),

            response.url

        )

    def test_dashboard_only_displays_own_tickets(self):

        self.make_ticket(

            self.farmer,

            "Farmer Private Ticket"

        )

        self.make_ticket(

            self.buyer,

            "Buyer Private Ticket"

        )

        self.client.force_login(self.farmer)

        response = self.client.get(self.dashboard_url)

        self.assertContains(response, "Farmer Private Ticket")

        self.assertNotContains(response, "Buyer Private Ticket")

    def test_cannot_view_another_users_ticket(self):

        ticket = self.make_ticket(self.farmer)

        self.client.force_login(self.buyer)

        response = self.client.get(

            self.detail_url(ticket)

        )

        self.assertEqual(response.status_code, 404)

    def test_cannot_reply_to_another_users_ticket(self):

        ticket = self.make_ticket(self.farmer)

        self.client.force_login(self.buyer)

        response = self.client.post(

            self.reply_url(ticket),

            {"message": "Unauthorized reply"}

        )

        self.assertEqual(response.status_code, 404)

        self.assertFalse(SupportReply.objects.exists())

    def test_owner_can_reply_but_cannot_impersonate_staff(self):

        ticket = self.make_ticket(self.farmer)

        self.client.force_login(self.farmer)

        response = self.client.post(

            self.reply_url(ticket),

            {

                "message": "Additional information",

                "staff_reply": True,

                "is_staff_reply": True

            }

        )

        self.assertEqual(response.status_code, 302)

        reply = SupportReply.objects.get()

        self.assertEqual(reply.author_id, self.farmer.pk)

        self.assertFalse(reply.is_staff_reply)

    def test_admin_can_open_support_dashboard(self):

        self.client.force_login(self.admin)

        response = self.client.get(self.admin_url)

        self.assertEqual(response.status_code, 200)

    def test_ordinary_user_cannot_access_admin_support(self):

        self.client.force_login(self.farmer)

        response = self.client.get(self.admin_url)

        self.assertEqual(response.status_code, 403)

    def test_staff_without_admin_role_cannot_access(self):

        self.farmer.is_staff = True

        self.farmer.save(update_fields=["is_staff"])

        self.client.force_login(self.farmer)

        response = self.client.get(self.admin_url)

        self.assertEqual(response.status_code, 403)

    def test_admin_reply_moves_ticket_to_in_progress(self):

        ticket = self.make_ticket()

        self.client.force_login(self.admin)

        response = self.client.post(

            self.admin_reply_url(ticket),

            {"message": "We are checking your issue."}

        )

        self.assertEqual(response.status_code, 302)

        reply = SupportReply.objects.get()

        self.assertTrue(reply.is_staff_reply)

        ticket.refresh_from_db()

        self.assertEqual(

            ticket.status,

            SupportTicket.Status.IN_PROGRESS

        )

    def test_customer_cannot_change_ticket_status(self):

        ticket = self.make_ticket()

        self.client.force_login(self.farmer)

        response = self.client.post(

            self.status_url(ticket),

            {"status": "resolved"}

        )

        self.assertEqual(response.status_code, 403)

    def test_resolved_ticket_rejects_customer_reply(self):

        ticket = self.make_ticket()

        self.client.force_login(self.admin)

        self.client.post(

            self.status_url(ticket),

            {"status": "resolved"}

        )

        ticket.refresh_from_db()

        self.assertEqual(

            ticket.status,

            SupportTicket.Status.RESOLVED

        )

        self.assertIsNotNone(ticket.resolved_at)

        self.client.force_login(self.farmer)

        self.client.post(

            self.reply_url(ticket),

            {"message": "Another reply"}

        )

        self.assertFalse(SupportReply.objects.exists())

    def test_admin_can_reopen_resolved_ticket(self):

        ticket = self.make_ticket()

        self.client.force_login(self.admin)

        self.client.post(

            self.status_url(ticket),

            {"status": "resolved"}

        )

        self.client.post(

            self.status_url(ticket),

            {"status": "in_progress"}

        )

        ticket.refresh_from_db()

        self.assertEqual(

            ticket.status,

            SupportTicket.Status.IN_PROGRESS

        )

        self.assertIsNone(ticket.resolved_at)

    def test_closed_ticket_cannot_be_reopened(self):

        ticket = self.make_ticket()

        self.client.force_login(self.admin)

        self.client.post(

            self.status_url(ticket),

            {"status": "closed"}

        )

        self.client.post(

            self.status_url(ticket),

            {"status": "open"}

        )

        ticket.refresh_from_db()

        self.assertEqual(

            ticket.status,

            SupportTicket.Status.CLOSED

        )

        self.assertIsNotNone(ticket.closed_at)

    def test_guest_ticket_requires_email_reply(self):

        self.client.post(

            self.contact_url,

            self.guest_data()

        )

        ticket = SupportTicket.objects.get()

        self.client.force_login(self.admin)

        self.client.post(

            self.admin_reply_url(ticket),

            {"message": "Support reply"}

        )

        self.assertFalse(SupportReply.objects.exists())

    def test_public_contact_requires_csrf(self):

        csrf_client = Client(enforce_csrf_checks=True)

        response = csrf_client.post(

            self.contact_url,

            self.guest_data()

        )

        self.assertEqual(response.status_code, 403)

        self.assertFalse(SupportTicket.objects.exists())

    def test_ticket_reply_requires_csrf(self):

        ticket = self.make_ticket()

        csrf_client = Client(enforce_csrf_checks=True)

        csrf_client.force_login(self.farmer)

        response = csrf_client.post(

            self.reply_url(ticket),

            {"message": "Test reply"}

        )

        self.assertEqual(response.status_code, 403)

    def test_status_change_requires_csrf(self):

        ticket = self.make_ticket()

        csrf_client = Client(enforce_csrf_checks=True)

        csrf_client.force_login(self.admin)

        response = csrf_client.post(

            self.status_url(ticket),

            {"status": "resolved"}

        )

        self.assertEqual(response.status_code, 403)

    def test_status_change_requires_post(self):

        ticket = self.make_ticket()

        self.client.force_login(self.admin)

        response = self.client.get(

            self.status_url(ticket)

        )

        self.assertEqual(response.status_code, 405)
    def test_admin_reply_notifies_ticket_owner(self):

        ticket = self.make_ticket()

        self.client.force_login(self.admin)

        self.client.post(

            self.admin_reply_url(ticket),

            {"message": "We are reviewing your issue."}

        )

        self.assertTrue(

            PlatformNotification.objects.filter(

                recipient=self.farmer,

                event_type=PlatformNotification.EventType.SUPPORT_TICKET,

                title="New Support Reply"

            ).exists()

        )

    def test_reply_notification_is_private(self):

        ticket = self.make_ticket()

        self.client.force_login(self.admin)

        self.client.post(

            self.admin_reply_url(ticket),

            {"message": "Support reply"}

        )

        notifications = PlatformNotification.objects.filter(

            event_type=PlatformNotification.EventType.SUPPORT_TICKET

        )

        self.assertEqual(notifications.count(), 1)

        self.assertEqual(

            notifications.first().recipient_id,

            self.farmer.pk

        )

    def test_customer_reply_does_not_notify_self(self):

        ticket = self.make_ticket()

        self.client.force_login(self.farmer)

        self.client.post(

            self.reply_url(ticket),

            {"message": "Additional information"}

        )

        self.assertFalse(

            PlatformNotification.objects.filter(

                event_type=PlatformNotification.EventType.SUPPORT_TICKET

            ).exists()

        )

    def test_status_change_creates_notification(self):

        ticket = self.make_ticket()

        self.client.force_login(self.admin)

        self.client.post(

            self.status_url(ticket),

            {"status": "resolved"}

        )

        self.assertTrue(

            PlatformNotification.objects.filter(

                recipient=self.farmer,

                event_type=PlatformNotification.EventType.SUPPORT_TICKET,

                title="Support Ticket Status Updated"

            ).exists()

        )

    def test_duplicate_status_notification_prevented(self):

        ticket = self.make_ticket()

        self.client.force_login(self.admin)

        for _ in range(2):

            self.client.post(

                self.status_url(ticket),

                {"status": "resolved"}

            )

        self.assertEqual(

            PlatformNotification.objects.filter(

                recipient=self.farmer,

                event_type=PlatformNotification.EventType.SUPPORT_TICKET

            ).count(),

            1

        )

    def test_guest_ticket_does_not_create_notification(self):

        self.client.post(

            self.contact_url,

            self.guest_data()

        )

        ticket = SupportTicket.objects.get()

        self.client.force_login(self.admin)

        self.client.post(

            self.status_url(ticket),

            {"status": "resolved"}

        )

        self.assertFalse(

            PlatformNotification.objects.filter(

                event_type=PlatformNotification.EventType.SUPPORT_TICKET

            ).exists()

        )

    def test_support_notification_opens_dashboard(self):

        ticket = self.make_ticket()

        self.client.force_login(self.admin)

        self.client.post(

            self.admin_reply_url(ticket),

            {"message": "Support reply"}

        )

        notification = PlatformNotification.objects.get(

            recipient=self.farmer,

            event_type=PlatformNotification.EventType.SUPPORT_TICKET

        )

        self.client.force_login(self.farmer)

        response = self.client.post(

            reverse(

                "accounts:notification_open",

                args=[notification.pk]

            )

        )

        self.assertRedirects(

            response,

            self.dashboard_url,

            fetch_redirect_response=False

        )

        notification.refresh_from_db()

        self.assertTrue(notification.is_read)

    def test_invalid_status_change_creates_no_notification(self):

        ticket = self.make_ticket()

        self.client.force_login(self.admin)

        self.client.post(

            self.status_url(ticket),

            {"status": "closed"}

        )

        self.client.post(

            self.status_url(ticket),

            {"status": "open"}

        )

        self.assertEqual(

            PlatformNotification.objects.filter(

                recipient=self.farmer,

                event_type=PlatformNotification.EventType.SUPPORT_TICKET

            ).count(),

            1

        )

    @override_settings(SUPPORT_CREATE_IP_LIMIT=2)
    def test_guest_ticket_rate_limit(self):

        for _ in range(2):

            response = self.client.post(

                self.contact_url,

                self.guest_data()

            )

            self.assertEqual(response.status_code, 302)

        response = self.client.post(

            self.contact_url,

            self.guest_data()

        )

        self.assertEqual(response.status_code, 429)

        self.assertEqual(SupportTicket.objects.count(), 2)

    @override_settings(SUPPORT_CREATE_USER_LIMIT=2)
    def test_registered_ticket_rate_limit(self):

        self.client.force_login(self.farmer)

        for _ in range(2):

            response = self.client.post(

                self.create_url,

                self.ticket_data()

            )

            self.assertEqual(response.status_code, 302)

        response = self.client.post(

            self.create_url,

            self.ticket_data()

        )

        self.assertEqual(response.status_code, 429)

        self.assertEqual(SupportTicket.objects.count(), 2)

    @override_settings(SUPPORT_REPLY_USER_LIMIT=2)
    def test_reply_rate_limit(self):

        ticket = self.make_ticket()

        self.client.force_login(self.farmer)

        for _ in range(2):

            response = self.client.post(

                self.reply_url(ticket),

                {"message": "Test reply"}

            )

            self.assertEqual(response.status_code, 302)

        response = self.client.post(

            self.reply_url(ticket),

            {"message": "Another reply"}

        )

        self.assertEqual(response.status_code, 429)

        self.assertEqual(SupportReply.objects.count(), 2)

    def test_admin_can_search_by_ticket_number(self):

        ticket = self.make_ticket(

            self.farmer,

            "Farmer Support Request"

        )

        self.make_ticket(

            self.buyer,

            "Buyer Support Request"

        )

        self.client.force_login(self.admin)

        response = self.client.get(

            self.admin_url,

            {"q": ticket.ticket_number}

        )

        self.assertContains(response, "Farmer Support Request")

        self.assertNotContains(response, "Buyer Support Request")
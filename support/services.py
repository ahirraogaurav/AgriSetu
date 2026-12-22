from django.core.exceptions import PermissionDenied, ValidationError

from django.db import transaction

from django.utils import timezone

from accounts.models import CustomUser

from .models import SupportTicket, SupportReply
from accounts.models import PlatformNotification

from accounts.services.notification_service import create_notification

# CHECK CUSTOMER ACCESS

def require_support_user(user):

    if not (

        user.is_authenticated

        and user.is_active

        and user.is_email_verified

        and user.role in [

            CustomUser.Role.FARMER,

            CustomUser.Role.BUYER,

            CustomUser.Role.SELLER

        ]

    ):

        raise PermissionDenied


# CHECK ADMINISTRATOR ACCESS

def require_support_admin(user):

    if not (

        user.is_authenticated

        and user.is_active

        and user.is_email_verified

        and user.is_staff

        and user.is_superuser

        and user.role == CustomUser.Role.ADMIN

    ):

        raise PermissionDenied


# CUSTOMER TICKET QUERY

def support_tickets_for_user(user):

    require_support_user(user)

    return SupportTicket.objects.filter(

        user=user

    )


# ADMINISTRATOR TICKET QUERY

def support_tickets_for_admin(user):

    require_support_admin(user)

    return SupportTicket.objects.all()


# CREATE SUPPORT TICKET

@transaction.atomic
def create_support_ticket(*, user=None, data):

    if user is not None:

        require_support_user(user)

        contact_name = (

            user.get_full_name().strip()

            or user.username

        )[:150]

        contact_email = user.email

    else:

        contact_name = data["contact_name"]

        contact_email = data["contact_email"]

    ticket = SupportTicket(

        user=user,

        contact_name=contact_name,

        contact_email=contact_email,

        category=data["category"],

        subject=data["subject"],

        message=data["message"],

        status=SupportTicket.Status.OPEN

    )

    ticket.full_clean()

    ticket.save()

    return ticket


# ADD SUPPORT REPLY

@transaction.atomic
def reply_to_support_ticket(

    user,

    ticket_reference,

    message,

    staff_reply=False

):

    if staff_reply:

        tickets = support_tickets_for_admin(user)

    else:

        tickets = support_tickets_for_user(user)

    ticket = tickets.select_for_update().filter(

        reference=ticket_reference

    ).first()

    if ticket is None:

        raise ValidationError("Support ticket not found.")

    if not ticket.can_reply:

        raise ValidationError(

            "This ticket no longer accepts replies."

        )

    if ticket.is_guest_ticket:

        raise ValidationError(

            "Guest inquiries require a response by email."

        )

    message = message.strip()

    if len(message) < 2 or len(message) > 5000:

        raise ValidationError(

            "Reply must contain between 2 and 5000 characters."

        )

    reply = SupportReply(

        ticket=ticket,

        author=user,

        message=message,

        is_staff_reply=staff_reply

    )

    reply.full_clean()

    reply.save()

    if staff_reply and ticket.status == SupportTicket.Status.OPEN:

        ticket.status = SupportTicket.Status.IN_PROGRESS

    ticket.save(

        update_fields=[

            "status",

            "updated_at"

        ]

    )
    if staff_reply and ticket.user_id:

        recipient = ticket.user

        if recipient.is_active and recipient.is_email_verified:

            create_notification(

                recipient=recipient,

                event_type=PlatformNotification.EventType.SUPPORT_TICKET,

                title="New Support Reply",

                message=(

                    f"AgriSetu Support replied to your ticket "
                    f"{ticket.ticket_number}."

                ),

                destination=PlatformNotification.Destination.SUPPORT_TICKETS,

                event_key=f"support_reply:{reply.pk}"

            )

    return reply


# VALID STATUS TRANSITIONS

STATUS_TRANSITIONS = {

    SupportTicket.Status.OPEN: {

        SupportTicket.Status.IN_PROGRESS,

        SupportTicket.Status.RESOLVED,

        SupportTicket.Status.CLOSED

    },

    SupportTicket.Status.IN_PROGRESS: {

        SupportTicket.Status.OPEN,

        SupportTicket.Status.RESOLVED,

        SupportTicket.Status.CLOSED

    },

    SupportTicket.Status.RESOLVED: {

        SupportTicket.Status.IN_PROGRESS,

        SupportTicket.Status.CLOSED

    },

    SupportTicket.Status.CLOSED: set()

}


# ADMINISTRATOR STATUS CHANGE

@transaction.atomic
def change_support_status(

    user,

    ticket_reference,

    new_status

):

    require_support_admin(user)

    ticket = SupportTicket.objects.select_for_update().filter(

        reference=ticket_reference

    ).first()

    if ticket is None:

        raise ValidationError("Support ticket not found.")

    if new_status == ticket.status:

        return ticket

    allowed_statuses = STATUS_TRANSITIONS.get(

        ticket.status,

        set()

    )

    if new_status not in allowed_statuses:

        raise ValidationError(

            "This status change is not permitted."

        )

    now = timezone.now()

    ticket.status = new_status

    if new_status == SupportTicket.Status.RESOLVED:

        ticket.resolved_at = now

        ticket.closed_at = None

    elif new_status == SupportTicket.Status.CLOSED:

        ticket.closed_at = now

    else:

        ticket.resolved_at = None

        ticket.closed_at = None

    ticket.save(

        update_fields=[

            "status",

            "resolved_at",

            "closed_at",

            "updated_at"

        ]

    )
    if ticket.user_id:

        recipient = ticket.user

        if recipient.is_active and recipient.is_email_verified:

            create_notification(

                recipient=recipient,

                event_type=PlatformNotification.EventType.SUPPORT_TICKET,

                title="Support Ticket Status Updated",

                message=(

                    f"Your support ticket {ticket.ticket_number} "
                    f"is now {ticket.get_status_display().lower()}."

                ),

                destination=PlatformNotification.Destination.SUPPORT_TICKETS,

                event_key=(

                    f"support_status:{ticket.pk}:"

                    f"{ticket.status}:"

                    f"{ticket.updated_at.isoformat()}"

                )

            )

    return ticket
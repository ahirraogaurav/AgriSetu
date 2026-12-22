from datetime import timedelta

from django.core.exceptions import ValidationError
from accounts.models import PlatformNotification

from accounts.services.notification_service import create_notification
from django.db import transaction
from .block_service import (
    is_blocked_between,
    validate_no_block
)
from django.db.models import Q

from django.utils import timezone

from .models import (
    CommunityProfile,
    CommunityConnection,
)

from .services import (
    get_community_layout,
    COMMUNITY_ROLES,
)


REQUEST_COOLDOWN_DAYS = 7


def get_member_profile(user):

    get_community_layout(user)

    profile = CommunityProfile.objects.filter(

        user=user

    ).first()

    if profile is None:

        raise ValidationError(

            "Please create your community profile first."

        )

    return profile


def lock_profiles(profile_ids):

    return {

        profile.pk: profile

        for profile in CommunityProfile.objects.select_for_update().filter(

            pk__in=profile_ids

        ).order_by("pk")

    }


def is_available_member(profile):

    return (

        profile.is_visible

        and profile.user.is_active

        and profile.user.role in COMMUNITY_ROLES

    )
def notify_connection_request(connection, target_profile):

    return create_notification(

        recipient=target_profile.user,

        event_type=PlatformNotification.EventType.CONNECTION_REQUEST,

        title="New Connection Request",

        message="A community member has sent you a connection request.",

        destination=PlatformNotification.Destination.CONNECTIONS,

        event_key=(

            f"connection_request:{connection.pk}:"

            f"{connection.updated_at.isoformat()}"

        )

    )

@transaction.atomic
def send_connection_request(sender, target_profile_id):

    sender_profile = get_member_profile(sender)

    if sender_profile.pk == target_profile_id:

        raise ValidationError(
            "You cannot connect with yourself."
        )

    low_id, high_id = sorted([
        sender_profile.pk,
        target_profile_id
    ])

    profiles = lock_profiles([low_id, high_id])

    sender_profile = profiles.get(sender_profile.pk)

    target_profile = profiles.get(target_profile_id)

    if sender_profile is None or target_profile is None:

        raise ValidationError(
            "Community member not found."
        )

    if not is_available_member(sender_profile):

        raise ValidationError(
            "Enable your community profile visibility first."
        )

    if not is_available_member(target_profile):

        raise ValidationError(
            "This member is not available."
        )

    # BLOCKING RESTRICTION

    validate_no_block(

        sender_profile.user,

        target_profile.user

    )

    if not target_profile.allow_connection_requests:

        raise ValidationError(
            "This member is not accepting connection requests."
        )

    connection, created = (

        CommunityConnection.objects.select_for_update().get_or_create(

            member_low_id=low_id,

            member_high_id=high_id,

            defaults={

                "requested_by": sender_profile,

                "status": CommunityConnection.Status.PENDING

            }

        )

    )

    if created:

        notify_connection_request(

            connection,

            target_profile

        )

        return connection

    if connection.status == CommunityConnection.Status.ACCEPTED:

        raise ValidationError(
            "You are already connected with this member."
        )

    if connection.status == CommunityConnection.Status.PENDING:

        raise ValidationError(
            "A connection request is already pending."
        )

    available_after = (

        connection.updated_at

        + timedelta(days=REQUEST_COOLDOWN_DAYS)

    )

    if timezone.now() < available_after:

        raise ValidationError(
            "Please wait before sending another connection request."
        )

    connection.requested_by = sender_profile

    connection.status = CommunityConnection.Status.PENDING

    connection.save(update_fields=[

        "requested_by",

        "status",

        "updated_at"

    ])

    notify_connection_request(

        connection,

        target_profile

    )

    return connection

@transaction.atomic
def change_connection_status(user, connection_id, action):

    profile = get_member_profile(user)

    connection = CommunityConnection.objects.filter(

        Q(member_low=profile) |

        Q(member_high=profile),

        pk=connection_id

    ).first()

    if connection is None:

        raise ValidationError(
            "Connection not found."
        )

    profiles = lock_profiles([

        connection.member_low_id,

        connection.member_high_id

    ])

    if len(profiles) != 2:

        raise ValidationError(
            "Connection members are no longer available."
        )

    connection = CommunityConnection.objects.select_for_update().filter(

        Q(member_low=profile) |

        Q(member_high=profile),

        pk=connection_id

    ).first()

    if connection is None:

        raise ValidationError(
            "Connection not found."
        )

    old_status = connection.status

    is_sender = (
        connection.requested_by_id == profile.pk
    )

    is_recipient = (
        connection.recipient_id == profile.pk
    )


    # ACCEPT CONNECTION REQUEST

    if action == "accept":

        if (

            old_status != CommunityConnection.Status.PENDING

            or not is_recipient

        ):

            raise ValidationError(
                "You cannot accept this request."
            )

        if not all(

            is_available_member(member)

            for member in profiles.values()

        ):

            raise ValidationError(
                "One of the community profiles is unavailable."
            )

        validate_no_block(

            profiles[connection.member_low_id].user,

            profiles[connection.member_high_id].user

        )

        new_status = CommunityConnection.Status.ACCEPTED


    # DECLINE CONNECTION REQUEST

    elif action == "decline":

        if (

            old_status != CommunityConnection.Status.PENDING

            or not is_recipient

        ):

            raise ValidationError(
                "You cannot decline this request."
            )

        new_status = CommunityConnection.Status.DECLINED


    # CANCEL CONNECTION REQUEST

    elif action == "cancel":

        if (

            old_status != CommunityConnection.Status.PENDING

            or not is_sender

        ):

            raise ValidationError(
                "You cannot withdraw this request."
            )

        new_status = CommunityConnection.Status.CANCELLED


    # REMOVE CONNECTION

    elif action == "remove":

        if old_status != CommunityConnection.Status.ACCEPTED:

            raise ValidationError(
                "This connection is not active."
            )

        new_status = CommunityConnection.Status.REMOVED


    # INVALID ACTION

    else:

        raise ValidationError(
            "Invalid connection action."
        )


    # UPDATE CONNECTION STATUS

    updated = CommunityConnection.objects.filter(

        pk=connection.pk,

        status=old_status

    ).update(

        status=new_status,

        updated_at=timezone.now()

    )

    if updated != 1:

        raise ValidationError(
            "Connection status has changed. Please try again."
        )

    connection.refresh_from_db()

    if action == "accept":

        create_notification(

            recipient=connection.requested_by.user,

            event_type=PlatformNotification.EventType.CONNECTION_ACCEPTED,

            title="Connection Accepted",

            message="A community member has accepted your connection request. You can now start a private conversation.",

            destination=PlatformNotification.Destination.CONNECTIONS,

            event_key=(

                f"connection_accepted:{connection.pk}:"

                f"{connection.updated_at.isoformat()}"

            )

        )

    return connection
def get_connection_actions(connection, profile, other_profile):

    actions = []

    if connection.status == CommunityConnection.Status.PENDING:

        if connection.requested_by_id == profile.pk:

            actions.append({

                "value": "cancel",

                "label": "Withdraw Request",

                "css": "btn-outline-danger"

            })

        else:

            if (

                is_available_member(profile)

                and is_available_member(other_profile)

                and not is_blocked_between(
                    profile.user,
                    other_profile.user
                )

                ):

                actions.append({

                    "value": "accept",

                    "label": "Accept",

                    "css": "community-action-primary"

                })

            actions.append({

                "value": "decline",

                "label": "Decline",

                "css": "btn-outline-danger"

            })

    elif connection.status == CommunityConnection.Status.ACCEPTED:

        actions.append({

            "value": "remove",

            "label": "Remove Connection",

            "css": "btn-outline-danger"

        })

    return actions


def get_connection_controls(user, target_profile):

    profile = CommunityProfile.objects.filter(

        user=user

    ).first()

    controls = {

        "can_send": False,

        "needs_profile": profile is None,

        "message": "",

        "connection_id": None,

        "actions": [],
        "can_message": False,

    }

    if profile is None:

        controls["message"] = (

            "Create your community profile first."

        )

        return controls

    if profile.pk == target_profile.pk:

        controls["message"] = "This is your own profile."

        return controls
    if is_blocked_between(
        user,
        target_profile.user
    ):

        controls["message"] = (
            "Connection requests are unavailable."
        )

        return controls

    low_id, high_id = sorted([

        profile.pk,

        target_profile.pk

    ])

    connection = CommunityConnection.objects.filter(

        member_low_id=low_id,

        member_high_id=high_id

    ).first()

    if connection:

        controls["connection_id"] = connection.pk

        controls["actions"] = get_connection_actions(

            connection,

            profile,

            target_profile

        )

        if connection.status == CommunityConnection.Status.ACCEPTED:

            controls["message"] = "You are connected."

            controls["can_message"] = (

                is_available_member(profile)

                and is_available_member(target_profile)

                and not is_blocked_between(
                    profile.user,
                    target_profile.user
                )

            )

            return controls

        if connection.status == CommunityConnection.Status.PENDING:

            controls["message"] = "Connection request pending."

            return controls

        available_after = (

            connection.updated_at

            + timedelta(days=REQUEST_COOLDOWN_DAYS)

        )

        if timezone.now() < available_after:

            controls["message"] = (

                "Please wait before sending another request."

            )

            return controls

    if not is_available_member(profile):

        controls["message"] = (

            "Enable your community profile visibility to connect."

        )

        return controls

    if not is_available_member(target_profile):

        controls["message"] = "This member is unavailable."

        return controls

    if not target_profile.allow_connection_requests:

        controls["message"] = (

            "This member is not accepting connection requests."

        )

        return controls

    controls["can_send"] = True

    return controls
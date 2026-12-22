from django.core.exceptions import (

    ValidationError,

    PermissionDenied

)

from django.db import transaction

from django.shortcuts import get_object_or_404

from django.utils import timezone

from accounts.models import PlatformNotification


@transaction.atomic
def create_notification(

    recipient,

    event_type,

    title,

    message,

    destination=PlatformNotification.Destination.NONE,

    event_key=""

):

    if not recipient.pk:

        raise ValidationError(

            "Invalid notification recipient."

        )

    if not recipient.is_active:

        return None

    if event_type not in PlatformNotification.EventType.values:

        raise ValidationError(

            "Invalid notification type."

        )

    if destination not in PlatformNotification.Destination.values:

        raise ValidationError(

            "Invalid notification destination."

        )

    title = title.strip()

    message = message.strip()

    event_key = event_key.strip()

    if not title or len(title) > 120:

        raise ValidationError(

            "Invalid notification title."

        )

    if not message or len(message) > 500:

        raise ValidationError(

            "Invalid notification message."

        )

    if len(event_key) > 160:

        raise ValidationError(

            "Invalid notification event key."

        )

    if event_key:

        notification, created = (

            PlatformNotification.objects.get_or_create(

                recipient=recipient,

                event_key=event_key,

                defaults={

                    "event_type": event_type,

                    "title": title,

                    "message": message,

                    "destination": destination

                }

            )

        )

        return notification

    return PlatformNotification.objects.create(

        recipient=recipient,

        event_type=event_type,

        title=title,

        message=message,

        destination=destination

    )


def get_user_notifications(user):

    if not (

        user.is_authenticated

        and user.is_active

    ):

        raise PermissionDenied

    return PlatformNotification.objects.filter(

        recipient=user

    ).order_by(

        "-created_at",

        "-pk"

    )


def get_unread_notification_count(user):

    return get_user_notifications(user).filter(

        read_at__isnull=True

    ).count()


@transaction.atomic
def mark_notification_read(user, notification_id):

    notification = get_object_or_404(

        get_user_notifications(user).select_for_update(),

        pk=notification_id

    )

    if notification.read_at is None:

        notification.read_at = timezone.now()

        notification.save(

            update_fields=["read_at"]

        )

    return notification


@transaction.atomic
def mark_all_notifications_read(user):

    return get_user_notifications(user).filter(

        read_at__isnull=True

    ).update(

        read_at=timezone.now()

    )
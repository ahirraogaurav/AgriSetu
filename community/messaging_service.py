from django.db import transaction

from django.db.models import Q, Count

from django.core.exceptions import ValidationError

from django.shortcuts import get_object_or_404

from django.utils import timezone

from .models import (

    CommunityConnection,

    CommunityConversation,

    CommunityDirectMessage

)

from .connection_service import (

    get_member_profile,

    lock_profiles,

    is_available_member

)

from .block_service import (

    is_blocked_between,

    validate_no_block

)


# CONVERSATION ACCESS


def conversations_for_profile(profile):

    return CommunityConversation.objects.filter(

        Q(connection__member_low=profile)

        |

        Q(connection__member_high=profile)

    )


def get_private_conversation(user, conversation_id):

    profile = get_member_profile(user)

    return get_object_or_404(

        conversations_for_profile(profile).select_related(

            "connection__member_low__user",

            "connection__member_high__user"

        ),

        pk=conversation_id

    )


def get_private_conversations(user):

    profile = get_member_profile(user)

    return conversations_for_profile(profile).select_related(

        "connection__member_low__user",

        "connection__member_high__user"

    ).annotate(

        unread_count=Count(

            "messages",

            filter=(

                Q(
                    messages__read_at__isnull=True,
                    messages__deleted_at__isnull=True
                )

                &

                ~Q(messages__sender=profile)

            )

        )

    ).order_by("-updated_at")


# START PRIVATE CONVERSATION


@transaction.atomic
def start_private_conversation(user, target_profile_id):

    profile = get_member_profile(user)

    if profile.pk == target_profile_id:

        raise ValidationError(

            "You cannot start a conversation with yourself."

        )

    low_id, high_id = sorted([

        profile.pk,

        target_profile_id

    ])

    profiles = lock_profiles([low_id, high_id])

    if len(profiles) != 2:

        raise ValidationError(

            "Community member not found."

        )

    sender_profile = profiles[profile.pk]

    target_profile = profiles[target_profile_id]

    if not (

        is_available_member(sender_profile)

        and is_available_member(target_profile)

    ):

        raise ValidationError(

            "This conversation is unavailable."

        )

    validate_no_block(

        sender_profile.user,

        target_profile.user

    )

    connection = CommunityConnection.objects.select_for_update().filter(

        member_low_id=low_id,

        member_high_id=high_id,

        status=CommunityConnection.Status.ACCEPTED

    ).first()

    if connection is None:

        raise ValidationError(

            "An accepted connection is required to start messaging."

        )

    conversation, created = (

        CommunityConversation.objects.get_or_create(

            connection=connection

        )

    )

    return conversation


# CHECK MESSAGING PERMISSIONS


def can_send_private_message(user, conversation_id):

    conversation = get_private_conversation(

        user,

        conversation_id

    )

    connection = conversation.connection

    if connection.status != CommunityConnection.Status.ACCEPTED:

        return False

    first = connection.member_low

    second = connection.member_high

    if not (

        is_available_member(first)

        and is_available_member(second)

    ):

        return False

    return not is_blocked_between(

        first.user,

        second.user

    )


# LOCK CONVERSATION FOR MESSAGE SENDING


def lock_private_conversation(user, conversation_id):

    profile = get_member_profile(user)

    initial = get_object_or_404(

        conversations_for_profile(profile).values(

            "connection_id",

            "connection__member_low_id",

            "connection__member_high_id"

        ),

        pk=conversation_id

    )

    profiles = lock_profiles([

        initial["connection__member_low_id"],

        initial["connection__member_high_id"]

    ])

    if len(profiles) != 2:

        raise ValidationError(

            "Conversation members are unavailable."

        )

    connection = get_object_or_404(

        CommunityConnection.objects.select_for_update().filter(

            Q(member_low_id=profile.pk)

            |

            Q(member_high_id=profile.pk)

        ),

        pk=initial["connection_id"]

    )

    if set(profiles) != {

        connection.member_low_id,

        connection.member_high_id

    }:

        raise ValidationError(

            "Conversation participants have changed."

        )

    conversation = get_object_or_404(

        CommunityConversation.objects.select_for_update(),

        pk=conversation_id,

        connection=connection

    )

    return conversation, connection, profiles, profiles[profile.pk]


# SEND MESSAGE


@transaction.atomic
def send_direct_message(user, conversation_id, content):

    if not isinstance(content, str):

        raise ValidationError(

            "Invalid message content."

        )

    content = content.strip()

    if not content:

        raise ValidationError(

            "Message cannot be empty."

        )

    if len(content) > 2000:

        raise ValidationError(

            "Message cannot exceed 2000 characters."

        )

    conversation, connection, profiles, sender = (

        lock_private_conversation(

            user,

            conversation_id

        )

    )

    if connection.status != CommunityConnection.Status.ACCEPTED:

        raise ValidationError(

            "An active connection is required to send messages."

        )

    first = profiles[connection.member_low_id]

    second = profiles[connection.member_high_id]

    if not (

        is_available_member(first)

        and is_available_member(second)

    ):

        raise ValidationError(

            "This conversation is unavailable."

        )

    validate_no_block(

        first.user,

        second.user

    )

    message = CommunityDirectMessage.objects.create(

        conversation=conversation,

        sender=sender,

        content=content

    )

    conversation.last_message_at = message.created_at

    conversation.save(

        update_fields=[

            "last_message_at",

            "updated_at"

        ]

    )

    return message


# CONVERSATION HISTORY


def get_conversation_messages(user, conversation_id):

    conversation = get_private_conversation(

        user,

        conversation_id

    )

    return CommunityDirectMessage.objects.filter(

        conversation=conversation,

        deleted_at__isnull=True

    ).select_related(

        "sender"

    ).order_by(

        "created_at",

        "pk"

    )


# MARK MESSAGES AS READ


@transaction.atomic
def mark_conversation_read(

    user,
    conversation_id,
    through_message_id

):

    profile = get_member_profile(user)

    conversation = get_private_conversation(

        user,
        conversation_id

    )

    if (

        isinstance(through_message_id, bool)

        or not isinstance(through_message_id, int)

        or through_message_id <= 0

    ):

        raise ValidationError(

            "Invalid message reference."

        )

    valid_reference = CommunityDirectMessage.objects.filter(

        conversation=conversation,

        pk=through_message_id

    ).exists()

    if not valid_reference:

        raise ValidationError(

            "Invalid message reference."

        )

    return CommunityDirectMessage.objects.filter(

        conversation=conversation,

        pk__lte=through_message_id,

        read_at__isnull=True,

        deleted_at__isnull=True

    ).exclude(

        sender=profile

    ).update(

        read_at=timezone.now()

    )

# DELETE OWN MESSAGE


@transaction.atomic
def delete_direct_message(user, conversation_id, message_id):

    profile = get_member_profile(user)

    conversation = get_private_conversation(

        user,

        conversation_id

    )

    message = get_object_or_404(

        CommunityDirectMessage.objects.select_for_update(),

        pk=message_id,

        conversation=conversation,

        sender=profile

    )

    if message.deleted_at is None:

        message.deleted_at = timezone.now()

        message.save(

            update_fields=["deleted_at"]

        )

    return message


# TOTAL UNREAD MESSAGES


def get_unread_message_count(user):

    profile = get_member_profile(user)

    return CommunityDirectMessage.objects.filter(

        Q(conversation__connection__member_low=profile)

        |

        Q(conversation__connection__member_high=profile),

        read_at__isnull=True,

        deleted_at__isnull=True

    ).exclude(

        sender=profile

    ).count()
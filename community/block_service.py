from django.db import transaction

from django.db.models import Q

from django.core.exceptions import (
    ValidationError,
    PermissionDenied
)

from django.shortcuts import get_object_or_404

from django.utils import timezone

from accounts.models import CustomUser

from .models import (
    CommunityBlock,
    CommunityConnection,
    CommunityProfile
)


COMMUNITY_ROLES = [

    CustomUser.Role.FARMER,

    CustomUser.Role.BUYER,

    CustomUser.Role.SELLER

]


def require_community_user(user):

    if not (
        user.is_authenticated
        and user.is_active
        and user.role in COMMUNITY_ROLES
    ):

        raise PermissionDenied


def is_blocked_between(first_user, second_user):

    return CommunityBlock.objects.filter(

        Q(
            blocker=first_user,
            blocked=second_user
        )

        |

        Q(
            blocker=second_user,
            blocked=first_user
        )

    ).exists()


def validate_no_block(first_user, second_user):

    if is_blocked_between(first_user, second_user):

        raise ValidationError(
            "This interaction is not available."
        )


@transaction.atomic
def block_user(user, target_user_id):

    require_community_user(user)

    target_user = get_object_or_404(

        CustomUser.objects.filter(
            is_active=True,
            role__in=COMMUNITY_ROLES
        ),

        pk=target_user_id

    )

    if user.pk == target_user.pk:

        raise ValidationError(
            "You cannot block yourself."
        )

    profiles = list(

        CommunityProfile.objects.select_for_update().filter(

            user_id__in=[user.pk, target_user.pk]

        ).order_by("pk")

    )

    if len(profiles) != 2:

        raise ValidationError(
            "Community profiles are required."
        )

    member_low = profiles[0]

    member_high = profiles[1]

    block, created = CommunityBlock.objects.get_or_create(

        blocker=user,

        blocked=target_user

    )

    connections = CommunityConnection.objects.filter(

        member_low=member_low,

        member_high=member_high

    )

    connections.filter(

        status=CommunityConnection.Status.PENDING

    ).update(

        status=CommunityConnection.Status.CANCELLED,

        updated_at=timezone.now()

    )

    connections.filter(

        status=CommunityConnection.Status.ACCEPTED

    ).update(

        status=CommunityConnection.Status.REMOVED,

        updated_at=timezone.now()

    )

    return block


@transaction.atomic
def unblock_user(user, target_user_id):

    require_community_user(user)

    list(

        CommunityProfile.objects.select_for_update().filter(

            user_id__in=[user.pk, target_user_id]

        ).order_by("pk")

    )

    CommunityBlock.objects.filter(

        blocker=user,

        blocked_id=target_user_id

    ).delete()


def get_blocked_users(user):

    require_community_user(user)

    return CommunityBlock.objects.filter(

        blocker=user

    ).select_related(

        "blocked"

    ).order_by("-created_at")

def exclude_blocked_users(
    queryset,
    user,
    user_field,
    scope=None
):

    require_community_user(user)

    outgoing_blocks = CommunityBlock.objects.filter(

        blocker_id=user.pk

    ).values("blocked_id")

    incoming_blocks = CommunityBlock.objects.filter(

        blocked_id=user.pk

    ).values("blocker_id")

    blocked_filter = (

        Q(
            **{
                f"{user_field}__in": outgoing_blocks
            }
        )

        |

        Q(
            **{
                f"{user_field}__in": incoming_blocks
            }
        )

    )

    if scope is not None:

        blocked_filter = scope & blocked_filter

    return queryset.exclude(blocked_filter)
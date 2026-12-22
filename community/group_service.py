from django.db import transaction
from django.db.models import Q
from django.core.exceptions import ValidationError
from accounts.models import PlatformNotification

from accounts.services.notification_service import create_notification
from accounts.models import CustomUser
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import (
    CommunityProfile,
    CommunityGroup,
    GroupMembership,
    CommunityConnection,
)
from .models import (

    CommunityGroup,

    CommunityProfile,

    GroupMembership

)

from .services import (

    get_community_layout,

    COMMUNITY_ROLES

)


MINIMUM_FARMERS = 3


def member_group_ids(user):

    get_community_layout(user)

    return GroupMembership.objects.filter(

        member__user=user,

        status=GroupMembership.Status.ACCEPTED,

        group__is_archived=False

    ).values("group_id")


def group_farmer_count(group):

    return GroupMembership.objects.filter(

        group=group,

        status=GroupMembership.Status.ACCEPTED,

        member__user__role=CustomUser.Role.FARMER,

        member__user__is_active=True

    ).count()


def group_is_active(group):

    return (

        not group.is_archived

        and group_farmer_count(group) >= MINIMUM_FARMERS

    )


@transaction.atomic
def create_community_group(user, name, description=""):

    get_community_layout(user)

    profile = CommunityProfile.objects.filter(

        user=user,

        is_visible=True

    ).first()

    if profile is None:

        raise ValidationError(

            "Enable your community profile before creating a group."

        )

    name = str(name or "").strip()

    description = str(description or "").strip()

    if not 3 <= len(name) <= 100:

        raise ValidationError(

            "Group name must contain 3 to 100 characters."

        )

    if len(description) > 500:

        raise ValidationError(

            "Group description cannot exceed 500 characters."

        )

    group = CommunityGroup.objects.create(

        name=name,

        description=description,

        created_by=profile

    )

    GroupMembership.objects.create(

        group=group,

        member=profile,

        status=GroupMembership.Status.ACCEPTED

    )

    return group


def get_group_publishing_profile(user, group):

    get_community_layout(user)

    membership = GroupMembership.objects.filter(

        group=group,

        group__is_archived=False,

        member__user=user,

        member__is_visible=True,

        status=GroupMembership.Status.ACCEPTED

    ).select_related("member").first()

    if membership is None:

        raise ValidationError(

            "Only eligible group members can publish here."

        )

    if not group_is_active(group):

        raise ValidationError(

            "The group needs at least three active farmer members."

        )

    return membership.member
@transaction.atomic
def invite_group_member(user, group_id, profile_id):

    group, manager = lock_managed_group(
        user,
        group_id
    )

    target = CommunityProfile.objects.filter(
        pk=profile_id,
        is_visible=True,
        user__is_active=True,
        user__role__in=[
            CustomUser.Role.FARMER,
            CustomUser.Role.BUYER,
            CustomUser.Role.SELLER,
        ]
    ).first()

    if target is None:
        raise ValidationError(
            "Member is not available."
        )

    if target.user_id == user.pk:
        raise ValidationError(
            "You are already a group member."
        )

    member_low, member_high = sorted([
        manager.member_id,
        target.pk
    ])

    connected = CommunityConnection.objects.filter(
        member_low_id=member_low,
        member_high_id=member_high,
        status=CommunityConnection.Status.ACCEPTED
    ).exists()

    if not connected:
        raise ValidationError(
            "Connect with this member before inviting them."
        )

    membership, created = GroupMembership.objects.get_or_create(
        group=group,
        member=target,
        defaults={
            "status": GroupMembership.Status.INVITED,
            "is_admin": False
        }
    )

    if not created:

        if membership.status == GroupMembership.Status.ACCEPTED:
            raise ValidationError(
                "This user is already a group member."
            )

        if membership.status == GroupMembership.Status.INVITED:
            raise ValidationError(
                "An invitation has already been sent."
            )

        membership.status = GroupMembership.Status.INVITED

        membership.is_admin = False

        membership.save(
            update_fields=[
                "status",
                "is_admin",
                "updated_at"
            ]
        )

    # Notify both newly invited and reinvited members.

    create_notification(
        recipient=target.user,
        event_type=PlatformNotification.EventType.GROUP_INVITATION,
        title="New Group Invitation",
        message=(
            "You have received an invitation to join "
            "a private agricultural community group."
        ),
        destination=PlatformNotification.Destination.GROUPS,
        event_key=(
            f"group_invitation:{membership.pk}:"
            f"{membership.updated_at.isoformat()}"
        )
    )

    return membership
@transaction.atomic
def respond_to_group_invitation(user, membership_id, action):

    get_community_layout(user)

    if action not in ["accept", "decline"]:
        raise ValidationError(
            "Invalid action."
        )

    invitation = GroupMembership.objects.filter(
        pk=membership_id,
        member__user=user
    ).first()

    if invitation is None:
        raise ValidationError(
            "Invitation not found."
        )

    group = CommunityGroup.objects.select_for_update().get(
        pk=invitation.group_id
    )

    membership = GroupMembership.objects.select_for_update().get(
        pk=invitation.pk
    )

    if membership.status != GroupMembership.Status.INVITED:
        raise ValidationError(
            "This invitation is no longer pending."
        )

    if action == "accept":

        if group.is_archived:
            raise ValidationError(
                "This group is no longer available."
            )

        if not membership.member.is_visible:
            raise ValidationError(
                "Enable your community profile first."
            )

        membership.status = GroupMembership.Status.ACCEPTED

    else:

        membership.status = GroupMembership.Status.DECLINED

    # Save both accepted and declined invitations.

    membership.save(
        update_fields=[
            "status",
            "updated_at"
        ]
    )

    # Notify the group creator when a member joins.

    if action == "accept":

        create_notification(
            recipient=group.created_by.user,
            event_type=PlatformNotification.EventType.GROUP_MEMBERSHIP,
            title="New Group Member",
            message=(
                "An invited community member has accepted "
                "an invitation to your group."
            ),
            destination=PlatformNotification.Destination.GROUPS,
            event_key=(
                f"group_joined:{membership.pk}:"
                f"{membership.updated_at.isoformat()}"
            )
        )

    return membership
@transaction.atomic
def leave_community_group(user, group_id):

    get_community_layout(user)

    group = CommunityGroup.objects.select_for_update().filter(

        pk=group_id

    ).first()

    if group is None:

        raise ValidationError("Group not found.")

    if group.created_by.user_id == user.pk:

        raise ValidationError(
            "The group creator cannot leave the group."
        )

    membership = GroupMembership.objects.select_for_update().filter(

        group=group,

        member__user=user,

        status=GroupMembership.Status.ACCEPTED

    ).first()

    if membership is None:

        raise ValidationError(
            "You are not a member of this group."
        )

    
    membership.status = GroupMembership.Status.LEFT

    membership.is_admin = False

    membership.save(

        update_fields=["status", "is_admin", "updated_at"]

    )

    return membership
def lock_owned_group(user, group_id):

    get_community_layout(user)

    group = CommunityGroup.objects.select_for_update().filter(

        pk=group_id,

        created_by__user=user,

        is_archived=False

    ).first()

    if group is None:

        raise ValidationError(
            "You cannot manage this group."
        )

    if not GroupMembership.objects.filter(

        group=group,

        member=group.created_by,

        status=GroupMembership.Status.ACCEPTED

    ).exists():

        raise ValidationError(
            "Group membership is required."
        )

    return group


@transaction.atomic
def update_community_group(user, group_id, name, description=""):

    group, manager = lock_managed_group(

    user,

    group_id

    )

    name = name.strip()

    description = description.strip()

    if not 3 <= len(name) <= 100:

        raise ValidationError(

            "Group name must contain 3 to 100 characters."

        )

    if len(description) > 500:

        raise ValidationError(

            "Description cannot exceed 500 characters."

        )

    group.name = name

    group.description = description

    group.save(

        update_fields=[

            "name",

            "description",

            "updated_at"

        ]

    )

    return group


@transaction.atomic
def remove_group_member(user, group_id, membership_id):

    group, manager = lock_managed_group(

        user,

        group_id

    )

    membership = GroupMembership.objects.select_for_update().filter(

        pk=membership_id,

        group=group,

        status=GroupMembership.Status.ACCEPTED

    ).first()

    if membership is None:

        raise ValidationError(

            "Group member not found."

        )

    if membership.member_id == group.created_by_id:

        raise ValidationError(

            "The group creator cannot be removed."

        )

    if (

        membership.is_admin

        and manager.member_id != group.created_by_id

    ):

        raise ValidationError(

            "Only the group creator can remove another admin."

        )

    membership.status = GroupMembership.Status.LEFT

    membership.is_admin = False

    membership.save(

        update_fields=[

            "status",

            "is_admin",

            "updated_at"

        ]

    )

    return membership
def group_manager_ids(user):

    get_community_layout(user)

    return GroupMembership.objects.filter(

        member__user=user,

        status=GroupMembership.Status.ACCEPTED,

        group__is_archived=False

    ).filter(

        Q(is_admin=True)

        |

        Q(group__created_by__user=user)

    ).values("group_id")
def lock_managed_group(user, group_id):

    get_community_layout(user)

    group = CommunityGroup.objects.select_for_update().filter(

        pk=group_id,

        is_archived=False

    ).first()

    if group is None:

        raise ValidationError(
            "Group not found."
        )

    membership = GroupMembership.objects.filter(

        group=group,

        member__user=user,

        status=GroupMembership.Status.ACCEPTED

    ).first()

    if membership is None:

        raise ValidationError(
            "Group membership is required."
        )

    is_owner = (

        membership.member_id == group.created_by_id

    )

    if not is_owner and not membership.is_admin:

        raise ValidationError(

            "You do not have group management permission."

        )

    return group, membership
@transaction.atomic
def set_group_admin(user, group_id, membership_id, make_admin):

    group = lock_owned_group(

        user,

        group_id

    )

    membership = GroupMembership.objects.select_for_update().filter(

        pk=membership_id,

        group=group,

        status=GroupMembership.Status.ACCEPTED

    ).first()

    if membership is None:

        raise ValidationError(

            "Accepted group member not found."

        )

    if membership.member_id == group.created_by_id:

        raise ValidationError(

            "The group creator's permissions cannot be changed."

        )

    if make_admin and not membership.member.user.is_active:

        raise ValidationError(

            "An inactive account cannot become an admin."

        )

    if membership.is_admin == make_admin:

        return membership

    membership.is_admin = make_admin

    membership.save(

        update_fields=["is_admin", "updated_at"]

    )

    if make_admin:

        title = "Group Admin Permission Granted"

        message = (

            "You have been appointed as an administrator "
            "of a community group."

        )

    else:

        title = "Group Admin Permission Removed"

        message = (

            "Your administrator permission has been removed. "
            "You are still a group member."

        )

    create_notification(

        recipient=membership.member.user,

        event_type=PlatformNotification.EventType.GROUP_MEMBERSHIP,

        title=title,

        message=message,

        destination=PlatformNotification.Destination.GROUPS,

        event_key=(

            f"group_admin:{membership.pk}:"

            f"{membership.updated_at.isoformat()}"

        )

    )

    return membership
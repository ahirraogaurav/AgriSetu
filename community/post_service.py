from django.core.exceptions import (
    PermissionDenied,
    ValidationError
)
from .block_service import exclude_blocked_users
from django.db import transaction

from django.db.models import (
    Q,
    Count,
    Exists,
    OuterRef
)

from django.shortcuts import get_object_or_404

from .models import (
    CommunityProfile,
    CommunityPost,
    CommunityPostLike,
    CommunityGroup
)

from .services import (
    COMMUNITY_ROLES,
    get_community_layout
)

from .group_service import member_group_ids


def public_posts(user=None):

    posts = CommunityPost.objects.filter(

        group__isnull=True,

        status=CommunityPost.Status.PUBLISHED,

        author__is_visible=True,

        author__user__is_active=True,

        author__user__role__in=COMMUNITY_ROLES

    ).select_related(

        "author",

        "author__user"

    )

    if user is not None:

        posts = exclude_blocked_users(

            queryset=posts,

            user=user,

            user_field="author__user_id"

        )

    return posts


def own_posts(user):

    get_community_layout(user)

    allowed_groups = member_group_ids(user)

    return CommunityPost.objects.filter(

        author__user=user

    ).filter(

        Q(group__isnull=True)

        |

        Q(group_id__in=allowed_groups)

    ).exclude(

        status=CommunityPost.Status.DELETED

    ).select_related(

        "author",

        "author__user",

        "group"

    )


def posts_accessible_to_user(user):

    get_community_layout(user)

    allowed_groups = member_group_ids(user)

    allowed_scope = (

        Q(group__isnull=True)

        |

        Q(group_id__in=allowed_groups)

    )

    visible_posts = Q(

        status=CommunityPost.Status.PUBLISHED,

        author__is_visible=True,

        author__user__is_active=True,

        author__user__role__in=COMMUNITY_ROLES

    )

    posts = CommunityPost.objects.filter(

        allowed_scope

    ).filter(

        Q(author__user=user)

        |

        visible_posts

    ).exclude(

        status=CommunityPost.Status.DELETED

    ).select_related(

        "author",

        "author__user",

        "group"

    )

    return exclude_blocked_users(

        queryset=posts,

        user=user,

        user_field="author__user_id",

        scope=Q(group__isnull=True)

    )

def group_posts(user, group):

    get_community_layout(user)

    if not member_group_ids(user).filter(

        group_id=group.pk

    ).exists():

        raise PermissionDenied

    return posts_accessible_to_user(user).filter(

        group=group

    )


def get_publishing_profile(user):

    get_community_layout(user)

    profile = CommunityProfile.objects.filter(

        user=user,

        is_visible=True

    ).first()

    if profile is None:

        raise ValidationError(

            "Create a visible community profile before publishing."

        )

    return profile

def with_post_likes(posts, user):

    return posts.annotate(

        like_count=Count(

            "likes",

            distinct=True

        ),

        liked_by_user=Exists(

            CommunityPostLike.objects.filter(

                post_id=OuterRef("pk"),

                user=user

            )

        )

    )
@transaction.atomic
def set_post_like(user, post_id, action):

    get_community_layout(user)

    if action not in ["like", "unlike"]:

        raise ValidationError(

            "Invalid reaction action."

        )

    accessible_posts = posts_accessible_to_user(user).filter(

        status=CommunityPost.Status.PUBLISHED,

        author__is_visible=True,

        author__user__is_active=True,

        author__user__role__in=COMMUNITY_ROLES

    ).select_related(None)

    candidate = get_object_or_404(

        accessible_posts.values("pk", "group_id"),

        pk=post_id

    )

    if candidate["group_id"] is not None:

        get_object_or_404(

            CommunityGroup.objects.select_for_update(),

            pk=candidate["group_id"],

            is_archived=False

        )

    post = get_object_or_404(

        accessible_posts.select_for_update(),

        pk=post_id

    )

    if action == "like":

        CommunityPostLike.objects.get_or_create(

            post=post,

            user=user

        )

    else:

        CommunityPostLike.objects.filter(

            post=post,

            user=user

        ).delete()

    return post
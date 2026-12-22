from django.db import transaction

from django.db.models import Q, Count

from django.core.exceptions import ValidationError

from django.shortcuts import get_object_or_404

from .models import (

    CommunityPost,

    CommunityPostComment,

    CommunityGroup

)

from .services import (

    COMMUNITY_ROLES,

    get_community_layout

)

from .post_service import (

    posts_accessible_to_user,

    get_publishing_profile

)

from .group_service import (

    get_group_publishing_profile

)


def get_discussion_post(user, post_id):

    get_community_layout(user)

    return get_object_or_404(

        posts_accessible_to_user(user).filter(

            status=CommunityPost.Status.PUBLISHED,

            author__is_visible=True,

            author__user__is_active=True,

            author__user__role__in=COMMUNITY_ROLES

        ),

        pk=post_id

    )


def visible_post_comments(post):

    return CommunityPostComment.objects.filter(

        post=post,

        is_deleted=False,

        author__is_visible=True,

        author__user__is_active=True,

        author__user__role__in=COMMUNITY_ROLES

    ).filter(

        Q(parent__isnull=True)

        |

        Q(

            parent__is_deleted=False,

            parent__author__is_visible=True,

            parent__author__user__is_active=True,

            parent__author__user__role__in=COMMUNITY_ROLES

        )

    ).select_related(

        "author",

        "author__user"

    )


def with_comment_count(posts):

    visible_comments = Q(

        comments__is_deleted=False,

        comments__author__is_visible=True,

        comments__author__user__is_active=True,

        comments__author__user__role__in=COMMUNITY_ROLES

    )

    visible_parent = (

        Q(comments__parent__isnull=True)

        |

        Q(

            comments__parent__is_deleted=False,

            comments__parent__author__is_visible=True,

            comments__parent__author__user__is_active=True,

            comments__parent__author__user__role__in=COMMUNITY_ROLES

        )

    )

    return posts.annotate(

        comment_count=Count(

            "comments",

            filter=visible_comments & visible_parent,

            distinct=True

        )

    )


@transaction.atomic
def create_post_comment(user, post_id, content, parent_id=None):

    post = get_discussion_post(user, post_id)

    if post.group_id is not None:

        group = get_object_or_404(

            CommunityGroup.objects.select_for_update(),

            pk=post.group_id,

            is_archived=False

        )

        profile = get_group_publishing_profile(

            user,

            group

        )

    else:

        profile = get_publishing_profile(user)

    # Verify post access again before writing.

    post = get_object_or_404(

        posts_accessible_to_user(user).filter(

            status=CommunityPost.Status.PUBLISHED,

            author__is_visible=True,

            author__user__is_active=True,

            author__user__role__in=COMMUNITY_ROLES

        ).select_related(None).select_for_update(),

        pk=post_id

    )

    content = content.strip()

    if not content:

        raise ValidationError(

            "Comment cannot be empty."

        )

    if len(content) > 1000:

        raise ValidationError(

            "Comment cannot exceed 1000 characters."

        )

    parent = None

    if parent_id is not None:

        parent = get_object_or_404(

            visible_post_comments(post).filter(

                parent__isnull=True

            ),

            pk=parent_id

        )

    comment = CommunityPostComment.objects.create(

        post=post,

        author=profile,

        parent=parent,

        content=content

    )

    return comment
def get_owned_discussion_comment(user, post_id, comment_id):

    post = get_discussion_post(

        user,

        post_id

    )

    return get_object_or_404(

        visible_post_comments(post),

        pk=comment_id,

        author__user=user

    )


def get_comment_publishing_profile(user, post):

    if post.group_id is not None:

        return get_group_publishing_profile(

            user,

            post.group

        )

    return get_publishing_profile(user)


def lock_discussion_post(user, post_id):

    post = get_discussion_post(

        user,

        post_id

    )

    if post.group_id is not None:

        get_object_or_404(

            CommunityGroup.objects.select_for_update(),

            pk=post.group_id,

            is_archived=False

        )

    return get_object_or_404(

        posts_accessible_to_user(user).filter(

            status=CommunityPost.Status.PUBLISHED,

            author__is_visible=True,

            author__user__is_active=True,

            author__user__role__in=COMMUNITY_ROLES

        ).select_related(None).select_for_update(),

        pk=post.pk

    )


@transaction.atomic
def update_post_comment(user, post_id, comment_id, content):

    post = lock_discussion_post(

        user,

        post_id

    )

    profile = get_comment_publishing_profile(

        user,

        post

    )

    comment = get_object_or_404(

        visible_post_comments(post).select_related(None).select_for_update(),

        pk=comment_id,

        author=profile

    )

    content = content.strip()

    if not content:

        raise ValidationError(

            "Comment cannot be empty."

        )

    if len(content) > 1000:

        raise ValidationError(

            "Comment cannot exceed 1000 characters."

        )

    comment.content = content

    comment.save(

        update_fields=["content", "updated_at"]

    )

    return comment


@transaction.atomic
def delete_post_comment(user, post_id, comment_id):

    post = lock_discussion_post(

        user,

        post_id

    )

    comment = get_object_or_404(

        CommunityPostComment.objects.select_for_update(),

        pk=comment_id,

        post=post,

        author__user=user,

        is_deleted=False

    )

    comment.is_deleted = True

    comment.save(

        update_fields=["is_deleted", "updated_at"]

    )

    return comment
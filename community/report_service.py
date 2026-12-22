from django.db import transaction

from django.core.exceptions import ValidationError

from django.shortcuts import get_object_or_404
from django.core.exceptions import PermissionDenied
from .models import CommunityReport
from django.utils import timezone

from .models import (

    CommunityPost,

    CommunityPostComment

)

from .group_service import lock_managed_group
from .comment_service import (

    get_discussion_post,

    visible_post_comments,

    lock_discussion_post

)


def get_report_target(user, post_id, comment_id=None):

    post = get_discussion_post(

        user,

        post_id

    )

    comment = None

    if comment_id is not None:

        comment = get_object_or_404(

            visible_post_comments(post),

            pk=comment_id

        )

    return post, comment


@transaction.atomic
def create_community_report(

    user,

    post_id,

    reason,

    details="",

    comment_id=None

):

    post = lock_discussion_post(

        user,

        post_id

    )

    comment = None

    if comment_id is not None:

        comment = get_object_or_404(

            visible_post_comments(post).select_related(None).select_for_update(),

            pk=comment_id

        )

    author = (

        comment.author

        if comment is not None

        else post.author

    )

    if author.user_id == user.pk:

        raise ValidationError(

            "You cannot report your own content."

        )

    if reason not in CommunityReport.Reason.values:

        raise ValidationError(

            "Please select a valid reporting reason."

        )

    details = details.strip()

    if len(details) > 500:

        raise ValidationError(

            "Report details cannot exceed 500 characters."

        )

    report, created = CommunityReport.objects.get_or_create(

        reporter=user,

        post=post,

        comment=comment,

        defaults={

            "reason": reason,

            "details": details,

            "status": CommunityReport.Status.PENDING

        }

    )

    if not created:

        raise ValidationError(

            "You have already reported this content."

        )

    return report

@transaction.atomic
def review_group_report(user, group_id, report_id, action):

    if action not in ["hide", "dismiss"]:

        raise ValidationError(

            "Invalid moderation action."

        )

    group, manager = lock_managed_group(

        user,

        group_id

    )

    target = get_object_or_404(

        CommunityReport.objects.filter(

            post__group=group

        ).values(

            "post_id",

            "comment_id"

        ),

        pk=report_id

    )

    post = get_object_or_404(

        CommunityPost.objects.select_for_update(),

        pk=target["post_id"],

        group=group

    )

    comment = None

    if target["comment_id"] is not None:

        comment = get_object_or_404(

            CommunityPostComment.objects.select_for_update(),

            pk=target["comment_id"],

            post=post

        )

    report = get_object_or_404(

        CommunityReport.objects.select_for_update(),

        pk=report_id,

        post=post,

        comment=comment

    )

    if report.status != CommunityReport.Status.PENDING:

        raise ValidationError(

            "This report has already been reviewed."

        )

    author = (

        comment.author

        if comment is not None

        else post.author

    )

    if author.user_id == user.pk:

        raise ValidationError(

            "Another group manager must review reports about your own content."

        )

    reviewed_at = timezone.now()

    if action == "hide":

        if comment is not None:

            comment.is_deleted = True

            comment.save(

                update_fields=["is_deleted", "updated_at"]

            )

        elif post.status == CommunityPost.Status.PUBLISHED:

            post.status = CommunityPost.Status.HIDDEN

            post.save(

                update_fields=["status", "updated_at"]

            )

        CommunityReport.objects.filter(

            post=post,

            comment=comment,

            status=CommunityReport.Status.PENDING

        ).update(

            status=CommunityReport.Status.RESOLVED,

            reviewed_by=user,

            reviewed_at=reviewed_at

        )

    else:

        report.status = CommunityReport.Status.DISMISSED

        report.reviewed_by = user

        report.reviewed_at = reviewed_at

        report.save(

            update_fields=[

                "status",

                "reviewed_by",

                "reviewed_at"

            ]

        )

    return report
def public_reports_for_staff(user):

    if not (
        user.is_authenticated
        and user.is_active
        and user.is_staff
        and user.has_perm("community.change_communityreport")
    ):
        raise PermissionDenied

    return CommunityReport.objects.filter(
        post__group__isnull=True
    )


@transaction.atomic
def review_public_report(user, report_id, action):

    reports = public_reports_for_staff(user)

    if action not in ["hide", "dismiss"]:

        raise ValidationError(
            "Invalid moderation action."
        )

    target = get_object_or_404(
        reports.values("post_id", "comment_id"),
        pk=report_id
    )

    post = get_object_or_404(
        CommunityPost.objects.select_for_update(),
        pk=target["post_id"],
        group__isnull=True
    )

    comment = None

    if target["comment_id"] is not None:

        comment = get_object_or_404(
            CommunityPostComment.objects.select_for_update(),
            pk=target["comment_id"],
            post=post
        )

    report = get_object_or_404(
        reports.select_for_update(),
        pk=report_id,
        post=post,
        comment=comment
    )

    if report.status != CommunityReport.Status.PENDING:

        raise ValidationError(
            "This report has already been reviewed."
        )

    author = (
        comment.author
        if comment is not None
        else post.author
    )

    if author.user_id == user.pk:

        raise ValidationError(
            "You cannot review reports about your own content."
        )

    reviewed_at = timezone.now()

    if action == "hide":

        if comment is not None:

            comment.is_deleted = True

            comment.save(
                update_fields=["is_deleted", "updated_at"]
            )

        elif post.status == CommunityPost.Status.PUBLISHED:

            post.status = CommunityPost.Status.HIDDEN

            post.save(
                update_fields=["status", "updated_at"]
            )

        reports.filter(
            post=post,
            comment=comment,
            status=CommunityReport.Status.PENDING
        ).update(
            status=CommunityReport.Status.RESOLVED,
            reviewed_by=user,
            reviewed_at=reviewed_at
        )

    else:

        report.status = CommunityReport.Status.DISMISSED

        report.reviewed_by = user

        report.reviewed_at = reviewed_at

        report.save(
            update_fields=[
                "status",
                "reviewed_by",
                "reviewed_at"
            ]
        )

    report.refresh_from_db()

    return report
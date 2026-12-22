from datetime import timedelta

from django.conf import settings

from django.core.exceptions import (
    PermissionDenied,
    ValidationError
)

from django.db import transaction

from django.utils import timezone

from accounts.models import CustomUser

from .models import UserFeedback


class FeedbackRateLimitExceeded(ValidationError):

    pass


# CHECK USER PERMISSIONS

def require_feedback_user(user):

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


# CHECK ADMINISTRATOR PERMISSIONS

def require_feedback_admin(user):

    if not (

        user.is_authenticated

        and user.is_active

        and user.is_email_verified

        and user.is_staff

        and user.is_superuser

        and user.role == CustomUser.Role.ADMIN

    ):

        raise PermissionDenied


# PRIVATE USER FEEDBACK HISTORY

def feedback_for_user(user):

    require_feedback_user(user)

    return UserFeedback.objects.filter(

        user=user

    )


# ADMINISTRATOR FEEDBACK QUERY

def feedback_for_admin(user):

    require_feedback_admin(user)

    return UserFeedback.objects.all()


# SUBMIT FEEDBACK

@transaction.atomic
def submit_feedback(user, data):

    require_feedback_user(user)

    account = CustomUser.objects.select_for_update().filter(

        pk=user.pk,

        is_active=True

    ).first()

    if account is None:

        raise PermissionDenied

    require_feedback_user(account)

    window_start = (

        timezone.now()

        - timedelta(hours=24)

    )

    recent_count = UserFeedback.objects.filter(

        user=account,

        created_at__gte=window_start

    ).count()

    if recent_count >= settings.FEEDBACK_DAILY_LIMIT:

        raise FeedbackRateLimitExceeded(

            "You have reached the feedback submission limit. "

            "Please try again later."

        )

    feedback_type = data["feedback_type"]

    rating = data.get("rating")

    if (

        feedback_type == UserFeedback.FeedbackType.FEEDBACK

        and rating is None

    ):

        raise ValidationError(

            "Please provide a rating."

        )

    subject = data["subject"].strip()

    message = data["message"].strip()

    if not subject:

        raise ValidationError(

            "Feedback subject is required."

        )

    if len(message) < 10:

        raise ValidationError(

            "Feedback must contain at least 10 characters."

        )

    feedback = UserFeedback(

        user=account,

        feedback_type=feedback_type,

        category=data["category"],

        rating=rating,

        subject=subject,

        message=message,

        status=UserFeedback.Status.SUBMITTED

    )

    feedback.full_clean()

    feedback.save()

    return feedback


# ADMINISTRATOR REVIEW

@transaction.atomic
def mark_feedback_reviewed(user, reference):

    require_feedback_admin(user)

    feedback = UserFeedback.objects.select_for_update().filter(

        reference=reference

    ).first()

    if feedback is None:

        raise ValidationError(

            "Feedback not found."

        )

    if feedback.status == UserFeedback.Status.REVIEWED:

        return feedback

    now = timezone.now()

    UserFeedback.objects.filter(

        pk=feedback.pk,

        status=UserFeedback.Status.SUBMITTED

    ).update(

        status=UserFeedback.Status.REVIEWED,

        reviewed_by=user,

        reviewed_at=now,

        updated_at=now

    )

    feedback.refresh_from_db()

    return feedback
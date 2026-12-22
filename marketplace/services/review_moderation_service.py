from django.core.exceptions import ValidationError

from django.db import transaction

from django.utils import timezone

from accounts.models import CustomUser

from marketplace.models import (

    CropOrder,

    CropReview,

    ProductOrder,

    ProductReview,

    ReviewReport,

    ReviewModerationLog

)


def validate_moderator(moderator):

    if (

        not moderator.is_authenticated

        or not moderator.is_active

        or moderator.role != CustomUser.Role.ADMIN

        or not moderator.is_staff

        or not moderator.is_superuser

    ):

        raise ValidationError(

            "Only authorized administrators can moderate reviews."

        )


def validate_text(value, required=False):

    if not isinstance(value, str):

        raise ValidationError("Invalid text.")

    value = value.strip()

    if required and not value:

        raise ValidationError(

            "Please provide a reason."

        )

    if len(value) > 500:

        raise ValidationError(

            "Text cannot exceed 500 characters."

        )

    return value


def get_locked_review(review_type, review_id):

    if review_type == "crop":

        review = CropReview.objects.select_for_update().select_related(

            "order__purchase_request"

        ).filter(

            pk=review_id,

            order__status=CropOrder.Status.COMPLETED

        ).first()

        field_name = "crop_review"

    elif review_type == "product":

        review = ProductReview.objects.select_for_update().select_related(

            "order_item__order__checkout"

        ).filter(

            pk=review_id,

            order_item__order__status=ProductOrder.Status.COMPLETED

        ).first()

        field_name = "product_review"

    else:

        raise ValidationError(

            "Invalid review type."

        )

    if review is None:

        raise ValidationError(

            "Review not found."

        )

    return review, field_name


@transaction.atomic
def submit_review_report(

    reporter,

    review_type,

    review_id,

    reason,

    details=""

):

    if (

        not reporter.is_authenticated

        or not reporter.is_active

        or reporter.role not in [

            CustomUser.Role.FARMER,

            CustomUser.Role.BUYER,

            CustomUser.Role.SELLER

        ]

    ):

        raise ValidationError(

            "You cannot submit review reports."

        )

    if reason not in ReviewReport.Reason.values:

        raise ValidationError(

            "Select a valid report reason."

        )

    details = validate_text(

        details,

        required=(

            reason == ReviewReport.Reason.OTHER

        )

    )

    review, field_name = get_locked_review(

        review_type,

        review_id

    )

    if review.is_hidden:

        raise ValidationError(

            "This review is no longer available."

        )

    if review.reviewer.pk == reporter.pk:

        raise ValidationError(

            "You cannot report your own review."

        )

    report, created = ReviewReport.objects.get_or_create(

        reporter=reporter,

        **{

            field_name: review

        },

        defaults={

            "reason": reason,

            "details": details

        }

    )

    if not created:

        raise ValidationError(

            "You have already reported this review."

        )

    return report


@transaction.atomic
def moderate_review(

    moderator,

    review_type,

    review_id,

    action,

    reason

):

    validate_moderator(moderator)

    if action not in ReviewModerationLog.Action.values:

        raise ValidationError(

            "Invalid moderation action."

        )

    reason = validate_text(

        reason,

        required=True

    )

    review, field_name = get_locked_review(

        review_type,

        review_id

    )

    hide_review = (

        action == ReviewModerationLog.Action.HIDE

    )

    if review.is_hidden == hide_review:

        return review

    review.is_hidden = hide_review

    review.save(

        update_fields=[

            "is_hidden",

            "updated_at"

        ]

    )

    ReviewModerationLog.objects.create(

        moderator=moderator,

        **{

            field_name: review

        },

        action=action,

        reason=reason

    )

    if hide_review:

        now = timezone.now()

        ReviewReport.objects.filter(

            **{

                field_name: review

            },

            status=ReviewReport.Status.PENDING

        ).update(

            status=ReviewReport.Status.ACTION_TAKEN,

            reviewed_by=moderator,

            reviewed_at=now,

            resolution_note=reason,

            updated_at=now

        )

    return review


@transaction.atomic
def dismiss_review_report(

    moderator,

    report_id,

    reason

):

    validate_moderator(moderator)

    reason = validate_text(

        reason,

        required=True

    )

    report = ReviewReport.objects.select_for_update().filter(

        pk=report_id

    ).first()

    if report is None:

        raise ValidationError(

            "Review report not found."

        )

    if report.status != ReviewReport.Status.PENDING:

        raise ValidationError(

            "This report has already been resolved."

        )

    report.status = ReviewReport.Status.DISMISSED

    report.reviewed_by = moderator

    report.reviewed_at = timezone.now()

    report.resolution_note = reason

    report.save(

        update_fields=[

            "status",

            "reviewed_by",

            "reviewed_at",

            "resolution_note",

            "updated_at"

        ]

    )

    return report
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from django.shortcuts import redirect

from django.views.decorators.http import require_POST

from django.views.decorators.csrf import csrf_protect

from marketplace.models import ReviewModerationLog

from marketplace.services.review_moderation_service import (

    moderate_review,

    dismiss_review_report

)
from django.core.exceptions import PermissionDenied, ValidationError

from django.core.paginator import Paginator

from django.db.models import Count, Q

from django.shortcuts import render, get_object_or_404

from django.views.decorators.cache import never_cache

from django.views.decorators.http import require_GET

from marketplace.models import ReviewReport

from marketplace.services.review_moderation_service import (

    validate_moderator

)


def require_review_admin(user):

    try:

        validate_moderator(user)

    except ValidationError as error:

        raise PermissionDenied from error


def get_review_reports():

    return ReviewReport.objects.select_related(

        "reporter",

        "reviewed_by",

        "crop_review__order__purchase_request",

        "product_review__order_item"

    )


@never_cache
@login_required
@require_GET
def review_reports(request):

    require_review_admin(request.user)

    reports = get_review_reports()

    stats = reports.aggregate(

        total=Count("pk"),

        pending=Count(

            "pk",

            filter=Q(status=ReviewReport.Status.PENDING)

        ),

        dismissed=Count(

            "pk",

            filter=Q(status=ReviewReport.Status.DISMISSED)

        ),

        action_taken=Count(

            "pk",

            filter=Q(status=ReviewReport.Status.ACTION_TAKEN)

        )

    )

    status_filter = request.GET.get(

        "status",

        ReviewReport.Status.PENDING

    )

    if status_filter not in ["", *ReviewReport.Status.values]:

        status_filter = ReviewReport.Status.PENDING

    review_type = request.GET.get("type", "")

    if review_type not in ["", "crop", "product"]:

        review_type = ""

    search = request.GET.get("q", "").strip()[:100]

    if status_filter:

        reports = reports.filter(status=status_filter)

    if review_type == "crop":

        reports = reports.filter(

            crop_review__isnull=False

        )

    elif review_type == "product":

        reports = reports.filter(

            product_review__isnull=False

        )

    if search:

        reports = reports.filter(

            Q(reporter__username__icontains=search)

            |

            Q(crop_review__order__purchase_request__crop_name__icontains=search)

            |

            Q(product_review__order_item__product_name__icontains=search)

        )

    status_options = [

        {

            "value": value,

            "label": label,

            "selected": value == status_filter

        }

        for value, label in [

            ("", "All Reports"),

            *ReviewReport.Status.choices

        ]

    ]

    paginator = Paginator(

        reports.order_by("-created_at", "-pk"),

        15

    )

    return render(

        request,

        "administration/review_reports.html",

        {

            "stats": stats,

            "page_obj": paginator.get_page(

                request.GET.get("page")

            ),

            "status_filter": status_filter,

            "status_options": status_options,

            "review_type": review_type,

            "search": search,

            "admin_reviews_active": True

        }

    )


@never_cache
@login_required
@require_GET
def review_report_detail(request, pk):

    require_review_admin(request.user)

    report = get_object_or_404(

        get_review_reports().select_related(

            "crop_review__order__purchase_request__buyer",

            "product_review__order_item__order__checkout__customer"

        ),

        pk=pk

    )

    review = report.reported_review

    if report.review_type == "crop":

        subject_name = review.order.purchase_request.crop_name

    else:

        subject_name = review.order_item.product_name

    moderation_logs = review.moderation_logs.select_related(

        "moderator"

    ).order_by(

        "-created_at",

        "-pk"

    )[:20]

    return render(

        request,

        "administration/review_report_detail.html",

        {

            "report": report,

            "review": review,

            "subject_name": subject_name,

            "moderation_logs": moderation_logs,

            "admin_reviews_active": True

        }

    )
@never_cache
@login_required
@require_POST
@csrf_protect
def review_report_action(request, pk):

    require_review_admin(request.user)

    report = get_object_or_404(

        ReviewReport,

        pk=pk

    )

    action = request.POST.get("action", "")

    reason = request.POST.get("reason", "").strip()

    try:

        if action == "dismiss":

            dismiss_review_report(

                moderator=request.user,

                report_id=report.pk,

                reason=reason

            )

            messages.success(

                request,

                "Review report dismissed successfully."

            )

        elif action in [

            ReviewModerationLog.Action.HIDE,

            ReviewModerationLog.Action.RESTORE

        ]:

            review_id = (

                report.crop_review_id

                if report.review_type == "crop"

                else report.product_review_id

            )

            review = moderate_review(

                moderator=request.user,

                review_type=report.review_type,

                review_id=review_id,

                action=action,

                reason=reason

            )

            if review.is_hidden:

                messages.success(

                    request,

                    "Review hidden successfully."

                )

            else:

                messages.success(

                    request,

                    "Review restored successfully."

                )

        else:

            raise ValidationError(

                "Invalid moderation action."

            )

    except ValidationError as error:

        messages.error(

            request,

            " ".join(error.messages)

        )

    return redirect(

        "administration:review_report_detail",

        pk=report.pk

    )
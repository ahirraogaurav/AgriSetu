from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.exceptions import ValidationError

from django.core.paginator import Paginator

from django.db.models import Avg, Count, Q

from django.shortcuts import render, redirect, get_object_or_404

from django.views.decorators.cache import never_cache

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import require_GET, require_POST

from .models import UserFeedback

from .services import (

    feedback_for_admin,

    mark_feedback_reviewed

)


@never_cache
@login_required
@require_GET
def dashboard(request):

    feedback = feedback_for_admin(

        request.user

    )

    total_feedback = feedback.count()

    reviewed_feedback = feedback.filter(

        status=UserFeedback.Status.REVIEWED

    ).count()

    pending_feedback = feedback.filter(

        status=UserFeedback.Status.SUBMITTED

    ).count()

    suggestions = feedback.filter(

        feedback_type=UserFeedback.FeedbackType.SUGGESTION

    ).count()

    rating_summary = feedback.aggregate(

        average=Avg("rating"),

        total=Count("rating")

    )

    average_rating = rating_summary["average"]

    rated_count = rating_summary["total"]

    rating_counts = dict(

        feedback.exclude(

            rating__isnull=True

        ).values(

            "rating"

        ).annotate(

            total=Count("pk")

        ).values_list(

            "rating",

            "total"

        )

    )

    rating_distribution = []

    for rating in range(5, 0, -1):

        count = rating_counts.get(rating, 0)

        percentage = (

            round(count * 100 / rated_count)

            if rated_count

            else 0

        )

        rating_distribution.append({

            "rating": rating,

            "count": count,

            "percentage": percentage

        })

    search = request.GET.get("q", "").strip()[:100]

    selected_status = request.GET.get("status", "all")

    selected_category = request.GET.get("category", "all")

    selected_type = request.GET.get("type", "all")

    if selected_status not in [

        "all",

        *UserFeedback.Status.values

    ]:

        selected_status = "all"

    if selected_category not in [

        "all",

        *UserFeedback.Category.values

    ]:

        selected_category = "all"

    if selected_type not in [

        "all",

        *UserFeedback.FeedbackType.values

    ]:

        selected_type = "all"

    if search:

        feedback = feedback.filter(

            Q(subject__icontains=search)

            | Q(message__icontains=search)

            | Q(user__username__icontains=search)

        )

    if selected_status != "all":

        feedback = feedback.filter(

            status=selected_status

        )

    if selected_category != "all":

        feedback = feedback.filter(

            category=selected_category

        )

    if selected_type != "all":

        feedback = feedback.filter(

            feedback_type=selected_type

        )

    feedback = feedback.select_related(

        "user",

        "reviewed_by"

    )

    paginator = Paginator(feedback, 12)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    return render(

        request,

        "feedback/admin_dashboard.html",

        {

            "page_obj": page_obj,

            "total_feedback": total_feedback,

            "pending_feedback": pending_feedback,

            "reviewed_feedback": reviewed_feedback,

            "suggestions": suggestions,

            "average_rating": average_rating,

            "rated_count": rated_count,

            "rating_distribution": rating_distribution,

            "search": search,

            "selected_status": selected_status,

            "selected_category": selected_category,

            "selected_type": selected_type,

            "status_choices": UserFeedback.Status.choices,

            "category_choices": UserFeedback.Category.choices,

            "type_choices": UserFeedback.FeedbackType.choices,

            "admin_feedback_active": True,

            "active_page": "feedback_management"

        }

    )


@never_cache
@login_required
@require_POST
@csrf_protect
def review_feedback(request, reference):

    feedback = get_object_or_404(

        feedback_for_admin(request.user),

        reference=reference

    )

    try:

        mark_feedback_reviewed(

            request.user,

            feedback.reference

        )

    except ValidationError as error:

        messages.error(

            request,

            "; ".join(error.messages)

        )

    else:

        messages.success(

            request,

            "Feedback marked as reviewed successfully."

        )

    return redirect(

        "feedback:admin_dashboard"

    )
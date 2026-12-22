from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.exceptions import ValidationError

from django.core.paginator import Paginator

from django.shortcuts import render, redirect

from django.views.decorators.cache import never_cache

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import require_http_methods

from accounts.security_views import get_security_layout

from .models import UserFeedback

from .forms import UserFeedbackForm

from .services import (

    submit_feedback,

    feedback_for_user,

    FeedbackRateLimitExceeded

)


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
@csrf_protect
def dashboard(request):

    submissions = feedback_for_user(

        request.user

    )

    layout_template = get_security_layout(

        request.user

    )

    rate_limited = False

    if request.method == "POST":

        form = UserFeedbackForm(request.POST)

        if form.is_valid():

            try:

                submit_feedback(

                    request.user,

                    form.cleaned_data

                )

            except FeedbackRateLimitExceeded as error:

                rate_limited = True

                form.add_error(

                    None,

                    "; ".join(error.messages)

                )

            except ValidationError as error:

                form.add_error(

                    None,

                    "; ".join(error.messages)

                )

            else:

                messages.success(

                    request,

                    "Thank you! Your feedback has been submitted successfully."

                )

                return redirect("feedback:dashboard")

    else:

        form = UserFeedbackForm()

    total_feedback = submissions.count()

    reviewed_feedback = submissions.filter(

        status=UserFeedback.Status.REVIEWED

    ).count()

    pending_feedback = submissions.filter(

        status=UserFeedback.Status.SUBMITTED

    ).count()

    paginator = Paginator(submissions, 10)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    return render(

        request,

        "feedback/dashboard.html",

        {

            "layout_template": layout_template,

            "form": form,

            "page_obj": page_obj,

            "total_feedback": total_feedback,

            "reviewed_feedback": reviewed_feedback,

            "pending_feedback": pending_feedback,

            "rate_limited": rate_limited,

            "feedback_active": True,

            "active_page": "feedback"

        },

        status=429 if rate_limited else 200

    )
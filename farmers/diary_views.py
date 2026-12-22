from urllib.parse import urlencode

from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.paginator import Paginator

from django.db.models import Q, Count

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)

from django.utils import timezone

from django.views.decorators.cache import never_cache

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import (
    require_GET,
    require_http_methods
)

from accounts.decorators import role_required

from accounts.models import CustomUser

from .models import FarmDiaryEntry

from .diary_forms import (
    FarmDiaryEntryForm,
    FarmDiaryFilterForm
)


# ==================================================
# FARM DIARY DASHBOARD
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def diary_home(request):

    entries = FarmDiaryEntry.objects.filter(

        farmer=request.user

    ).select_related("crop_season")

    today = timezone.localdate()

    month_start = today.replace(day=1)

    statistics = entries.aggregate(

        total_entries=Count("pk"),

        month_entries=Count(
            "pk",
            filter=Q(
                activity_date__gte=month_start,
                activity_date__lte=today
            )
        ),

        irrigation_entries=Count(
            "pk",
            filter=Q(
                activity_type=(
                    FarmDiaryEntry.ActivityType.IRRIGATION
                )
            )
        ),

        harvest_entries=Count(
            "pk",
            filter=Q(
                activity_type=(
                    FarmDiaryEntry.ActivityType.HARVESTING
                )
            )
        )

    )

    filter_form = FarmDiaryFilterForm(
        request.GET
    )

    pagination_query = ""

    if filter_form.is_valid():

        filters = filter_form.cleaned_data

        search = filters.get("q", "")

        activity_type = filters.get("activity_type")

        date_from = filters.get("date_from")

        date_to = filters.get("date_to")

        if search:

            entries = entries.filter(

                Q(title__icontains=search)

                | Q(crop_name__icontains=search)

                | Q(field_name__icontains=search)

                | Q(notes__icontains=search)

            )

        if activity_type:

            entries = entries.filter(
                activity_type=activity_type
            )

        if date_from:

            entries = entries.filter(
                activity_date__gte=date_from
            )

        if date_to:

            entries = entries.filter(
                activity_date__lte=date_to
            )

        pagination_query = urlencode({

            key: value

            for key, value in filters.items()

            if value not in ("", None)

        })

    else:

        entries = entries.none()

    paginator = Paginator(
        entries,
        12
    )

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    return render(

        request,

        "farmers/diary_home.html",

        {
            "statistics": statistics,

            "filter_form": filter_form,

            "page_obj": page_obj,

            "pagination_query": pagination_query,

            "filtered_count": paginator.count,

            "diary_active": True,

            "active_page": "farm_diary",

        }

    )


# ==================================================
# CREATE DIARY ENTRY
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
def diary_create(request):

    if request.method == "POST":

        form = FarmDiaryEntryForm(

            request.POST,

            farmer=request.user

        )

        if form.is_valid():

            entry = form.save(commit=False)

            entry.farmer = request.user

            entry.save()

            messages.success(
                request,
                "Farm diary entry added successfully."
            )

            return redirect(
                "farmers:diary_home"
            )

    else:

        form = FarmDiaryEntryForm(

            farmer=request.user

        )

    return render(

        request,

        "farmers/diary_form.html",

        {
            "form": form,

            "page_title": "Add Diary Entry",

            "submit_label": "Save Entry",

            "diary_active": True,

            "active_page": "farm_diary",

        }

    )


# ==================================================
# EDIT DIARY ENTRY
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
def diary_edit(request, pk):

    entry = get_object_or_404(

        FarmDiaryEntry,

        pk=pk,

        farmer=request.user

    )

    if request.method == "POST":

        form = FarmDiaryEntryForm(

            request.POST,

            instance=entry,

            farmer=request.user

        )

        if form.is_valid():

            form.save()

            messages.success(

                request,

                "Farm diary entry updated successfully."

            )

            return redirect(

                "farmers:diary_home"

            )

    else:

        form = FarmDiaryEntryForm(

            instance=entry,

            farmer=request.user

        )

    return render(

        request,

        "farmers/diary_form.html",

        {

            "form": form,

            "entry": entry,

            "page_title": "Edit Diary Entry",

            "submit_label": "Save Changes",

            "diary_active": True,

            "active_page": "farm_diary",

        }

    )

# ==================================================
# DELETE DIARY ENTRY
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
def diary_delete(request, pk):

    entry = get_object_or_404(

        FarmDiaryEntry,

        pk=pk,

        farmer=request.user

    )

    if request.method == "POST":

        entry.delete()

        messages.success(
            request,
            "Farm diary entry deleted successfully."
        )

        return redirect(
            "farmers:diary_home"
        )

    return render(

        request,

        "farmers/diary_confirm_delete.html",

        {
            "entry": entry,

            "diary_active": True,

            "active_page": "farm_diary",

        }

    )
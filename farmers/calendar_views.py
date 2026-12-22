import calendar

from datetime import timedelta

from urllib.parse import urlencode

from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.db.models import Q, Count

from django.core.exceptions import ValidationError

from .crop_schedule_forms import CropScheduleForm

from .crop_schedule_service import build_crop_schedule
from urllib.parse import urlencode

from django.urls import reverse

from .crop_schedule_service import (

    build_crop_schedule,

    create_schedule_preview_token,

    save_crop_schedule

)
from django.shortcuts import (

    render,

    redirect,

    get_object_or_404

)

from django.urls import reverse

from django.utils import timezone

from django.utils.dateparse import parse_date

from django.views.decorators.cache import never_cache

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import (

    require_GET,

    require_http_methods

)

from accounts.decorators import role_required

from accounts.models import CustomUser

from .models import (

    CropSeason,

    FarmDiaryEntry,

    FarmCalendarTask

)

from .calendar_forms import (

    FarmCalendarTaskForm,

    FarmCalendarFilterForm

)

from .calendar_service import build_month_calendar


def calendar_month_url(month, crop_season=None):

    params = {

        "month": month.strftime("%Y-%m")

    }

    if crop_season:

        params["crop_season"] = crop_season.pk

    return (

        reverse("farmers:calendar_home")

        + "?"

        + urlencode(params)

    )


# ==================================================
# MONTHLY CALENDAR
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def calendar_home(request):

    today = timezone.localdate()

    data = request.GET.copy()

    if not data.get("month"):

        data["month"] = today.strftime("%Y-%m")

    filter_form = FarmCalendarFilterForm(

        data,

        farmer=request.user

    )

    seasons = CropSeason.objects.filter(

        farmer=request.user

    )

    tasks = FarmCalendarTask.objects.filter(

        farmer=request.user

    ).select_related("crop_season")

    entries = FarmDiaryEntry.objects.filter(

        farmer=request.user

    )

    selected_crop = None

    if filter_form.is_valid():

        month = filter_form.cleaned_data["month"]

        selected_crop = filter_form.cleaned_data.get(

            "crop_season"

        )

        if selected_crop:

            seasons = seasons.filter(

                pk=selected_crop.pk

            )

            tasks = tasks.filter(

                crop_season=selected_crop

            )

            entries = entries.filter(

                crop_season=selected_crop

            )

    else:

        month = today.replace(day=1)

        seasons = seasons.none()

        tasks = tasks.none()

        entries = entries.none()

    month_start = month.replace(day=1)

    month_end = month.replace(

        day=calendar.monthrange(

            month.year,

            month.month

        )[1]

    )

    monthly_seasons = seasons.filter(

        Q(sowing_date__range=(month_start, month_end))

        | Q(
            expected_harvest_date__range=(
                month_start,
                month_end
            )
        )

        | Q(
            actual_harvest_date__range=(
                month_start,
                month_end
            )
        )

    )

    monthly_tasks = tasks.filter(

        Q(scheduled_date__range=(month_start, month_end))

        | Q(reminder_date__range=(month_start, month_end))

    ).order_by("scheduled_date", "pk")

    monthly_entries = entries.filter(

        activity_date__range=(month_start, month_end)

    )

    calendar_data = build_month_calendar(

        month,

        today,

        monthly_seasons,

        monthly_tasks,

        monthly_entries

    )

    statistics = tasks.filter(

        scheduled_date__range=(month_start, month_end)

    ).aggregate(

        pending_tasks=Count(

            "pk",

            filter=Q(

                status="pending",

                scheduled_date__gte=today

            )

        ),

        completed_tasks=Count(

            "pk",

            filter=Q(status="completed")

        ),

        overdue_tasks=Count(

            "pk",

            filter=Q(

                status="pending",

                scheduled_date__lt=today

            )

        )

    )

    previous_month = (

        month_start - timedelta(days=1)

    ).replace(day=1)

    next_month = month_end + timedelta(days=1)

    previous_url = None

    next_url = None

    if previous_month.year >= 2000:

        previous_url = calendar_month_url(

            previous_month,

            selected_crop

        )

    if next_month.year <= 2100:

        next_url = calendar_month_url(

            next_month,

            selected_crop

        )
    can_schedule_activity = (

        selected_crop is None

        or selected_crop.status in [

            CropSeason.Status.PLANNED,

            CropSeason.Status.GROWING,

        ]

    )

    return render(

        request,

        "farmers/calendar_home.html",

        {

            **calendar_data,

            "filter_form": filter_form,

            "selected_crop": selected_crop,

            "month": month,

            "today": today,

            "previous_url": previous_url,

            "next_url": next_url,

            "statistics": statistics,

            "calendar_active": True,

            "active_page": "farm_calendar",

            "can_schedule_activity": can_schedule_activity,

        }

    )


# ==================================================
# CREATE CALENDAR TASK
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
def calendar_task_create(request):

    if request.method == "POST":

        form = FarmCalendarTaskForm(

            request.POST,

            farmer=request.user

        )

        if form.is_valid():

            task = form.save()

            messages.success(

                request,

                "Farm activity scheduled successfully."

            )

            return redirect(

                calendar_month_url(

                    task.scheduled_date,

                    task.crop_season

                )

            )

    else:

        initial = {}

        raw_date = request.GET.get("date", "")

        try:

            selected_date = parse_date(raw_date)

        except ValueError:

            selected_date = None

        if (

            selected_date

            and 2000 <= selected_date.year <= 2100

        ):

            initial["scheduled_date"] = selected_date

        crop_id = request.GET.get("crop_season", "")

        if (

            crop_id.isdecimal()

            and len(crop_id) <= 18

        ):

            crop = CropSeason.objects.filter(

                pk=int(crop_id),

                farmer=request.user,

                status__in=["planned", "growing"]

            ).first()

            if crop:

                initial["crop_season"] = crop

        form = FarmCalendarTaskForm(

            farmer=request.user,

            initial=initial

        )

    return render(

        request,

        "farmers/calendar_task_form.html",

        {

            "form": form,

            "page_title": "Schedule Farm Activity",

            "submit_label": "Save Activity",

            "calendar_active": True,

            "active_page": "farm_calendar"

        }

    )


# ==================================================
# TASK DETAILS
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def calendar_task_detail(request, pk):

    task = get_object_or_404(

        FarmCalendarTask.objects.select_related(

            "crop_season"

        ),

        pk=pk,

        farmer=request.user

    )

    is_overdue = (

        task.status == FarmCalendarTask.Status.PENDING

        and task.scheduled_date < timezone.localdate()

    )

    return render(

        request,

        "farmers/calendar_task_detail.html",

        {

            "task": task,

            "is_overdue": is_overdue,

            "calendar_active": True,

            "active_page": "farm_calendar"

        }

    )


# ==================================================
# EDIT SCHEDULED TASK
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
def calendar_task_edit(request, pk):

    task = get_object_or_404(

        FarmCalendarTask,

        pk=pk,

        farmer=request.user

    )

    if task.status != FarmCalendarTask.Status.PENDING:

        messages.error(

            request,

            "Only pending activities can be edited."

        )

        return redirect(

            "farmers:calendar_task_detail",

            pk=task.pk

        )

    if request.method == "POST":

        form = FarmCalendarTaskForm(

            request.POST,

            instance=task,

            farmer=request.user

        )

        if form.is_valid():

            updated_task = form.save(commit=False)

            updated_task.save(

                update_fields=[

                    *form.Meta.fields,

                    "updated_at"

                ]

            )

            messages.success(

                request,

                "Scheduled activity updated successfully."

            )

            return redirect(

                "farmers:calendar_task_detail",

                pk=task.pk

            )

    else:

        form = FarmCalendarTaskForm(

            instance=task,

            farmer=request.user

        )

    return render(

        request,

        "farmers/calendar_task_form.html",

        {

            "form": form,

            "task": task,

            "page_title": "Edit Scheduled Activity",

            "submit_label": "Save Changes",

            "calendar_active": True,

            "active_page": "farm_calendar"

        }

    )


# ==================================================
# DELETE TASK WITH CONFIRMATION
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
def calendar_task_delete(request, pk):

    task = get_object_or_404(

        FarmCalendarTask,

        pk=pk,

        farmer=request.user

    )

    if request.method == "POST":

        target_url = calendar_month_url(

            task.scheduled_date,

            task.crop_season

        )

        task.delete()

        messages.success(

            request,

            "Farm activity deleted successfully."

        )

        return redirect(target_url)

    return render(

        request,

        "farmers/calendar_task_confirm_delete.html",

        {

            "task": task,

            "calendar_active": True,

            "active_page": "farm_calendar"

        }

    )


@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
def crop_schedule_generate(request):

    schedule = []

    season = None

    preview_token = ""

    form = CropScheduleForm(

        request.POST if request.method == "POST" else None,

        farmer=request.user,

        initial={

            "crop_season": request.GET.get("crop_season")

        }

    )

    if request.method == "POST" and form.is_valid():

        season = form.cleaned_data["crop_season"]

        preparation_days = form.cleaned_data[
            "preparation_days"
        ]

        reminder_days = form.cleaned_data[
            "reminder_days"
        ]

        try:

            if request.POST.get("action") == "save":

                created, existing, saved_schedule = (

                    save_crop_schedule(

                        farmer=request.user,

                        season_id=season.pk,

                        preparation_days=preparation_days,

                        reminder_days=reminder_days,

                        preview_token=request.POST.get(
                            "preview_token", ""
                        )

                    )

                )

                messages.success(

                    request,

                    f"{created} activities added. "
                    f"{existing} existing activities preserved."

                )

                query = urlencode({

                    "month": saved_schedule[0][
                        "scheduled_date"
                    ].strftime("%Y-%m"),

                    "crop_season": season.pk,

                })

                return redirect(

                    f"{reverse('farmers:calendar_home')}?{query}"

                )

            schedule = build_crop_schedule(

                season,

                preparation_days=preparation_days,

                reminder_days=reminder_days

            )

            preview_token = create_schedule_preview_token(

                season,

                preparation_days,

                reminder_days

            )

        except ValidationError as error:

            form.add_error(None, error)

    return render(

        request,

        "farmers/crop_schedule_form.html",

        {

            "form": form,

            "schedule": schedule,

            "season": season,

            "preview_token": preview_token,

            "calendar_active": True,

            "active_page": "farm_calendar",

        }

    )
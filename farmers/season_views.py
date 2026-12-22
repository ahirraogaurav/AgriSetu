from decimal import Decimal
from django.db import transaction

from django.utils import timezone

from .models import FarmCalendarTask
from urllib.parse import urlencode

from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.paginator import Paginator

from django.db.models import Count, Sum, Q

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

from .models import CropSeason

from .season_forms import (
    CropSeasonForm,
    CropSeasonFilterForm
)


# ==================================================
# HARVEST COUNTDOWN
# ==================================================

def add_season_information(season, today):

    season.days_since_sowing = None

    season.days_until_harvest = None

    season.harvest_date_passed = False

    if season.status == CropSeason.Status.GROWING:

        season.days_since_sowing = (

            today - season.sowing_date

        ).days

    if (

        season.status in [

            CropSeason.Status.PLANNED,

            CropSeason.Status.GROWING

        ]

        and season.expected_harvest_date

    ):

        remaining = (

            season.expected_harvest_date - today

        ).days

        if remaining < 0:

            season.harvest_date_passed = True

        else:

            season.days_until_harvest = remaining

    return season


# ==================================================
# CROP SEASON DASHBOARD
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def season_home(request):

    today = timezone.localdate()

    seasons = CropSeason.objects.filter(

        farmer=request.user

    )

    statistics = seasons.aggregate(

        total_seasons=Count("pk"),

        planned_seasons=Count(

            "pk",

            filter=Q(
                status=CropSeason.Status.PLANNED
            )

        ),

        growing_seasons=Count(

            "pk",

            filter=Q(
                status=CropSeason.Status.GROWING
            )

        ),

        harvested_seasons=Count(

            "pk",

            filter=Q(
                status=CropSeason.Status.HARVESTED
            )

        ),

        growing_area=Sum(

            "area_acres",

            filter=Q(
                status=CropSeason.Status.GROWING
            )

        )

    )

    statistics["growing_area"] = (

        statistics["growing_area"]

        or Decimal("0.00")

    )

    upcoming_harvests = seasons.filter(

        status__in=[

            CropSeason.Status.PLANNED,

            CropSeason.Status.GROWING

        ],

        expected_harvest_date__gte=today

    ).order_by(

        "expected_harvest_date",

        "pk"

    )[:5]

    filter_form = CropSeasonFilterForm(

        request.GET

    )

    pagination_query = ""

    if filter_form.is_valid():

        filters = filter_form.cleaned_data

        search = filters.get("q", "")

        season_type = filters.get("season_type")

        selected_status = filters.get("status")

        if search:

            seasons = seasons.filter(

                Q(crop_name__icontains=search)

                | Q(variety__icontains=search)

                | Q(field_name__icontains=search)

            )

        if season_type:

            seasons = seasons.filter(

                season_type=season_type

            )

        if selected_status:

            seasons = seasons.filter(

                status=selected_status

            )

        pagination_query = urlencode({

            key: value

            for key, value in filters.items()

            if value not in ("", None)

        })

    else:

        seasons = seasons.none()

    paginator = Paginator(

        seasons,

        12

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    for season in page_obj:

        add_season_information(

            season,

            today

        )

    return render(

        request,

        "farmers/season_home.html",

        {

            "statistics": statistics,

            "upcoming_harvests": upcoming_harvests,

            "filter_form": filter_form,

            "page_obj": page_obj,

            "filtered_count": paginator.count,

            "pagination_query": pagination_query,

            "crop_seasons_active": True,

            "active_page": "crop_seasons",

        }

    )


# ==================================================
# CREATE CROP SEASON
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
def season_create(request):

    if request.method == "POST":

        form = CropSeasonForm(

            request.POST

        )

        if form.is_valid():

            season = form.save(commit=False)

            season.farmer = request.user

            season.save()

            messages.success(

                request,

                "Crop season added successfully."

            )

            return redirect(

                "farmers:season_detail",

                pk=season.pk

            )

    else:

        form = CropSeasonForm()

    return render(

        request,

        "farmers/season_form.html",

        {

            "form": form,

            "page_title": "Add Crop Season",

            "submit_label": "Save Crop Season",

            "crop_seasons_active": True,

            "active_page": "crop_seasons",

        }

    )


# ==================================================
# CROP SEASON DETAIL
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def season_detail(request, pk):

    season = get_object_or_404(

        CropSeason,

        pk=pk,

        farmer=request.user

    )

    add_season_information(

        season,

        timezone.localdate()

    )

    return render(

        request,

        "farmers/season_detail.html",

        {

            "season": season,

            "crop_seasons_active": True,

            "active_page": "crop_seasons",

        }

    )


# ==================================================
# EDIT CROP SEASON
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
def season_edit(request, pk):

    season = get_object_or_404(

        CropSeason,

        pk=pk,

        farmer=request.user

    )

    if request.method == "POST":

        form = CropSeasonForm(

            request.POST,

            instance=season

        )

        if form.is_valid():

            with transaction.atomic():

                saved_season = form.save()

                if saved_season.status in [

                    CropSeason.Status.HARVESTED,

                    CropSeason.Status.CANCELLED

                ]:

                    FarmCalendarTask.objects.filter(

                        crop_season=saved_season,

                        farmer=request.user,

                        status=FarmCalendarTask.Status.PENDING

                    ).update(

                        status=FarmCalendarTask.Status.CANCELLED,

                        updated_at=timezone.now()

                    )

            messages.success(

                request,

                "Crop season updated successfully."

            )

            return redirect(

                "farmers:season_detail",

                pk=season.pk

            )

    else:

        form = CropSeasonForm(

            instance=season

        )

    return render(

        request,

        "farmers/season_form.html",

        {

            "form": form,

            "season": season,

            "page_title": "Edit Crop Season",

            "submit_label": "Save Changes",

            "crop_seasons_active": True,

            "active_page": "crop_seasons",

        }

    )


# ==================================================
# DELETE CROP SEASON
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
def season_delete(request, pk):

    season = get_object_or_404(

        CropSeason,

        pk=pk,

        farmer=request.user

    )

    if request.method == "POST":

        with transaction.atomic():

            season = get_object_or_404(

                CropSeason.objects.select_for_update(),

                pk=pk,

                farmer=request.user

            )

            FarmCalendarTask.objects.filter(

                crop_season=season,

                farmer=request.user,

                status=FarmCalendarTask.Status.PENDING

            ).update(

                status=FarmCalendarTask.Status.CANCELLED,

                updated_at=timezone.now()

            )

            season.delete()

        messages.success(

            request,

            "Crop season deleted successfully."

        )

        return redirect(

            "farmers:season_home"

        )

    return render(

        request,

        "farmers/season_confirm_delete.html",

        {

            "season": season,

            "crop_seasons_active": True,

            "active_page": "crop_seasons",

        }

    )
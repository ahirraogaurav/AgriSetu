from datetime import timedelta

from django.db.models import Q, Count

from django.utils import timezone

from .models import (

    CropSeason,

    FarmCalendarTask,

    FarmDiaryEntry

)


def get_farm_overview(farmer):

    today = timezone.localdate()

    week_end = today + timedelta(days=7)

    harvest_end = today + timedelta(days=30)

    active_seasons = CropSeason.objects.filter(

        farmer=farmer,

        status__in=[

            CropSeason.Status.PLANNED,

            CropSeason.Status.GROWING,

        ]

    )

    pending_tasks = FarmCalendarTask.objects.filter(

        farmer=farmer,

        status=FarmCalendarTask.Status.PENDING

    ).filter(

        Q(crop_season__in=active_seasons)

        | Q(

            crop_season__isnull=True,

            generation_key=""

        )

    ).exclude(

        crop_season__isnull=True,

        activity_type__in=[

            FarmCalendarTask.ActivityType.FERTILIZER,

            FarmCalendarTask.ActivityType.PESTICIDE_SPRAY,

        ]

    )

    upcoming_tasks = pending_tasks.filter(

        scheduled_date__gte=today,

        scheduled_date__lte=week_end

    )
    task_statistics = pending_tasks.aggregate(

    today_count=Count(

        "pk",

        filter=Q(scheduled_date=today)

    ),

    overdue_count=Count(

        "pk",

        filter=Q(scheduled_date__lt=today)

    ),

    upcoming_count=Count(

        "pk",

        filter=Q(

            scheduled_date__gte=today,

            scheduled_date__lte=week_end

        )

    )

)

    statistics = [

    {

        "title": "Active Crop Seasons",

        "icon": "bi-flower1",

        "value": active_seasons.count(),

        "color": "success",

    },

    {

        "title": "Today's Activities",

        "icon": "bi-calendar-check",

        "value": task_statistics["today_count"],

        "color": "success",

    },

    {

        "title": "Overdue Activities",

        "icon": "bi-exclamation-circle",

        "value": task_statistics["overdue_count"],

        "color": "danger",

    },

    {

        "title": "Upcoming Activities (7 Days)",

        "icon": "bi-calendar-week",

        "value": task_statistics["upcoming_count"],

        "color": "success",

    },

]

    upcoming_harvests = active_seasons.filter(

        expected_harvest_date__gte=today,

        expected_harvest_date__lte=harvest_end

    ).order_by("expected_harvest_date")[:5]

    recent_diary_entries = FarmDiaryEntry.objects.filter(

        farmer=farmer

    ).order_by("-activity_date", "-pk")[:5]

    return {

        "statistics": statistics,

        "upcoming_tasks": upcoming_tasks.select_related(

            "crop_season"

        ).order_by("scheduled_date", "pk")[:5],

        "upcoming_harvests": upcoming_harvests,

        "recent_diary_entries": recent_diary_entries,

    }
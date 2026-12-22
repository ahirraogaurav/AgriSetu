import calendar

from collections import defaultdict

from datetime import date

from django.urls import reverse

from .models import (
    CropSeason,
    FarmCalendarTask
)


def build_month_calendar(

    month,

    today,

    seasons,

    tasks,

    diary_entries

):

    month_start = month.replace(day=1)

    month_end = month.replace(

        day=calendar.monthrange(

            month.year,

            month.month

        )[1]

    )

    events = defaultdict(list)


    def add_event(

        event_date,

        title,

        kind,

        label,

        url,

        status="",

        crop_name=""

    ):

        if event_date is None:

            return

        if not month_start <= event_date <= month_end:

            return

        events[event_date].append({

            "date": event_date,

            "title": title,

            "kind": kind,

            "label": label,

            "url": url,

            "status": status,

            "crop_name": crop_name

        })


    # Crop season milestones

    for season in seasons:

        if season.status == CropSeason.Status.CANCELLED:

            continue

        detail_url = reverse(

            "farmers:season_detail",

            args=[season.pk]

        )

        add_event(

            season.sowing_date,

            f"{season.crop_name} sowing",

            "sowing",

            (

                "Planned Sowing"

                if season.status == CropSeason.Status.PLANNED

                else "Recorded Sowing"

            ),

            detail_url,

            crop_name=season.crop_name

        )

        if season.status in [

            CropSeason.Status.PLANNED,

            CropSeason.Status.GROWING

        ]:

            add_event(

                season.expected_harvest_date,

                f"{season.crop_name} expected harvest",

                "harvest",

                "Expected Harvest",

                detail_url,

                crop_name=season.crop_name

            )

        if season.status == CropSeason.Status.HARVESTED:

            add_event(

                season.actual_harvest_date,

                f"{season.crop_name} harvest",

                "harvest",

                "Recorded Harvest",

                detail_url,

                status="completed",

                crop_name=season.crop_name

            )


    # Scheduled farming tasks

    for task in tasks:

        status = task.status

        if (

            task.status == FarmCalendarTask.Status.PENDING

            and task.scheduled_date < today

        ):

            status = "overdue"

        task_url = reverse(

            "farmers:calendar_task_detail",

            args=[task.pk]

        )

        crop_name = ""

        if (

            task.crop_season

            and task.crop_season.farmer_id == task.farmer_id

        ):

            crop_name = task.crop_season.crop_name

        add_event(

            task.scheduled_date,

            task.title,

            "task",

            task.get_activity_type_display(),

            task_url,

            status=status,

            crop_name=crop_name

        )

        active_season = (

            task.crop_season is None

            or (

                task.crop_season.farmer_id == task.farmer_id

                and task.crop_season.status in [

                    CropSeason.Status.PLANNED,

                    CropSeason.Status.GROWING

                ]

            )

        )

        chemical_task_without_crop = (

            task.activity_type in [

                FarmCalendarTask.ActivityType.FERTILIZER,

                FarmCalendarTask.ActivityType.PESTICIDE_SPRAY

            ]

            and task.crop_season is None

        )

        if (

            task.status == FarmCalendarTask.Status.PENDING

            and task.reminder_date

            and active_season

            and not chemical_task_without_crop

            and task.scheduled_date >= today

        ):

            add_event(

                task.reminder_date,

                f"Reminder: {task.title}",

                "reminder",

                "Scheduled Reminder",

                task_url,

                crop_name=crop_name

            )


    # Farm diary activities

    for entry in diary_entries:

        add_event(

            entry.activity_date,

            entry.title,

            "diary",

            entry.get_activity_type_display(),

            reverse(

                "farmers:diary_edit",

                args=[entry.pk]

            ),

            status="recorded",

            crop_name=entry.crop_name

        )


    # Generate month grid

    weeks = []

    month_calendar = calendar.Calendar(

        firstweekday=calendar.MONDAY

    )

    for week in month_calendar.monthdayscalendar(

        month.year,

        month.month

    ):

        week_days = []

        for day_number in week:

            if day_number == 0:

                week_days.append({

                    "day": 0,

                    "events": []

                })

                continue

            current_date = date(

                month.year,

                month.month,

                day_number

            )

            week_days.append({

                "day": day_number,

                "date": current_date,

                "is_today": current_date == today,

                "events": events.get(

                    current_date,

                    []

                )

            })

        weeks.append(week_days)


    agenda = []

    for event_date in sorted(events):

        agenda.extend(

            events[event_date]

        )

    return {

        "weeks": weeks,

        "agenda": agenda,

        "event_count": len(agenda)

    }
from django.conf import settings

from django.db import transaction

from django.utils import timezone

from accounts.models import CustomUser, PlatformNotification

from accounts.services.notification_service import create_notification

from .models import CropSeason, FarmCalendarTask


@transaction.atomic
def send_task_reminder(task_id, today):

    link = FarmCalendarTask.objects.filter(

        pk=task_id

    ).values("crop_season_id").first()

    if link is None:

        return False

    season_id = link["crop_season_id"]

    season = None

    if season_id:

        season = CropSeason.objects.select_for_update().filter(

            pk=season_id

        ).first()

    task = FarmCalendarTask.objects.select_for_update().filter(

        pk=task_id,

        status=FarmCalendarTask.Status.PENDING,

        reminder_date__lte=today,

        scheduled_date__gte=today

    ).first()

    if task is None:

        return False

    if task.crop_season_id != season_id:

        return False

    farmer = task.farmer

    if not farmer.is_active:

        return False

    if farmer.role != CustomUser.Role.FARMER:

        return False

    if (

        getattr(settings, "EMAIL_VERIFICATION_REQUIRED", True)

        and not farmer.is_email_verified

    ):

        return False

    if season_id:

        if (

            season is None

            or season.farmer_id != farmer.pk

            or season.status not in [

                CropSeason.Status.PLANNED,

                CropSeason.Status.GROWING

            ]

        ):

            return False

    elif (

        task.generation_key

        or task.activity_type in [

            FarmCalendarTask.ActivityType.FERTILIZER,

            FarmCalendarTask.ActivityType.PESTICIDE_SPRAY

        ]

    ):

        return False

    event_key = (

        f"farm-task:{task.pk}:"

        f"{task.reminder_date.isoformat()}:"

        f"{task.scheduled_date.isoformat()}"

    )

    if PlatformNotification.objects.filter(

        recipient=farmer,

        event_key=event_key

    ).exists():

        return False

    crop_name = (

        season.crop_name

        if season is not None

        else "Farm activity"

    )

    message = (

        f"{task.title} - {crop_name}. "

        f"Scheduled for "

        f"{task.scheduled_date:%d %b %Y}. "

        "Review the activity in your Smart Farm Calendar."

    )

    notification = create_notification(

        recipient=farmer,

        event_type=PlatformNotification.EventType.FARM_ACTIVITY,

        title="Farm Activity Reminder",

        message=message,

        destination=PlatformNotification.Destination.FARM_CALENDAR,

        event_key=event_key

    )

    return notification is not None


def send_due_farm_reminders(today=None):

    today = today or timezone.localdate()

    task_ids = list(

        FarmCalendarTask.objects.filter(

            status=FarmCalendarTask.Status.PENDING,

            reminder_date__isnull=False,

            reminder_date__lte=today,

            scheduled_date__gte=today

        ).values_list("pk", flat=True)

    )

    sent_count = 0

    for task_id in task_ids:

        if send_task_reminder(task_id, today):

            sent_count += 1

    return sent_count
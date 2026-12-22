import logging

from zoneinfo import ZoneInfo

from django.conf import settings

from django.core.exceptions import ValidationError

from django.db import (
    transaction,
    OperationalError,
)

from django.db.models import F

from django.utils import timezone

from assistant.models import AIUsageBucket


logger = logging.getLogger(__name__)


class AIRateLimitError(ValidationError):

    pass
class AIServiceUnavailableError(ValidationError):

    pass

# ==========================================
# GET CURRENT TIME WINDOWS
# ==========================================

def get_usage_windows():

    local_timezone = ZoneInfo(

        settings.GROQ_USAGE_TIME_ZONE

    )

    now = timezone.localtime(

        timezone.now(),

        local_timezone

    )

    minute_start = now.replace(

        second=0,

        microsecond=0

    )

    day_start = now.replace(

        hour=0,

        minute=0,

        second=0,

        microsecond=0

    )

    return minute_start, day_start


# ==========================================
# RESERVE ONE REQUEST
# ==========================================

def increment_usage(
    scope,
    subject,
    window_start,
    limit,
    error_message
):

    bucket, _ = AIUsageBucket.objects.get_or_create(

        scope=scope,

        subject=subject,

        window_start=window_start,

        defaults={

            "request_count": 0

        }

    )

    updated = AIUsageBucket.objects.filter(

        pk=bucket.pk,

        request_count__lt=limit

    ).update(

        request_count=F("request_count") + 1

    )

    if not updated:

        raise AIRateLimitError(error_message)


# ==========================================
# CHECK ALL USAGE LIMITS
# ==========================================

def reserve_ai_request(user):

    minute_start, day_start = get_usage_windows()

    user_key = str(user.pk)

    try:

        with transaction.atomic():

            # Platform minute limit.

            increment_usage(

                scope=AIUsageBucket.Scope.GLOBAL_MINUTE,

                subject="all",

                window_start=minute_start,

                limit=settings.GROQ_GLOBAL_MINUTE_LIMIT,

                error_message=(

                    "The AI Assistant is busy. "

                    "Please try again in a minute."

                )

            )


            # Platform daily limit.

            increment_usage(

                scope=AIUsageBucket.Scope.GLOBAL_DAY,

                subject="all",

                window_start=day_start,

                limit=settings.GROQ_GLOBAL_DAILY_LIMIT,

                error_message=(

                    "The platform AI usage limit has been "

                    "reached for today. Please try tomorrow."

                )

            )


            # Individual minute limit.

            increment_usage(

                scope=AIUsageBucket.Scope.USER_MINUTE,

                subject=user_key,

                window_start=minute_start,

                limit=settings.GROQ_USER_MINUTE_LIMIT,

                error_message=(

                    "You are sending messages too quickly. "

                    "Please wait a minute."

                )

            )


            # Individual daily limit.

            increment_usage(

                scope=AIUsageBucket.Scope.USER_DAY,

                subject=user_key,

                window_start=day_start,

                limit=settings.GROQ_USER_DAILY_LIMIT,

                error_message=(

                    "You have reached your daily AI Assistant "

                    "limit. Please try again tomorrow."

                )

            )

    except OperationalError:

        logger.warning(

            "AI usage reservation failed due to a database error."

        )

        raise AIServiceUnavailableError(

            "The AI Assistant is temporarily busy. "

            "Please try again shortly."

        ) from None
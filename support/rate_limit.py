from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import SupportRateBucket


def get_window_start():

    now = timezone.now()

    seconds = settings.SUPPORT_RATE_WINDOW_MINUTES * 60

    return now - timedelta(

        seconds=int(now.timestamp()) % seconds,

        microseconds=now.microsecond

    )


def consume_limit(scope, value, window_start, limit):

    subject = salted_hmac(

        f"agrisetu.support.{scope}",

        str(value),

        algorithm="sha256"

    ).hexdigest()

    bucket, _ = SupportRateBucket.objects.get_or_create(

        scope=scope,

        subject=subject,

        window_start=window_start,

        defaults={"request_count": 0}

    )

    updated = SupportRateBucket.objects.filter(

        pk=bucket.pk,

        request_count__lt=limit

    ).update(

        request_count=F("request_count") + 1

    )

    return bool(updated)


@transaction.atomic
def reserve_support_request(request, action):

    if action == "create":

        ip_scope = SupportRateBucket.Scope.CREATE_IP

        user_scope = SupportRateBucket.Scope.CREATE_USER

        ip_limit = settings.SUPPORT_CREATE_IP_LIMIT

        user_limit = settings.SUPPORT_CREATE_USER_LIMIT

    elif action == "reply":

        ip_scope = SupportRateBucket.Scope.REPLY_IP

        user_scope = SupportRateBucket.Scope.REPLY_USER

        ip_limit = settings.SUPPORT_REPLY_IP_LIMIT

        user_limit = settings.SUPPORT_REPLY_USER_LIMIT

    else:

        raise ValueError("Invalid support action.")

    window_start = get_window_start()

    ip_address = request.META.get(

        "REMOTE_ADDR",

        "unknown"

    )

    if not consume_limit(

        ip_scope,

        ip_address,

        window_start,

        ip_limit

    ):

        return False

    if not request.user.is_authenticated:

        return True

    return consume_limit(

        user_scope,

        request.user.pk,

        window_start,

        user_limit

    )
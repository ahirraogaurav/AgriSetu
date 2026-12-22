from datetime import timedelta

from django.conf import settings

from django.db import transaction

from django.db.models import F

from django.utils import timezone

from django.utils.crypto import salted_hmac

from .models import AccountRecoveryBucket


def recovery_window_start():

    minutes = settings.ACCOUNT_RECOVERY_WINDOW_MINUTES

    window_seconds = minutes * 60

    now = timezone.now()

    return now - timedelta(

        seconds=int(now.timestamp()) % window_seconds,

        microseconds=now.microsecond

    )


def recovery_subject(scope, value):

    return salted_hmac(

        f"agrisetu.account_recovery.{scope}",

        value,

        algorithm="sha256"

    ).hexdigest()


def consume_recovery_limit(scope, subject, window_start, limit):

    bucket, _ = AccountRecoveryBucket.objects.get_or_create(

        scope=scope,

        subject=subject,

        window_start=window_start,

        defaults={

            "request_count": 0

        }

    )

    updated = AccountRecoveryBucket.objects.filter(

        pk=bucket.pk,

        request_count__lt=limit

    ).update(

        request_count=F("request_count") + 1

    )

    return bool(updated)


@transaction.atomic
def reserve_recovery_request(request, email):

    window_start = recovery_window_start()

    ip_address = request.META.get(

        "REMOTE_ADDR",

        "unknown"

    )

    normalized_email = email.strip().casefold()

    ip_subject = recovery_subject(

        AccountRecoveryBucket.Scope.IP,

        ip_address

    )

    email_subject = recovery_subject(

        AccountRecoveryBucket.Scope.EMAIL,

        normalized_email

    )

    ip_allowed = consume_recovery_limit(

        scope=AccountRecoveryBucket.Scope.IP,

        subject=ip_subject,

        window_start=window_start,

        limit=settings.ACCOUNT_RECOVERY_IP_LIMIT

    )

    if not ip_allowed:

        return False

    email_allowed = consume_recovery_limit(

        scope=AccountRecoveryBucket.Scope.EMAIL,

        subject=email_subject,

        window_start=window_start,

        limit=settings.ACCOUNT_RECOVERY_EMAIL_LIMIT

    )

    return email_allowed
@transaction.atomic
def reserve_email_change_recipient(email):

    subject = recovery_subject(

        "email_change_recipient",

        email.strip().casefold()

    )

    return consume_recovery_limit(

        scope=AccountRecoveryBucket.Scope.EMAIL,

        subject=subject,

        window_start=recovery_window_start(),

        limit=settings.ACCOUNT_RECOVERY_EMAIL_LIMIT

    )
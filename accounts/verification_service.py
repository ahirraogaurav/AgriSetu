import hashlib
import re
import secrets

from datetime import timedelta

from django.conf import settings

from django.core.mail import send_mail

from django.core.exceptions import ValidationError

from django.db import transaction

from django.urls import reverse

from django.utils import timezone

from .models import (
    CustomUser,
    EmailVerificationChallenge,
)

from .recovery_service import (
    get_recovery_email,
    get_recovery_base_url,
)


def generate_verification_token():

    return secrets.token_urlsafe(32)


def hash_verification_token(token):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


@transaction.atomic
def create_email_verification(user):

    account = CustomUser.objects.select_for_update().filter(

        pk=user.pk,

        is_active=True

    ).first()

    if account is None:

        raise ValidationError(
            "Account is unavailable."
        )

    email = get_recovery_email(account)

    if not email:

        raise ValidationError(
            "A valid email address is required."
        )

    if account.is_email_verified:

        raise ValidationError(
            "Your email address is already verified."
        )

    token = generate_verification_token()

    token_digest = hash_verification_token(token)

    expires_at = (

        timezone.now()

        + timedelta(
            seconds=settings.EMAIL_VERIFICATION_TIMEOUT
        )

    )

    EmailVerificationChallenge.objects.update_or_create(

        user=account,

        defaults={

            "email": email,

            "token_digest": token_digest,

            "expires_at": expires_at,

        }

    )

    return token, email, account.username


def send_email_verification(user):

    base_url = get_recovery_base_url()

    token, email, username = create_email_verification(user)

    verification_path = reverse(

        "accounts:verify_email_link",

        kwargs={"token": token}

    )

    verification_url = (
        base_url + verification_path
    )

    subject = "Verify your AgriSetu email address"

    message = (

        f"Hello {username},\n\n"

        "Thank you for joining AgriSetu.\n\n"

        "Use the following link to verify your email address:\n\n"

        f"{verification_url}\n\n"

        "Sign in to your AgriSetu account to confirm verification.\n\n"

        f"This link expires after "
        f"{settings.EMAIL_VERIFICATION_TIMEOUT // 60} minutes.\n\n"

        "If you did not request this verification, "
        "you can ignore this email.\n\n"

        "Regards,\n"

        "AgriSetu Support"

    )

    sent = send_mail(

        subject,

        message,

        settings.DEFAULT_FROM_EMAIL,

        [email],

        fail_silently=False

    )

    return sent == 1


@transaction.atomic
def confirm_email_verification(user, token):

    if not isinstance(token, str):

        return False

    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):

        return False

    account = CustomUser.objects.select_for_update().filter(

        pk=user.pk,

        is_active=True

    ).first()

    if account is None:

        return False

    if account.is_email_verified:

        return False

    challenge = EmailVerificationChallenge.objects.select_for_update().filter(

        user=account

    ).first()

    if challenge is None:

        return False

    now = timezone.now()

    if challenge.expires_at <= now:

        return False

    email = get_recovery_email(account)

    if not email or challenge.email != email:

        return False

    token_digest = hash_verification_token(token)

    if not secrets.compare_digest(

        challenge.token_digest,

        token_digest

    ):

        return False

    deleted, _ = EmailVerificationChallenge.objects.filter(

        pk=challenge.pk,

        token_digest=token_digest,

        expires_at__gt=now

    ).delete()

    if not deleted:

        return False

    updated = CustomUser.objects.filter(

        pk=account.pk,

        email=account.email,

        is_active=True

    ).update(

        verified_email=email,

        email_verified_at=now,

        updated_at=now

    )

    if not updated:

        raise ValidationError(
            "Account details changed. Please request a new verification link."
        )

    return True
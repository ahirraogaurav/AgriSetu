from urllib.parse import urlsplit

from django.conf import settings

from django.contrib.auth.tokens import default_token_generator

from django.core.exceptions import (
    ImproperlyConfigured,
    ValidationError
)

from django.core.mail import send_mail

from django.core.validators import validate_email

from django.urls import reverse

from django.utils.encoding import force_bytes

from django.utils.http import urlsafe_base64_encode

from .models import CustomUser


def get_recovery_email(user):

    email = (user.email or "").strip()

    try:

        validate_email(email)

    except ValidationError:

        return ""

    return email


def get_recovery_base_url():

    base_url = settings.ACCOUNT_RECOVERY_BASE_URL.strip()

    parsed = urlsplit(base_url)

    if (

        parsed.scheme not in ["http", "https"]

        or not parsed.hostname

        or parsed.username is not None

        or parsed.password is not None

        or parsed.path not in ["", "/"]

        or parsed.query

        or parsed.fragment

    ):

        raise ImproperlyConfigured(

            "Invalid account recovery base URL."

        )

    if not settings.DEBUG and parsed.scheme != "https":

        raise ImproperlyConfigured(

            "Account recovery requires HTTPS in production."

        )

    return base_url.rstrip("/")


def send_password_reset_email(user):

    if not user.is_active or not user.is_email_verified:

        return False

    if not user.has_usable_password():

        return False

    email = get_recovery_email(user)

    if not email:

        return False

    uid = urlsafe_base64_encode(

        force_bytes(user.pk)

    )

    token = default_token_generator.make_token(user)

    reset_path = reverse(

        "accounts:password_reset_confirm",

        kwargs={

            "uidb64": uid,

            "token": token

        }

    )

    reset_url = get_recovery_base_url() + reset_path

    timeout_minutes = settings.PASSWORD_RESET_TIMEOUT // 60

    subject = "Reset your AgriSetu password"

    message = (

        f"Hello {user.username},\n\n"

        "A password reset has been requested for your "

        "AgriSetu account.\n\n"

        "Open the following link to create a new password:\n\n"

        f"{reset_url}\n\n"

        f"This link expires after {timeout_minutes} minutes.\n\n"

        "If you did not request this reset, you can "

        "ignore this email.\n\n"

        "Regards,\n"

        "AgriSetu Support"

    )

    return bool(

        send_mail(

            subject,

            message,

            settings.DEFAULT_FROM_EMAIL,

            [email],

            fail_silently=False

        )

    )


def request_password_reset(username, email):

    user = CustomUser.objects.filter(

        username=username,

        email__iexact=email.strip(),

        is_active=True

    ).first()

    if user is None:

        return False

    return send_password_reset_email(user)


def send_username_list(email, usernames):

    if not usernames:

        return False

    username_text = "\n".join(

        f"- {username}"

        for username in usernames

    )

    subject = "AgriSetu username recovery"

    message = (

        "Hello,\n\n"

        "The following AgriSetu username(s) are associated "

        "with your email address:\n\n"

        f"{username_text}\n\n"

        "You can use your username to log in or request "

        "a password reset.\n\n"

        "If you did not request this reminder, "

        "you can ignore this email.\n\n"

        "Regards,\n"

        "AgriSetu Support"

    )

    return bool(

        send_mail(

            subject,

            message,

            settings.DEFAULT_FROM_EMAIL,

            [email],

            fail_silently=False

        )

    )


def request_username_reminder(email):

    user = CustomUser.objects.filter(

        email__iexact=email.strip(),

        is_active=True

    ).first()

    if user is None or not user.is_email_verified:

        return 0

    return int(send_username_reminder(user))


def send_username_reminder(user):

    if not user.is_active:

        return False

    email = get_recovery_email(user)

    if not email:

        return False

    return send_username_list(

        email,

        [user.username]

    )
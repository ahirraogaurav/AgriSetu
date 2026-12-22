import re
import secrets
import uuid
from .recovery_rate_limit import reserve_email_change_recipient
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.db.models.functions import Lower, Trim
from django.urls import reverse
from django.utils import timezone

from .models import (
    CustomUser,
    EmailChangeChallenge,
    EmailVerificationChallenge
)

from .recovery_service import (
    get_recovery_email,
    get_recovery_base_url
)

from .verification_service import (
    generate_verification_token,
    hash_verification_token
)


# CHECK EMAIL AVAILABILITY

def email_is_available(email, user_id):

    return not CustomUser.objects.annotate(

        normalized_email=Lower(Trim("email"))

    ).filter(

        normalized_email=email.strip().lower()

    ).exclude(

        pk=user_id

    ).exists()


# CREATE EMAIL CHANGE REQUEST

@transaction.atomic
def create_email_change(user, new_email, current_password):

    account = CustomUser.objects.select_for_update().filter(

        pk=user.pk,

        is_active=True

    ).first()

    if account is None or not account.is_email_verified:

        raise ValidationError(

            "A verified and active account is required."

        )

    if not account.check_password(current_password):

        raise ValidationError(

            "Your current password is incorrect."

        )

    old_email = get_recovery_email(account)

    if not old_email:

        raise ValidationError(

            "Your registered email is invalid."

        )

    new_email = new_email.strip().lower()

    validate_email(new_email)

    if len(new_email) > 254:

        raise ValidationError(

            "Email address is too long."

        )

    if old_email.strip().lower() == new_email:

        raise ValidationError(

            "Please enter a different email address."

        )

    if not email_is_available(new_email, account.pk):

        raise ValidationError(

            "This email address is already registered."

        )
    if not reserve_email_change_recipient(new_email):

        raise ValidationError(

            "Too many verification requests for this email. "
            "Please try again later."

        )

    old_token = generate_verification_token()

    new_token = generate_verification_token()

    cancel_token = generate_verification_token()

    expires_at = (

        timezone.now()

        + timedelta(seconds=settings.EMAIL_CHANGE_TIMEOUT)

    )

    challenge, _ = EmailChangeChallenge.objects.update_or_create(

        user=account,

        defaults={

            "request_id": uuid.uuid4(),

            "old_email": old_email,

            "new_email": new_email,

            "old_token_digest": hash_verification_token(
                old_token
            ),

            "new_token_digest": hash_verification_token(
                new_token
            ),

            "cancel_token_digest": hash_verification_token(
                cancel_token
            ),

            "password_auth_hash": account.get_session_auth_hash(),

            "old_approved_at": None,

            "new_verified_at": None,

            "expires_at": expires_at

        }

    )

    return challenge, old_token, new_token, cancel_token


# BUILD CONFIRMATION LINK

def build_email_change_link(base_url, action, token):

    return base_url + reverse(

        "accounts:verified_email_change_link",

        kwargs={

            "action": action,

            "token": token

        }

    )


# SEND EMAIL CHANGE MESSAGES

def send_email_change_request(
    user,
    new_email,
    current_password
):

    base_url = get_recovery_base_url()

    challenge, old_token, new_token, cancel_token = (
        create_email_change(
            user,
            new_email,
            current_password
        )
    )

    try:

        old_link = build_email_change_link(

            base_url,

            "approve-old",

            old_token

        )

        new_link = build_email_change_link(

            base_url,

            "verify-new",

            new_token

        )

        cancel_link = build_email_change_link(

            base_url,

            "cancel",

            cancel_token

        )

        expiry_minutes = settings.EMAIL_CHANGE_TIMEOUT // 60

        old_message = (

            "Hello,\n\n"

            "A request was made to change the registered "
            "email address of your AgriSetu account.\n\n"

            f"Current email: {challenge.old_email}\n"

            f"Requested email: {challenge.new_email}\n\n"

            "Approve this change using the following link:\n\n"

            f"{old_link}\n\n"

            "If you did not request this change, cancel it "
            "using the following link:\n\n"

            f"{cancel_link}\n\n"

            "Sign in to your account to confirm or cancel.\n\n"

            f"These links expire after {expiry_minutes} minutes.\n\n"

            "Regards,\n"

            "AgriSetu Support"

        )

        new_message = (

            "Hello,\n\n"

            "This email address has been requested as the "
            "new registered email for an AgriSetu account.\n\n"

            "Verify that you own this email address:\n\n"

            f"{new_link}\n\n"

            "Sign in to the same AgriSetu account "
            "to confirm verification.\n\n"

            f"This link expires after {expiry_minutes} minutes.\n\n"

            "If you did not request this change, "
            "you can ignore this email.\n\n"

            "Regards,\n"

            "AgriSetu Support"

        )

        old_sent = send_mail(

            "AgriSetu Email Change Approval",

            old_message,

            settings.DEFAULT_FROM_EMAIL,

            [challenge.old_email],

            fail_silently=False

        )

        if old_sent != 1:

            raise ValidationError(

                "Could not send the approval email."

            )

        new_sent = send_mail(

            "Verify Your New AgriSetu Email",

            new_message,

            settings.DEFAULT_FROM_EMAIL,

            [challenge.new_email],

            fail_silently=False

        )

        if new_sent != 1:

            raise ValidationError(

                "Could not send the verification email."

            )

    except Exception:

        EmailChangeChallenge.objects.filter(

            user_id=user.pk,

            request_id=challenge.request_id

        ).delete()

        raise

    return challenge


# CHECK CHALLENGE VALIDITY

def email_change_is_valid(account, challenge):

    if not account.is_active:

        return False

    if not account.is_email_verified:

        return False

    if challenge.expires_at <= timezone.now():

        return False

    if get_recovery_email(account) != challenge.old_email:

        return False

    if not secrets.compare_digest(

        challenge.password_auth_hash,

        account.get_session_auth_hash()

    ):

        return False

    return True


# PROCESS CONFIRMATION OR CANCELLATION

@transaction.atomic
def process_email_change_token(user, action, token):

    if action not in [

        "approve-old",

        "verify-new",

        "cancel"

    ]:

        return "invalid"

    if not isinstance(token, str):

        return "invalid"

    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):

        return "invalid"

    account = CustomUser.objects.select_for_update().filter(

        pk=user.pk

    ).first()

    if account is None:

        return "invalid"

    challenge = EmailChangeChallenge.objects.select_for_update().filter(

        user=account

    ).first()

    if challenge is None:

        return "invalid"

    if not email_change_is_valid(account, challenge):

        return "invalid"

    token_digest = hash_verification_token(token)

    expected_digest = {

        "approve-old": challenge.old_token_digest,

        "verify-new": challenge.new_token_digest,

        "cancel": challenge.cancel_token_digest

    }[action]

    if not secrets.compare_digest(

        token_digest,

        expected_digest

    ):

        return "invalid"

    if action == "cancel":

        challenge.delete()

        return "cancelled"

    now = timezone.now()

    if action == "approve-old":

        if challenge.old_approved_at:

            return "invalid"

        challenge.old_approved_at = now

    elif action == "verify-new":

        if challenge.new_verified_at:

            return "invalid"

        challenge.new_verified_at = now

    challenge.save(

        update_fields=[

            "old_approved_at",

            "new_verified_at",

            "updated_at"

        ]

    )

    if not (

        challenge.old_approved_at

        and challenge.new_verified_at

    ):

        return "awaiting_confirmation"

    # CHECK EMAIL AVAILABILITY AGAIN

    if not email_is_available(

        challenge.new_email,

        account.pk

    ):

        challenge.delete()

        return "email_unavailable"

    # UPDATE EMAIL ONLY AFTER BOTH CONFIRMATIONS

    try:

        with transaction.atomic():

            updated = CustomUser.objects.filter(

                pk=account.pk,

                email=account.email,

                password=account.password,

                verified_email=account.verified_email,

                email_verified_at=account.email_verified_at,

                is_active=True

            ).update(

                email=challenge.new_email,

                verified_email=challenge.new_email,

                email_verified_at=now,

                updated_at=now

            )

    except IntegrityError:

        if not email_is_available(

            challenge.new_email,

            account.pk

        ):

            challenge.delete()

            return "email_unavailable"

        raise

    if not updated:

        raise ValidationError(

            "Account details changed. Please start a new request."

        )

    EmailVerificationChallenge.objects.filter(

        user=account

    ).delete()

    challenge.delete()

    return "completed"


# CANCEL REQUEST FROM ACCOUNT SETTINGS

@transaction.atomic
def cancel_pending_email_change(user, request_id):

    account = CustomUser.objects.select_for_update().filter(

        pk=user.pk,

        is_active=True

    ).first()

    if account is None:

        return False

    deleted, _ = EmailChangeChallenge.objects.filter(

        user=account,

        request_id=request_id

    ).delete()

    return deleted > 0
import logging
import re
from django.contrib.auth import update_session_auth_hash

from django.db import IntegrityError, transaction

from django.db.models.functions import Lower, Trim

from .forms import EmailCorrectionForm

from .models import CustomUser, EmailVerificationChallenge
from smtplib import SMTPException

from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.exceptions import (
    ValidationError,
    ImproperlyConfigured,
)

from django.shortcuts import render, redirect

from django.views.decorators.cache import never_cache

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import (
    require_GET,
    require_POST,
    require_http_methods,
)

from .recovery_rate_limit import reserve_recovery_request

from .recovery_service import get_recovery_email

from .verification_service import (
    send_email_verification,
    confirm_email_verification,
)


logger = logging.getLogger(__name__)

VERIFICATION_SESSION_KEY = "agrisetu_email_verification"


def request_verification_email(request):

    user = request.user

    if user.is_email_verified:

        messages.info(
            request,
            "Your email is already verified."
        )

        return False

    email = get_recovery_email(user)

    if not email:

        messages.error(
            request,
            "A valid registered email address is required."
        )

        return False

    if not reserve_recovery_request(request, email):

        messages.warning(
            request,
            "Request limit reached. Please try again later."
        )

        return False

    try:

        sent = send_email_verification(user)

    except (
        SMTPException,
        OSError,
        ValueError,
        ValidationError,
        ImproperlyConfigured,
    ) as error:

        logger.warning(
            "Email verification request failed: %s",
            type(error).__name__
        )

        sent = False

    if sent:

        messages.success(
            request,
            "Verification email submitted for delivery."
        )

    else:

        messages.error(
            request,
            "Unable to send the verification email. Please try again."
        )

    return sent


@never_cache
@login_required
@require_GET
def verify_email(request):

    if request.user.is_email_verified:

        return redirect("accounts:verify_email_complete")

    return render(

        request,

        "accounts/verify_email.html"

    )


@never_cache
@login_required
@require_POST
@csrf_protect
def resend_verification(request):

    request_verification_email(request)

    return redirect("accounts:verify_email")


@never_cache
@require_GET
def verify_email_link(request, token):

    if re.fullmatch(r"[A-Za-z0-9_-]{43}", token):

        request.session[VERIFICATION_SESSION_KEY] = token

    else:

        request.session.pop(
            VERIFICATION_SESSION_KEY,
            None
        )

    response = redirect(
        "accounts:verify_email_confirm"
    )

    response["Referrer-Policy"] = "no-referrer"

    return response


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
@csrf_protect
def verify_email_confirm(request):

    token = request.session.get(
        VERIFICATION_SESSION_KEY
    )

    if request.method == "POST":

        try:

            verified = confirm_email_verification(
                request.user,
                token
            )

        except ValidationError:

            verified = False

        request.session.pop(
            VERIFICATION_SESSION_KEY,
            None
        )

        if verified:

            response = redirect(
                "accounts:verify_email_complete"
            )

        else:

            messages.error(
                request,
                "This verification link is invalid, expired, "
                "already used, or belongs to another account."
            )

            response = redirect(
                "accounts:verify_email"
            )

    else:

        response = render(

            request,

            "accounts/verify_email_confirm.html",

            {
                "has_token": bool(token),
            }

        )

    response["Referrer-Policy"] = "same-origin"

    return response


@never_cache
@login_required
@require_GET
def verify_email_complete(request):

    if not request.user.is_email_verified:

        return redirect("accounts:verify_email")

    return render(

        request,

        "accounts/verify_email_complete.html"

    )

@never_cache
@login_required
@require_http_methods(["GET", "POST"])
@csrf_protect
def change_email(request):

    if request.user.is_email_verified:

        messages.info(

            request,

            "This correction option is only available "
            "for unverified email addresses."

        )

        return redirect("accounts:dashboard")

    if request.method == "POST":

        form = EmailCorrectionForm(request.POST)

        if form.is_valid():

            new_email = form.cleaned_data["new_email"]

            current_password = form.cleaned_data["current_password"]

            if not reserve_recovery_request(
                request,
                request.user.email
            ):

                form.add_error(

                    None,

                    "Too many requests. Please try again later."

                )

            else:

                try:

                    with transaction.atomic():

                        account = CustomUser.objects.select_for_update().filter(

                            pk=request.user.pk,

                            is_active=True

                        ).first()

                        if account is None or account.is_email_verified:

                            raise ValidationError(

                                "Email correction is unavailable."

                            )

                        if not account.check_password(current_password):

                            raise ValidationError(

                                "Your current password is incorrect."

                            )

                        if account.email.strip().lower() == new_email:

                            raise ValidationError(

                                "Enter a different email address."

                            )

                        duplicate = CustomUser.objects.annotate(

                            normalized_email=Lower(Trim("email"))

                        ).exclude(

                            pk=account.pk

                        ).filter(

                            normalized_email=new_email

                        ).exists()

                        if duplicate:

                            raise ValidationError(

                                "This email address is unavailable."

                            )

                        account.email = new_email

                        account.verified_email = ""

                        account.email_verified_at = None

                        account.save(

                            update_fields=[

                                "email",

                                "verified_email",

                                "email_verified_at",

                                "updated_at",

                            ]

                        )

                        EmailVerificationChallenge.objects.filter(

                            user=account

                        ).delete()

                except ValidationError as error:

                    form.add_error(None, error)

                except IntegrityError:

                    if CustomUser.objects.annotate(

                        normalized_email=Lower(Trim("email"))

                    ).exclude(

                        pk=request.user.pk

                    ).filter(

                        normalized_email=new_email

                    ).exists():

                        form.add_error(

                            "new_email",

                            "This email address is unavailable."

                        )

                    else:

                        raise

                else:

                    request.session.pop(
                        VERIFICATION_SESSION_KEY,
                        None
                    )

                    request.user = account

                    update_session_auth_hash(
                        request,
                        account
                    )

                    messages.success(

                        request,

                        "Email address updated. Please verify your new email."

                    )

                    request_verification_email(request)

                    return redirect(
                        "accounts:verify_email"
                    )

    else:

        form = EmailCorrectionForm()

    return render(

        request,

        "accounts/change_email.html",

        {"form": form}

    )
import re
import secrets
import uuid

from smtplib import SMTPException

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponseBadRequest
from django.shortcuts import render, redirect
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import (
    sensitive_post_parameters,
    sensitive_variables
)
from django.views.decorators.http import (
    require_GET,
    require_POST,
    require_http_methods
)

from .forms import VerifiedEmailChangeForm

from .models import EmailChangeChallenge

from .security_views import get_security_layout

from .recovery_rate_limit import reserve_recovery_request

from .verification_service import hash_verification_token

from .email_change_service import (
    send_email_change_request,
    email_change_is_valid,
    process_email_change_token,
    cancel_pending_email_change
)


CONFIRMATION_SESSION_KEY = "verified_email_change_confirmation"


VALID_ACTIONS = {

    "approve-old",

    "verify-new",

    "cancel"

}


# EMAIL CHANGE PAGE

@sensitive_post_parameters("current_password")
@never_cache
@login_required
@require_http_methods(["GET", "POST"])
@csrf_protect
def verified_email_change(request):

    if not request.user.is_email_verified:

        return redirect("accounts:verify_email")

    layout_template = get_security_layout(request.user)

    rate_limited = False

    if request.method == "POST":

        if not reserve_recovery_request(

            request,

            request.user.email

        ):

            rate_limited = True

            form = VerifiedEmailChangeForm()

        else:

            form = VerifiedEmailChangeForm(request.POST)

            if form.is_valid():

                try:

                    send_email_change_request(

                        request.user,

                        form.cleaned_data["new_email"],

                        form.cleaned_data["current_password"]

                    )

                except ValidationError as error:

                    form.add_error(

                        None,

                        "; ".join(error.messages)

                    )

                except (SMTPException, OSError):

                    form.add_error(

                        None,

                        "Unable to send verification emails. "
                        "Please try again later."

                    )

                else:

                    request.session.pop(

                        CONFIRMATION_SESSION_KEY,

                        None

                    )

                    messages.success(

                        request,

                        "Confirmation emails have been sent "
                        "to both email addresses."

                    )

                    return redirect(

                        "accounts:verified_email_change"

                    )

    else:

        form = VerifiedEmailChangeForm()

    pending_change = EmailChangeChallenge.objects.filter(

        user=request.user

    ).first()

    if pending_change is not None:

        if not email_change_is_valid(

            request.user,

            pending_change

        ):

            pending_change = None

    response = render(

        request,

        "accounts/verified_email_change.html",

        {

            "layout_template": layout_template,

            "form": form,

            "pending_change": pending_change,

            "rate_limited": rate_limited,

            "email_change_active": True,

            "active_page": "email_change"

        },

        status=429 if rate_limited else 200

    )

    response["Referrer-Policy"] = "same-origin"

    return response


# OPEN LINK FROM EMAIL

@sensitive_variables("token")
@never_cache
@require_GET
def verified_email_change_link(request, action, token):

    if action not in VALID_ACTIONS:

        return HttpResponseBadRequest(

            "Invalid confirmation link."

        )

    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):

        return HttpResponseBadRequest(

            "Invalid confirmation link."

        )

    request.session[CONFIRMATION_SESSION_KEY] = {

        "action": action,

        "token": token,

        "confirmation_id": secrets.token_urlsafe(24)

    }

    response = redirect(

        "accounts:verified_email_change_confirm"

    )

    response["Referrer-Policy"] = "no-referrer"

    return response


# CHECK CONFIRMATION DETAILS

@sensitive_variables("pending", "token")
def get_confirmation_challenge(user, pending):

    if not isinstance(pending, dict):

        return None

    action = pending.get("action")

    token = pending.get("token")

    if action not in VALID_ACTIONS:

        return None

    if not isinstance(token, str):

        return None

    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):

        return None

    challenge = EmailChangeChallenge.objects.filter(

        user=user

    ).first()

    if challenge is None:

        return None

    if not email_change_is_valid(user, challenge):

        return None

    expected_digest = {

        "approve-old": challenge.old_token_digest,

        "verify-new": challenge.new_token_digest,

        "cancel": challenge.cancel_token_digest

    }[action]

    if not secrets.compare_digest(

        hash_verification_token(token),

        expected_digest

    ):

        return None

    if action == "approve-old" and challenge.old_approved_at:

        return None

    if action == "verify-new" and challenge.new_verified_at:

        return None

    return challenge


# CONFIRM EMAIL CHANGE

@sensitive_variables("pending")
@never_cache
@login_required
@require_http_methods(["GET", "POST"])
@csrf_protect
def verified_email_change_confirm(request):

    if not request.user.is_email_verified:

        raise PermissionDenied

    layout_template = get_security_layout(request.user)

    pending = request.session.get(

        CONFIRMATION_SESSION_KEY

    )

    challenge = get_confirmation_challenge(

        request.user,

        pending

    )

    if challenge is None:

        request.session.pop(

            CONFIRMATION_SESSION_KEY,

            None

        )

        messages.error(

            request,

            "This link is invalid, expired, already used, "
            "or belongs to another account."

        )

        return redirect(

            "accounts:verified_email_change"

        )

    if request.method == "POST":

        confirmation_id = request.POST.get(

            "confirmation_id",

            ""

        )

        if not re.fullmatch(

            r"[A-Za-z0-9_-]{32}",

            confirmation_id

        ) or not secrets.compare_digest(

            confirmation_id,

            pending["confirmation_id"]

        ):

            messages.error(

                request,

                "This confirmation page is outdated. "
                "Please open the email link again."

            )

            return redirect(

                "accounts:verified_email_change"

            )

        try:

            result = process_email_change_token(

                request.user,

                pending["action"],

                pending["token"]

            )

        except ValidationError as error:

            messages.error(

                request,

                "; ".join(error.messages)

            )

        else:

            if result == "completed":

                request.session.cycle_key()

                messages.success(

                    request,

                    "Your email address has been changed "
                    "and verified successfully."

                )

            elif result == "awaiting_confirmation":

                messages.success(

                    request,

                    "Confirmation received. Please complete "
                    "the confirmation from the other email address."

                )

            elif result == "cancelled":

                messages.success(

                    request,

                    "Your email change request has been cancelled."

                )

            elif result == "email_unavailable":

                messages.error(

                    request,

                    "The new email address is no longer available."

                )

            else:

                messages.error(

                    request,

                    "This confirmation link is no longer valid."

                )

        request.session.pop(

            CONFIRMATION_SESSION_KEY,

            None

        )

        return redirect(

            "accounts:verified_email_change"

        )

    response = render(

        request,

        "accounts/email_change_confirm.html",

        {

            "layout_template": layout_template,

            "pending_change": challenge,

            "confirmation_action": pending["action"],

            "confirmation_id": pending["confirmation_id"],

            "email_change_active": True,

            "active_page": "email_change"

        }

    )

    response["Referrer-Policy"] = "same-origin"

    return response


# CANCEL FROM ACCOUNT SETTINGS

@never_cache
@login_required
@require_POST
@csrf_protect
def verified_email_change_cancel(request):

    if not request.user.is_email_verified:

        raise PermissionDenied

    get_security_layout(request.user)

    try:

        request_id = uuid.UUID(

            request.POST.get("request_id", "")

        )

    except (ValueError, TypeError, AttributeError):

        return HttpResponseBadRequest(

            "Invalid request."

        )

    cancelled = cancel_pending_email_change(

        request.user,

        request_id

    )

    if cancelled:

        request.session.pop(

            CONFIRMATION_SESSION_KEY,

            None

        )

        messages.success(

            request,

            "Email change request cancelled successfully."

        )

    else:

        messages.error(

            request,

            "This email change request is no longer available."

        )

    return redirect(

        "accounts:verified_email_change"

    )
import logging

from smtplib import SMTPException

from django.contrib import messages

from django.core.exceptions import (
    ImproperlyConfigured,
    PermissionDenied,
)

from django.shortcuts import (
    get_object_or_404,
    redirect,
)

from django.views.decorators.http import require_POST

from django.views.decorators.csrf import csrf_protect

from accounts.models import CustomUser

from accounts.recovery_service import (
    get_recovery_email,
    send_username_reminder,
    send_password_reset_email,
)

from accounts.recovery_rate_limit import (
    reserve_recovery_request,
)

from .decorators import admin_required

from .models import AdminAuditLog


logger = logging.getLogger(__name__)


@admin_required
@require_POST
@csrf_protect
def send_account_recovery(request, pk):

    target = get_object_or_404(

        CustomUser,

        pk=pk,

        role__in=[

            CustomUser.Role.FARMER,

            CustomUser.Role.BUYER,

            CustomUser.Role.SELLER,

        ],

        is_staff=False,

        is_superuser=False

    )

    if target.pk == request.user.pk:

        raise PermissionDenied

    action = request.POST.get("action", "")

    reason = request.POST.get("reason", "").strip()

    if action not in ["username", "password"]:

        messages.error(
            request,
            "Invalid recovery action."
        )

        return redirect(
            "administration:user_detail",
            pk=target.pk
        )

    if not reason or len(reason) > 300:

        messages.error(
            request,
            "Enter a valid reason of up to 300 characters."
        )

        return redirect(
            "administration:user_detail",
            pk=target.pk
        )

    if not target.is_active:

        messages.error(
            request,
            "Account recovery is unavailable for inactive accounts."
        )

        return redirect(
            "administration:user_detail",
            pk=target.pk
        )
    if not target.is_email_verified:

        messages.error(

            request,

            "This user's email address has not been verified."

        )

        return redirect(

            "administration:user_detail",

            pk=target.pk

        )

    email = get_recovery_email(target)

    if not email:

        messages.error(
            request,
            "This user does not have a valid registered email."
        )

        return redirect(
            "administration:user_detail",
            pk=target.pk
        )

    if action == "password" and not target.has_usable_password():

        messages.error(
            request,
            "Password recovery is unavailable for this account."
        )

        return redirect(
            "administration:user_detail",
            pk=target.pk
        )

    if not reserve_recovery_request(request, email):

        messages.error(
            request,
            "Recovery request limit reached. Please try again later."
        )

        return redirect(
            "administration:user_detail",
            pk=target.pk
        )

    if action == "username":

        audit_action = "username_reminder"

    else:

        audit_action = "password_reset"

    # Record the authorized recovery request.
    # Never store passwords or reset tokens in audit logs.

    AdminAuditLog.objects.create(

        actor=request.user,

        target_user=target,

        actor_username=request.user.username,

        target_username=target.username,

        action=audit_action,

        reason=reason

    )

    try:

        if action == "username":

            sent = send_username_reminder(target)

        else:

            sent = send_password_reset_email(target)

    except (
        SMTPException,
        OSError,
        ValueError,
        ImproperlyConfigured,
    ) as error:

        logger.warning(
            "Admin account recovery failed: %s",
            type(error).__name__
        )

        sent = False

    if sent:

        if action == "username":

            messages.success(
                request,
                "Username reminder submitted for email delivery."
            )

        else:

            messages.success(
                request,
                "Password reset link submitted for email delivery."
            )

    else:

        messages.error(
            request,
            "Unable to submit the recovery email."
        )

    return redirect(

        "administration:user_detail",

        pk=target.pk

    )
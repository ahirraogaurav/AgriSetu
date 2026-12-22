import logging

from smtplib import SMTPException

from django.contrib.auth.forms import SetPasswordForm

from django.contrib.auth.views import PasswordResetConfirmView

from django.core.exceptions import ImproperlyConfigured

from django.shortcuts import render, redirect

from django.urls import reverse_lazy

from django.views.decorators.cache import never_cache

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import (
    require_GET,
    require_http_methods
)

from .forms import (
    UsernameRecoveryForm,
    PasswordRecoveryForm
)

from .recovery_rate_limit import reserve_recovery_request

from .recovery_service import (
    request_password_reset,
    request_username_reminder
)


logger = logging.getLogger(__name__)


@never_cache
@csrf_protect
@require_http_methods(["GET", "POST"])
def forgot_username(request):

    if request.method == "POST":

        form = UsernameRecoveryForm(request.POST)

        if form.is_valid():

            email = form.cleaned_data["email"]

            if reserve_recovery_request(request, email):

                try:

                    request_username_reminder(email)

                except (

                    SMTPException,

                    OSError,

                    ValueError,

                    ImproperlyConfigured

                ) as error:

                    logger.warning(

                        "Username recovery delivery failed: %s",

                        type(error).__name__

                    )

            return redirect("accounts:recovery_sent")

    else:

        form = UsernameRecoveryForm()

    return render(

        request,

        "accounts/forgot_username.html",

        {

            "form": form

        }

    )


@never_cache
@csrf_protect
@require_http_methods(["GET", "POST"])
def forgot_password(request):

    if request.method == "POST":

        form = PasswordRecoveryForm(request.POST)

        if form.is_valid():

            username = form.cleaned_data["username"]

            email = form.cleaned_data["email"]

            if reserve_recovery_request(request, email):

                try:

                    request_password_reset(

                        username=username,

                        email=email

                    )

                except (

                    SMTPException,

                    OSError,

                    ValueError,

                    ImproperlyConfigured

                ) as error:

                    logger.warning(

                        "Password recovery delivery failed: %s",

                        type(error).__name__

                    )

            return redirect("accounts:recovery_sent")

    else:

        form = PasswordRecoveryForm()

    return render(

        request,

        "accounts/forgot_password.html",

        {

            "form": form

        }

    )


@never_cache
@require_GET
def recovery_sent(request):

    return render(

        request,

        "accounts/recovery_sent.html"

    )


class RecoverySetPasswordForm(SetPasswordForm):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["new_password1"].widget.attrs.update({

            "class": "form-control",

            "placeholder": "Enter new password",

            "autocomplete": "new-password"

        })

        self.fields["new_password2"].widget.attrs.update({

            "class": "form-control",

            "placeholder": "Confirm new password",

            "autocomplete": "new-password"

        })


class ActivePasswordResetConfirmView(PasswordResetConfirmView):

    template_name = "accounts/password_reset_confirm.html"

    form_class = RecoverySetPasswordForm

    success_url = reverse_lazy(

        "accounts:password_reset_complete"

    )

    post_reset_login = False


    def get_user(self, uidb64):

        user = super().get_user(uidb64)

        if user is None:

            return None

        if (

            not user.is_active

            or not user.has_usable_password()

            or not user.is_email_verified

        ):

            return None

        return user


    def dispatch(self, request, *args, **kwargs):

        response = super().dispatch(
            request,
            *args,
            **kwargs
        )

        if kwargs.get("token") == self.reset_url_token:

            response["Referrer-Policy"] = "same-origin"

        else:

            response["Referrer-Policy"] = "no-referrer"

        return response
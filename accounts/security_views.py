from django.contrib import messages

from django.contrib.auth import update_session_auth_hash

from django.contrib.auth.decorators import login_required

from django.core.exceptions import PermissionDenied

from django.db import transaction

from django.shortcuts import render, redirect

from django.views.decorators.cache import never_cache

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.debug import sensitive_post_parameters

from django.views.decorators.http import require_http_methods

from .forms import AccountPasswordChangeForm

from .models import CustomUser

from .recovery_rate_limit import reserve_recovery_request


def get_security_layout(user):

    layouts = {

        CustomUser.Role.FARMER: "layouts/farmer_base.html",

        CustomUser.Role.BUYER: "layouts/buyer_base.html",

        CustomUser.Role.SELLER: "layouts/seller_base.html",

        CustomUser.Role.ADMIN: "administration/base.html",

    }

    if user.role not in layouts:

        raise PermissionDenied

    if user.role == CustomUser.Role.ADMIN:

        if not user.is_staff or not user.is_superuser:

            raise PermissionDenied

    return layouts[user.role]


@sensitive_post_parameters(
    "old_password",
    "new_password1",
    "new_password2"
)
@never_cache
@login_required
@require_http_methods(["GET", "POST"])
@csrf_protect
def change_password(request):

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

            form = AccountPasswordChangeForm(
                request.user
            )

        else:

            changed_user = None

            with transaction.atomic():

                account = CustomUser.objects.select_for_update().filter(

                    pk=request.user.pk,

                    is_active=True

                ).first()

                if account is None or not account.is_email_verified:

                    raise PermissionDenied

                form = AccountPasswordChangeForm(

                    account,

                    request.POST

                )

                if form.is_valid():

                    changed_user = form.save(commit=False)

                    changed_user.save(

                        update_fields=[

                            "password",

                            "updated_at",

                        ]

                    )

            if changed_user is not None:

                update_session_auth_hash(

                    request,

                    changed_user

                )

                messages.success(

                    request,

                    "Your password has been changed successfully."

                )

                return redirect(
                    "accounts:change_password"
                )

    else:

        form = AccountPasswordChangeForm(
            request.user
        )

    return render(

        request,

        "accounts/change_password.html",

        {

            "form": form,

            "layout_template": layout_template,

            "rate_limited": rate_limited,

            "password_change_active": True,

            "active_page": "password_change",

        },

        status=429 if rate_limited else 200

    )
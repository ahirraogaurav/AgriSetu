from functools import wraps

from django.contrib.auth.decorators import login_required

from django.core.exceptions import PermissionDenied

from django.views.decorators.cache import never_cache


def admin_required(view_func):

    @never_cache
    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        user = request.user

        if not (

            user.is_active

            and user.is_staff

            and user.is_superuser

        ):

            raise PermissionDenied(

                "Administrator access is required."

            )

        return view_func(

            request,

            *args,

            **kwargs

        )

    return wrapper
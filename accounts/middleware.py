from django.conf import settings

from django.shortcuts import redirect

from django.http import HttpResponseForbidden


class EmailVerificationMiddleware:

    ALLOWED_ROUTES = {

        "accounts:login",

        "accounts:logout",

        "accounts:verify_email",

        "accounts:resend_verification",

        "accounts:verify_email_link",

        "accounts:verify_email_confirm",

        "accounts:verify_email_complete",

        "accounts:change_email",

        "admin:logout",

        "support:contact",

        "support:contact_success",

        "core:privacy_policy",

        "core:terms_and_conditions",

        "core:ai_disclaimer",

        

    }

    def __init__(self, get_response):

        self.get_response = get_response

    def __call__(self, request):

        return self.get_response(request)

    def process_view(
        self,
        request,
        view_func,
        view_args,
        view_kwargs
    ):

        if not settings.EMAIL_VERIFICATION_REQUIRED:

            return None

        if not request.user.is_authenticated:

            return None

        if request.user.is_email_verified:

            return None

        route = request.resolver_match.view_name

        if route in self.ALLOWED_ROUTES:

            return None

        if request.method in ["GET", "HEAD"]:

            return redirect(
                "accounts:verify_email"
            )

        return HttpResponseForbidden(

            "Verify your email address before continuing."

        )
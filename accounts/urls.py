from django.urls import path
from . import notification_views
from django.contrib.auth.views import (
    LoginView,
    LogoutView
)
from django.contrib.auth.views import PasswordResetCompleteView
from . import verification_views
from . import recovery_views
from . import views
from . import security_views
from .forms import LoginForm
from . import email_change_views

app_name = 'accounts'


urlpatterns = [

    path(

        'register/',

        views.register,

        name='register'

    ),

    path(

        'login/',

        LoginView.as_view(

            template_name='accounts/login.html',

            authentication_form=LoginForm,

            redirect_authenticated_user=True

        ),

        name='login'

    ),

    path(

        'logout/',

        LogoutView.as_view(),

        name='logout'

    ),

    path(

        'dashboard/',

        views.dashboard,

        name='dashboard'

    ),
    path(

    "profile/personal/",

    views.personal_profile,

    name="personal_profile"

),

path(

    "profile/personal/edit/",

    views.edit_personal_profile,

    name="edit_personal_profile"

),
path(
    "profile/location-options/",
    views.profile_location_options,
    name="profile_location_options"
),
path(

    "notifications/",

    notification_views.notification_center,

    name="notification_center"

),

path(

    "notifications/<int:notification_id>/open/",

    notification_views.notification_open,

    name="notification_open"

),

path(

    "notifications/read-all/",

    notification_views.notifications_read_all,

    name="notifications_read_all"

),

path(

    "notifications/unread-count/",

    notification_views.notification_unread_count,

    name="notification_unread_count"

),
path(

    "forgot-username/",

    recovery_views.forgot_username,

    name="forgot_username"

),

path(

    "forgot-password/",

    recovery_views.forgot_password,

    name="forgot_password"

),

path(

    "recovery-sent/",

    recovery_views.recovery_sent,

    name="recovery_sent"

),

path(

    "reset-password/<uidb64>/<token>/",

    recovery_views.ActivePasswordResetConfirmView.as_view(),

    name="password_reset_confirm"

),

path(

    "reset-password/complete/",

    PasswordResetCompleteView.as_view(

        template_name="accounts/password_reset_complete.html"

    ),

    name="password_reset_complete"

),
path(

    "verify-email/",

    verification_views.verify_email,

    name="verify_email"

),

path(

    "verify-email/resend/",

    verification_views.resend_verification,

    name="resend_verification"

),

path(

    "verify-email/link/<str:token>/",

    verification_views.verify_email_link,

    name="verify_email_link"

),

path(

    "verify-email/confirm/",

    verification_views.verify_email_confirm,

    name="verify_email_confirm"

),

path(

    "verify-email/complete/",

    verification_views.verify_email_complete,

    name="verify_email_complete"

),
path(

    "change-email/",

    verification_views.change_email,

    name="change_email"

),
path(

    "change-password/",

    security_views.change_password,

    name="change_password"

),
    path(

        "security/change-email/",

        email_change_views.verified_email_change,

        name="verified_email_change"

    ),

    path(

        "security/change-email/link/<str:action>/<str:token>/",

        email_change_views.verified_email_change_link,

        name="verified_email_change_link"

    ),

    path(

        "security/change-email/confirm/",

        email_change_views.verified_email_change_confirm,

        name="verified_email_change_confirm"

    ),

    path(

        "security/change-email/cancel/",

        email_change_views.verified_email_change_cancel,

        name="verified_email_change_cancel"

    ),
]
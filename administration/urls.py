from django.urls import path

from . import views, recovery_views, review_views


app_name = "administration"


urlpatterns = [

    # Dashboard
    path(
        "",
        views.dashboard,
        name="dashboard"
    ),

    # User management
    path(
        "users/",
        views.user_management,
        name="users"
    ),

    path(
        "users/<int:pk>/",
        views.user_detail,
        name="user_detail"
    ),

    path(
        "users/<int:pk>/status/",
        views.change_user_status,
        name="change_user_status"
    ),

    path(
        "users/<int:pk>/recovery/",
        recovery_views.send_account_recovery,
        name="send_account_recovery"
    ),

    # Marketplace management
    path(
        "marketplace/<str:listing_type>/",
        views.marketplace_listings,
        name="marketplace_listings"
    ),

    path(
        "marketplace/<str:listing_type>/<int:pk>/",
        views.marketplace_listing_detail,
        name="marketplace_listing_detail"
    ),

    path(
        "marketplace/<str:listing_type>/<int:pk>/moderate/",
        views.marketplace_listing_moderation,
        name="marketplace_listing_moderation"
    ),

    # Order management
    path(
        "orders/<str:order_type>/",
        views.order_management,
        name="orders"
    ),

    path(
        "orders/<str:order_type>/<int:pk>/",
        views.order_detail,
        name="order_detail"
    ),

    # AI analytics
    path(
        "ai-analytics/",
        views.ai_analytics,
        name="ai_analytics"
    ),

    # Activity logs
    path(
        "activity/<str:log_type>/",
        views.activity_logs,
        name="activity_logs"
    ),

    # Review moderation
    path(
        "review-reports/",
        review_views.review_reports,
        name="review_reports"
    ),

    path(
        "review-reports/<int:pk>/",
        review_views.review_report_detail,
        name="review_report_detail"
    ),

    path(
        "review-reports/<int:pk>/action/",
        review_views.review_report_action,
        name="review_report_action"
    ),

]
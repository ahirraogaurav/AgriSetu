from django.urls import path

from . import views, admin_views


app_name = "feedback"


urlpatterns = [

    path(

        "",

        views.dashboard,

        name="dashboard"

    ),

    path(

        "manage/",

        admin_views.dashboard,

        name="admin_dashboard"

    ),

    path(

        "manage/<uuid:reference>/review/",

        admin_views.review_feedback,

        name="admin_review"

    )

]
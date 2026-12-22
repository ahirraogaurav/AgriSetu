from django.urls import path
from . import weather_views
from . import views
from . import diary_views
from . import season_views
from . import finance_views
from . import calendar_views
app_name = 'farmers'


urlpatterns = [

    path(

        'dashboard/',

        views.dashboard,

        name='dashboard'

    ),

    path(

        'profile/',

        views.profile,

        name='profile'

    ),

    path(

        'profile/edit/',

        views.edit_profile,

        name='edit_profile'

    ),
    path(
        "locations/",
        views.location_options,
        name="location_options"
    ),
    path(
        "weather/current/",
        weather_views.weather_current,
        name="weather_current"
    ),
        # Farm Diary

    path(
        "diary/",
        diary_views.diary_home,
        name="diary_home"
    ),

    path(
        "diary/add/",
        diary_views.diary_create,
        name="diary_create"
    ),

    path(
        "diary/<int:pk>/edit/",
        diary_views.diary_edit,
        name="diary_edit"
    ),

    path(
        "diary/<int:pk>/delete/",
        diary_views.diary_delete,
        name="diary_delete"
    ),
        # Crop Season Management

    path(
        "crop-seasons/",
        season_views.season_home,
        name="season_home"
    ),

    path(
        "crop-seasons/add/",
        season_views.season_create,
        name="season_create"
    ),

    path(
        "crop-seasons/<int:pk>/",
        season_views.season_detail,
        name="season_detail"
    ),

    path(
        "crop-seasons/<int:pk>/edit/",
        season_views.season_edit,
        name="season_edit"
    ),

    path(
        "crop-seasons/<int:pk>/delete/",
        season_views.season_delete,
        name="season_delete"
    ),
        # Farm Finance Management

    path(
        "finance/",
        finance_views.finance_home,
        name="finance_home"
    ),

    path(
        "finance/add/",
        finance_views.finance_create,
        name="finance_create"
    ),

    path(
        "finance/<int:pk>/edit/",
        finance_views.finance_edit,
        name="finance_edit"
    ),

    path(
        "finance/<int:pk>/delete/",
        finance_views.finance_delete,
        name="finance_delete"
    ),

    path(
        "finance/export/",
        finance_views.finance_export_csv,
        name="finance_export_csv"
    ),
        # Farm Activity Calendar

    path(
        "calendar/",
        calendar_views.calendar_home,
        name="calendar_home"
    ),

    path(
        "calendar/add/",
        calendar_views.calendar_task_create,
        name="calendar_task_create"
    ),

    path(
        "calendar/task/<int:pk>/",
        calendar_views.calendar_task_detail,
        name="calendar_task_detail"
    ),

    path(
        "calendar/task/<int:pk>/edit/",
        calendar_views.calendar_task_edit,
        name="calendar_task_edit"
    ),

    path(
        "calendar/task/<int:pk>/delete/",
        calendar_views.calendar_task_delete,
        name="calendar_task_delete"
    ),
    path(

    "calendar/generate/",

    calendar_views.crop_schedule_generate,

    name="crop_schedule_generate"

),
]
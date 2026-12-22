from django.urls import path
from . import saved_crop_views
from . import views

from . import comparison_views


app_name = "buyers"


urlpatterns = [

    path(

        "dashboard/",

        views.dashboard,

        name="dashboard"

    ),

    path(

        "compare/",

        comparison_views.compare_crops,

        name="compare_crops"

    ),

    path(

        "compare/add/<int:listing_id>/",

        comparison_views.add_comparison,

        name="add_comparison"

    ),

    path(

        "compare/remove/<int:listing_id>/",

        comparison_views.remove_comparison,

        name="remove_comparison"

    ),

    path(

        "compare/clear/",

        comparison_views.clear_comparison_view,

        name="clear_comparison"

    ),
    path(

    "saved-crops/",

    saved_crop_views.saved_crops,

    name="saved_crops"

),

path(

    "saved-crops/<int:pk>/save/",

    saved_crop_views.save_crop,

    name="save_crop"

),

path(

    "saved-crops/<int:pk>/remove/",

    saved_crop_views.remove_saved_crop,

    name="remove_saved_crop"

),

]
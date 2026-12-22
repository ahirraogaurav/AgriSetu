from django.urls import path

from . import views

from . import admin_views
app_name = "support"


urlpatterns = [

    path(

        "contact/",

        views.contact,

        name="contact"

    ),

    path(

        "contact/success/",

        views.contact_success,

        name="contact_success"

    ),

    path(

        "",

        views.dashboard,

        name="dashboard"

    ),

    path(

        "tickets/create/",

        views.create_ticket,

        name="create_ticket"

    ),

    path(

        "tickets/<uuid:reference>/",

        views.ticket_detail,

        name="ticket_detail"

    ),

    path(

        "tickets/<uuid:reference>/reply/",

        views.ticket_reply,

        name="ticket_reply"

    ),
        path(

        "manage/",

        admin_views.dashboard,

        name="admin_dashboard"

    ),

    path(

        "manage/tickets/<uuid:reference>/",

        admin_views.ticket_detail,

        name="admin_ticket_detail"

    ),

    path(

        "manage/tickets/<uuid:reference>/reply/",

        admin_views.ticket_reply,

        name="admin_ticket_reply"

    ),

    path(

        "manage/tickets/<uuid:reference>/status/",

        admin_views.ticket_status,

        name="admin_ticket_status"

    ),

]
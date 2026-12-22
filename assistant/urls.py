from django.urls import path

from django.views.decorators.cache import never_cache

from . import views


app_name = "assistant"


urlpatterns = [

    path(
        "",
        never_cache(views.home),
        name="home"
    ),

    path(
        "chat/create/",
        never_cache(views.create_chat),
        name="create_chat"
    ),

    path(
        "chat/<int:pk>/",
        never_cache(views.conversation_detail),
        name="conversation_detail"
    ),

    path(
        "chat/<int:pk>/send/",
        never_cache(views.send_chat_message),
        name="send_message"
    ),

    path(
        "chat/<int:pk>/rename/",
        never_cache(views.rename_chat),
        name="rename_chat"
    ),

    path(
        "chat/<int:pk>/language/",
        never_cache(views.change_language),
        name="change_language"
    ),

    path(
        "chat/<int:pk>/delete/",
        never_cache(views.delete_chat),
        name="delete_chat"
    ),

]
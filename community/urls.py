from django.urls import path

from . import views
from django.views.decorators.cache import never_cache

app_name = "community"


urlpatterns = [

    path(

        "",

        views.home,

        name="home"

    ),

    path(

        "profile/edit/",

        views.edit_profile,

        name="edit_profile"

    ),

    path(

        "members/",

        views.members,

        name="members"

    ),

    path(

        "members/<int:pk>/",

        views.member_detail,

        name="member_detail"

    ),
path(

    "members/<int:pk>/connect/",

    views.connect,

    name="connect"

),

path(

    "connections/",

    views.connections,

    name="connections"

),

path(

    "connections/<int:pk>/action/",

    views.connection_action,

    name="connection_action"

),
path(

    "feed/",

    views.feed,

    name="feed"

),

path(

    "posts/create/",

    views.create_post,

    name="create_post"

),

path(

    "posts/<int:pk>/edit/",

    views.edit_post,

    name="edit_post"

),

path(

    "posts/<int:pk>/delete/",

    views.delete_post,

    name="delete_post"

),

path(

    "posts/<int:pk>/image/",

    views.post_image,

    name="post_image"

),
path(

    "groups/",

    views.my_groups,

    name="my_groups"

),
path(

    "groups/create/",

    views.create_group,

    name="create_group"

),
path(

    "groups/<int:group_id>/invite/",

    views.invite_group_members,

    name="invite_group_members"

),
path(

    "groups/invitations/<int:membership_id>/respond/",

    views.group_invitation_action,

    name="group_invitation_action"

),
path(

    "groups/<int:group_id>/",

    views.group_detail,

    name="group_detail"

),
path(

    "groups/<int:group_id>/posts/create/",

    views.group_post_form,

    name="create_group_post"

),

path(

    "groups/<int:group_id>/posts/<int:post_id>/edit/",

    views.group_post_form,

    name="edit_group_post"

),

path(

    "groups/<int:group_id>/posts/<int:post_id>/delete/",

    views.delete_group_post,

    name="delete_group_post"

),
path(

    "groups/<int:group_id>/manage/",

    views.manage_group,

    name="manage_group"

),

path(

    "groups/<int:group_id>/members/<int:membership_id>/remove/",

    views.remove_group_member_action,

    name="remove_group_member"

),

path(

    "groups/<int:group_id>/leave/",

    views.leave_group,

    name="leave_group"

),
path(

    "groups/<int:group_id>/members/<int:membership_id>/admin/",

    views.group_admin_action,

    name="group_admin_action"

),

path(

    "posts/<int:pk>/like/",

    views.post_like_action,

    name="post_like_action"

),
path(

    "posts/<int:pk>/discussion/",

    views.post_discussion,

    name="post_discussion"

),
path(

    "posts/<int:post_id>/comments/<int:comment_id>/edit/",

    views.edit_comment,

    name="edit_comment"

),

path(

    "posts/<int:post_id>/comments/<int:comment_id>/delete/",

    views.delete_comment,

    name="delete_comment"

),
path(

    "posts/<int:post_id>/report/",

    views.report_content,

    name="report_post"

),

path(

    "posts/<int:post_id>/comments/<int:comment_id>/report/",

    views.report_content,

    name="report_comment"

),
path(

    "groups/<int:group_id>/reports/",

    views.group_reports,

    name="group_reports"

),
path(
    "reports/public/",
    views.public_report_review,
    name="public_report_review"
),

path(
    "reports/public/<int:report_id>/image/",
    views.public_report_image,
    name="public_report_image"
),
path(
    "members/<int:pk>/block/",
    views.member_block_action,
    name="member_block_action"
),
path(
    "blocked-members/",
    views.blocked_members,
    name="blocked_members"
),

path(
    "blocked-members/<int:block_id>/unblock/",
    views.unblock_blocked_member,
    name="unblock_blocked_member"
),
    # PRIVATE MESSAGING

    path(
    "messages/",
    never_cache(views.private_inbox),
    name="private_inbox"
),

    path(
        "messages/start/<int:pk>/",
        views.start_message_conversation,
        name="start_message_conversation"
    ),

    path(
        "members/<int:pk>/message/",
        views.start_message_conversation,
        name="start_message_conversation_legacy"
    ),

    path(
    "messages/<int:conversation_id>/",
    never_cache(views.private_conversation),
    name="private_conversation"
),

    path(
        "messages/<int:conversation_id>/read/",
        views.mark_private_messages_read,
        name="mark_private_messages_read"
    ),

    path(
        "messages/<int:conversation_id>/delete/<int:message_id>/",
        views.delete_private_message,
        name="delete_private_message"
    ),

    path(
        "messages/<int:conversation_id>/live/",
        views.private_chat_live,
        name="private_chat_live"
    ),

    path(
        "messages/unread-count/",
        views.private_unread_count,
        name="private_unread_count"
    ),

]
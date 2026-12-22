from django.contrib.auth.decorators import login_required

from django.core.paginator import Paginator

from django.http import JsonResponse

from django.shortcuts import render, redirect

from django.urls import reverse

from django.views.decorators.http import (

    require_GET,

    require_POST

)

from django.views.decorators.cache import never_cache

from community.services import get_community_layout

from .models import PlatformNotification, CustomUser

from .services.notification_service import (

    get_user_notifications,

    get_unread_notification_count,

    mark_notification_read,

    mark_all_notifications_read

)


def get_notification_destination(notification, user):

    destinations = {

        PlatformNotification.Destination.CONNECTIONS:

            "community:connections",

        PlatformNotification.Destination.GROUPS:

            "community:my_groups"

    }

    if user.role == CustomUser.Role.FARMER:

        destinations[

            PlatformNotification.Destination.FARMER_REQUESTS

        ] = "marketplace:buyer_requests"
        destinations[

            PlatformNotification.Destination.FARM_CALENDAR

        ] = "farmers:calendar_home"

    if user.role == CustomUser.Role.BUYER:

        destinations[

            PlatformNotification.Destination.BUYER_REQUESTS

        ] = "marketplace:buyer_purchase_requests"

    if user.role in [

        CustomUser.Role.FARMER,

        CustomUser.Role.BUYER

    ]:

        destinations[

            PlatformNotification.Destination.CROP_ORDERS

        ] = "marketplace:my_orders"

        destinations[

            PlatformNotification.Destination.PRODUCT_ORDERS

        ] = "marketplace:my_product_orders"

    if user.role == CustomUser.Role.SELLER:

        destinations[

            PlatformNotification.Destination.SELLER_ORDERS

        ] = "sellers:product_orders"
    if user.role in [

        CustomUser.Role.FARMER,

        CustomUser.Role.BUYER,

        CustomUser.Role.SELLER

    ]:

        destinations[

            PlatformNotification.Destination.SUPPORT_TICKETS

        ] = "support:dashboard"

    route_name = destinations.get(

        notification.destination

    )

    if route_name:

        return reverse(route_name)

    return None


@login_required
@never_cache
@require_GET
def notification_center(request):

    layout_template = get_community_layout(

        request.user

    )

    notifications = get_user_notifications(

        request.user

    )

    total_notifications = notifications.count()

    unread_notifications = get_unread_notification_count(

        request.user

    )

    selected_status = request.GET.get("status", "all")

    if selected_status not in ["all", "unread"]:

        selected_status = "all"

    if selected_status == "unread":

        notifications = notifications.filter(

            read_at__isnull=True

        )

    paginator = Paginator(notifications, 15)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    for notification in page_obj:

        notification.target_url = get_notification_destination(

            notification,

            request.user

        )

    return render(

        request,

        "accounts/notifications.html",

        {

            "layout_template": layout_template,

            "notifications_active": True,

            "page_obj": page_obj,

            "total_notifications": total_notifications,

            "unread_notifications": unread_notifications,

            "selected_status": selected_status

        }

    )


@login_required
@require_POST
def notification_open(request, notification_id):

    get_community_layout(request.user)

    notification = mark_notification_read(

        request.user,

        notification_id

    )

    destination = get_notification_destination(

        notification,

        request.user

    )

    if destination:

        return redirect(destination)

    return redirect("accounts:notification_center")


@login_required
@require_POST
def notifications_read_all(request):

    get_community_layout(request.user)

    mark_all_notifications_read(request.user)

    return redirect("accounts:notification_center")


@login_required
@never_cache
@require_GET
def notification_unread_count(request):

    get_community_layout(request.user)

    return JsonResponse({

        "status": "success",

        "unread_count": get_unread_notification_count(

            request.user

        )

    })
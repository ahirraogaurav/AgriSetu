from .services.notification_service import (

    get_unread_notification_count

)


def platform_notification_count(request):

    user = request.user

    count = 0

    if user.is_authenticated and user.is_active:

        count = get_unread_notification_count(user)

    return {

        "platform_unread_count": count

    }
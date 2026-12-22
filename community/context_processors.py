from django.core.exceptions import ValidationError

from .services import COMMUNITY_ROLES

from .messaging_service import get_unread_message_count


def community_unread_messages(request):

    user = request.user

    if not (

        user.is_authenticated

        and user.is_active

        and user.role in COMMUNITY_ROLES

    ):

        return {

            "community_unread_count": 0

        }

    try:

        unread_count = get_unread_message_count(user)

    except ValidationError:

        unread_count = 0

    return {

        "community_unread_count": unread_count

    }
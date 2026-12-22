from urllib.parse import urlsplit

from django.urls import reverse

from django.utils.http import url_has_allowed_host_and_scheme


def get_order_list_return_url(request, return_to):

    fallback = reverse("sellers:product_orders")

    if not return_to:

        return fallback

    if not return_to.startswith("/"):

        return fallback

    if not url_has_allowed_host_and_scheme(

        return_to,

        allowed_hosts={request.get_host()},

        require_https=request.is_secure()

    ):

        return fallback

    try:

        parts = urlsplit(return_to)

    except ValueError:

        return fallback

    if parts.scheme or parts.netloc or parts.fragment:

        return fallback

    if parts.path != fallback:

        return fallback

    return return_to
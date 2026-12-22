from urllib.parse import urlsplit

from django.shortcuts import redirect
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme


def redirect_after_purchase_request(request, pk):

    return_to = request.POST.get("return_to", "")

    allowed_paths = {

        reverse("marketplace:buyer_purchase_requests"),

        reverse(

            "marketplace:buyer_purchase_request_detail",

            args=[pk]

        )

    }

    if return_to and len(return_to) <= 2048:

        try:

            parsed_url = urlsplit(return_to)

            if (

                not parsed_url.scheme

                and not parsed_url.netloc

                and not parsed_url.fragment

                and parsed_url.path in allowed_paths

                and url_has_allowed_host_and_scheme(

                    return_to,

                    allowed_hosts={request.get_host()},

                    require_https=request.is_secure()

                )

            ):

                return redirect(return_to)

        except ValueError:

            pass

    return redirect("marketplace:buyer_purchase_requests")
from urllib.parse import urlsplit

from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.shortcuts import render, redirect, get_object_or_404

from django.urls import reverse

from django.utils.http import url_has_allowed_host_and_scheme

from django.views.decorators.cache import never_cache

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import require_GET, require_POST

from accounts.decorators import role_required

from accounts.models import CustomUser

from marketplace.catalogue_service import get_available_crop_listings

from marketplace.comparison_service import (

    MAX_COMPARISON_ITEMS,

    get_comparison_listings,

    save_comparison_ids,

    clear_comparison,

)


def comparison_redirect(request):

    target = request.POST.get("return_to", "")

    if target and len(target) <= 2048:

        if url_has_allowed_host_and_scheme(

            target,

            allowed_hosts={request.get_host()},

            require_https=request.is_secure()

        ):

            parts = urlsplit(target)

            if (

                not parts.scheme

                and not parts.netloc

                and not parts.fragment

                and parts.path == reverse("marketplace:catalogue")

            ):

                return redirect(target)

    return redirect("buyers:compare_crops")


@never_cache
@login_required
@role_required(CustomUser.Role.BUYER)
@require_GET
def compare_crops(request):

    listings = get_comparison_listings(request)

    return render(

        request,

        "buyers/compare_crops.html",

        {

            "listings": listings,

            "comparison_count": len(listings),

            "max_items": MAX_COMPARISON_ITEMS,

            "comparison_active": True,

            "active_page": "compare_crops",

        }

    )


@never_cache
@login_required
@role_required(CustomUser.Role.BUYER)
@require_POST
@csrf_protect
def add_comparison(request, listing_id):

    listing = get_object_or_404(

        get_available_crop_listings(),

        pk=listing_id

    )

    ids = [

        item.pk

        for item in get_comparison_listings(request)

    ]

    if listing.pk in ids:

        messages.info(

            request,

            "This crop is already selected for comparison."

        )

    elif len(ids) >= MAX_COMPARISON_ITEMS:

        messages.warning(

            request,

            "You can compare a maximum of four crop listings."

        )

    else:

        ids.append(listing.pk)

        save_comparison_ids(request, ids)

        messages.success(

            request,

            "Crop added to comparison."

        )

    return comparison_redirect(request)


@never_cache
@login_required
@role_required(CustomUser.Role.BUYER)
@require_POST
@csrf_protect
def remove_comparison(request, listing_id):

    ids = [

        item.pk

        for item in get_comparison_listings(request)

        if item.pk != listing_id

    ]

    save_comparison_ids(request, ids)

    messages.success(

        request,

        "Crop removed from comparison."

    )

    return comparison_redirect(request)


@never_cache
@login_required
@role_required(CustomUser.Role.BUYER)
@require_POST
@csrf_protect
def clear_comparison_view(request):

    clear_comparison(request)

    messages.success(

        request,

        "Crop comparison cleared."

    )

    return redirect("buyers:compare_crops")
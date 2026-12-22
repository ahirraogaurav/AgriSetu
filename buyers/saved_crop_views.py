from urllib.parse import urlsplit

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST

from accounts.decorators import role_required
from accounts.models import CustomUser

from marketplace.catalogue_service import get_available_crop_listings

from .models import SavedCrop


# Safe return to marketplace or wishlist

def get_saved_crop_redirect(request):

    return_to = request.POST.get("return_to", "")

    if return_to and len(return_to) <= 2048:

        try:

            parsed_url = urlsplit(return_to)

            if (

                not parsed_url.scheme

                and not parsed_url.netloc

                and not parsed_url.fragment

                and parsed_url.path == reverse(
                    "marketplace:catalogue"
                )

                and url_has_allowed_host_and_scheme(

                    return_to,

                    allowed_hosts={request.get_host()},

                    require_https=request.is_secure()

                )

            ):

                return redirect(return_to)

        except ValueError:

            pass

    return redirect("buyers:saved_crops")


# ==========================================
# SAVED CROPS PAGE
# ==========================================

@never_cache
@login_required
@role_required(CustomUser.Role.BUYER)
@require_GET
def saved_crops(request):

    saved_items = SavedCrop.objects.filter(

        buyer=request.user

    ).order_by(

        "-created_at",

        "-pk"

    )

    paginator = Paginator(saved_items, 12)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    listing_ids = [

        item.listing_id

        for item in page_obj

    ]

    available_listings = {

        listing.pk: listing

        for listing in get_available_crop_listings().filter(

            pk__in=listing_ids

        )

    }

    for item in page_obj:

        item.available_listing = available_listings.get(

            item.listing_id

        )

    return render(

        request,

        "buyers/saved_crops.html",

        {

            "page_obj": page_obj,

            "saved_total": paginator.count,

            "saved_crops_active": True,

            "active_page": "saved_crops",

        }

    )


# ==========================================
# SAVE CROP
# ==========================================

@never_cache
@login_required
@role_required(CustomUser.Role.BUYER)
@require_POST
@csrf_protect
def save_crop(request, pk):

    listing = get_object_or_404(

        get_available_crop_listings(),

        pk=pk

    )

    saved_item, created = SavedCrop.objects.get_or_create(

        buyer=request.user,

        listing=listing

    )

    if created:

        messages.success(

            request,

            "Crop added to your saved listings."

        )

    else:

        messages.info(

            request,

            "This crop is already saved."

        )

    return get_saved_crop_redirect(request)


# ==========================================
# REMOVE SAVED CROP
# ==========================================

@never_cache
@login_required
@role_required(CustomUser.Role.BUYER)
@require_POST
@csrf_protect
def remove_saved_crop(request, pk):

    deleted, _ = SavedCrop.objects.filter(

        buyer=request.user,

        listing_id=pk

    ).delete()

    if deleted:

        messages.success(

            request,

            "Crop removed from your saved listings."

        )

    else:

        messages.info(

            request,

            "This crop is not in your saved listings."

        )

    return get_saved_crop_redirect(request)
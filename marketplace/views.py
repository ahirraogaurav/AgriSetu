from django.shortcuts import render, redirect
from django.db import transaction
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.contrib.auth.decorators import login_required
from .models import CropOrder
from urllib.parse import urlencode
from .comparison_service import get_comparison_listings
from django.db.models import F
from buyers.models import SavedCrop
from .catalogue_forms import CropCatalogueFilterForm
from urllib.parse import urlencode
from django.shortcuts import get_object_or_404
from django.db.models import Count, Q
from .purchase_request_navigation import redirect_after_purchase_request
from django.views.decorators.cache import never_cache
from urllib.parse import urlencode
from django.http import FileResponse
from .crop_order_navigation import redirect_after_crop_order
from .crop_order_pdf import generate_crop_order_pdf
from django.db.models import Count, Q
from marketplace.services.review_service import (

    get_crop_review_summary,

    get_product_review_summary,

    annotate_crop_ratings,

    annotate_product_ratings,

    get_farmer_rating_summary,

    get_seller_rating_summary

)
from marketplace.services.review_service import (

    get_crop_review_summary,

    get_product_review_summary,

    annotate_crop_ratings,

    annotate_product_ratings

)
from marketplace.services.review_service import (

    get_crop_review_summary,

    get_product_review_summary

)
from marketplace.services.order_tracking_service import (

    get_product_order_timeline

)
from django.views.decorators.cache import never_cache

from .crop_order_forms import CropOrderFilterForm
from .purchase_request_forms import PurchaseRequestFilterForm
from .catalogue_service import get_available_crop_listings
from .services.crop_order_service import (

    place_crop_order,

    mark_order_ready,

    complete_crop_order,

    cancel_crop_order

)
from django.core.paginator import Paginator

from django.views.decorators.http import (
    require_GET,
    require_http_methods
)

from accounts.models import CustomUser

from accounts.decorators import role_required

from .models import CropListing

from .forms import CropListingForm


@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
def add_crop_listing(request):

    if request.method == "POST":

        form = CropListingForm(

            request.POST,

            request.FILES

        )

        if form.is_valid():

            listing = form.save(commit=False)

            listing.farmer = request.user

            listing.save()

            messages.success(

                request,

                "Crop listing saved successfully."

            )

            return redirect(

                "marketplace:my_crop_listings"

            )

    else:

        form = CropListingForm()

    return render(

        request,

        "marketplace/add_crop_listing.html",

        {

            "form": form,

            "active_page": "crop_listings",

            "crop_listings_active": True

        }

    )


@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def my_crop_listings(request):

    listings = CropListing.objects.filter(

        farmer=request.user

    )

    paginator = Paginator(listings, 12)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    context = {

        "page_obj": page_obj,

        "total_listings": listings.count(),

        "active_listings": listings.filter(

            status=CropListing.Status.ACTIVE

        ).count(),

        "draft_listings": listings.filter(

            status=CropListing.Status.DRAFT

        ).count(),

        "sold_out_listings": listings.filter(

            status=CropListing.Status.SOLD_OUT

        ).count(),

        "active_page": "crop_listings",

        "crop_listings_active": True

    }

    return render(

        request,

        "marketplace/my_crop_listings.html",

        context

    )
from django.shortcuts import get_object_or_404

from django.views.decorators.http import require_POST

from django.utils import timezone
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
def edit_crop_listing(request, pk):

    listing = get_object_or_404(

        CropListing,

        pk=pk,

        farmer=request.user

    )

    original_version = listing.updated_at

    if request.method == "POST":

        form = CropListingForm(

            request.POST,

            request.FILES,

            instance=listing

        )

        if form.is_valid():

            try:

                with transaction.atomic():

                    updated = CropListing.objects.filter(

                        pk=pk,

                        farmer=request.user,

                        updated_at=original_version

                    ).update(

                        updated_at=timezone.now()

                    )

                    if not updated:

                        raise ValidationError(

                            "Stock has changed. Reload the page and try again."

                        )

                    updated_listing = form.save(commit=False)

                    editable_fields = [
                        "crop_name",
                        "category",
                        "variety",
                        "quantity_kg",
                        "price_per_kg",
                        "harvest_date",
                        "state",
                        "district",
                        "village",
                        "description",
                        "image"
                    ]

                    updated_listing.save(
                        update_fields=[
                            field
                            for field in editable_fields
                            if field in form.fields
                        ] + ["updated_at"]
                    )

                messages.success(

                    request,

                    "Crop listing updated successfully."

                )

                return redirect(

                    "marketplace:my_crop_listings"

                )

            except ValidationError as error:

                form.add_error(

                    None,

                    error.messages[0]

                )

    else:

        form = CropListingForm(

            instance=listing

        )

    return render(

        request,

        "marketplace/add_crop_listing.html",

        {

            "form": form,

            "listing": listing,

            "page_title": "Edit Crop Listing",

            "submit_label": "Save Changes",

            "active_page": "crop_listings",

            "crop_listings_active": True

        }

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_POST
def publish_crop_listing(request, pk):

    listing = get_object_or_404(

        CropListing,

        pk=pk,

        farmer=request.user

    )

    updated = CropListing.objects.filter(

        pk=listing.pk,

        farmer=request.user,

        quantity_kg__gt=0,
        is_admin_suspended=False

    ).update(

        status=CropListing.Status.ACTIVE,

        updated_at=timezone.now()

    )

    if updated:

        messages.success(

            request,

            "Crop listing published successfully."

        )

    else:

        messages.error(

            request,

            "Add available stock before publishing."

        )

    return redirect(

        "marketplace:my_crop_listings"

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_POST
def deactivate_crop_listing(request, pk):

    listing = get_object_or_404(

        CropListing,

        pk=pk,

        farmer=request.user

    )

    CropListing.objects.filter(

        pk=listing.pk,

        farmer=request.user

    ).update(

        status=CropListing.Status.INACTIVE,

        updated_at=timezone.now()

    )

    messages.success(

        request,

        "Crop listing deactivated successfully."

    )

    return redirect(

        "marketplace:my_crop_listings"

    )
from django.db.models import Q
@login_required
@require_GET
def marketplace_catalogue(request):

    if request.user.role not in [

        CustomUser.Role.FARMER,

        CustomUser.Role.BUYER

    ]:

        raise PermissionDenied


    is_buyer = request.user.role == CustomUser.Role.BUYER

    layout_template = (

        "layouts/buyer_base.html"

        if is_buyer

        else "layouts/farmer_base.html"

    )


    # Only publicly available crop listings

    listings = get_available_crop_listings()


    # Available filter locations

    locations = list(

        listings.order_by(

            "state",

            "district"

        ).values_list(

            "state",

            "district"

        ).distinct()

    )

    states = sorted({

        state for state, district in locations if state

    })

    districts = sorted({

        district for state, district in locations if district

    })


    # Validate filters

    filter_form = CropCatalogueFilterForm(

        request.GET,

        states=states,

        districts=districts

    )

    filter_query = ""

    search = ""

    if filter_form.is_valid():

        filters = filter_form.cleaned_data

        search = filters.get("q", "")

        category = filters.get("category")

        state = filters.get("state")

        district = filters.get("district")

        min_price = filters.get("min_price")

        max_price = filters.get("max_price")

        min_quantity = filters.get("min_quantity")

        sort = filters.get("sort") or "latest"


        # Search

        if search:

            listings = listings.filter(

                Q(crop_name__icontains=search)

                | Q(variety__icontains=search)

                | Q(state__icontains=search)

                | Q(district__icontains=search)

                | Q(village__icontains=search)

            )


        # Category

        if category:

            listings = listings.filter(category=category)


        # Location

        if state:

            listings = listings.filter(state=state)

        if district:

            listings = listings.filter(district=district)


        # Price range

        if min_price is not None:

            listings = listings.filter(

                price_per_kg__gte=min_price

            )

        if max_price is not None:

            listings = listings.filter(

                price_per_kg__lte=max_price

            )


        # Available quantity

        if min_quantity is not None:

            listings = listings.filter(

                quantity_kg__gte=min_quantity

            )


        # Sorting

        sorting = {

            "latest": "-created_at",

            "oldest": "created_at",

            "price_low": "price_per_kg",

            "price_high": "-price_per_kg",

            "quantity": "-quantity_kg",

            "recent_harvest": F(
                "harvest_date"
            ).desc(nulls_last=True),

        }

        listings = listings.order_by(

            sorting[sort],

            "-pk"

        )


        # Preserve valid filters during pagination

        filter_query = urlencode({

            key: value

            for key, value in filters.items()

            if value not in ("", None)

        })

    else:

        # Do not display misleading unfiltered results
        # when submitted filters are invalid.

        listings = listings.none()


    # Pagination
    listings = annotate_crop_ratings(listings)

    paginator = Paginator(listings, 12)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )
    saved_crop_ids = []

    if is_buyer:

        page_listing_ids = [
            listing.pk for listing in page_obj
        ]

        saved_crop_ids = list(

            SavedCrop.objects.filter(

                buyer=request.user,

                listing_id__in=page_listing_ids

            ).values_list(

                "listing_id",

                flat=True

            )

        )
    comparison_ids = []

    if is_buyer:

        comparison_ids = [

            listing.pk

            for listing in get_comparison_listings(request)

        ]

    return render(

    request,

    "marketplace/catalogue.html",

    {

        "page_obj": page_obj,

        "total_results": paginator.count,

        "search": search,

        "filter_form": filter_form,

        "filter_query": filter_query,

        "comparison_ids": comparison_ids,

        "comparison_count": len(comparison_ids),

        "saved_crop_ids": saved_crop_ids,

        "marketplace_active": True,

        "active_page": "marketplace",

        "layout_template": layout_template,

        "is_buyer": is_buyer,

        "is_farmer": not is_buyer,

        

    }

)

    
@login_required

@require_GET
def crop_detail(request, pk):

    listing = get_object_or_404(

        CropListing,

        pk=pk,

        status=CropListing.Status.ACTIVE,

        quantity_kg__gt=0,

        is_admin_suspended=False,

        farmer__is_active=True,

        farmer__role=CustomUser.Role.FARMER

    )
    if request.user.role not in [

        CustomUser.Role.FARMER,

        CustomUser.Role.BUYER

    ]:

        raise PermissionDenied

    is_buyer = request.user.role == CustomUser.Role.BUYER

    layout_template = (

        "layouts/buyer_base.html"

        if is_buyer

        else "layouts/farmer_base.html"

    )

    return render(

        request,

        "marketplace/crop_detail.html",

        {

            "listing": listing,

          "review_summary": get_crop_review_summary(
    listing,
    viewer_id=request.user.pk
),

            "provider_rating": get_farmer_rating_summary(listing.farmer_id),

            "marketplace_active": True,

            "active_page": "marketplace",
            "layout_template": layout_template,

            "is_buyer": is_buyer,

            "is_farmer": not is_buyer,

            "review_type": "crop",

        }

    )
from django.core.exceptions import ValidationError

from .models import CropRequest

from .services.crop_request_service import (

    accept_crop_request,

    reject_crop_request

)
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def buyer_requests(request):

    requests_queryset = CropRequest.objects.filter(

        listing__farmer=request.user

    ).select_related(

        "listing",

        "buyer"

    )

    status_filter = request.GET.get("status", "")

    context = {

        "total_requests": requests_queryset.count(),

        "pending_requests": requests_queryset.filter(

            status=CropRequest.Status.PENDING

        ).count(),

        "accepted_requests": requests_queryset.filter(

            status=CropRequest.Status.ACCEPTED

        ).count(),

        "rejected_requests": requests_queryset.filter(

            status=CropRequest.Status.REJECTED

        ).count(),

        "cancelled_requests": requests_queryset.filter(

            status=CropRequest.Status.CANCELLED

        ).count(),
        "ordered_requests": requests_queryset.filter(

            status=CropRequest.Status.ORDERED

        ).count(),


    }

    if status_filter in CropRequest.Status.values:

        requests_queryset = requests_queryset.filter(

            status=status_filter

        )

    else:

        status_filter = ""

    paginator = Paginator(requests_queryset, 10)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    status_options = [

        {

            "value": value,

            "label": label,

            "selected": value == status_filter

        }

        for value, label in [

            ("", "All Requests"),

            *CropRequest.Status.choices

        ]

    ]

    context.update({

        "page_obj": page_obj,

        "status_filter": status_filter,

        "status_options": status_options,

        "buyer_requests_active": True,

        "active_page": "buyer_requests"

    })

    return render(

        request,

        "marketplace/buyer_requests.html",

        context

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_POST
def accept_buyer_request(request, pk):

    get_object_or_404(

        CropRequest,

        pk=pk,

        listing__farmer=request.user

    )

    try:

        accept_crop_request(

            farmer=request.user,

            request_id=pk

        )

        messages.success(

            request,

            "Purchase request accepted and stock reserved."

        )

    except ValidationError as error:

        messages.error(

            request,

            error.messages[0]

        )

    return redirect(

        "marketplace:buyer_requests"

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_POST
def reject_buyer_request(request, pk):

    get_object_or_404(

        CropRequest,

        pk=pk,

        listing__farmer=request.user

    )

    try:

        reject_crop_request(

            farmer=request.user,

            request_id=pk

        )

        messages.success(

            request,

            "Purchase request rejected successfully."

        )

    except ValidationError as error:

        messages.error(

            request,

            error.messages[0]

        )

    return redirect(

        "marketplace:buyer_requests"

    )
from .forms import CropRequestForm

from .services.crop_request_service import (

    create_crop_request,

    cancel_crop_request

)
@login_required
@role_required(CustomUser.Role.BUYER)
@require_http_methods(["GET", "POST"])
def submit_crop_request(request, pk):

    listing = get_object_or_404(

        CropListing,

        pk=pk,

        status=CropListing.Status.ACTIVE,

        quantity_kg__gt=0,

        is_admin_suspended=False,

        farmer__is_active=True,

        farmer__role=CustomUser.Role.FARMER

    )

    if request.method == "POST":

        form = CropRequestForm(request.POST)

        if form.is_valid():

            try:

                create_crop_request(

                    buyer=request.user,

                    listing_id=listing.pk,

                    quantity=form.cleaned_data["quantity_kg"],

                    message=form.cleaned_data["message"],

                    expected_price=form.cleaned_data["quoted_price"]

                )

                messages.success(

                    request,

                    "Purchase request sent to the farmer."

                )

                return redirect(

                    "marketplace:buyer_purchase_requests"

                )

            except ValidationError as error:

                form.add_error(

                    None,

                    error.messages[0]

                )

    else:

        form = CropRequestForm(

            initial={

                "quoted_price": listing.price_per_kg

            }

        )

    return render(

        request,

        "marketplace/submit_crop_request.html",

        {

            "listing": listing,

            "form": form,

            "marketplace_active": True,

            "active_page": "marketplace"

        }

    )
@never_cache
@login_required
@role_required(CustomUser.Role.BUYER)
@require_GET
def buyer_purchase_requests(request):

    requests_queryset = CropRequest.objects.filter(

        buyer=request.user

    )

    # Calculate all statistics in one database query.

    statistics = requests_queryset.aggregate(

        total_requests=Count("pk"),

        pending_requests=Count(

            "pk",

            filter=Q(status=CropRequest.Status.PENDING)

        ),

        accepted_requests=Count(

            "pk",

            filter=Q(status=CropRequest.Status.ACCEPTED)

        ),

        rejected_requests=Count(

            "pk",

            filter=Q(status=CropRequest.Status.REJECTED)

        ),

        cancelled_requests=Count(

            "pk",

            filter=Q(status=CropRequest.Status.CANCELLED)

        ),

        ordered_requests=Count(

            "pk",

            filter=Q(status=CropRequest.Status.ORDERED)

        )

    )

    requests_queryset = requests_queryset.select_related(

        "listing",

        "listing__farmer"

    )

    filter_form = PurchaseRequestFilterForm(

        request.GET

    )

    filter_query = ""

    if filter_form.is_valid():

        filters = filter_form.cleaned_data

        search = filters.get("q")

        status = filters.get("status")

        date_from = filters.get("date_from")

        date_to = filters.get("date_to")

        sort = filters.get("sort") or "latest"

        if search:

            requests_queryset = requests_queryset.filter(

                Q(crop_name__icontains=search)

                | Q(listing__farmer__username__icontains=search)

                | Q(listing__district__icontains=search)

                | Q(listing__state__icontains=search)

            )

        if status:

            requests_queryset = requests_queryset.filter(

                status=status

            )

        if date_from:

            requests_queryset = requests_queryset.filter(

                created_at__date__gte=date_from

            )

        if date_to:

            requests_queryset = requests_queryset.filter(

                created_at__date__lte=date_to

            )

        sorting = {

            "latest": "-created_at",

            "oldest": "created_at",

            "quantity_high": "-quantity_kg",

            "quantity_low": "quantity_kg",

            "price_high": "-price_per_kg",

            "price_low": "price_per_kg"

        }

        requests_queryset = requests_queryset.order_by(

            sorting[sort],

            "-pk"

        )

        filter_query = urlencode({

            key: value

            for key, value in filters.items()

            if value not in ("", None)

        })

    else:

        requests_queryset = requests_queryset.none()

    paginator = Paginator(

        requests_queryset,

        10

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    context = {

        **statistics,

        "filter_form": filter_form,

        "filter_query": filter_query,

        "filtered_count": paginator.count,

        "page_obj": page_obj,

        "purchase_requests_active": True,

        "active_page": "purchase_requests"

    }

    return render(

        request,

        "marketplace/buyer_purchase_requests.html",

        context

    )

# ==================================================
# BUYER PURCHASE REQUEST DETAILS
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.BUYER)
@require_GET
def buyer_purchase_request_detail(request, pk):

    purchase_request = get_object_or_404(

        CropRequest.objects.select_related(

            "listing",

            "listing__farmer"

        ),

        pk=pk,

        buyer=request.user

    )

    status_descriptions = {

        CropRequest.Status.PENDING:

            "Waiting for the farmer to respond.",

        CropRequest.Status.ACCEPTED:

            "Your request has been accepted. You can confirm the order.",

        CropRequest.Status.REJECTED:

            "The farmer has rejected this purchase request.",

        CropRequest.Status.CANCELLED:

            "This purchase request has been cancelled.",

        CropRequest.Status.ORDERED:

            "Your purchase request has been converted into a crop order."

    }

    return render(

        request,

        "marketplace/buyer_purchase_request_detail.html",

        {

            "item": purchase_request,

            "status_description": status_descriptions.get(

                purchase_request.status,

                ""

            ),

            "purchase_requests_active": True,

            "active_page": "purchase_requests"

        }

    )
@login_required
@role_required(CustomUser.Role.BUYER)
@require_POST
def cancel_purchase_request(request, pk):

    get_object_or_404(

        CropRequest,

        pk=pk,

        buyer=request.user

    )

    try:

        cancel_crop_request(

            buyer=request.user,

            request_id=pk

        )

        messages.success(

            request,

            "Purchase request cancelled successfully."

        )

    except ValidationError as error:

        messages.error(

            request,

            error.messages[0]

        )

    return redirect_after_purchase_request(

        request,

        pk

    )
# ==================================================
# ACCESSIBLE CROP ORDERS
# ==================================================

def get_accessible_crop_orders(user):

    orders = CropOrder.objects.select_related(

        "purchase_request",

        "purchase_request__buyer",

        "purchase_request__listing__farmer"

    )

    if user.role == CustomUser.Role.BUYER:

        return orders.filter(

            purchase_request__buyer=user

        )

    if user.role == CustomUser.Role.FARMER:

        return orders.filter(

            purchase_request__listing__farmer=user

        )

    raise PermissionDenied


# ==================================================
# MY CROP ORDERS
# ==================================================

@never_cache
@login_required
@require_GET
def my_orders(request):

    orders = get_accessible_crop_orders(

        request.user

    )

    is_buyer = (

        request.user.role == CustomUser.Role.BUYER

    )

    layout_template = (

        "layouts/buyer_base.html"

        if is_buyer

        else "layouts/farmer_base.html"

    )

    # Calculate statistics using one database query.

    statistics = orders.aggregate(

        total_orders=Count("pk"),

        confirmed_orders=Count(

            "pk",

            filter=Q(status=CropOrder.Status.CONFIRMED)

        ),

        ready_orders=Count(

            "pk",

            filter=Q(status=CropOrder.Status.READY)

        ),

        completed_orders=Count(

            "pk",

            filter=Q(status=CropOrder.Status.COMPLETED)

        ),

        cancelled_orders=Count(

            "pk",

            filter=Q(status=CropOrder.Status.CANCELLED)

        )

    )

    filter_form = CropOrderFilterForm(

        request.GET

    )

    filter_query = ""

    if filter_form.is_valid():

        filters = filter_form.cleaned_data

        search = filters.get("q")

        status = filters.get("status")

        date_from = filters.get("date_from")

        date_to = filters.get("date_to")

        sort = filters.get("sort") or "latest"

        if search:

            search_query = (

                Q(purchase_request__crop_name__icontains=search)

                | Q(
                    purchase_request__buyer__username__icontains=search
                )

                | Q(
                    purchase_request__listing__farmer__username__icontains=search
                )

            )

            # Support order numbers such as AG-000001.

            order_number = search.strip().upper()

            if order_number.startswith("AG-"):

                order_number = order_number[3:]

            if (

                order_number.isascii()

                and order_number.isdecimal()

                and len(order_number) <= 19

            ):

                order_id = int(order_number)

                if 0 < order_id <= 9223372036854775807:

                    search_query |= Q(pk=order_id)

            orders = orders.filter(search_query)

        if status:

            orders = orders.filter(

                status=status

            )

        if date_from:

            orders = orders.filter(

                created_at__date__gte=date_from

            )

        if date_to:

            orders = orders.filter(

                created_at__date__lte=date_to

            )

        sorting = {

            "latest": "-created_at",

            "oldest": "created_at",

            "quantity_high": "-purchase_request__quantity_kg",

            "quantity_low": "purchase_request__quantity_kg",

            "price_high": "-purchase_request__price_per_kg",

            "price_low": "purchase_request__price_per_kg"

        }

        orders = orders.order_by(

            sorting[sort],

            "-pk"

        )

        filter_query = urlencode({

            key: value

            for key, value in filters.items()

            if value not in ("", None)

        })

    else:

        orders = orders.none()

    paginator = Paginator(

        orders,

        10

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    context = {

        **statistics,

        "page_obj": page_obj,

        "filter_form": filter_form,

        "filter_query": filter_query,

        "filtered_count": paginator.count,

        "layout_template": layout_template,

        "is_buyer": is_buyer,

        "is_farmer": not is_buyer,

        "orders_active": True,

        "active_page": "orders"

    }

    return render(

        request,

        "marketplace/my_orders.html",

        context

    )

# ==================================================
# CROP ORDER DETAILS
# ==================================================

@never_cache
@login_required
@require_GET
def crop_order_detail(request, pk):

    order = get_object_or_404(

        get_accessible_crop_orders(request.user),

        pk=pk

    )

    is_buyer = (

        request.user.role == CustomUser.Role.BUYER

    )

    layout_template = (

        "layouts/buyer_base.html"

        if is_buyer

        else "layouts/farmer_base.html"

    )

    timeline = [

        {
            "title": "Order Confirmed",
            "date": order.created_at,
            "state": "completed",
            "icon": "bi-check-circle-fill"
        }

    ]

    if order.status == CropOrder.Status.CANCELLED:

        if order.ready_at:

            timeline.append({

                "title": "Ready for Collection",

                "date": order.ready_at,

                "state": "completed",

                "icon": "bi-box-seam"

            })

        timeline.append({

            "title": "Order Cancelled",

            "date": order.cancelled_at,

            "state": "cancelled",

            "icon": "bi-x-circle-fill"

        })

    else:

        ready = order.status in [

            CropOrder.Status.READY,

            CropOrder.Status.COMPLETED

        ]

        completed = (

            order.status == CropOrder.Status.COMPLETED

        )

        timeline.extend([

            {

                "title": "Ready for Collection",

                "date": order.ready_at,

                "state": "completed" if ready else "pending",

                "icon": "bi-box-seam"

            },

            {

                "title": "Order Completed",

                "date": order.completed_at,

                "state": "completed" if completed else "pending",

                "icon": "bi-bag-check"

            }

        ])

    return render(

        request,

        "marketplace/crop_order_detail.html",

        {

            "order": order,

            "timeline": timeline,

            "layout_template": layout_template,

            "is_buyer": is_buyer,

            "is_farmer": not is_buyer,

            "orders_active": True,

            "active_page": "orders"

        }

    )
# ==================================================
# DOWNLOAD CROP ORDER SUMMARY
# ==================================================

@never_cache
@login_required
@require_GET
def crop_order_summary_download(request, pk):

    order = get_object_or_404(

        get_accessible_crop_orders(request.user),

        pk=pk

    )

    pdf_file = generate_crop_order_pdf(order)

    return FileResponse(

        pdf_file,

        as_attachment=True,

        filename=f"AgriSetu-{order.order_number}.pdf",

        content_type="application/pdf"

    )
@login_required
@role_required(CustomUser.Role.BUYER)
@require_POST
def place_crop_order_view(request, pk):

    get_object_or_404(

        CropRequest,

        pk=pk,

        buyer=request.user

    )

    try:

        order = place_crop_order(

            buyer=request.user,

            request_id=pk

        )

        messages.success(

            request,

            f"Order {order.order_number} confirmed successfully."

        )

        return redirect("marketplace:my_orders")

    except ValidationError as error:

        messages.error(

            request,

            error.messages[0]

        )

    return redirect(

        "marketplace:buyer_purchase_requests"

    )
@login_required
@role_required(CustomUser.Role.FARMER)
@require_POST
def mark_order_ready_view(request, pk):

    get_object_or_404(

        CropOrder,

        pk=pk,

        purchase_request__listing__farmer=request.user

    )

    try:

        mark_order_ready(

            farmer=request.user,

            order_id=pk

        )

        messages.success(

            request,

            "Order is ready for collection."

        )

    except ValidationError as error:

        messages.error(

            request,

            error.messages[0]

        )

    return redirect_after_crop_order(
    request,
    pk
)
@login_required
@role_required(CustomUser.Role.BUYER)
@require_POST
def complete_order_view(request, pk):

    get_object_or_404(

        CropOrder,

        pk=pk,

        purchase_request__buyer=request.user

    )

    try:

        complete_crop_order(

            buyer=request.user,

            order_id=pk

        )

        messages.success(

            request,

            "Collection confirmed. Order completed successfully."

        )

    except ValidationError as error:

        messages.error(

            request,

            error.messages[0]

        )

    return redirect_after_crop_order(
    request,
    pk
)
@login_required
@require_POST
def cancel_order_view(request, pk):

    if request.user.role == CustomUser.Role.BUYER:

        get_object_or_404(

            CropOrder,

            pk=pk,

            purchase_request__buyer=request.user

        )

    elif request.user.role == CustomUser.Role.FARMER:

        get_object_or_404(

            CropOrder,

            pk=pk,

            purchase_request__listing__farmer=request.user

        )

    else:

        raise PermissionDenied

    try:

        cancel_crop_order(

            user=request.user,

            order_id=pk

        )

        messages.success(

            request,

            "Order cancelled and reserved stock restored."

        )

    except ValidationError as error:

        messages.error(

            request,

            error.messages[0]

        )

    return redirect_after_crop_order(
    request,
    pk
)
from django.db.models import (
    Q,
    Case,
    When,
    Value,
    IntegerField
)

from django.core.exceptions import PermissionDenied

from django.core.paginator import Paginator

from django.contrib.auth.decorators import login_required

from django.views.decorators.http import require_GET

from django.shortcuts import render, get_object_or_404

from .models import ProductListing
def product_marketplace_layout(user):

    if user.role == CustomUser.Role.FARMER:

        return "layouts/farmer_base.html"

    if user.role == CustomUser.Role.BUYER:

        return "layouts/buyer_base.html"

    raise PermissionDenied


def available_products():

    return ProductListing.objects.filter(

        status=ProductListing.Status.ACTIVE,

        stock_quantity__gt=0,

        seller__is_active=True,

        seller__role=CustomUser.Role.SELLER,

        is_admin_suspended=False

    

    ).select_related(

        "seller",

        "seller__seller_profile"

    )


@login_required
@require_GET
def product_catalogue(request):

    layout_template = product_marketplace_layout(
        request.user
    )

    products = available_products()

    if request.user.role == CustomUser.Role.FARMER:

        profile = getattr(

            request.user,

            "farmer_profile",

            None

        )

    else:

        profile = getattr(

            request.user,

            "buyer_profile",

            None

        )

    user_state = getattr(profile, "state", "").strip()

    user_district = getattr(profile, "district", "").strip()

    user_village = getattr(profile, "village", "").strip()

    location_conditions = []

    # Same village, district and state

    if user_state and user_district and user_village:

        location_conditions.append(

            When(

                seller__seller_profile__state__iexact=user_state,

                seller__seller_profile__district__iexact=user_district,

                seller__seller_profile__village__iexact=user_village,

                then=Value(3)

            )

        )

    # Same district and state

    if user_state and user_district:

        location_conditions.append(

            When(

                seller__seller_profile__state__iexact=user_state,

                seller__seller_profile__district__iexact=user_district,

                then=Value(2)

            )

        )

    # Same state

    if user_state:

        location_conditions.append(

            When(

                seller__seller_profile__state__iexact=user_state,

                then=Value(1)

            )

        )

    products = products.annotate(

        location_rank=Case(

            *location_conditions,

            default=Value(0),

            output_field=IntegerField()

        )

    )

    search = request.GET.get("q", "").strip()

    category = request.GET.get("category", "")

    state = request.GET.get("state", "")

    district = request.GET.get("district", "")

    sort = request.GET.get("sort", "recommended")


    # Available seller locations

    available_states = list(

        products.order_by(

            "seller__seller_profile__state"

        ).values_list(

            "seller__seller_profile__state",

            flat=True

        ).distinct()

    )

    district_source = products

    if state:

        district_source = district_source.filter(

            seller__seller_profile__state__iexact=state

        )

    available_districts = list(

        district_source.order_by(

            "seller__seller_profile__district"

        ).values_list(

            "seller__seller_profile__district",

            flat=True

        ).distinct()

    )


    # Product search

    if search:

        products = products.filter(

            Q(product_name__icontains=search)

            | Q(brand__icontains=search)

            | Q(seller__seller_profile__business_name__icontains=search)

        )

    if category:

        products = products.filter(
            category=category
        )

    if state:

        products = products.filter(

            seller__seller_profile__state__iexact=state

        )

    if district:

        products = products.filter(

            seller__seller_profile__district__iexact=district

        )


    # Sorting

    sorting = {

        "recommended": [
            "-location_rank",
            "-created_at",
            "-pk"
        ],

        "price_low": [
            "price_per_unit",
            "pk"
        ],

        "price_high": [
            "-price_per_unit",
            "pk"
        ],

        "newest": [
            "-created_at",
            "-pk"
        ]

    }

    if sort not in sorting:

        sort = "recommended"

    products = products.order_by(
        *sorting[sort]
    )

    def make_options(choices, selected):

        return [

            {

                "value": value,

                "label": label,

                "selected": value == selected

            }

            for value, label in choices

        ]

    category_options = make_options(

        [("", "All Categories")]

        + list(ProductListing.Category.choices),

        category

    )

    state_options = make_options(

        [("", "All States")]

        + [(name, name) for name in available_states if name],

        state

    )

    district_options = make_options(

        [("", "All Districts")]

        + [(name, name) for name in available_districts if name],

        district

    )

    sort_options = make_options(

        [

            ("recommended", "Recommended by Location"),

            ("price_low", "Price: Low to High"),

            ("price_high", "Price: High to Low"),

            ("newest", "Newest Products")

        ],

        sort

    )
    products = annotate_product_ratings(products)

    paginator = Paginator(products, 12)

    filters = request.GET.copy()

    filters.pop("page", None)

    return render(

        request,

        "marketplace/product_catalogue.html",

        {

            "layout_template": layout_template,

            "page_obj": paginator.get_page(
                request.GET.get("page")
            ),

            "total_products": paginator.count,

            "search": search,

            "category_options": category_options,

            "state_options": state_options,

            "district_options": district_options,

            "sort_options": sort_options,

            "user_state": user_state,

            "user_district": user_district,

            "user_village": user_village,

            "filter_query": filters.urlencode(),

            "active_page": "agricultural_products",

            "agricultural_products_active": True

        }

    )


@login_required
@require_GET
def product_detail(request, pk):

    layout_template = product_marketplace_layout(
        request.user
    )

    product = get_object_or_404(

        available_products(),

        pk=pk

    )

    return render(

        request,

        "marketplace/product_detail.html",

        {

            "product": product,

            "review_summary": get_product_review_summary(
    product,
    viewer_id=request.user.pk
),

            "provider_rating": get_seller_rating_summary(product.seller_id),

            "business": product.seller.seller_profile,

            "layout_template": layout_template,

            "active_page": "agricultural_products",

            "agricultural_products_active": True,

            "review_type": "product",

        }

    )
from decimal import Decimal
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET, require_POST

from marketplace.models import ProductCartItem
from marketplace.forms import ProductCartQuantityForm

from marketplace.services.product_cart_service import (
    add_to_product_cart,
    update_cart_quantity,
    remove_cart_item,
)
@login_required
@require_GET
def product_cart(request):

    layout_template = product_marketplace_layout(
        request.user
    )

    items = list(
        ProductCartItem.objects.filter(
            customer=request.user
        ).select_related(
            "product",
            "product__seller",
            "product__seller__seller_profile"
        ).order_by("-created_at")
    )

    available_ids = set(
        available_products().filter(
            pk__in=[item.product_id for item in items]
        ).values_list("pk", flat=True)
    )

    cart_rows = []

    estimated_total = Decimal("0.00")

    unavailable_count = 0

    for item in items:

        available = item.is_available

        if available:

            estimated_total += item.line_total

        else:

            unavailable_count += 1

        cart_rows.append({

            "item": item,

            "available": available,

            "can_update": item.product_id in available_ids

        })

    return render(

        request,

        "marketplace/product_cart.html",

        {

            "layout_template": layout_template,

            "cart_rows": cart_rows,

            "total_items": len(items),

            "total_packages": sum(
                item.quantity for item in items
            ),

            "estimated_total": estimated_total,

            "unavailable_count": unavailable_count,

            "shopping_cart_active": True

        }

    )
@login_required
@require_POST
def add_product_to_cart(request, pk):

    product_marketplace_layout(request.user)

    form = ProductCartQuantityForm(request.POST)

    if not form.is_valid():

        messages.error(
            request,
            "Please enter a valid quantity."
        )

        return redirect(
            "marketplace:product_detail",
            pk=pk
        )

    try:

        add_to_product_cart(

            customer=request.user,

            product_id=pk,

            quantity=form.cleaned_data["quantity"]

        )

        messages.success(
            request,
            "Product added to your shopping cart."
        )

    except ValidationError as error:

        messages.error(
            request,
            " ".join(error.messages)
        )

    return redirect("marketplace:product_cart")
@login_required
@require_POST
def update_product_cart(request, pk):

    product_marketplace_layout(request.user)

    form = ProductCartQuantityForm(request.POST)

    if not form.is_valid():

        messages.error(
            request,
            "Please enter a valid quantity."
        )

        return redirect("marketplace:product_cart")

    try:

        update_cart_quantity(

            customer=request.user,

            item_id=pk,

            quantity=form.cleaned_data["quantity"]

        )

        messages.success(
            request,
            "Cart quantity updated."
        )

    except ValidationError as error:

        messages.error(
            request,
            " ".join(error.messages)
        )

    return redirect("marketplace:product_cart")
@login_required
@require_POST
def remove_product_cart_item(request, pk):

    product_marketplace_layout(request.user)

    try:

        remove_cart_item(

            customer=request.user,

            item_id=pk

        )

        messages.success(
            request,
            "Product removed from your cart."
        )

    except ValidationError as error:

        messages.error(
            request,
            " ".join(error.messages)
        )

    return redirect("marketplace:product_cart")
from uuid import uuid4
from decimal import Decimal

from django.core import signing
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404

from django.views.decorators.http import (
    require_GET,
    require_http_methods,
)

from marketplace.models import ProductCheckout

from marketplace.forms import ProductCheckoutForm

from marketplace.services.product_checkout_service import (
    prepare_product_checkout,
    place_product_checkout,
)
PRODUCT_CHECKOUT_SALT = "agrisetu.product.checkout"


@login_required
@require_http_methods(["GET", "POST"])
def product_checkout(request):

    layout_template = product_marketplace_layout(

        request.user

    )

    if request.method == "POST":

        token = request.POST.get("checkout_token", "")

        try:

            payload = signing.loads(

                token,

                salt=PRODUCT_CHECKOUT_SALT,

                max_age=1800

            )

        except signing.BadSignature:

            messages.error(

                request,

                "Checkout expired or is invalid. "
                "Please review your order again."

            )

            return redirect(
                "marketplace:product_checkout"
            )

        if payload.get("customer_id") != str(request.user.pk):

            messages.error(

                request,

                "Invalid checkout session."

            )

            return redirect("marketplace:product_cart")

        quote = payload["quote"]

        form = ProductCheckoutForm(request.POST)

        if form.is_valid():

            try:

                checkout = place_product_checkout(

                    customer=request.user,

                    request_token=payload["request_token"],

                    expected_quote=quote,

                    fulfillment_method=form.cleaned_data[
                        "fulfillment_method"
                    ],

                    delivery_address=form.cleaned_data[
                        "delivery_address"
                    ]

                )

                messages.success(

                    request,

                    "Your product order has been placed."

                )

                return redirect(

                    "marketplace:product_checkout_success",

                    pk=checkout.pk

                )

            except ValidationError as error:

                messages.error(

                    request,

                    " ".join(error.messages)

                )

                return redirect(

                    "marketplace:product_cart"

                )

    else:

        try:

            prepared = prepare_product_checkout(

                request.user

            )

        except ValidationError as error:

            messages.error(

                request,

                " ".join(error.messages)

            )

            return redirect("marketplace:product_cart")

        quote = prepared["quote"]

        token = signing.dumps(

            {

                "customer_id": str(request.user.pk),

                "request_token": str(uuid4()),

                "quote": quote

            },

            salt=PRODUCT_CHECKOUT_SALT,

            compress=True

        )

        form = ProductCheckoutForm(initial={

            "checkout_token": token,

            "fulfillment_method": "pickup"

        })

    checkout_items = []

    total_amount = Decimal("0.00")

    for row in quote:

        subtotal = (

            Decimal(row["unit_price"])

            * row["quantity"]

        )

        checkout_items.append({

            **row,

            "subtotal": subtotal

        })

        total_amount += subtotal

    return render(

        request,

        "marketplace/product_checkout.html",

        {

            "layout_template": layout_template,

            "form": form,

            "checkout_items": checkout_items,

            "total_amount": total_amount,

            "total_packages": sum(
                row["quantity"] for row in quote
            ),

            "total_sellers": len({

                row["seller_id"] for row in quote

            }),

            "shopping_cart_active": True

        }

    )
@login_required
@require_GET
def product_checkout_success(request, pk):

    layout_template = product_marketplace_layout(

        request.user

    )

    checkout = get_object_or_404(

        ProductCheckout.objects.filter(

            customer=request.user

        ).prefetch_related(

            "orders__items"

        ),

        pk=pk

    )

    return render(

        request,

        "marketplace/product_checkout_success.html",

        {

            "layout_template": layout_template,

            "checkout": checkout,

            "orders": checkout.orders.all(),

            "shopping_cart_active": True

        }

    )
from django.db.models import Count, Q
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404
from marketplace.models import ProductOrder
@login_required
@require_GET
def my_product_orders(request):

    layout_template = product_marketplace_layout(
        request.user
    )

    orders = ProductOrder.objects.filter(

        checkout__customer=request.user

    ).select_related(

        "checkout",

        "seller"

    ).order_by("-created_at")

    stats = orders.aggregate(

        total=Count("pk"),

        active=Count(

            "pk",

            filter=Q(status__in=[

                ProductOrder.Status.PLACED,

                ProductOrder.Status.CONFIRMED,

                ProductOrder.Status.READY

            ])

        ),

        completed=Count(

            "pk",

            filter=Q(
                status=ProductOrder.Status.COMPLETED
            )

        ),

        cancelled=Count(

            "pk",

            filter=Q(
                status=ProductOrder.Status.CANCELLED
            )

        )

    )

    selected_status = request.GET.get("status", "")

    if selected_status not in ProductOrder.Status.values:

        selected_status = ""

    if selected_status:

        orders = orders.filter(
            status=selected_status
        )

    status_options = [

        {

            "value": value,

            "label": label,

            "selected": value == selected_status

        }

        for value, label in ProductOrder.Status.choices

    ]

    paginator = Paginator(orders, 12)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    return render(

        request,

        "marketplace/my_product_orders.html",

        {

            "layout_template": layout_template,

            "page_obj": page_obj,

            "stats": stats,

            "selected_status": selected_status,

            "status_options": status_options,

            "product_orders_active": True

        }

    )
@login_required
@require_GET
def customer_product_order_detail(request, pk):

    layout_template = product_marketplace_layout(

        request.user

    )

    order = get_object_or_404(

        ProductOrder.objects.filter(

            checkout__customer=request.user

        ).select_related(

            "checkout",

            "seller",

            "seller__seller_profile"

        ).prefetch_related(

    "items__product",

    "items__review"

),

        pk=pk

    )

    progress_steps = get_product_order_timeline(order)

    return render(

        request,

        "marketplace/customer_product_order_detail.html",

        {

            "layout_template": layout_template,

            "order": order,

            "progress_steps": progress_steps,

            "is_cancelled": (

                order.status == ProductOrder.Status.CANCELLED

            ),

            "product_orders_active": True

        }

    )

from decimal import Decimal, ROUND_HALF_UP
from marketplace.catalogue_service import get_available_crop_listings
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET
from django.db.models import Count, Q, Sum
from .models import SavedCrop
from accounts.decorators import role_required
from accounts.models import CustomUser

from marketplace.models import (
    CropListing,
    CropRequest,
    CropOrder,
    ProductOrder,
)


@login_required
@role_required(CustomUser.Role.BUYER)
@require_GET
def dashboard(request):

    buyer = request.user

    purchase_requests = CropRequest.objects.filter(
        buyer=buyer
    )

    available_crops = get_available_crop_listings()

    crop_orders = CropOrder.objects.filter(
        purchase_request__buyer=buyer
    )

    product_orders = ProductOrder.objects.filter(
        checkout__customer=buyer
    )


    # Purchase request statistics

    request_counts = purchase_requests.aggregate(

        total=Count("pk"),

        pending=Count(
            "pk",
            filter=Q(
                status=CropRequest.Status.PENDING
            )
        ),

        accepted=Count(
            "pk",
            filter=Q(
                status=CropRequest.Status.ACCEPTED
            )
        )

    )


    # Crop order statistics

    crop_counts = crop_orders.aggregate(

        active=Count(
            "pk",
            filter=Q(
                status__in=[
                    CropOrder.Status.CONFIRMED,
                    CropOrder.Status.READY,
                ]
            )
        ),

        completed=Count(
            "pk",
            filter=Q(
                status=CropOrder.Status.COMPLETED
            )
        )

    )


    # Product order statistics

    product_counts = product_orders.aggregate(

        active=Count(
            "pk",
            filter=Q(
                status__in=[
                    ProductOrder.Status.PLACED,
                    ProductOrder.Status.CONFIRMED,
                    ProductOrder.Status.READY,
                ]
            )
        ),

        completed=Count(
            "pk",
            filter=Q(
                status=ProductOrder.Status.COMPLETED
            )
        ),

        completed_value=Sum(
            "total_amount",
            filter=Q(
                status=ProductOrder.Status.COMPLETED
            ),
            default=Decimal("0.00")
        )

    )


    # Completed crop order value

    completed_crop_values = crop_orders.filter(

        status=CropOrder.Status.COMPLETED

    ).values_list(

        "purchase_request__quantity_kg",

        "purchase_request__price_per_kg"

    )

    crop_order_value = sum(

        (

            (quantity * price).quantize(

                Decimal("0.01"),

                rounding=ROUND_HALF_UP

            )

            for quantity, price in completed_crop_values.iterator()

        ),

        Decimal("0.00")

    )

    completed_order_value = (

        crop_order_value

        + product_counts["completed_value"]

    )


    # Recent purchase requests

    recent_requests = purchase_requests.order_by(

        "-created_at",

        "-pk"

    )[:5]


    # Dashboard statistics

    statistics = [

        {
            "title": "Available Crop Listings",
            "icon": "bi-shop",
            "value": available_crops.count(),
        },

        {
            "title": "Total Requests",
            "icon": "bi-send",
            "value": request_counts["total"],
        },

        {
            "title": "Pending Requests",
            "icon": "bi-hourglass-split",
            "value": request_counts["pending"],
        },

        {
            "title": "Accepted Requests",
            "icon": "bi-check-circle",
            "value": request_counts["accepted"],
        },

        {
            "title": "Active Crop Orders",
            "icon": "bi-flower1",
            "value": crop_counts["active"],
        },

        {
            "title": "Active Product Orders",
            "icon": "bi-bag",
            "value": product_counts["active"],
        },

        {
            "title": "Completed Orders",
            "icon": "bi-bag-check",
            "value": (
                crop_counts["completed"]
                + product_counts["completed"]
            ),
        },

        {
            "title": "Completed Order Value",
            "icon": "bi-currency-rupee",
            "value": completed_order_value,
            "currency": True,
        },

    ]
    saved_crop_count = SavedCrop.objects.filter(

        buyer=request.user

    ).count()

    context = {

        "statistics": statistics,

        "recent_requests": recent_requests,

        "buyer_dashboard_active": True,

        "active_page": "dashboard",

        "saved_crop_count": saved_crop_count,

    }

    return render(

        request,

        "buyers/dashboard.html",

        context

    )
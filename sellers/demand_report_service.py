from decimal import Decimal
from math import ceil

from django.db.models import Sum
from django.utils import timezone

from marketplace.models import (
    ProductListing,
    ProductOrder,
    ProductOrderItem
)


def enrich_demand_report(seller, report):

    product = report["product"]

    chart_history = report["history"][-12:]

    forecast = report["forecast"]

    chart_values = [

        item["packages"]

        for item in chart_history

    ] + [

        item["packages"]

        for item in forecast

    ]

    chart_max = max(chart_values, default=0) or 1

    report = {

        **report,

        "chart_history": chart_history,

        "chart_max": chart_max,

        "restocking": None

    }

    if not report["forecast_available"]:

        return report

    # Orders already placed during the current week

    current_week_ordered = ProductOrderItem.objects.filter(

        product_id=product.pk,

        order__seller=seller,

        package_size=product.package_size,

        order__status__in=[

            ProductOrder.Status.PLACED,

            ProductOrder.Status.CONFIRMED,

            ProductOrder.Status.READY,

            ProductOrder.Status.COMPLETED

        ],

        order__created_at__date__gte=report["current_week_start"],

        order__created_at__lte=timezone.now()

    ).aggregate(

        total=Sum("quantity", default=0)

    )["total"]

    current_week_forecast = Decimal(

        str(forecast[0]["packages"])

    )

    remaining_current_week = max(

        Decimal("0"),

        current_week_forecast - Decimal(current_week_ordered)

    )

    future_weeks_forecast = sum(

        (

            Decimal(str(item["packages"]))

            for item in forecast[1:]

        ),

        Decimal("0")

    )

    remaining_demand = (

        remaining_current_week

        + future_weeks_forecast

    )

    required_packages = ceil(remaining_demand)

    current_stock = product.stock_quantity

    suggestion_available = (

        not product.is_admin_suspended

        and product.status in [

            ProductListing.Status.ACTIVE,

            ProductListing.Status.SOLD_OUT

        ]

    )

    suggested_packages = (

        max(0, required_packages - current_stock)

        if suggestion_available

        else None

    )

    if not suggestion_available:

        message = (

            "Restocking suggestions are unavailable for "

            "inactive, draft or administrator-suspended products."

        )

    elif suggested_packages > 0:

        message = (

            f"The forecast indicates a possible stock "

            f"shortfall of {suggested_packages} packages. "

            "Review supplier availability and upcoming orders "

            "before purchasing additional stock."

        )

    else:

        message = (

            "Current available stock covers the estimated "

            "remaining demand in the forecast period."

        )

    report["restocking"] = {

        "current_stock": current_stock,

        "current_week_ordered": current_week_ordered,

        "remaining_current_week": round(

            remaining_current_week,

            2

        ),

        "remaining_demand": round(

            remaining_demand,

            2

        ),

        "required_packages": required_packages,

        "suggested_packages": suggested_packages,

        "suggestion_available": suggestion_available,

        "message": message

    }

    return report
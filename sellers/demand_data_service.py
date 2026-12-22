from datetime import timedelta

from django.db.models import Sum, Count

from django.db.models.functions import TruncWeek

from django.shortcuts import get_object_or_404

from django.utils import timezone

from marketplace.models import (
    ProductListing,
    ProductOrder,
    ProductOrderItem
)


MAX_HISTORY_WEEKS = 26

MIN_HISTORY_WEEKS = 12

MIN_NONZERO_WEEKS = 4


def get_week_start(value):

    return value - timedelta(

        days=value.weekday()

    )


def get_product_demand_history(seller, product_id):

    # Validate product ownership

    product = get_object_or_404(

        ProductListing,

        pk=product_id,

        seller=seller

    )

    today = timezone.localdate()

    current_week = get_week_start(today)

    # Maximum 26 completed weeks

    earliest_week = (

        current_week

        - timedelta(weeks=MAX_HISTORY_WEEKS)

    )

    # Exclude the partial product creation week

    product_created_date = timezone.localdate(

        product.created_at

    )

    first_full_product_week = (

        get_week_start(product_created_date)

        + timedelta(weeks=1)

    )

    start_date = max(

        earliest_week,

        first_full_product_week

    )

    # Include non-cancelled orders only

    valid_statuses = [

        ProductOrder.Status.PLACED,

        ProductOrder.Status.CONFIRMED,

        ProductOrder.Status.READY,

        ProductOrder.Status.COMPLETED

    ]

    weekly_lookup = {}

    if start_date < current_week:

        weekly_items = (

            ProductOrderItem.objects.filter(

                product_id=product.pk,

                order__seller=seller,

                order__status__in=valid_statuses,

                package_size=product.package_size,

                order__created_at__date__gte=start_date,

                order__created_at__date__lt=current_week

            ).annotate(

                week=TruncWeek(

                    "order__created_at",

                    tzinfo=timezone.get_current_timezone()

                )

            ).values(

                "week"

            ).annotate(

                total_packages=Sum("quantity"),

                total_orders=Count(

                    "order_id",

                    distinct=True

                )

            ).order_by("week")

        )

        weekly_lookup = {

            item["week"].date(): item

            for item in weekly_items

        }

    # Fill missing weeks with zero observed orders

    history = []

    week = start_date

    while week < current_week:

        data = weekly_lookup.get(week, {})

        history.append({

            "week_start": week,

            "week_end": week + timedelta(days=6),

            "packages": data.get(

                "total_packages",

                0

            ),

            "order_count": data.get(

                "total_orders",

                0

            )

        })

        week += timedelta(weeks=1)

    # Historical statistics

    history_weeks = len(history)

    nonzero_weeks = sum(

        1

        for item in history

        if item["packages"] > 0

    )

    total_packages = sum(

        item["packages"]

        for item in history

    )

    total_orders = sum(

        item["order_count"]

        for item in history

    )

    average_weekly_demand = (

        total_packages / history_weeks

        if history_weeks

        else 0

    )

    # Data availability validation

    sufficient_data = (

        history_weeks >= MIN_HISTORY_WEEKS

        and nonzero_weeks >= MIN_NONZERO_WEEKS

    )

    if history_weeks < MIN_HISTORY_WEEKS:

        data_message = (

            f"At least {MIN_HISTORY_WEEKS} complete weeks "

            f"of product history are required. "

            f"Currently available: {history_weeks} weeks."

        )

    elif nonzero_weeks < MIN_NONZERO_WEEKS:

        data_message = (

            f"Orders are required in at least "

            f"{MIN_NONZERO_WEEKS} different weeks. "

            f"Currently available: {nonzero_weeks} weeks."

        )

    else:

        data_message = (

            "Historical order data is available "

            "for baseline demand forecasting."

        )

    return {

        "product": product,

        "history": history,

        "history_weeks": history_weeks,

        "nonzero_weeks": nonzero_weeks,

        "total_packages": total_packages,

        "total_orders": total_orders,

        "average_weekly_demand": round(

            average_weekly_demand,

            2

        ),

        "sufficient_data": sufficient_data,

        "data_message": data_message,

        "current_week_start": current_week,

        "history_start": (

            history[0]["week_start"]

            if history

            else None

        ),

        "history_end": (

            history[-1]["week_end"]

            if history

            else None

        )

    }
from datetime import timedelta

from django.db.models import Sum, Count, Q, F

from django.utils import timezone

from marketplace.models import (
    ProductListing,
    ProductOrder,
    ProductOrderItem
)


MAX_RECOMMENDATIONS = 20

DEMAND_GROWTH_THRESHOLD = 25

MIN_RECENT_PACKAGES = 10

MIN_PREVIOUS_PACKAGES = 5


def filter_recommendations(recommendations, filters):

    filters = filters or {}

    search = filters.get("q", "").strip().casefold()

    kind = filters.get("kind", "")

    priority = filters.get("priority", "")

    sort = filters.get("sort") or "priority"

    filtered = list(recommendations)

    if search:

        exact_sku_matches = [

            item

            for item in filtered

            if item["product"].sku.casefold() == search

        ]

        if exact_sku_matches:

            filtered = exact_sku_matches

        else:

            filtered = [

                item

                for item in filtered

                if (

                    search in item["product"].product_name.casefold()

                    or search in item["product"].sku.casefold()

                    or search in (item["product"].brand or "").casefold()

                )

            ]

    if kind:

        filtered = [

            item for item in filtered

            if item["kind"] == kind

        ]

    if priority:

        filtered = [

            item for item in filtered

            if str(item["priority"]) == str(priority)

        ]

    if sort == "recent_high":

        filtered.sort(

            key=lambda item: (

                -item["recent_packages"],

                -item["priority"],

                item["product"].pk

            )

        )

    elif sort == "stock_low":

        filtered.sort(

            key=lambda item: (

                item["product"].stock_quantity,

                -item["priority"],

                item["product"].pk

            )

        )

    elif sort == "name":

        filtered.sort(

            key=lambda item: (

                item["product"].product_name.casefold(),

                item["product"].pk

            )

        )

    return filtered


def get_product_recommendations(seller, filters=None):

    today = timezone.localdate()

    recent_start = today - timedelta(days=30)

    previous_start = today - timedelta(days=60)

    eligible_statuses = [

        ProductListing.Status.ACTIVE,

        ProductListing.Status.SOLD_OUT

    ]

    products = list(

        ProductListing.objects.filter(

            seller=seller,

            is_admin_suspended=False,

            status__in=eligible_statuses

        ).order_by("pk")

    )

    demand_data = ProductOrderItem.objects.filter(

        product__seller=seller,

        product__is_admin_suspended=False,

        product__status__in=eligible_statuses,

        order__seller=seller,

        package_size=F("product__package_size"),

        order__status__in=[

            ProductOrder.Status.PLACED,

            ProductOrder.Status.CONFIRMED,

            ProductOrder.Status.READY,

            ProductOrder.Status.COMPLETED

        ],

        order__created_at__date__gte=previous_start,

        order__created_at__date__lt=today

    ).values(

        "product_id"

    ).annotate(

        recent_packages=Sum(

            "quantity",

            filter=Q(

                order__created_at__date__gte=recent_start

            ),

            default=0

        ),

        previous_packages=Sum(

            "quantity",

            filter=Q(

                order__created_at__date__lt=recent_start

            ),

            default=0

        ),

        recent_orders=Count(

            "order_id",

            distinct=True,

            filter=Q(

                order__created_at__date__gte=recent_start

            )

        )

    ).order_by()

    demand_lookup = {

        item["product_id"]: item

        for item in demand_data

    }

    recommendations = []

    for product in products:

        metrics = demand_lookup.get(

            product.pk,

            {}

        )

        recent_packages = metrics.get(

            "recent_packages",

            0

        )

        previous_packages = metrics.get(

            "previous_packages",

            0

        )

        recent_orders = metrics.get(

            "recent_orders",

            0

        )

        created_date = timezone.localdate(

            product.created_at

        )

        has_full_recent_period = (

            created_date < recent_start

        )

        has_full_comparison_period = (

            created_date < previous_start

        )

        growth = None

        if (

            has_full_comparison_period

            and previous_packages >= MIN_PREVIOUS_PACKAGES

        ):

            growth = round(

                (

                    (recent_packages - previous_packages)

                    / previous_packages

                ) * 100,

                1

            )

        recommendation = None

        # Out of stock recommendation

        if product.stock_quantity == 0:

            recommendation = {

                "kind": "out_of_stock",

                "title": "Out of Stock",

                "icon": "bi-box-seam",

                "priority": (

                    3 if recent_packages > 0 else 2

                ),

                "description": (

                    f"{recent_packages} packages were ordered "

                    "in the last 30 complete days. "

                    "Review demand and stock availability "

                    "before restocking this product."

                ),

                "action": "inventory"

            }

        # Low stock recommendation

        elif product.stock_quantity <= product.low_stock_threshold:

            recommendation = {

                "kind": "low_stock",

                "title": "Low Stock Alert",

                "icon": "bi-exclamation-triangle",

                "priority": (

                    3 if recent_packages > 0 else 2

                ),

                "description": (

                    f"Only {product.stock_quantity} packages "

                    "remain. Stock is at or below your "

                    "configured low-stock threshold."

                ),

                "action": "inventory"

            }

        # Growing demand recommendation

        elif (

            growth is not None

            and growth >= DEMAND_GROWTH_THRESHOLD

            and recent_packages >= MIN_RECENT_PACKAGES

        ):

            recommendation = {

                "kind": "growing_demand",

                "title": "Growing Recorded Demand",

                "icon": "bi-graph-up-arrow",

                "priority": 2,

                "description": (

                    f"Recorded order quantities increased "

                    f"by {growth:.1f}% compared with the "

                    "previous 30-day period. Review future "

                    "demand and stock availability."

                ),

                "action": "forecast"

            }

        # Slow movement recommendation

        elif (

            has_full_recent_period

            and recent_packages == 0

            and product.stock_quantity > 0

        ):

            recommendation = {

                "kind": "slow_movement",

                "title": "Review Product Visibility",

                "icon": "bi-hourglass-split",

                "priority": 1,

                "description": (

                    "No non-cancelled orders were recorded "

                    "during the last 30 complete days. "

                    "Review listing information, "

                    "availability and customer interest."

                ),

                "action": "product"

            }

        # Recent order activity recommendation

        elif recent_packages >= MIN_RECENT_PACKAGES:

            recommendation = {

                "kind": "recent_activity",

                "title": "Recent Order Activity",

                "icon": "bi-bag-check",

                "priority": 1,

                "description": (

                    f"{recent_packages} packages were ordered "

                    f"across {recent_orders} orders in the "

                    "last 30 complete days. Continue monitoring "

                    "product performance."

                ),

                "action": "forecast"

            }

        if recommendation:

            priority = recommendation["priority"]

            recommendation.update({

                "product": product,

                "recent_packages": recent_packages,

                "previous_packages": previous_packages,

                "recent_orders": recent_orders,

                "growth_percentage": growth,

                "priority_label": {

                    3: "High",

                    2: "Medium",

                    1: "Normal"

                }[priority]

            })

            recommendations.append(recommendation)

    # Default priority sorting

    recommendations.sort(

        key=lambda item: (

            -item["priority"],

            -item["recent_packages"],

            item["product"].pk

        )

    )

    # Overall statistics

    statistics = {

        "evaluated_products": len(products),

        "total_recommendations": len(recommendations),

        "stock_attention": sum(

            1

            for item in recommendations

            if item["kind"] in [

                "out_of_stock",

                "low_stock"

            ]

        ),

        "growing_products": sum(

            1

            for item in recommendations

            if item["kind"] == "growing_demand"

        ),

        "slow_products": sum(

            1

            for item in recommendations

            if item["kind"] == "slow_movement"

        ),

        "recent_activity_products": sum(

            1

            for item in recommendations

            if item["kind"] == "recent_activity"

        )

    }

    # Apply search and filters

    filtered = filter_recommendations(

        recommendations,

        filters

    )

    # Always return the report dictionary

    return {

        "statistics": statistics,

        "recommendations": filtered,

        "filtered_count": len(filtered),

        "recent_start": recent_start,

        "recent_end": today - timedelta(days=1),

        "previous_start": previous_start,

        "previous_end": recent_start - timedelta(days=1)

    }
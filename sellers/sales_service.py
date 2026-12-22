from decimal import Decimal

from django.db.models import (
    Count,
    Sum,
    Q,
    F,
    DecimalField,
    ExpressionWrapper
)

from django.db.models.functions import TruncMonth

from django.utils import timezone

from marketplace.models import (
    ProductOrder,
    ProductOrderItem
)

from .order_statistics_service import (
    get_seller_order_statistics
)


def get_seller_sales_report(seller, date_from, date_to):

    orders = ProductOrder.objects.filter(

        seller=seller,

        created_at__date__gte=date_from,

        created_at__date__lte=date_to

    )

    completed_orders = orders.filter(

        status=ProductOrder.Status.COMPLETED

    )

    # Order statistics

    stats = get_seller_order_statistics(orders)

    # Completed order items

    completed_items = ProductOrderItem.objects.filter(

        order__in=completed_orders

    )

    item_statistics = completed_items.aggregate(

        total_packages_sold=Sum(

            "quantity",

            default=0

        ),

        total_products_sold=Count(

            "product_id",

            distinct=True

        )

    )

    # Average completed order value

    if stats["completed"]:

        average_order_value = (

            stats["completed_value"]

            / stats["completed"]

        ).quantize(Decimal("0.01"))

    else:

        average_order_value = Decimal("0.00")

    # Best-selling products

    line_amount = ExpressionWrapper(

        F("price_per_unit") * F("quantity"),

        output_field=DecimalField(

            max_digits=30,

            decimal_places=2

        )

    )

    top_products = list(

        completed_items.values(

            "product_id",

            "product_name",

            "sku",

            "package_size"

        ).annotate(

            packages_sold=Sum("quantity"),

            order_value=Sum(line_amount),

            total_orders=Count(

                "order_id",

                distinct=True

            )

        ).order_by(

            "-packages_sold",

            "-order_value",

            "product_id",

            "sku",

            "product_name",

            "package_size"

        )[:10]

    )
        # Product performance contribution

    for product in top_products:

        product["value_share"] = (

            product["order_value"]

            * Decimal("100")

            / stats["completed_value"]

        ).quantize(

            Decimal("0.1")

        ) if stats["completed_value"] else Decimal("0.0")

    # Monthly order statistics
    

    monthly_data = list(

        orders.annotate(

            month=TruncMonth(

                "created_at",

                tzinfo=timezone.get_current_timezone()

            )

        ).values(

            "month"

        ).annotate(

            total_orders=Count("pk"),

            completed_orders=Count(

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

        ).order_by("month")

    )

    # Fill months that have no orders

    monthly_lookup = {

        item["month"].date(): item

        for item in monthly_data

    }

    monthly_sales = []

    current_month = date_from.replace(day=1)

    end_month = date_to.replace(day=1)

    while current_month <= end_month:

        item = monthly_lookup.get(

            current_month,

            {}

        )

        monthly_sales.append({

            "month": current_month.strftime("%b %Y"),

            "total_orders": item.get("total_orders", 0),

            "completed_orders": item.get("completed_orders", 0),

            "completed_value": item.get(

                "completed_value",

                Decimal("0.00")

            )

        })

        if current_month.month == 12:

            current_month = current_month.replace(

                year=current_month.year + 1,

                month=1

            )

        else:

            current_month = current_month.replace(

                month=current_month.month + 1

            )

            # Monthly chart maximum value

    max_monthly_value = max(

        (

            item["completed_value"]

            for item in monthly_sales

        ),

        default=Decimal("0.00")

    ) or Decimal("1.00")

    # Order status distribution

    status_breakdown = [

        {

            "label": "New Orders",

            "count": stats["placed"],

            "color": "placed"

        },

        {

            "label": "Confirmed",

            "count": stats["confirmed"],

            "color": "confirmed"

        },

        {

            "label": "Ready",

            "count": stats["ready"],

            "color": "ready"

        },

        {

            "label": "Completed",

            "count": stats["completed"],

            "color": "completed"

        },

        {

            "label": "Cancelled",

            "count": stats["cancelled"],

            "color": "cancelled"

        }

    ]

    for item in status_breakdown:

        item["percentage"] = round(

            item["count"] * 100 / stats["total"],

            1

        ) if stats["total"] else 0

        return {

        "stats": stats,

        **item_statistics,

        "average_order_value": average_order_value,

        "top_products": top_products,

        "monthly_sales": monthly_sales,

        "max_monthly_value": max_monthly_value,

        "status_breakdown": status_breakdown,

        "status_chart_max": stats["total"] or 1,

        "date_from": date_from,

        "date_to": date_to

    }
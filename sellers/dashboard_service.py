from decimal import Decimal

from django.db.models import Count, F, Q, Sum

from marketplace.models import ProductListing, ProductOrder


def get_seller_dashboard_data(seller):

    products = ProductListing.objects.filter(

        seller=seller

    )

    orders = ProductOrder.objects.filter(

        seller=seller

    )


    # Product statistics

    product_statistics = products.aggregate(

        total_products=Count("pk"),

        active_products=Count(

            "pk",

            filter=Q(

                status=ProductListing.Status.ACTIVE,

                stock_quantity__gt=0,

                is_admin_suspended=False

            )

        ),

        low_stock_products=Count(

            "pk",

            filter=Q(

                stock_quantity__gt=0,

                stock_quantity__lte=F("low_stock_threshold")

            )

        ),

        out_of_stock_products=Count(

            "pk",

            filter=Q(stock_quantity=0)

        )

    )


    # Order statistics

    order_statistics = orders.aggregate(

        total_orders=Count("pk"),

        pending_orders=Count(

            "pk",

            filter=Q(

                status=ProductOrder.Status.PLACED

            )

        ),

        active_orders=Count(

            "pk",

            filter=Q(

                status__in=[

                    ProductOrder.Status.PLACED,

                    ProductOrder.Status.CONFIRMED,

                    ProductOrder.Status.READY

                ]

            )

        ),

        completed_orders=Count(

            "pk",

            filter=Q(

                status=ProductOrder.Status.COMPLETED

            )

        ),

        cancelled_orders=Count(

            "pk",

            filter=Q(

                status=ProductOrder.Status.CANCELLED

            )

        ),

        completed_order_value=Sum(

            "total_amount",

            filter=Q(

                status=ProductOrder.Status.COMPLETED

            ),

            default=Decimal("0.00")

        )

    )


    # Dashboard statistics cards

    statistics = [

        {

            "title": "Total Products",

            "icon": "bi-box-seam",

            "value": product_statistics["total_products"]

        },

        {

            "title": "Active Products",

            "icon": "bi-check-circle",

            "value": product_statistics["active_products"]

        },

        {

            "title": "Low Stock Products",

            "icon": "bi-exclamation-triangle",

            "value": product_statistics["low_stock_products"],

            "color": "warning"

        },

        {

            "title": "Out of Stock Products",

            "icon": "bi-box",

            "value": product_statistics["out_of_stock_products"],

            "color": "danger"

        },

        {

            "title": "Pending Orders",

            "icon": "bi-hourglass-split",

            "value": order_statistics["pending_orders"]

        },

        {

            "title": "Open Orders",

            "icon": "bi-bag",

            "value": order_statistics["active_orders"]

        },

        {

            "title": "Completed Orders",

            "icon": "bi-bag-check",

            "value": order_statistics["completed_orders"]

        },

        {

            "title": "Completed Order Value",

            "icon": "bi-currency-rupee",

            "value": order_statistics["completed_order_value"],

            "currency": True

        }

    ]


    # Low stock and out-of-stock alerts

    stock_alerts = products.filter(

        stock_quantity__lte=F("low_stock_threshold")

    ).order_by(

        "stock_quantity",

        "product_name",

        "pk"

    )[:5]


    stock_alert_count = (

        product_statistics["low_stock_products"]

        + product_statistics["out_of_stock_products"]

    )


    # Recent customer orders

    recent_orders = orders.select_related(

        "checkout",

        "checkout__customer"

    ).order_by(

        "-created_at",

        "-pk"

    )[:5]


    return {

        "statistics": statistics,

        "product_statistics": product_statistics,

        "order_statistics": order_statistics,

        "stock_alerts": stock_alerts,

        "stock_alert_count": stock_alert_count,

        "recent_orders": recent_orders

    }
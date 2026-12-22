from decimal import Decimal

from django.db.models import Count, Q, Sum

from marketplace.models import ProductOrder


def get_seller_order_statistics(orders):

    active_statuses = [

        ProductOrder.Status.PLACED,

        ProductOrder.Status.CONFIRMED,

        ProductOrder.Status.READY

    ]

    return orders.aggregate(

        total=Count("pk"),

        placed=Count(

            "pk",

            filter=Q(status=ProductOrder.Status.PLACED)

        ),

        confirmed=Count(

            "pk",

            filter=Q(status=ProductOrder.Status.CONFIRMED)

        ),

        ready=Count(

            "pk",

            filter=Q(status=ProductOrder.Status.READY)

        ),

        processing=Count(

            "pk",

            filter=Q(status__in=[

                ProductOrder.Status.CONFIRMED,

                ProductOrder.Status.READY

            ])

        ),

        completed=Count(

            "pk",

            filter=Q(status=ProductOrder.Status.COMPLETED)

        ),

        cancelled=Count(

            "pk",

            filter=Q(status=ProductOrder.Status.CANCELLED)

        ),

        active_value=Sum(

            "total_amount",

            filter=Q(status__in=active_statuses),

            default=Decimal("0.00")

        ),

        completed_value=Sum(

            "total_amount",

            filter=Q(status=ProductOrder.Status.COMPLETED),

            default=Decimal("0.00")

        )

    )
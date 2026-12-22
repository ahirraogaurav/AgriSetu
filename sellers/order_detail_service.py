from marketplace.models import ProductOrder


def get_order_detail_summary(order):

    items = list(order.items.all())

    return {

        "items": items,

        "product_count": len(items),

        "total_packages": sum(

            item.quantity for item in items

        )

    }


def get_order_progress(order):

    stages = [

        (

            ProductOrder.Status.PLACED,

            "Order Placed",

            "bi-bag-check"

        ),

        (

            ProductOrder.Status.CONFIRMED,

            "Confirmed",

            "bi-check-circle"

        ),

        (

            ProductOrder.Status.READY,

            "Ready",

            "bi-box-seam"

        ),

        (

            ProductOrder.Status.COMPLETED,

            "Completed",

            "bi-check2-all"

        )

    ]

    if order.status == ProductOrder.Status.CANCELLED:

        return [

            {

                "title": "Order Placed",

                "icon": "bi-bag-check",

                "state": "previous",

                "description": "Order received"

            },

            {

                "title": "Cancelled",

                "icon": "bi-x-circle",

                "state": "cancelled",

                "description": "Order closed"

            }

        ]

    statuses = [stage[0] for stage in stages]

    current_index = statuses.index(order.status)

    progress = []

    for index, (status, title, icon) in enumerate(stages):

        if index < current_index:

            state = "previous"

            description = "Earlier stage"

        elif index == current_index:

            state = "current"

            description = "Current status"

        else:

            state = "pending"

            description = "Pending"

        progress.append({

            "title": title,

            "icon": icon,

            "state": state,

            "description": description

        })

    return progress
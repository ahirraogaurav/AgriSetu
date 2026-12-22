from marketplace.models import ProductOrder


PRODUCT_ORDER_STAGES = [

    (

        ProductOrder.Status.PLACED,

        "Order Placed",

        "bi-bag-check",

        "created_at"

    ),

    (

        ProductOrder.Status.CONFIRMED,

        "Order Confirmed",

        "bi-check-circle",

        "confirmed_at"

    ),

    (

        ProductOrder.Status.READY,

        "Ready for Collection / Dispatch",

        "bi-box-seam",

        "ready_at"

    ),

    (

        ProductOrder.Status.COMPLETED,

        "Order Completed",

        "bi-check2-all",

        "completed_at"

    )

]


def get_product_order_timeline(order):

    timeline = []

    stage_values = [

        stage[0]

        for stage in PRODUCT_ORDER_STAGES

    ]

    is_cancelled = (

        order.status == ProductOrder.Status.CANCELLED

    )

    if is_cancelled:

        last_completed_index = 0

        if order.cancelled_from_status in stage_values[:3]:

            last_completed_index = stage_values.index(

                order.cancelled_from_status

            )

        if order.confirmed_at:

            last_completed_index = max(

                last_completed_index,

                1

            )

        if order.ready_at:

            last_completed_index = max(

                last_completed_index,

                2

            )

        for index, stage in enumerate(

            PRODUCT_ORDER_STAGES

        ):

            if index > last_completed_index:

                break

            value, label, icon, date_field = stage

            timeline.append({

                "value": value,

                "label": label,

                "icon": icon,

                "date": getattr(order, date_field),

                "state": "completed",

                "completed": True,

                "current": False

            })

        timeline.append({

            "value": ProductOrder.Status.CANCELLED,

            "label": "Order Cancelled",

            "icon": "bi-x-circle-fill",

            "date": order.cancelled_at,

            "state": "cancelled",

            "completed": False,

            "current": True

        })

        return timeline

    if order.status not in stage_values:

        return timeline

    current_index = stage_values.index(

        order.status

    )

    for index, stage in enumerate(

        PRODUCT_ORDER_STAGES

    ):

        value, label, icon, date_field = stage

        if (

            order.status == ProductOrder.Status.COMPLETED

            or index < current_index

        ):

            state = "completed"

        elif index == current_index:

            state = "current"

        else:

            state = "pending"

        timeline.append({

            "value": value,

            "label": label,

            "icon": icon,

            "date": (

                getattr(order, date_field)

                if state != "pending"

                else None

            ),

            "state": state,

            "completed": state == "completed",

            "current": state == "current"

        })

    return timeline
from urllib.parse import urlencode

from django.db.models import Q, Value
from django.db.models.functions import Concat

from .order_filter_forms import SellerOrderFilterForm


def filter_seller_orders(orders, parameters):

    form = SellerOrderFilterForm(parameters)

    if not form.is_valid():

        return orders.none(), form, ""

    data = form.cleaned_data

    search = data.get("q", "").strip()

    status = data.get("status")

    fulfillment = data.get("fulfillment")

    date_from = data.get("date_from")

    date_to = data.get("date_to")

    sort = data.get("sort") or "latest"

    if search:

        orders = orders.alias(

            customer_full_name=Concat(

                "checkout__customer__first_name",

                Value(" "),

                "checkout__customer__last_name"

            )

        )

        conditions = (

            Q(checkout__customer__username__icontains=search)

            | Q(customer_full_name__icontains=search)

            | Q(items__product_name__icontains=search)

            | Q(items__sku__icontains=search)

        )

        order_id = search.upper().removeprefix("AGR-P-")

        if order_id.isascii() and order_id.isdigit():

            if len(order_id) <= 18:

                conditions |= Q(pk=int(order_id))

        orders = orders.filter(conditions).distinct()

    if status:

        orders = orders.filter(status=status)

    if fulfillment:

        orders = orders.filter(

            checkout__fulfillment_method=fulfillment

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

        "latest": ("-created_at", "-pk"),

        "oldest": ("created_at", "pk"),

        "amount_high": ("-total_amount", "-pk"),

        "amount_low": ("total_amount", "pk")

    }

    orders = orders.order_by(*sorting[sort])

    filter_query = urlencode({

        key: value

        for key, value in data.items()

        if value not in ("", None)

    })

    return orders, form, filter_query
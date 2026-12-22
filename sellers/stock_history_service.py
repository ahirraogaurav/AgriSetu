from urllib.parse import urlencode

from django.db.models import Q

from .stock_history_forms import StockHistoryFilterForm


def filter_stock_movements(movements, parameters):

    filter_form = StockHistoryFilterForm(parameters)

    filter_query = ""

    if filter_form.is_valid():

        filters = filter_form.cleaned_data

        search = filters.get("q")
        movement_type = filters.get("movement_type")
        date_from = filters.get("date_from")
        date_to = filters.get("date_to")
        sort = filters.get("sort") or "latest"

        if search:

            movements = movements.filter(

                Q(product__product_name__icontains=search)

                | Q(product__sku__icontains=search)

                | Q(reason__icontains=search)

            )

        if movement_type:

            movements = movements.filter(
                movement_type=movement_type
            )

        if date_from:

            movements = movements.filter(
                created_at__date__gte=date_from
            )

        if date_to:

            movements = movements.filter(
                created_at__date__lte=date_to
            )

        sorting = {

            "latest": "-created_at",

            "oldest": "created_at",

            "quantity_high": "-quantity",

            "quantity_low": "quantity"

        }

        movements = movements.order_by(

            sorting[sort],

            "-pk"

        )

        filter_query = urlencode({

            key: value

            for key, value in filters.items()

            if value not in ("", None)

        })

    else:

        movements = movements.none()

    return movements, filter_form, filter_query
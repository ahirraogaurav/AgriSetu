from decimal import Decimal
from urllib.parse import urlencode

from django.db.models import (
    Count,
    Sum,
    Q,
    F,
    ExpressionWrapper,
    DecimalField
)

from .inventory_forms import InventoryFilterForm


def inventory_value_expression():

    return ExpressionWrapper(

        F("price_per_unit") * F("stock_quantity"),

        output_field=DecimalField(

            max_digits=25,

            decimal_places=2

        )

    )


def get_inventory_statistics(products):

    return products.aggregate(

        total_products=Count("pk"),

        total_packages=Sum(

            "stock_quantity",

            default=0

        ),

        total_stock_value=Sum(

            inventory_value_expression(),

            default=Decimal("0.00")

        ),

        low_stock_count=Count(

            "pk",

            filter=Q(

                stock_quantity__gt=0,

                stock_quantity__lte=F("low_stock_threshold")

            )

        ),

        out_of_stock_count=Count(

            "pk",

            filter=Q(stock_quantity=0)

        )

    )


def filter_inventory_products(products, parameters):

    filter_form = InventoryFilterForm(

        parameters

    )

    filter_query = ""

    if filter_form.is_valid():

        filters = filter_form.cleaned_data

        search = filters.get("q")

        category = filters.get("category")

        status = filters.get("status")

        stock = filters.get("stock")

        sort = filters.get("sort") or "stock_low"


        if search:

            products = products.filter(

                Q(product_name__icontains=search)

                | Q(sku__icontains=search)

                | Q(brand__icontains=search)

            )


        if category:

            products = products.filter(

                category=category

            )


        if status:

            products = products.filter(

                status=status

            )


        if stock == "attention":

            products = products.filter(

                stock_quantity__lte=F("low_stock_threshold")

            )

        elif stock == "low":

            products = products.filter(

                stock_quantity__gt=0,

                stock_quantity__lte=F("low_stock_threshold")

            )

        elif stock == "out":

            products = products.filter(

                stock_quantity=0

            )

        elif stock == "available":

            products = products.filter(

                stock_quantity__gt=F("low_stock_threshold")

            )

        elif stock == "in_stock":

            products = products.filter(

                stock_quantity__gt=0

            )


        if sort in ["value_high", "value_low"]:

            products = products.annotate(

                inventory_sort_value=inventory_value_expression()

            )


        sorting = {

            "stock_low": "stock_quantity",

            "stock_high": "-stock_quantity",

            "value_high": "-inventory_sort_value",

            "value_low": "inventory_sort_value",

            "name": "product_name",

            "latest": "-updated_at"

        }

        products = products.order_by(

            sorting[sort],

            "pk"

        )


        filter_query = urlencode({

            key: value

            for key, value in filters.items()

            if value not in ("", None)

        })

    else:

        products = products.none()


    return products, filter_form, filter_query
import csv

from django.contrib.auth.decorators import login_required
from django.http import FileResponse

from django.shortcuts import get_object_or_404

from django.views.decorators.cache import never_cache

from marketplace.models import ProductOrder

from .order_pdf import build_seller_order_summary_pdf
from django.http import HttpResponse, HttpResponseBadRequest

from django.shortcuts import get_object_or_404

from django.utils import timezone

from django.views.decorators.cache import never_cache

from django.views.decorators.http import require_GET

from accounts.decorators import role_required

from accounts.models import CustomUser

from marketplace.models import ProductListing, StockMovement

from .inventory_service import filter_inventory_products

from .stock_history_service import filter_stock_movements


# ==================================================
# SAFE CSV TEXT
# ==================================================

def safe_csv_text(value):

    value = "" if value is None else str(value)

    if (

        value.lstrip().startswith(

            ("=", "+", "-", "@", "＝", "＋", "－", "＠")

        )

        or value.startswith(("\t", "\r", "\n"))

    ):

        return "'" + value

    return value


def create_csv_response(filename):

    response = HttpResponse(

        content_type="text/csv; charset=utf-8"

    )

    response["Content-Disposition"] = (

        f'attachment; filename="{filename}"'

    )

    # UTF-8 BOM for improved Excel compatibility.

    response.write("\ufeff")

    return response


def format_csv_date(value):

    if timezone.is_aware(value):

        value = timezone.localtime(value)

    return value.strftime("%Y-%m-%d %H:%M:%S")


# ==================================================
# INVENTORY CSV EXPORT
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def export_inventory_csv(request):

    products = ProductListing.objects.filter(

        seller=request.user

    )

    products, filter_form, _ = (

        filter_inventory_products(

            products,

            request.GET

        )

    )

    if not filter_form.is_valid():

        return HttpResponseBadRequest(

            "Invalid inventory filters."

        )

    response = create_csv_response(

        f"AgriSetu-Inventory-{timezone.localdate()}.csv"

    )

    writer = csv.writer(response)

    writer.writerow([

        "Product Name",

        "SKU",

        "Category",

        "Brand",

        "Package Size",

        "Price Per Unit (INR)",

        "Stock Quantity",

        "Low Stock Threshold",

        "Stock Value (INR)",

        "Stock Status",

        "Publication Status",

        "Administrator Suspended",

        "Last Updated"

    ])

    for product in products.iterator(chunk_size=1000):

        if product.is_out_of_stock:

            stock_status = "Out of Stock"

        elif product.is_low_stock:

            stock_status = "Low Stock"

        else:

            stock_status = "Sufficient Stock"

        writer.writerow([

            safe_csv_text(product.product_name),

            safe_csv_text(product.sku),

            product.get_category_display(),

            safe_csv_text(product.brand),

            safe_csv_text(product.package_size),

            f"{product.price_per_unit:.2f}",

            product.stock_quantity,

            product.low_stock_threshold,

            f"{product.stock_value:.2f}",

            stock_status,

            product.get_status_display(),

            "Yes" if product.is_admin_suspended else "No",

            format_csv_date(product.updated_at)

        ])

    return response


# ==================================================
# STOCK MOVEMENT CSV EXPORT
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def export_stock_history_csv(request, pk=None):

    movements = StockMovement.objects.filter(

        product__seller=request.user

    ).select_related(

        "product",

        "performed_by"

    )

    if pk is not None:

        product = get_object_or_404(

            ProductListing,

            pk=pk,

            seller=request.user

        )

        movements = movements.filter(

            product=product

        )

    movements, filter_form, _ = (

        filter_stock_movements(

            movements,

            request.GET

        )

    )

    if not filter_form.is_valid():

        return HttpResponseBadRequest(

            "Invalid stock history filters."

        )

    product_suffix = f"-Product-{pk}" if pk is not None else ""

    response = create_csv_response(

        f"AgriSetu-Stock-History{product_suffix}-{timezone.localdate()}.csv"

    )

    writer = csv.writer(response)

    writer.writerow([

        "Movement Date",

        "Product Name",

        "SKU",

        "Movement Type",

        "Quantity",

        "Stock Before",

        "Stock After",

        "Reason",

        "Performed By"

    ])

    for movement in movements.iterator(chunk_size=1000):

        writer.writerow([

            format_csv_date(movement.created_at),

            safe_csv_text(movement.product.product_name),

            safe_csv_text(movement.product.sku),

            movement.get_movement_type_display(),

            movement.quantity,

            movement.stock_before,

            movement.stock_after,

            safe_csv_text(movement.reason),

            safe_csv_text(

                movement.performed_by.get_full_name()

                or movement.performed_by.username

            )

        ])

    return response

@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def download_product_order_summary(request, pk):

    order = get_object_or_404(

        ProductOrder.objects.filter(

            seller=request.user

        ).select_related(

            "checkout",

            "checkout__customer"

        ).prefetch_related(

            "items"

        ),

        pk=pk

    )

    pdf_buffer = build_seller_order_summary_pdf(order)

    return FileResponse(

        pdf_buffer,

        as_attachment=True,

        filename=f"{order.order_number}-summary.pdf",

        content_type="application/pdf"

    )
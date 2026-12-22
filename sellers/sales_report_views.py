import csv

from django.contrib.auth.decorators import login_required

from django.http import (
    HttpResponse,
    HttpResponseBadRequest,
    FileResponse
)

from django.views.decorators.cache import never_cache

from django.views.decorators.http import require_GET

from accounts.decorators import role_required

from accounts.models import CustomUser

from .sales_forms import (

    SellerSalesFilterForm,

    get_default_sales_parameters

)

from .sales_service import get_seller_sales_report

from .sales_report_pdf import build_sales_report_pdf

from .report_views import safe_csv_text


def get_requested_sales_report(request):

    parameters = (

        request.GET

        if request.GET

        else get_default_sales_parameters()

    )

    form = SellerSalesFilterForm(parameters)

    if not form.is_valid():

        return None

    return get_seller_sales_report(

        request.user,

        form.cleaned_data["date_from"],

        form.cleaned_data["date_to"]

    )


def get_report_filename(report, extension):

    return (

        "agrisetu-sales-"

        f'{report["date_from"].isoformat()}'

        "-to-"

        f'{report["date_to"].isoformat()}'

        f".{extension}"

    )


@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def download_sales_csv(request):

    report = get_requested_sales_report(request)

    if report is None:

        return HttpResponseBadRequest(

            "Invalid sales report date range."

        )

    filename = get_report_filename(report, "csv")

    response = HttpResponse(

        content_type="text/csv; charset=utf-8"

    )

    response["Content-Disposition"] = (

        f'attachment; filename="{filename}"'

    )

    # UTF-8 BOM for Excel compatibility

    response.write("\ufeff")

    writer = csv.writer(response)

    stats = report["stats"]

    writer.writerow(["AgriSetu Sales Analytics Report"])

    writer.writerow([

        "Seller",

        safe_csv_text(request.user.username)

    ])

    writer.writerow([

        "From Date",

        report["date_from"].isoformat()

    ])

    writer.writerow([

        "To Date",

        report["date_to"].isoformat()

    ])

    writer.writerow([])

    # Summary

    writer.writerow(["Sales Performance Summary"])

    writer.writerow(["Metric", "Value"])

    writer.writerows([

        ["Total Orders", stats["total"]],

        ["New Orders", stats["placed"]],

        ["Confirmed Orders", stats["confirmed"]],

        ["Ready Orders", stats["ready"]],

        ["Completed Orders", stats["completed"]],

        ["Cancelled Orders", stats["cancelled"]],

        ["Packages Sold", report["total_packages_sold"]],

        ["Different Products Sold", report["total_products_sold"]],

        [

            "Active Order Value (INR)",

            stats["active_value"]

        ],

        [

            "Completed Order Value (INR)",

            stats["completed_value"]

        ],

        [

            "Average Completed Order Value (INR)",

            report["average_order_value"]

        ]

    ])

    writer.writerow([])

    # Monthly report

    writer.writerow(["Monthly Order Performance"])

    writer.writerow([

        "Month",

        "Total Orders",

        "Completed Orders",

        "Completed Order Value (INR)"

    ])

    for month in report["monthly_sales"]:

        writer.writerow([

            month["month"],

            month["total_orders"],

            month["completed_orders"],

            month["completed_value"]

        ])

    writer.writerow([])

    # Best selling products

    writer.writerow(["Best-Selling Products"])

    writer.writerow([

        "Product Name",

        "SKU",

        "Package Size",

        "Packages Sold",

        "Completed Orders",

        "Order Value (INR)",

        "Value Share (%)"

    ])

    for product in report["top_products"]:

        writer.writerow([

            safe_csv_text(product["product_name"]),

            safe_csv_text(product["sku"]),

            safe_csv_text(product["package_size"]),

            product["packages_sold"],

            product["total_orders"],

            product["order_value"],

            product["value_share"]

        ])

    writer.writerow([])

    writer.writerow([

        "Note",

        "Monthly figures use order placement dates "

        "and current order statuses."

    ])

    writer.writerow([

        "Note",

        "Completed order values are not verified "

        "payments or business profit."

    ])

    return response


@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def download_sales_pdf(request):

    report = get_requested_sales_report(request)

    if report is None:

        return HttpResponseBadRequest(

            "Invalid sales report date range."

        )

    pdf_buffer = build_sales_report_pdf(

        request.user,

        report

    )

    return FileResponse(

        pdf_buffer,

        as_attachment=True,

        filename=get_report_filename(report, "pdf"),

        content_type="application/pdf"

    )
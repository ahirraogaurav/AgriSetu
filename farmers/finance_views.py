import csv

from decimal import Decimal

from urllib.parse import urlencode

from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.paginator import Paginator

from django.db.models import Q, Sum, Count

from django.http import HttpResponse

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)

from django.utils import timezone

from django.views.decorators.cache import never_cache

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import (
    require_GET,
    require_http_methods
)

from accounts.decorators import role_required

from accounts.models import CustomUser

from .models import FarmFinanceRecord

from .finance_forms import (
    FarmFinanceRecordForm,
    FarmFinanceFilterForm
)


# ==================================================
# APPLY FINANCE FILTERS
# ==================================================

def get_finance_querysets(request):

    data = request.GET.copy()

    if not data.get("period"):

        data["period"] = "month"

    form = FarmFinanceFilterForm(

        data,

        farmer=request.user

    )

    records = FarmFinanceRecord.objects.filter(

        farmer=request.user

    ).select_related("crop_season")

    if not form.is_valid():

        return (

            form,

            records.none(),

            records.none(),

            ""

        )

    filters = form.cleaned_data

    today = timezone.localdate()

    period = filters.get("period")

    if period == "month":

        records = records.filter(

            transaction_date__gte=today.replace(day=1),

            transaction_date__lte=today

        )

    elif period == "year":

        records = records.filter(

            transaction_date__gte=today.replace(

                month=1,

                day=1

            ),

            transaction_date__lte=today

        )

    elif period == "custom":

        records = records.filter(

            transaction_date__gte=filters["date_from"],

            transaction_date__lte=filters["date_to"]

        )

    crop_season = filters.get("crop_season")

    if crop_season:

        records = records.filter(

            crop_season=crop_season

        )

    summary_records = records

    table_records = records

    transaction_type = filters.get("transaction_type")

    search = filters.get("q", "")

    if transaction_type:

        table_records = table_records.filter(

            transaction_type=transaction_type

        )

    if search:

        table_records = table_records.filter(

            Q(title__icontains=search)

            | Q(notes__icontains=search)

        )

    query_values = {

        "period": period,

        "transaction_type": transaction_type,

        "q": search

    }

    if crop_season:

        query_values["crop_season"] = crop_season.pk

    if period == "custom":

        query_values["date_from"] = filters["date_from"]

        query_values["date_to"] = filters["date_to"]

    query = urlencode({

        key: value

        for key, value in query_values.items()

        if value not in ("", None)

    })

    return (

        form,

        summary_records,

        table_records,

        query

    )


# ==================================================
# FINANCE DASHBOARD
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def finance_home(request):

    (

        filter_form,

        summary_records,

        records,

        pagination_query

    ) = get_finance_querysets(request)

    statistics = summary_records.aggregate(

        total_income=Sum(

            "amount",

            filter=Q(
                transaction_type="income"
            )

        ),

        total_expenses=Sum(

            "amount",

            filter=Q(
                transaction_type="expense"
            )

        ),

        total_transactions=Count("pk")

    )

    statistics["total_income"] = (

        statistics["total_income"]

        or Decimal("0.00")

    )

    statistics["total_expenses"] = (

        statistics["total_expenses"]

        or Decimal("0.00")

    )

    statistics["net_income"] = (

        statistics["total_income"]

        - statistics["total_expenses"]

    )

    expense_rows = (

        summary_records.filter(

            transaction_type="expense"

        )

        .values("category")

        .annotate(total=Sum("amount"))

        .order_by("-total")

    )

    category_labels = dict(

        FarmFinanceRecord.Category.choices

    )

    expense_breakdown = []

    for row in expense_rows:

        percentage = 0

        if statistics["total_expenses"]:

            percentage = int(

                row["total"]

                / statistics["total_expenses"]

                * 100

            )

        expense_breakdown.append({

            "category": category_labels.get(

                row["category"],

                row["category"]

            ),

            "amount": row["total"],

            "percentage": percentage

        })

    paginator = Paginator(

        records,

        15

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    return render(

        request,

        "farmers/finance_home.html",

        {

            "statistics": statistics,

            "expense_breakdown": expense_breakdown,

            "filter_form": filter_form,

            "page_obj": page_obj,

            "pagination_query": pagination_query,

            "filtered_count": paginator.count,

            "finance_active": True,

            "active_page": "farm_finance",

        }

    )


# ==================================================
# ADD FINANCIAL RECORD
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
def finance_create(request):

    if request.method == "POST":

        form = FarmFinanceRecordForm(

            request.POST,

            farmer=request.user

        )

        if form.is_valid():

            form.save()

            messages.success(

                request,

                "Financial record added successfully."

            )

            return redirect(

                "farmers:finance_home"

            )

    else:

        form = FarmFinanceRecordForm(

            farmer=request.user

        )

    return render(

        request,

        "farmers/finance_form.html",

        {

            "form": form,

            "page_title": "Add Financial Record",

            "submit_label": "Save Record",

            "finance_active": True,

            "active_page": "farm_finance",

        }

    )


# ==================================================
# EDIT FINANCIAL RECORD
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
def finance_edit(request, pk):

    record = get_object_or_404(

        FarmFinanceRecord,

        pk=pk,

        farmer=request.user

    )

    if request.method == "POST":

        form = FarmFinanceRecordForm(

            request.POST,

            instance=record,

            farmer=request.user

        )

        if form.is_valid():

            form.save()

            messages.success(

                request,

                "Financial record updated successfully."

            )

            return redirect(

                "farmers:finance_home"

            )

    else:

        form = FarmFinanceRecordForm(

            instance=record,

            farmer=request.user

        )

    return render(

        request,

        "farmers/finance_form.html",

        {

            "form": form,

            "record": record,

            "page_title": "Edit Financial Record",

            "submit_label": "Save Changes",

            "finance_active": True,

            "active_page": "farm_finance",

        }

    )


# ==================================================
# DELETE FINANCIAL RECORD
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_http_methods(["GET", "POST"])
@csrf_protect
def finance_delete(request, pk):

    record = get_object_or_404(

        FarmFinanceRecord,

        pk=pk,

        farmer=request.user

    )

    if request.method == "POST":

        record.delete()

        messages.success(

            request,

            "Financial record deleted successfully."

        )

        return redirect(

            "farmers:finance_home"

        )

    return render(

        request,

        "farmers/finance_confirm_delete.html",

        {

            "record": record,

            "finance_active": True,

            "active_page": "farm_finance",

        }

    )


# ==================================================
# CSV SAFETY
# ==================================================

def safe_csv_text(value):

    text = str(value or "")

    stripped = text.lstrip(" \t\r\n\ufeff")

    if (

        stripped.startswith(

            ("=", "+", "-", "@", "＝", "＋", "－", "＠")

        )

        or text.startswith(

            ("\t", "\r", "\n")

        )

    ):

        return "'" + text

    return text


# ==================================================
# EXPORT FINANCE CSV
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.FARMER)
@require_GET
def finance_export_csv(request):

    (

        filter_form,

        _,

        records,

        _

    ) = get_finance_querysets(request)

    if not filter_form.is_valid():

        return HttpResponse(

            "Invalid finance filters.",

            status=400

        )

    if records.count() > 10000:

        return HttpResponse(

            "Select a smaller date range before exporting.",

            status=400

        )

    response = HttpResponse(

        content_type="text/csv; charset=utf-8"

    )

    response["Content-Disposition"] = (

        'attachment; filename="agrisetu-farm-finance.csv"'

    )

    response.write("\ufeff")

    writer = csv.writer(

        response,

        quoting=csv.QUOTE_ALL

    )

    writer.writerow([

        "Date",

        "Title",

        "Transaction Type",

        "Category",

        "Amount (INR)",

        "Crop Season",

        "Notes"

    ])

    for record in records.iterator(chunk_size=1000):

        crop_name = ""

        if (

            record.crop_season

            and record.crop_season.farmer_id == request.user.pk

        ):

            crop_name = record.crop_season.crop_name

        writer.writerow([

            record.transaction_date.isoformat(),

            safe_csv_text(record.title),

            record.get_transaction_type_display(),

            record.get_category_display(),

            format(record.amount, ".2f"),

            safe_csv_text(crop_name),

            safe_csv_text(record.notes)

        ])

    return response
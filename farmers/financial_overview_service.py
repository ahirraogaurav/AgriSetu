from datetime import date

from decimal import Decimal

from django.db.models import Sum, Count, Q

from django.db.models.functions import TruncMonth

from django.utils import timezone

from .models import FarmFinanceRecord


ZERO = Decimal("0.00")


def calculate_totals(records):

    totals = records.aggregate(

        income=Sum(

            "amount",

            filter=Q(transaction_type="income")

        ),

        expenses=Sum(

            "amount",

            filter=Q(transaction_type="expense")

        ),

        transactions=Count("pk")

    )

    income = totals["income"] or ZERO

    expenses = totals["expenses"] or ZERO

    return {

        "income": income,

        "expenses": expenses,

        "net_income": income - expenses,

        "transactions": totals["transactions"],

    }


def shift_month(month, offset):

    index = month.year * 12 + month.month - 1 + offset

    year, month_index = divmod(index, 12)

    return date(year, month_index + 1, 1)


def chart_percentage(amount, maximum):

    if not maximum or not amount:

        return 0

    return max(

        1,

        min(100, int(amount / maximum * 100))

    )


def get_financial_overview(farmer):

    today = timezone.localdate()

    month_start = today.replace(day=1)

    first_chart_month = shift_month(month_start, -5)

    records = FarmFinanceRecord.objects.filter(

        farmer=farmer,

        transaction_date__lte=today

    )

    monthly_records = records.filter(

        transaction_date__gte=month_start

    )

    # Total financial summary

    totals = calculate_totals(records)

    current_month = calculate_totals(monthly_records)

    # Six-month income and expense chart

    monthly_rows = (

        records.filter(

            transaction_date__gte=first_chart_month

        )

        .annotate(month=TruncMonth("transaction_date"))

        .values("month")

        .annotate(

            income=Sum(

                "amount",

                filter=Q(transaction_type="income")

            ),

            expenses=Sum(

                "amount",

                filter=Q(transaction_type="expense")

            )

        )

        .order_by("month")

    )

    monthly_lookup = {

        row["month"].strftime("%Y-%m"): row

        for row in monthly_rows

    }

    monthly_chart = []

    for offset in range(-5, 1):

        month = shift_month(month_start, offset)

        row = monthly_lookup.get(

            month.strftime("%Y-%m"),

            {}

        )

        monthly_chart.append({

            "month": month.strftime("%b %Y"),

            "income": row.get("income") or ZERO,

            "expenses": row.get("expenses") or ZERO,

        })

    maximum = max(

        [ZERO]

        + [

            max(row["income"], row["expenses"])

            for row in monthly_chart

        ]

    )

    for row in monthly_chart:

        row["income_percent"] = chart_percentage(

            row["income"],

            maximum

        )

        row["expense_percent"] = chart_percentage(

            row["expenses"],

            maximum

        )

    # Current month expense breakdown

    category_labels = dict(

        FarmFinanceRecord.Category.choices

    )

    expense_rows = (

        monthly_records.filter(

            transaction_type="expense"

        )

        .values("category")

        .annotate(amount=Sum("amount"))

        .order_by("-amount")

    )

    expense_breakdown = []

    for row in expense_rows:

        expense_breakdown.append({

            "category": category_labels.get(

                row["category"],

                row["category"]

            ),

            "amount": row["amount"],

            "percentage": chart_percentage(

                row["amount"],

                current_month["expenses"]

            ),

        })

    # Financial performance by crop season

    crop_rows = (

        records.filter(

            crop_season__isnull=False,

            crop_season__farmer=farmer

        )

        .values(

            "crop_season_id",

            "crop_season__crop_name",

            "crop_season__variety",

            "crop_season__field_name",

        )

        .annotate(

            income=Sum(

                "amount",

                filter=Q(transaction_type="income")

            ),

            expenses=Sum(

                "amount",

                filter=Q(transaction_type="expense")

            )

        )

        .order_by("-crop_season__sowing_date")[:5]

    )

    crop_performance = []

    for row in crop_rows:

        income = row["income"] or ZERO

        expenses = row["expenses"] or ZERO

        crop_performance.append({

            "season_id": row["crop_season_id"],

            "crop_name": row["crop_season__crop_name"],

            "variety": row["crop_season__variety"],

            "field_name": row["crop_season__field_name"],

            "income": income,

            "expenses": expenses,

            "net_income": income - expenses,

        })

    # Recent financial records

    recent_transactions = records.order_by(

        "-transaction_date",

        "-pk"

    )[:5]

    return {

        "totals": totals,

        "current_month": current_month,

        "month_label": today.strftime("%B %Y"),

        "monthly_chart": monthly_chart,

        "expense_breakdown": expense_breakdown,

        "crop_performance": crop_performance,

        "recent_transactions": recent_transactions,

    }
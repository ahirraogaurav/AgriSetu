from urllib.parse import urlencode

from django.shortcuts import render

from django.contrib.auth.decorators import login_required

from django.views.decorators.http import require_GET

from django.views.decorators.cache import never_cache

from accounts.decorators import role_required

from accounts.models import CustomUser

from .sales_forms import (

    SellerSalesFilterForm,

    get_default_sales_parameters

)

from .sales_service import get_seller_sales_report


@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def sales_reports(request):

    parameters = (

        request.GET

        if request.GET

        else get_default_sales_parameters()

    )

    filter_form = SellerSalesFilterForm(parameters)

    report = None

    filter_query = ""

    if filter_form.is_valid():

        date_from = filter_form.cleaned_data["date_from"]

        date_to = filter_form.cleaned_data["date_to"]

        report = get_seller_sales_report(

            request.user,

            date_from,

            date_to

        )

        filter_query = urlencode({

            "date_from": date_from.isoformat(),

            "date_to": date_to.isoformat()

        })

    return render(

        request,

        "sellers/sales_reports.html",

        {

            "filter_form": filter_form,

            "filter_query": filter_query,

            "report": report,

            "sales_reports_active": True,

            "active_page": "sales_reports"

        }

    )
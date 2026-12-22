from django.shortcuts import render
from .demand_report_service import enrich_demand_report
from django.contrib.auth.decorators import login_required

from django.views.decorators.cache import never_cache

from django.views.decorators.http import require_GET

from accounts.models import CustomUser

from accounts.decorators import role_required

from .demand_forms import SellerDemandForecastForm

from .demand_forecast_service import get_product_demand_forecast


@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def demand_forecasting(request):

    form = SellerDemandForecastForm(

        request.GET or None,

        seller=request.user

    )

    report = None

    if form.is_valid():

        product = form.cleaned_data["product"]

        report = get_product_demand_forecast(

            request.user,

            product.pk

        )
        report = enrich_demand_report(

            request.user,

            report

        )

    return render(

        request,

        "sellers/demand_forecasting.html",

        {

            "form": form,

            "report": report,

            "has_products": form.fields["product"].queryset.exists(),

            "demand_forecasting_active": True,

            "active_page": "demand_forecasting"

        }

    )
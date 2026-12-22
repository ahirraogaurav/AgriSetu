from urllib.parse import urlencode

from django.core.paginator import Paginator

from django.shortcuts import render

from django.contrib.auth.decorators import login_required

from django.views.decorators.cache import never_cache

from django.views.decorators.http import require_GET

from accounts.models import CustomUser

from accounts.decorators import role_required

from .recommendation_forms import SellerRecommendationFilterForm

from .recommendation_service import (

    get_product_recommendations,

    MAX_RECOMMENDATIONS

)


@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def product_recommendations(request):

    filter_form = SellerRecommendationFilterForm(

        request.GET

    )

    filter_query = ""

    if filter_form.is_valid():

        filters = filter_form.cleaned_data

        report = get_product_recommendations(

            request.user,

            filters=filters

        )

        filter_query = urlencode({

            key: value

            for key, value in filters.items()

            if value not in ("", None)

        })

    else:

        report = get_product_recommendations(

            request.user

        )

        report["recommendations"] = []

        report["filtered_count"] = 0

    paginator = Paginator(

        report["recommendations"],

        MAX_RECOMMENDATIONS

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    report["recommendations"] = page_obj.object_list

    report["displayed_count"] = len(page_obj.object_list)

    return render(

        request,

        "sellers/product_recommendations.html",

        {

            "report": report,

            "filter_form": filter_form,

            "filter_query": filter_query,

            "page_obj": page_obj,

            "product_recommendations_active": True,

            "active_page": "product_recommendations"

        }

    )
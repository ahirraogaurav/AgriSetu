from django.shortcuts import render, redirect

from django.contrib import messages

from django.http import HttpResponseBadRequest

from django.contrib.auth.decorators import login_required

from django.views.decorators.cache import never_cache

from django.views.decorators.http import require_http_methods

from accounts.models import CustomUser

from accounts.decorators import role_required

from .models import SellerProfile

from .settings_forms import (

    SellerPreferenceForm,

    SellerBusinessPreferenceForm

)


@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_http_methods(["GET", "POST"])
def seller_settings(request):

    preference_form = SellerPreferenceForm(

        initial={

            "unread_auto_refresh":
                request.user.unread_auto_refresh

        }

    )

    business_form = SellerBusinessPreferenceForm(

        initial={

            "seller_default_low_stock_threshold":
                request.user.seller_default_low_stock_threshold

        }

    )

    if request.method == "POST":

        preference_type = request.POST.get(

            "preference_type",

            "notifications"

        )

        if preference_type == "notifications":

            preference_form = SellerPreferenceForm(
                request.POST
            )

            if preference_form.is_valid():

                request.user.unread_auto_refresh = (

                    preference_form.cleaned_data[
                        "unread_auto_refresh"
                    ]

                )

                request.user.save(

                    update_fields=[
                        "unread_auto_refresh"
                    ]

                )

                messages.success(

                    request,

                    "Notification preferences saved successfully."

                )

                return redirect("sellers:settings")

        elif preference_type == "business":

            business_form = SellerBusinessPreferenceForm(
                request.POST
            )

            if business_form.is_valid():

                request.user.seller_default_low_stock_threshold = (

                    business_form.cleaned_data[
                        "seller_default_low_stock_threshold"
                    ]

                )

                request.user.save(

                    update_fields=[
                        "seller_default_low_stock_threshold"
                    ]

                )

                messages.success(

                    request,

                    "Business preferences saved successfully."

                )

                return redirect("sellers:settings")

        else:

            return HttpResponseBadRequest(
                "Invalid preference type."
            )

    business_profile = SellerProfile.objects.filter(

        user=request.user

    ).first()

    return render(

        request,

        "sellers/settings.html",

        {

            "business_profile": business_profile,

            "preference_form": preference_form,

            "business_form": business_form,

            "settings_active": True,

            "active_page": "settings"

        }

    )
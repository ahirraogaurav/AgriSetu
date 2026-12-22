from django.shortcuts import render
from .financial_overview_service import get_financial_overview
from accounts.decorators import role_required
from .farm_overview_service import get_farm_overview
from accounts.models import CustomUser

from django.shortcuts import redirect

from django.contrib import messages

from django.db import transaction

from .models import FarmerProfile
from marketplace.services.review_service import (

    get_farmer_received_reviews

)
from .forms import UserProfileForm, FarmerProfileForm

from django.http import JsonResponse

from django.views.decorators.http import require_GET

from django.db import transaction

from django.contrib import messages

from django.shortcuts import render, redirect

from .models import FarmerProfile

from .forms import (
    UserProfileForm,
    FarmerProfileForm
)

from .location_service import (
    get_districts,
    get_villages
)
from django.urls import reverse

from intelligence.models import CropPrediction

from marketplace.models import (
    CropListing,
    CropRequest,
    CropOrder
)
@role_required(CustomUser.Role.FARMER)
def dashboard(request):

    user = request.user

    farm_profile = FarmerProfile.objects.filter(
        user=user
    ).first()

    statistics = [
        {
            "title": "Crop Recommendations",
            "icon": "bi-bar-chart-line",
            "value": CropPrediction.objects.filter(
                user=user
            ).count(),
        },
        {
            "title": "Active Crop Listings",
            "icon": "bi-box-seam",
            "value": CropListing.objects.filter(
                farmer=user,
                status=CropListing.Status.ACTIVE,
                is_admin_suspended=False,
                quantity_kg__gt=0
            ).count(),
        },
        {
            "title": "Pending Buyer Requests",
            "icon": "bi-people",
            "value": CropRequest.objects.filter(
                listing__farmer=user,
                status=CropRequest.Status.PENDING
            ).count(),
        },
        {
            "title": "Orders to Fulfil",
            "icon": "bi-bag-check",
            "value": CropOrder.objects.filter(
                purchase_request__listing__farmer=user,
                status__in=[
                    CropOrder.Status.CONFIRMED,
                    CropOrder.Status.READY
                ]
            ).count(),
        },
    ]

    ai_tools = [

        {
            'title': 'Crop Recommendation',
            'icon': 'bi-flower1',
            'description': 'Find crops suitable for your soil and climate.'
        },

        {
            'title': 'Disease Detection',
            'icon': 'bi-camera',
            'description': 'Identify possible diseases from crop leaf images.',
            "url": reverse("intelligence:disease_detection")
            
        },

        {

            'title': 'Fertilizer Advice',

            'icon': 'bi-droplet-half',

            'description': 'Explore fertilizer categories based on soil and crop conditions.',

            'url': reverse('intelligence:fertilizer_recommendation')

        },

        {

            'title': 'Yield Prediction',

            'icon': 'bi-graph-up-arrow',

            'description': 'Explore crop yield estimates using historical agricultural data.',

            'url': reverse('intelligence:yield_prediction')

        },

        {
            "title": "Crop Price Forecasting",
            "icon": "bi-graph-up-arrow",
            "description": (
            "Explore historical mandi prices and "
            "estimate possible crop price ranges."
            ),
            "url": reverse("intelligence:price_forecasting")
        },

        {
            "title": "Crop Export Forecasting",

            "icon": "bi-globe2",

            "description": (

                "Explore India's historical crop exports "

                "and experimental annual forecasts."

            ),

            "url": reverse("intelligence:export_forecasting")
        },

        {

            "title": "Crop Quality Classification",

            "icon": "bi-basket",

            "description": (
                "Assess the visual freshness of fruits "
                "and vegetables using image classification."
            ),

            "url": reverse("intelligence:crop_quality")

        },

        {

            "title": "Nutrient Deficiency Detection",

            "icon": "bi-flower1",

            "description": (
                "Explore experimental maize nutrient "
                "deficiency classification."
            ),

            "url": reverse("intelligence:nutrient_upload")

        },

        {

            "title": "Smart Irrigation Planning",

            "icon": "bi-droplet-half",

            "description": (
                "Simulate crop water requirements and "
                "irrigation schedules using historical weather."
            ),

            "url": reverse("intelligence:smart_irrigation")

        },

        {

            "title": "Soil Classification",

            "icon": "bi-layers",

            "description": (
                "Identify soil texture using measured sand, "
                "silt and clay percentages."
            ),

            "url": reverse("intelligence:soil_classification")

        },

        {

            "title": "Weed Detection",

            "icon": "bi-flower1",

            "description": (

                "Explore experimental weed detections "

                "from uploaded crop field images."

            ),

            "url": reverse("intelligence:weed_detection")

        },
        


    ]
    predictions = CropPrediction.objects.filter(

        user=request.user

    ).order_by("-created_at")


    

    recent_predictions = predictions[:5]


    

    for tool in ai_tools:

        if "crop recommendation" in tool["title"].lower():

         tool["url"] = reverse(
            "intelligence:crop_recommendation"
        )

    farm_tools = [
        {
            "title": "My Crop Listings",
            "icon": "bi-box-seam",
            "description": "Manage your available crops.",
            "url": reverse("marketplace:my_crop_listings")
        },
        {
            "title": "Buyer Requests",
            "icon": "bi-people",
            "description": "Review incoming purchase requests.",
            "url": reverse("marketplace:buyer_requests")
        },
        {
            "title": "My Orders",
            "icon": "bi-bag-check",
            "description": "Manage your agricultural orders.",
            "url": reverse("marketplace:my_orders")
        },
        {
            "title": "Farm Profile",
            "icon": "bi-person",
            "description": "Manage your farm and location details.",
            "url": reverse("farmers:profile")
        },
                {
            "title": "Farm Diary",
            "icon": "bi-journal-bookmark",
            "description": "Record your daily farming activities.",
            "url": reverse("farmers:diary_home")
        },
        {
            "title": "Crop Seasons",
            "icon": "bi-flower2",
            "description": "Manage crops from sowing to harvesting.",
            "url": reverse("farmers:season_home")
        },
                {
            "title": "Farm Finance",
            "icon": "bi-wallet2",
            "description": "Track your farm income and expenses.",
            "url": reverse("farmers:finance_home")
        },
        {
            "title": "Farm Calendar",
            "icon": "bi-calendar3",
            "description": (
                "Schedule farming activities and view reminders."
            ),
            "url": reverse("farmers:calendar_home")
        },
    ]

    context = {
        "statistics": statistics,
        "ai_tools": ai_tools,
        "farm_tools": farm_tools,
        "recent_predictions": recent_predictions,
        "farm_profile": farm_profile,
        "dashboard_active": True,
        "active_page": "dashboard",
        "farm_overview": get_farm_overview(request.user),
        "financial_overview": get_financial_overview(request.user),
        "received_reviews": get_farmer_received_reviews(request.user.pk),
    }

    return render(

        request,

        'farmers/dashboard.html',

        context

    )
@role_required(CustomUser.Role.FARMER)
def profile(request):

    farmer_profile = FarmerProfile.objects.filter(

        user=request.user

    ).first()

    return render(

        request,

        'farmers/profile.html',

        {
            'profile': farmer_profile,
        }

    )


@role_required(CustomUser.Role.FARMER)
def edit_profile(request):

    profile = FarmerProfile.objects.filter(
        user=request.user
    ).first()

    if profile is None:

        profile = FarmerProfile(
            user=request.user
        )

    if request.method == "POST":

        user_form = UserProfileForm(

            request.POST,

            request.FILES,

            instance=request.user
        )

        profile_form = FarmerProfileForm(

            request.POST,

            instance=profile
        )

        user_valid = user_form.is_valid()

        profile_valid = profile_form.is_valid()

        if user_valid and profile_valid:

            with transaction.atomic():

                user_form.save()

                profile_form.save()

            messages.success(
                request,
                "Profile updated successfully."
            )

            return redirect(
                "farmers:profile"
            )

    else:

        user_form = UserProfileForm(
            instance=request.user
        )

        profile_form = FarmerProfileForm(
            instance=profile
        )

    return render(

        request,

        "farmers/edit_profile.html",

        {
            "user_form": user_form,
            "profile_form": profile_form,
        }
    )
    
@role_required(CustomUser.Role.FARMER)
@require_GET
def location_options(request):

    state = request.GET.get(
        "state", ""
    ).strip()

    district = request.GET.get(
        "district", ""
    ).strip()

    if not state or state == "__other__":

        return JsonResponse({
            "options": []
        })

    if district == "__other__":

        options = []

    elif district:

        options = get_villages(
            state,
            district
        )

    else:

        options = get_districts(state)

    return JsonResponse({
        "options": options
    })
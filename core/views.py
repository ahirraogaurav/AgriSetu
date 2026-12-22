from django.shortcuts import render
from django.views.decorators.http import require_safe
from django.db.models import F

from accounts.models import CustomUser
from marketplace.models import CropListing, ProductListing

def home(request):

    ai_tools = [

        {
            'icon': 'bi-flower1',
            'title': 'Crop Recommendation',
            'description': 'Find suitable crops using soil nutrients and climate conditions.'
        },

        {
            'icon': 'bi-camera',
            'title': 'Disease Detection',
            'description': 'Analyze crop leaf images for possible plant diseases.'
        },

        {
            'icon': 'bi-droplet-half',
            'title': 'Fertilizer Recommendation',
            'description': 'Explore fertilizer suggestions based on crop and soil requirements.'
        },

        {
            'icon': 'bi-graph-up-arrow',
            'title': 'Yield Prediction',
            'description': 'Estimate agricultural crop production.'
        },

        {
            'icon': 'bi-currency-rupee',
            'title': 'Crop Price Forecasting',
            'description': 'Explore historical market prices and experimental forecasts.'
        },

        {
            'icon': 'bi-patch-check',
            'title': 'Crop Quality Analysis',
            'description': 'Assess visible produce freshness using image analysis.'
        },

        {
            "icon": "bi-globe",
            "title": "Crop Export Forecasting",
            "description": (
                "Explore historical agricultural exports "
                "and experimental export forecasts."
            )
        },
        {
            'icon': 'bi-droplet',
            'title': 'Irrigation Planning',
            'description': 'Estimate crop water requirements using weather and soil information.'
        },

        {
            'icon': 'bi-layers',
            'title': 'Soil Classification',
            'description': 'Identify soil texture using measured sand, silt and clay percentages.'
        },

        {
            'icon': 'bi-leaf',
            'title': 'Nutrient Deficiency',
            'description': 'Explore experimental detection of visible crop nutrient deficiencies.'
        },

        {
            'icon': 'bi-bounding-box',
            'title': 'Weed Detection',
            'description': 'Explore experimental weed identification in agricultural images.'
        },

        {
            'icon': 'bi-robot',
            'title': 'AI Assistant',
            'description': 'Get role-specific assistance for farming, purchasing and selling.'
        },

    ]
    platform_stats = {

        "ai_tools": len(ai_tools),

        "farmers": CustomUser.objects.filter(
            role=CustomUser.Role.FARMER,
            is_active=True,
            email_verified_at__isnull=False,
            verified_email=F("email")
        ).count(),

        "crop_listings": CropListing.objects.filter(
            status=CropListing.Status.ACTIVE,
            is_admin_suspended=False,
            quantity_kg__gt=0,
            farmer__is_active=True
        ).count(),

        "products": ProductListing.objects.filter(
            status=ProductListing.Status.ACTIVE,
            is_admin_suspended=False,
            stock_quantity__gt=0,
            seller__is_active=True
        ).count(),

    }

    return render(
        request,
        "core/home.html",
        {
            "ai_tools": ai_tools,
            "platform_stats": platform_stats,
        }
    )

@require_safe
def privacy_policy(request):

    return render(

        request,

        "core/privacy_policy.html"

    )


@require_safe
def terms_and_conditions(request):

    return render(

        request,

        "core/terms_and_conditions.html"

    )


@require_safe
def ai_disclaimer(request):

    return render(

        request,

        "core/ai_disclaimer.html"

    )


from django.http import JsonResponse

from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache

from accounts.decorators import role_required
from accounts.models import CustomUser

from .models import FarmerProfile

from .weather_service import get_current_weather

from .weather_advice import build_weather_advice
@never_cache
@role_required(CustomUser.Role.FARMER)
@require_GET
def weather_current(request):

    profile = FarmerProfile.objects.filter(
        user=request.user
    ).first()

    if profile is None:

        return JsonResponse({
            "status": "missing_location"
        })

    result = get_current_weather(
        profile.state,
        profile.district
    )

    if result.get("status") == "success":

        result = {
            **result,

            "planning_notes": build_weather_advice(
                result.get("forecast", [])
            )
        }

    return JsonResponse(result)
from django.shortcuts import render, redirect
from .verification_views import request_verification_email
from django.contrib.auth import login
from django.db import IntegrityError

from django.db.models.functions import Lower, Trim
from django.contrib.auth.decorators import login_required

from django.contrib import messages

from django.core.exceptions import PermissionDenied

from .forms import RegisterForm, PUBLIC_ROLES

from .models import CustomUser

from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.exceptions import PermissionDenied

from django.shortcuts import render, redirect

from django.views.decorators.http import (
    require_GET,
    require_http_methods
)

from .forms import (

    PersonalProfileForm,

    PHONE_FIELD

)
from django.http import JsonResponse
from django.core.exceptions import PermissionDenied
from django.db import transaction

from django.contrib.auth.decorators import login_required
from django.views.decorators.http import (
    require_GET,
    require_http_methods
)

from buyers.models import BuyerProfile
from buyers.forms import BuyerProfileForm

from sellers.models import SellerProfile

from farmers.location_service import (
    get_states,
    get_districts,
    get_villages
)

from .models import CustomUser
def register(request):

    if request.user.is_authenticated:

        return redirect("accounts:dashboard")

    selected_role = request.GET.get(

        "role",

        CustomUser.Role.FARMER

    )

    allowed_roles = [
        role for role, label in PUBLIC_ROLES
    ]

    if selected_role not in allowed_roles:

        selected_role = CustomUser.Role.FARMER

    if request.method == "POST":

        form = RegisterForm(request.POST)

        if form.is_valid():

            try:

                with transaction.atomic():

                    user = form.save()

            except IntegrityError:

                email = form.cleaned_data["email"].strip().lower()

                duplicate = CustomUser.objects.annotate(

                    normalized_email=Lower(Trim("email"))

                ).filter(

                    normalized_email=email

                ).exists()

                if duplicate:

                    form.add_error(

                        "email",

                        "This email address cannot be registered. "
                        "Please log in or use account recovery."

                    )

                else:

                    raise

            else:

                login(request, user)

                messages.success(

                    request,

                    "Your AgriSetu account has been created successfully."

                )

                request_verification_email(request)

                return redirect(
                    "accounts:verify_email"
                )

    else:

        form = RegisterForm(

            initial={"role": selected_role}

        )

    return render(

        request,

        "accounts/register.html",

        {"form": form}

    )

@login_required
def dashboard(request):

    user = request.user

    if user.role == CustomUser.Role.FARMER:

        return redirect('farmers:dashboard')

    if user.role == CustomUser.Role.SELLER:

        return redirect('sellers:dashboard')

    if user.role == CustomUser.Role.BUYER:

        return redirect('buyers:dashboard')

    if (
        user.role == CustomUser.Role.ADMIN
        and user.is_staff
    ):

        return redirect('administration:dashboard')

    raise PermissionDenied
def personal_profile_layout(user):

    if user.role == CustomUser.Role.BUYER:

        return "layouts/buyer_base.html"

    if user.role == CustomUser.Role.SELLER:

        return "layouts/seller_base.html"

    raise PermissionDenied
@login_required
@require_GET
def personal_profile(request):

    layout_template = personal_profile_layout(
        request.user
    )

    is_buyer = (
        request.user.role == CustomUser.Role.BUYER
    )

    is_seller = (
        request.user.role == CustomUser.Role.SELLER
    )

    buyer_profile = None

    seller_profile = None

    if is_buyer:

        buyer_profile = BuyerProfile.objects.filter(
            user=request.user
        ).first()

    if is_seller:

        seller_profile = SellerProfile.objects.filter(
            user=request.user
        ).first()

    return render(

        request,

        "accounts/personal_profile.html",

        {

            "layout_template": layout_template,

            "account_phone": request.user.phone,

            "is_buyer": is_buyer,

            "is_seller": is_seller,

            "buyer_profile": buyer_profile,

            "seller_profile": seller_profile,

            "personal_profile_active": True,

            "active_page": "personal_profile"

        }

    )


@login_required
@require_http_methods(["GET", "POST"])
def edit_personal_profile(request):

    layout_template = personal_profile_layout(
        request.user
    )

    is_buyer = (
        request.user.role == CustomUser.Role.BUYER
    )

    buyer_form = None

    if is_buyer:

        buyer_profile = BuyerProfile.objects.filter(
            user=request.user
        ).first()

        if buyer_profile is None:

            buyer_profile = BuyerProfile(
                user=request.user
            )

    if request.method == "POST":

        form = PersonalProfileForm(

            request.POST,

            request.FILES,

            instance=request.user

        )

        if is_buyer:

            buyer_form = BuyerProfileForm(

                request.POST,

                instance=buyer_profile

            )

        personal_valid = form.is_valid()

        buyer_valid = (

            buyer_form.is_valid()

            if buyer_form is not None

            else True

        )

        if personal_valid and buyer_valid:

            with transaction.atomic():

                account = form.save(commit=False)

                account.save(

                    update_fields=[
                        *form.Meta.fields,
                        "updated_at"
                    ]

                )

                if buyer_form is not None:

                    profile = buyer_form.save(
                        commit=False
                    )

                    profile.user = request.user

                    profile.save()

            messages.success(

                request,

                "Profile updated successfully."

            )

            return redirect(
                "accounts:personal_profile"
            )

    else:

        form = PersonalProfileForm(
            instance=request.user
        )

        if is_buyer:

            buyer_form = BuyerProfileForm(
                instance=buyer_profile
            )

    return render(

        request,

        "accounts/edit_personal_profile.html",

        {

            "form": form,

            "buyer_form": buyer_form,

            "is_buyer": is_buyer,

            "layout_template": layout_template,

            "personal_profile_active": True,

            "active_page": "personal_profile"

        }

    )
@login_required
@require_GET
def profile_location_options(request):

    if request.user.role not in (

        CustomUser.Role.FARMER,

        CustomUser.Role.BUYER,

        CustomUser.Role.SELLER

    ):

        raise PermissionDenied

    state = request.GET.get("state", "").strip()

    district = request.GET.get("district", "").strip()

    states = list(get_states())

    if not state:

        if district:

            return JsonResponse(
                {"error": "Select a state first."},
                status=400
            )

        return JsonResponse({"options": states})

    if state not in states:

        return JsonResponse(
            {"error": "Invalid state."},
            status=400
        )

    districts = list(get_districts(state))

    if not district:

        return JsonResponse({
            "options": districts
        })

    if district not in districts:

        return JsonResponse(
            {"error": "Invalid district."},
            status=400
        )

    return JsonResponse({

        "options": list(
            get_villages(state, district)
        )

    })
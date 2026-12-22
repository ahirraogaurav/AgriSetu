from django.shortcuts import render
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST
from datetime import timedelta
from .models import AdminAuditLog, ListingModerationLog
from django.db.models import Value
from django.db.models.functions import Concat
from community.models import CommunityReport
from django.conf import settings
from django.db.models import Case, When, BooleanField, Value
from django.db.models.functions import Trim
from django.db.models import Count, Q, Sum
from django.db.models import Q, Case, When, BooleanField, Value
from django.db.models.functions import Concat, Trim
from django.db.models.functions import TruncDate

from assistant.models import (
    AIConversation,
    AIMessage,
    AIUsageBucket
)

from assistant.services.rate_limit_service import (
    get_usage_windows
)

from intelligence.models import (
    CropPrediction,
    DiseaseScan,
    FertilizerPrediction,
    YieldPrediction,
    PriceForecast,
    ExportForecast,
    CropQualityScan,
    NutrientScan,
    IrrigationPlan,
    SoilClassification,
    WeedScan
)
from .models import ListingModerationLog

from .services.listing_moderation_service import moderate_listing
from django.views.decorators.http import require_GET
from urllib.parse import urlencode
from urllib.parse import urlencode

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import render
from django.views.decorators.http import require_GET

from marketplace.models import CropListing, ProductListing

from .decorators import admin_required
from django.contrib import messages

from django.core.paginator import Paginator

from django.db import transaction

from django.db.models import Q

from django.shortcuts import get_object_or_404, redirect

from django.views.decorators.http import require_POST

from .models import AdminAuditLog

from .forms import UserFilterForm, AccountStatusForm
from accounts.models import CustomUser

from marketplace.models import (

    CropListing,

    ProductListing,

    CropOrder,

    ProductOrder,
    ProductOrderItem,

)

from community.models import (

    CommunityProfile,

    CommunityGroup,

    CommunityPost,

    CommunityReport,

)

from assistant.models import (

    AIConversation,

    AIUsageBucket,

)

from assistant.services.rate_limit_service import (

    get_usage_windows,

)

from .decorators import admin_required


@admin_required
@require_GET
def dashboard(request):

    users = CustomUser.objects.filter(

        is_superuser=False,

        role__in=[

            CustomUser.Role.FARMER,

            CustomUser.Role.BUYER,

            CustomUser.Role.SELLER,

        ]

    )
    user_counts = users.aggregate(

        total=Count("pk"),

        farmers=Count(
            "pk",
            filter=Q(role=CustomUser.Role.FARMER)
        ),

        buyers=Count(
            "pk",
            filter=Q(role=CustomUser.Role.BUYER)
        ),

        sellers=Count(
            "pk",
            filter=Q(role=CustomUser.Role.SELLER)
        ),

        active=Count(
            "pk",
            filter=Q(is_active=True)
        ),

        inactive=Count(
            "pk",
            filter=Q(is_active=False)
        )

    )

    farmer_count = user_counts["farmers"]

    buyer_count = user_counts["buyers"]

    seller_count = user_counts["sellers"]

    _, day_start = get_usage_windows()

    daily_ai_requests = AIUsageBucket.objects.filter(

        scope=AIUsageBucket.Scope.GLOBAL_DAY,

        subject="all",

        window_start=day_start

    ).values_list(

        "request_count",

        flat=True

    ).first() or 0


    user_statistics = [

        {

            "label": "Total Users",

            "value": user_counts["total"],

            "icon": "bi-people"

        },

        {

            "label": "Farmers",

            "value": farmer_count,

            "icon": "bi-flower1"

        },

        {

            "label": "Buyers",

            "value": buyer_count,

            "icon": "bi-bag"

        },

        {

            "label": "Sellers",

            "value": seller_count,

            "icon": "bi-shop"

        },

    ]


    marketplace_statistics = [

        {

            "label": "Crop Listings",

            "value": CropListing.objects.count()

        },

        {

            "label": "Product Listings",

            "value": ProductListing.objects.count()

        },

        {

            "label": "Crop Orders",

            "value": CropOrder.objects.count()

        },

        {

            "label": "Product Orders",

            "value": ProductOrder.objects.count()

        },

    ]


    community_statistics = [

        {

            "label": "Community Profiles",

            "value": CommunityProfile.objects.count()

        },

        {

            "label": "Active Groups",

            "value": CommunityGroup.objects.filter(

                is_archived=False

            ).count()

        },

        {

            "label": "Public Posts",

            "value": CommunityPost.objects.filter(

                group__isnull=True,

                status=CommunityPost.Status.PUBLISHED,

                author__is_visible=True,

                author__user__is_active=True

            ).count()

        },

        {

            "label": "Community Reports",

            "value": CommunityReport.objects.count()

        },

    ]


    ai_statistics = [

        {

            "label": "AI Conversations",

            "value": AIConversation.objects.count()

        },

        {

            "label": "Today's AI Requests",

            "value": daily_ai_requests

        },

    ]


    return render(

        request,

        "administration/dashboard.html",

        {

            "admin_dashboard_active": True,

            "user_statistics": user_statistics,

            "marketplace_statistics": marketplace_statistics,

            "community_statistics": community_statistics,

            "ai_statistics": ai_statistics,

            "active_users": user_counts["active"],

            "inactive_users": user_counts["inactive"],

        }

    )
# ==========================================
# PLATFORM USER QUERYSET
# ==========================================

def get_platform_users():

    return CustomUser.objects.filter(

        is_superuser=False,

        role__in=[

            CustomUser.Role.FARMER,

            CustomUser.Role.BUYER,

            CustomUser.Role.SELLER,

        ]

    )


# ==========================================
# USER MANAGEMENT
# ==========================================

@admin_required
@require_GET
def user_management(request):

    users = get_platform_users()

    query = request.GET.get("q", "").strip()[:100]

    role = request.GET.get("role", "")

    status = request.GET.get("status", "")

    verification = request.GET.get("verification", "")

    # Validate filters

    if role not in [

        CustomUser.Role.FARMER,

        CustomUser.Role.BUYER,

        CustomUser.Role.SELLER,

    ]:

        role = ""

    if status not in ["active", "inactive"]:

        status = ""

    if verification not in ["verified", "unverified"]:

        verification = ""

    # Search users

    if query:

        users = users.alias(

            full_name=Concat(

                "first_name",

                Value(" "),

                "last_name"

            )

        ).filter(

            Q(username__icontains=query)

            | Q(first_name__icontains=query)

            | Q(last_name__icontains=query)

            | Q(full_name__icontains=query)

            | Q(email__icontains=query)

        )

    # Role filter

    if role:

        users = users.filter(role=role)

    # Account status filter

    if status == "active":

        users = users.filter(is_active=True)

    elif status == "inactive":

        users = users.filter(is_active=False)

    # Email verification filter

    if verification:

        users = users.alias(

            verification_match=Case(

                When(

                    Q(email_verified_at__isnull=False)

                    & ~Q(verified_email="")

                    & Q(verified_email=Trim("email")),

                    then=Value(True)

                ),

                default=Value(False),

                output_field=BooleanField()

            )

        )

        if verification == "verified":

            users = users.filter(

                verification_match=True

            )

        elif verification == "unverified":

            users = users.filter(

                verification_match=False

            )

    # Pagination

    paginator = Paginator(

        users.order_by("-date_joined", "-pk"),

        20

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    # Preserve filters during pagination

    filter_values = {

        "q": query,

        "role": role,

        "status": status,

        "verification": verification

    }

    return render(

        request,

        "administration/users.html",

        {

            "admin_users_active": True,

            "page_obj": page_obj,

            "total_users": paginator.count,

            "filter_form": UserFilterForm(

                initial=filter_values

            ),

            "filter_query": urlencode(filter_values),

        }

    )


# ==========================================
# USER DETAILS
# ==========================================

@admin_required
@require_GET
def user_detail(request, pk):

    selected_user = get_object_or_404(

        get_platform_users(),

        pk=pk

    )

    can_manage = (

        not selected_user.is_staff

        and not selected_user.is_superuser

        and selected_user.pk != request.user.pk

    )

    audit_logs = AdminAuditLog.objects.filter(

        target_user=selected_user

    ).order_by(

        "-created_at",

        "-pk"

    )[:10]

    return render(

        request,

        "administration/user_detail.html",

        {

            "admin_users_active": True,

            "selected_user": selected_user,

            "can_manage": can_manage,

            "audit_logs": audit_logs,

        }

    )


# ==========================================
# CHANGE USER ACCOUNT STATUS
# ==========================================

@admin_required
@require_POST
def change_user_status(request, pk):

    form = AccountStatusForm(request.POST)

    manageable_users = get_platform_users().filter(

        is_staff=False

    ).exclude(

        pk=request.user.pk

    )

    with transaction.atomic():

        selected_user = get_object_or_404(

            manageable_users.select_for_update(),

            pk=pk

        )

        if not form.is_valid():

            messages.error(

                request,

                "Please select a valid action and provide a reason."

            )

            return redirect(

                "administration:user_detail",

                pk=pk

            )

        action = form.cleaned_data["action"]

        reason = form.cleaned_data["reason"]

        new_status = action == "activate"

        if selected_user.is_active == new_status:

            messages.info(

                request,

                "This account already has the requested status."

            )

            return redirect(

                "administration:user_detail",

                pk=pk

            )

        updated = manageable_users.filter(

            pk=selected_user.pk,

            role=selected_user.role,

            is_active=not new_status

        ).update(

            is_active=new_status

        )

        if not updated:

            messages.error(

                request,

                "The account status has changed. Please try again."

            )

            return redirect(

                "administration:user_detail",

                pk=pk

            )

        AdminAuditLog.objects.create(

            actor=request.user,

            target_user=selected_user,

            actor_username=request.user.username,

            target_username=selected_user.username,

            action=(

                AdminAuditLog.Action.USER_ACTIVATED

                if new_status

                else AdminAuditLog.Action.USER_DEACTIVATED

            ),

            reason=reason

        )

    messages.success(

        request,

        "Account activated successfully."

        if new_status

        else "Account deactivated successfully."

    )

    return redirect(

        "administration:user_detail",

        pk=pk

    )
@admin_required
@require_GET
def marketplace_listings(request, listing_type):

    is_crop = listing_type == "crop"

    if listing_type not in ["crop", "product"]:
        raise Http404("Invalid listing type.")

    query = request.GET.get("q", "").strip()[:100]

    selected_status = request.GET.get("status", "")

    selected_moderation = request.GET.get("moderation", "")

    if is_crop:

        model = CropListing

        listings = model.objects.select_related("farmer")

        page_title = "Crop Listings"

    else:

        model = ProductListing

        listings = model.objects.select_related("seller")

        page_title = "Product Listings"

    total_listings = listings.count()

    active_listings = listings.filter(
        status=model.Status.ACTIVE
    ).count()

    suspended_listings = listings.filter(
        is_admin_suspended=True
    ).count()

    if selected_status not in model.Status.values:

        selected_status = ""

    if selected_moderation not in ["suspended", "normal"]:

        selected_moderation = ""

    if query:

        if is_crop:

            listings = listings.filter(

                Q(crop_name__icontains=query)
                | Q(farmer__username__icontains=query)
                | Q(district__icontains=query)
                | Q(state__icontains=query)

            )

        else:

            listings = listings.filter(

                Q(product_name__icontains=query)
                | Q(seller__username__icontains=query)
                | Q(sku__icontains=query)
                | Q(brand__icontains=query)

            )

    if selected_status:

        listings = listings.filter(
            status=selected_status
        )

    if selected_moderation == "suspended":

        listings = listings.filter(
            is_admin_suspended=True
        )

    elif selected_moderation == "normal":

        listings = listings.filter(
            is_admin_suspended=False
        )

    paginator = Paginator(
        listings.order_by("-created_at", "-pk"),
        20
    )

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    listing_rows = []

    for listing in page_obj:

        listing_rows.append({

            "id": listing.pk,

            "name": (
                listing.crop_name
                if is_crop
                else listing.product_name
            ),

            "owner": (
                listing.farmer
                if is_crop
                else listing.seller
            ),

            "category": listing.get_category_display(),

            "quantity": (
                listing.quantity_kg
                if is_crop
                else listing.stock_quantity
            ),

            "price": (
                listing.price_per_kg
                if is_crop
                else listing.price_per_unit
            ),

            "status": listing.get_status_display(),

            "is_active": (
                listing.status == model.Status.ACTIVE
            ),

            "is_suspended": listing.is_admin_suspended,

            "created_at": listing.created_at

        })

    status_options = [

        {
            "value": value,
            "label": label,
            "selected": selected_status == value
        }

        for value, label in model.Status.choices

    ]

    moderation_options = [

        {
            "value": "suspended",
            "label": "Suspended",
            "selected": selected_moderation == "suspended"
        },

        {
            "value": "normal",
            "label": "Not Suspended",
            "selected": selected_moderation == "normal"
        }

    ]

    filter_query = urlencode({

        "q": query,

        "status": selected_status,

        "moderation": selected_moderation

    })

    return render(

        request,

        "administration/marketplace_listings.html",

        {

            "page_title": page_title,

            "listing_type": listing_type,

            "is_crop": is_crop,

            "listing_rows": listing_rows,

            "page_obj": page_obj,

            "total_listings": total_listings,

            "active_listings": active_listings,

            "suspended_listings": suspended_listings,

            "filtered_count": paginator.count,

            "query": query,

            "status_options": status_options,

            "moderation_options": moderation_options,

            "filter_query": filter_query,

            "admin_crops_active": is_crop,

            "admin_products_active": not is_crop

        }

    )
def get_marketplace_listing(listing_type, pk):

    if listing_type == "crop":

        listings = CropListing.objects.select_related(
            "farmer"
        )

    elif listing_type == "product":

        listings = ProductListing.objects.select_related(
            "seller"
        )

    else:

        raise Http404("Invalid listing type.")

    return get_object_or_404(listings, pk=pk)


@admin_required
@require_GET
def marketplace_listing_detail(request, listing_type, pk):

    listing = get_marketplace_listing(
        listing_type,
        pk
    )

    is_crop = listing_type == "crop"

    owner = (
        listing.farmer
        if is_crop
        else listing.seller
    )

    listing_name = (
        listing.crop_name
        if is_crop
        else listing.product_name
    )

    moderation_logs = ListingModerationLog.objects.filter(

        listing_type=listing_type,

        listing_id=listing.pk

    ).order_by("-created_at", "-pk")

    paginator = Paginator(moderation_logs, 15)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    return render(

        request,

        "administration/marketplace_listing_detail.html",

        {

            "listing": listing,

            "listing_name": listing_name,

            "listing_type": listing_type,

            "is_crop": is_crop,

            "owner": owner,

            "page_obj": page_obj,

            "admin_crops_active": is_crop,

            "admin_products_active": not is_crop

        }

    )


@admin_required
@require_POST
def marketplace_listing_moderation(request, listing_type, pk):

    listing = get_marketplace_listing(
        listing_type,
        pk
    )

    action = request.POST.get("action", "")

    reason = request.POST.get("reason", "").strip()

    if action not in ["suspend", "restore"]:

        messages.error(
            request,
            "Invalid moderation action."
        )

    elif not reason or len(reason) > 300:

        messages.error(
            request,
            "Enter a valid moderation reason of up to 300 characters."
        )

    else:

        try:

            moderate_listing(

                admin_user=request.user,

                listing_type=listing_type,

                listing_id=listing.pk,

                action=action,

                reason=reason

            )

        except ValidationError as error:

            messages.error(
                request,
                " ".join(error.messages)
            )

        else:

            if action == "suspend":

                messages.success(
                    request,
                    "Listing suspended successfully."
                )

            else:

                messages.success(
                    request,
                    "Listing suspension removed successfully."
                )

    return redirect(

        "administration:marketplace_listing_detail",

        listing_type=listing_type,

        pk=listing.pk

    )
@admin_required
@require_GET
def order_management(request, order_type):

    if order_type not in ["crop", "product"]:

        raise Http404("Invalid order type.")

    is_crop = order_type == "crop"

    query = request.GET.get("q", "").strip()[:100]

    selected_status = request.GET.get("status", "")

    if is_crop:

        model = CropOrder

        orders = CropOrder.objects.select_related(

            "purchase_request",

            "purchase_request__buyer",

            "purchase_request__listing__farmer"

        )

        page_title = "Crop Orders"

    else:

        model = ProductOrder

        orders = ProductOrder.objects.select_related(

            "checkout__customer",

            "seller"

        ).annotate(

            item_count=Count("items")

        )

        page_title = "Product Orders"

    total_orders = orders.count()

    completed_orders = orders.filter(
        status=model.Status.COMPLETED
    ).count()

    cancelled_orders = orders.filter(
        status=model.Status.CANCELLED
    ).count()

    ongoing_orders = orders.exclude(

        status__in=[

            model.Status.COMPLETED,

            model.Status.CANCELLED

        ]

    ).count()

    if selected_status not in model.Status.values:

        selected_status = ""

    if selected_status:

        orders = orders.filter(
            status=selected_status
        )

    if query:

        order_id = query.upper()

        if is_crop:

            order_id = order_id.removeprefix("AG-")

            search_filter = (

                Q(purchase_request__crop_name__icontains=query)

                | Q(purchase_request__buyer__username__icontains=query)

                | Q(purchase_request__listing__farmer__username__icontains=query)

            )

        else:

            order_id = order_id.removeprefix("AGR-P-")

            matching_items = ProductOrderItem.objects.filter(

                Q(product_name__icontains=query)

                | Q(sku__icontains=query)

            ).values("order_id")

            search_filter = (

                Q(checkout__customer__username__icontains=query)

                | Q(seller__username__icontains=query)

                | Q(seller_business_name__icontains=query)

                | Q(pk__in=matching_items)

            )

        if (

            order_id.isascii()

            and order_id.isdigit()

            and len(order_id) <= 18

        ):

            search_filter |= Q(pk=int(order_id))

        orders = orders.filter(search_filter)

    paginator = Paginator(

        orders.order_by("-created_at", "-pk"),

        20

    )

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    order_rows = []

    for order in page_obj:

        order_rows.append({

            "id": order.pk,

            "order_number": order.order_number,

            "name": (
                order.crop_name
                if is_crop
                else f"{order.item_count} product(s)"
            ),

            "customer": (
                order.buyer
                if is_crop
                else order.customer
            ),

            "supplier": (
                order.farmer
                if is_crop
                else order.seller
            ),

            "total_amount": order.total_amount,

            "status": order.get_status_display(),

            "status_value": order.status,

            "created_at": order.created_at

        })

    status_options = [

        {

            "value": value,

            "label": label,

            "selected": selected_status == value

        }

        for value, label in model.Status.choices

    ]

    return render(

        request,

        "administration/orders.html",

        {

            "page_title": page_title,

            "order_type": order_type,

            "is_crop": is_crop,

            "order_rows": order_rows,

            "page_obj": page_obj,

            "total_orders": total_orders,

            "completed_orders": completed_orders,

            "cancelled_orders": cancelled_orders,

            "ongoing_orders": ongoing_orders,

            "filtered_count": paginator.count,

            "query": query,

            "status_options": status_options,

            "filter_query": urlencode({

                "q": query,

                "status": selected_status

            }),

            "admin_crop_orders_active": is_crop,

            "admin_product_orders_active": not is_crop

        }

    )
@admin_required
@require_GET
def order_detail(request, order_type, pk):

    if order_type not in ["crop", "product"]:

        raise Http404("Invalid order type.")

    is_crop = order_type == "crop"

    page_obj = None

    if is_crop:

        order = get_object_or_404(

            CropOrder.objects.select_related(

                "purchase_request",

                "purchase_request__buyer",

                "purchase_request__listing__farmer"

            ),

            pk=pk

        )

        customer = order.buyer

        supplier = order.farmer

    else:

        order = get_object_or_404(

            ProductOrder.objects.select_related(

                "checkout__customer",

                "seller"

            ),

            pk=pk

        )

        customer = order.customer

        supplier = order.seller

        paginator = Paginator(

            order.items.all().order_by("pk"),

            20

        )

        page_obj = paginator.get_page(
            request.GET.get("page")
        )

    return render(

        request,

        "administration/order_detail.html",

        {

            "order": order,

            "order_type": order_type,

            "is_crop": is_crop,

            "customer": customer,

            "supplier": supplier,

            "page_obj": page_obj,

            "admin_crop_orders_active": is_crop,

            "admin_product_orders_active": not is_crop

        }

    )
@admin_required
@require_GET
def ai_analytics(request):

    minute_start, day_start = get_usage_windows()

    day_end = day_start + timedelta(days=1)

    first_day = day_start - timedelta(days=6)

    tool_models = [

        ("Crop Recommendation", "bi-flower1", CropPrediction),

        ("Disease Detection", "bi-camera", DiseaseScan),

        ("Fertilizer Advice", "bi-droplet-half", FertilizerPrediction),

        ("Yield Prediction", "bi-graph-up-arrow", YieldPrediction),

        ("Crop Price Forecasting", "bi-currency-rupee", PriceForecast),

        ("Crop Export Forecasting", "bi-globe", ExportForecast),

        ("Crop Quality Classification", "bi-patch-check", CropQualityScan),

        ("Nutrient Deficiency Detection", "bi-flower1", NutrientScan),

        ("Smart Irrigation Planning", "bi-droplet", IrrigationPlan),

        ("Soil Classification", "bi-layers", SoilClassification),

        ("Weed Detection", "bi-search", WeedScan)

    ]

    tool_rows = []

    for name, icon, model in tool_models:

        counts = model.objects.aggregate(

            total=Count("pk"),

            today=Count(

                "pk",

                filter=Q(

                    created_at__gte=day_start,

                    created_at__lt=day_end

                )

            )

        )

        tool_rows.append({

            "name": name,

            "icon": icon,

            "total": counts["total"],

            "today": counts["today"]

        })

    total_predictions = sum(

        item["total"]

        for item in tool_rows

    )

    today_predictions = sum(

        item["today"]

        for item in tool_rows

    )

    for item in tool_rows:

        item["percentage"] = (

            round(item["total"] * 100 / total_predictions)

            if total_predictions

            else 0

        )

    conversation_counts = AIConversation.objects.aggregate(

        total=Count("pk"),

        unique_users=Count(
            "user_id",
            distinct=True
        ),

        null_users=Count(
            "pk",
            filter=Q(user_id__isnull=True)
        )

    )

    total_conversations = conversation_counts["total"]

    assistant_users = (

        conversation_counts["unique_users"]

        + int(conversation_counts["null_users"] > 0)

    )

    message_counts = AIMessage.objects.aggregate(

        user_messages=Count(

            "pk",

            filter=Q(role=AIMessage.Role.USER)

        ),

        assistant_messages=Count(

            "pk",

            filter=Q(role=AIMessage.Role.ASSISTANT)

        )

    )

    daily_usage = AIUsageBucket.objects.filter(

        scope=AIUsageBucket.Scope.GLOBAL_DAY,

        window_start__gte=first_day,

        window_start__lt=day_end

    ).annotate(

        day=TruncDate(

            "window_start",

            tzinfo=day_start.tzinfo

        )

    ).values("day").annotate(

        total=Sum("request_count")

    ).order_by("day")

    usage_by_day = {

        row["day"]: row["total"]

        for row in daily_usage

    }

    daily_rows = []

    for index in range(7):

        current_day = first_day + timedelta(days=index)

        daily_rows.append({

            "date": current_day.date(),

            "requests": usage_by_day.get(

                current_day.date(),

                0

            )

        })

    maximum_requests = max(

        [row["requests"] for row in daily_rows],

        default=0

    )

    for row in daily_rows:

        row["percentage"] = (

            round(row["requests"] * 100 / maximum_requests)

            if maximum_requests

            else 0

        )

    today_api_requests = usage_by_day.get(

        day_start.date(),

        0

    )

    seven_day_requests = sum(

        row["requests"]

        for row in daily_rows

    )
    global_daily_limit = settings.GROQ_GLOBAL_DAILY_LIMIT

    global_minute_limit = settings.GROQ_GLOBAL_MINUTE_LIMIT

    user_daily_limit = settings.GROQ_USER_DAILY_LIMIT

    user_minute_limit = settings.GROQ_USER_MINUTE_LIMIT

    minute_api_requests = AIUsageBucket.objects.filter(

        scope=AIUsageBucket.Scope.GLOBAL_MINUTE,

        window_start=minute_start

    ).aggregate(

        total=Sum("request_count")

    )["total"] or 0

    remaining_daily_requests = max(

        0,

        global_daily_limit - today_api_requests

    )

    remaining_minute_requests = max(

        0,

        global_minute_limit - minute_api_requests

    )

    daily_usage_percent = (

        round(today_api_requests * 100 / global_daily_limit)

        if global_daily_limit > 0

        else 0

    )

    minute_usage_percent = (

        round(minute_api_requests * 100 / global_minute_limit)

        if global_minute_limit > 0

        else 0

    )

    return render(

        request,

        "administration/ai_analytics.html",

        {

            "tool_count": len(tool_models),

            "tool_rows": tool_rows,

            "total_predictions": total_predictions,

            "today_predictions": today_predictions,

            "total_conversations": total_conversations,

            "assistant_users": assistant_users,

            "user_messages": message_counts["user_messages"],

            "assistant_messages": message_counts["assistant_messages"],

            "today_api_requests": today_api_requests,

            "seven_day_requests": seven_day_requests,

            "daily_rows": daily_rows,

            "groq_model": getattr(
                settings,
                "GROQ_MODEL",
                "Not configured"
            ),

            "groq_configured": bool(

                getattr(settings, "GROQ_API_KEY", "")

            ),
            "global_daily_limit": global_daily_limit,

            "global_minute_limit": global_minute_limit,

            "user_daily_limit": user_daily_limit,

            "user_minute_limit": user_minute_limit,

            "minute_api_requests": minute_api_requests,

            "remaining_daily_requests": remaining_daily_requests,

            "remaining_minute_requests": remaining_minute_requests,

            "daily_usage_percent": daily_usage_percent,

            "minute_usage_percent": minute_usage_percent,

            "daily_bar_width": min(100, daily_usage_percent),

            "minute_bar_width": min(100, minute_usage_percent),

            "usage_timezone": settings.GROQ_USAGE_TIME_ZONE,

            "admin_ai_active": True

        }

    )
@admin_required
@require_GET
def activity_logs(request, log_type):

    if log_type not in [

        "accounts",

        "marketplace",

        "community"

    ]:

        raise Http404("Invalid activity type.")

    query = request.GET.get("q", "").strip()[:100]

    account_logs = AdminAuditLog.objects.all()

    marketplace_logs = ListingModerationLog.objects.all()

    community_logs = CommunityReport.objects.filter(

        post__group__isnull=True,

        reviewed_at__isnull=False,

        status__in=[

            CommunityReport.Status.RESOLVED,

            CommunityReport.Status.DISMISSED

        ]

    ).select_related("reviewed_by")

    total_account_logs = account_logs.count()

    total_marketplace_logs = marketplace_logs.count()

    total_community_logs = community_logs.count()

    if log_type == "accounts":

        logs = account_logs

        if query:

            logs = logs.filter(

                Q(actor_username__icontains=query)

                | Q(target_username__icontains=query)

                | Q(reason__icontains=query)

                | Q(action__icontains=query)

            )

        logs = logs.order_by("-created_at", "-pk")

    elif log_type == "marketplace":

        logs = marketplace_logs

        if query:

            logs = logs.filter(

                Q(actor_username__icontains=query)

                | Q(listing_name__icontains=query)

                | Q(reason__icontains=query)

                | Q(action__icontains=query)

            )

        logs = logs.order_by("-created_at", "-pk")

    else:

        logs = community_logs

        if query:

            logs = logs.filter(

                Q(reviewed_by__username__icontains=query)

                | Q(reason__icontains=query)

                | Q(status__icontains=query)

            )

        logs = logs.order_by("-reviewed_at", "-pk")

    paginator = Paginator(logs, 20)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    activity_rows = []

    for log in page_obj:

        if log_type == "accounts":

            activity_rows.append({

                "actor": log.actor_username,

                "action": log.get_action_display(),

                "target": log.target_username,

                "reason": log.reason,

                "date": log.created_at

            })

        elif log_type == "marketplace":

            activity_rows.append({

                "actor": log.actor_username,

                "action": log.get_action_display(),

                "target": (

                    f"{log.listing_name} "

                    f"({log.get_listing_type_display()} "

                    f"#{log.listing_id})"

                ),

                "reason": log.reason,

                "details": (

                    f"Previous status: {log.previous_status}. "

                    f"Resulting status: {log.resulting_status}."

                ),

                "date": log.created_at

            })

        else:

            activity_rows.append({

                "actor": (

                    log.reviewed_by.username

                    if log.reviewed_by

                    else "Former administrator"

                ),

                "action": log.get_status_display(),

                "target": f"Report #{log.pk}",

                "reason": log.get_reason_display(),

                "date": log.reviewed_at

            })

    log_options = [

        {

            "value": value,

            "label": label,

            "selected": log_type == value

        }

        for value, label in [

            ("accounts", "User Activity"),

            ("marketplace", "Marketplace Activity"),

            ("community", "Community Activity")

        ]

    ]

    return render(

        request,

        "administration/activity_logs.html",

        {

            "activity_rows": activity_rows,

            "page_obj": page_obj,

            "log_type": log_type,

            "log_options": log_options,

            "query": query,

            "filtered_count": paginator.count,

            "total_account_logs": total_account_logs,

            "total_marketplace_logs": total_marketplace_logs,

            "total_community_logs": total_community_logs,

            "filter_query": urlencode({"q": query}),

            "admin_activity_active": True

        }

    )
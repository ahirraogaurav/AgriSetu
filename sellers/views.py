from django.shortcuts import render, redirect
from .product_navigation import redirect_after_product_action
from django.contrib import messages
from .inventory_navigation import get_inventory_return_url
from urllib.parse import urlencode
from .stock_history_service import filter_stock_movements
from django.db.models import Q, Sum
from django.views.decorators.cache import never_cache
from .order_statistics_service import get_seller_order_statistics
from .order_filter_service import filter_seller_orders
from django.urls import reverse
from urllib.parse import urlencode
from marketplace.services.review_service import (

    get_seller_received_reviews

)
from marketplace.services.order_tracking_service import (

    get_product_order_timeline

)
from django.urls import reverse

from django.views.decorators.csrf import csrf_protect
from .order_detail_service import (
    get_order_detail_summary,
    get_order_progress
)

from .order_navigation import get_order_list_return_url
from .stock_history_forms import StockHistoryFilterForm
from .inventory_service import (

    get_inventory_statistics,

    filter_inventory_products

)
from django.contrib.auth.decorators import login_required

from django.views.decorators.http import (
    require_GET,
    require_http_methods
)
from urllib.parse import urlencode

from django.db.models import Count, F, Q

from django.views.decorators.cache import never_cache

from .product_filter_forms import SellerProductFilterForm
from accounts.decorators import role_required

from accounts.models import CustomUser
from django.views.decorators.cache import never_cache

from .dashboard_service import get_seller_dashboard_data
from .models import SellerProfile

from .forms import SellerProfileForm


@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def dashboard(request):

    profile = SellerProfile.objects.filter(

        user=request.user

    ).first()

    dashboard_data = get_seller_dashboard_data(

        request.user

    )

    context = {

        "seller_profile": profile,

        "profile_complete": profile is not None,

        "seller_dashboard_active": True,

        "active_page": "dashboard",

        **dashboard_data,

        "received_reviews": get_seller_received_reviews(request.user.pk),

    }

    return render(

        request,

        "sellers/dashboard.html",

        context

    )


@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def profile(request):

    seller_profile = SellerProfile.objects.filter(

        user=request.user

    ).first()

    return render(

        request,

        "sellers/profile.html",

        {

            "seller_profile": seller_profile,

            "seller_profile_active": True,

            "active_page": "profile"

        }

    )


@login_required
@role_required(CustomUser.Role.SELLER)
@require_http_methods(["GET", "POST"])
def edit_profile(request):

    seller_profile = SellerProfile.objects.filter(

        user=request.user

    ).first()

    if request.method == "POST":

        form = SellerProfileForm(

            request.POST,

            instance=seller_profile

        )

        if form.is_valid():

            updated_profile = form.save(commit=False)

            updated_profile.user = request.user

            updated_profile.save()

            messages.success(

                request,

                "Business profile saved successfully."

            )

            return redirect("sellers:profile")

    else:

        form = SellerProfileForm(

            instance=seller_profile

        )

    return render(

        request,

        "sellers/edit_profile.html",

        {

            "form": form,

            "seller_profile_active": True,

            "active_page": "profile"

        }

    )
from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)

from django.views.decorators.http import (
    require_GET,
    require_POST,
    require_http_methods
)

from django.core.paginator import Paginator

from django.db import transaction, IntegrityError

from django.db.models import Q, F

from django.utils import timezone

from marketplace.models import ProductListing

from marketplace.forms import ProductListingForm
# ==================================================
# SELLER PRODUCT MANAGEMENT
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def my_products(request):

    products = ProductListing.objects.filter(

        seller=request.user

    )


    # Product statistics using one database query.

    statistics = products.aggregate(

        total_products=Count("pk"),

        active_products=Count(

            "pk",

            filter=Q(

                status=ProductListing.Status.ACTIVE,

                stock_quantity__gt=0,

                is_admin_suspended=False

            )

        ),

        low_stock_products=Count(

            "pk",

            filter=Q(

                stock_quantity__gt=0,

                stock_quantity__lte=F("low_stock_threshold")

            )

        ),

        out_of_stock_products=Count(

            "pk",

            filter=Q(stock_quantity=0)

        )

    )


    # Advanced product filters

    filter_form = SellerProductFilterForm(

        request.GET

    )

    filter_query = ""

    if filter_form.is_valid():

        filters = filter_form.cleaned_data

        search = filters.get("q")

        category = filters.get("category")

        status = filters.get("status")

        stock = filters.get("stock")

        min_price = filters.get("min_price")

        max_price = filters.get("max_price")

        sort = filters.get("sort") or "latest"


        if search:

            products = products.filter(

                Q(product_name__icontains=search)

                | Q(sku__icontains=search)

                | Q(brand__icontains=search)

            )


        if category:

            products = products.filter(

                category=category

            )


        if status:

            products = products.filter(

                status=status

            )


        if stock == "available":

            products = products.filter(

                stock_quantity__gt=0

            )

        elif stock == "low":

            products = products.filter(

                stock_quantity__gt=0,

                stock_quantity__lte=F("low_stock_threshold")

            )

        elif stock == "out":

            products = products.filter(

                stock_quantity=0

            )

        elif stock == "healthy":

            products = products.filter(

                stock_quantity__gt=F("low_stock_threshold")

            )


        if min_price is not None:

            products = products.filter(

                price_per_unit__gte=min_price

            )


        if max_price is not None:

            products = products.filter(

                price_per_unit__lte=max_price

            )


        sorting = {

            "latest": "-created_at",

            "oldest": "created_at",

            "name": "product_name",

            "price_low": "price_per_unit",

            "price_high": "-price_per_unit",

            "stock_low": "stock_quantity",

            "stock_high": "-stock_quantity"

        }

        products = products.order_by(

            sorting[sort],

            "-pk"

        )


        filter_query = urlencode({

            key: value

            for key, value in filters.items()

            if value not in ("", None)

        })

    else:

        products = products.none()


    paginator = Paginator(

        products,

        12

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )


    return render(

        request,

        "sellers/my_products.html",

        {

            **statistics,

            "page_obj": page_obj,

            "filter_form": filter_form,

            "filter_query": filter_query,

            "filtered_count": paginator.count,

            "active_page": "my_products",

            "my_products_active": True

        }

    )
# ==================================================
# SELLER PRODUCT DETAILS
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def product_detail(request, pk):

    product = get_object_or_404(

        ProductListing,

        pk=pk,

        seller=request.user

    )

    return render(

        request,

        "sellers/product_detail.html",

        {

            "product": product,

            "my_products_active": True,

            "active_page": "my_products"

        }

    )
@login_required
@role_required(CustomUser.Role.SELLER)
@require_http_methods(["GET", "POST"])
def add_product(request):

    if request.method == "POST":

        form = ProductListingForm(

            request.POST,

            request.FILES,

            seller=request.user

        )

        if form.is_valid():

            product = form.save(commit=False)

            product.seller = request.user

            product.status = ProductListing.Status.DRAFT

            try:

                with transaction.atomic():

                    product.save()

                    record_opening_stock(product)

            except IntegrityError:

                if ProductListing.objects.filter(

                    seller=request.user,

                    sku=product.sku

                ).exists():

                    form.add_error(
                        "sku",
                        "This product SKU already exists."
                    )

                else:

                    raise

            else:

                messages.success(

                    request,

                    "Product saved as draft successfully."

                )

                return redirect("sellers:my_products")

    else:

        form = ProductListingForm(

            seller=request.user

        )

    return render(

        request,

        "sellers/product_form.html",

        {

            "form": form,

            "page_title": "Add New Product",

            "submit_label": "Save Product as Draft",

            "active_page": "add_product",

            "add_product_active": True

        }

    )


@login_required
@role_required(CustomUser.Role.SELLER)
@require_http_methods(["GET", "POST"])
def edit_product(request, pk):

    product = get_object_or_404(

        ProductListing,

        pk=pk,

        seller=request.user

    )

    if request.method == "POST":

        form = ProductListingForm(

            request.POST,

            request.FILES,

            instance=product,

            seller=request.user

        )

        if form.is_valid():

            updated_product = form.save(commit=False)

            updated_product.save(
                    update_fields=[
                        field
                        for field in form.Meta.fields
                        if field in form.fields
                        and field not in [
                            "sku",
                            "seller",
                            "stock_quantity",
                            "status",
                            "is_admin_suspended"
                        ]
                    ] + ["updated_at"]
            )

            messages.success(

                request,

                "Product updated successfully."

            )

            return redirect("sellers:my_products")

    else:

        form = ProductListingForm(

            instance=product,

            seller=request.user

        )

    return render(

        request,

        "sellers/product_form.html",

        {

            "form": form,

            "product": product,

            "page_title": "Edit Product",

            "submit_label": "Save Changes",

            "active_page": "my_products",

            "my_products_active": True

        }

    )

@login_required
@role_required(CustomUser.Role.SELLER)
@require_POST
def publish_product(request, pk):

    product = get_object_or_404(

        ProductListing,

        pk=pk,

        seller=request.user

    )

    business = SellerProfile.objects.filter(

        user=request.user

    ).first()

    if not business or not all([

        business.business_name.strip(),

        business.state.strip(),

        business.district.strip(),

        business.village.strip()

    ]):

        messages.error(

            request,

            "Complete your business profile and store location before publishing products."

        )

        return redirect("sellers:edit_profile")

    updated = ProductListing.objects.filter(

        pk=product.pk,

        seller=request.user,

        status__in=[

            ProductListing.Status.DRAFT,

            ProductListing.Status.INACTIVE

        ],

        stock_quantity__gt=0,

is_admin_suspended=False

).update(

    status=ProductListing.Status.ACTIVE,

    updated_at=timezone.now()

)

    if updated:

        messages.success(

            request,

            "Product published successfully."

        )

    else:

        messages.error(

            request,

            "This product cannot be published. Check its stock and status."

        )

    return redirect_after_product_action(

    request,

    pk

)

from .models import SellerProfile
@login_required
@role_required(CustomUser.Role.SELLER)
@require_POST
def deactivate_product(request, pk):

    product = get_object_or_404(

        ProductListing,

        pk=pk,

        seller=request.user

    )

    updated = ProductListing.objects.filter(

        pk=product.pk,

        seller=request.user,

        status=ProductListing.Status.ACTIVE

    ).update(

        status=ProductListing.Status.INACTIVE,

        updated_at=timezone.now()

    )

    if updated:

        messages.success(

            request,

            "Product deactivated successfully."

        )

    else:

        messages.error(

            request,

            "Only active products can be deactivated."

        )

    return redirect_after_product_action(

    request,

    pk

)

from marketplace.services.inventory_service import (
    record_opening_stock
)
from decimal import Decimal

from django.core.exceptions import ValidationError

from django.db.models import (
    Sum,
    F,
    DecimalField,
    ExpressionWrapper
)

from marketplace.models import StockMovement

from marketplace.forms import StockAdjustmentForm

from marketplace.services.inventory_service import adjust_stock
# ==================================================
# INVENTORY MANAGEMENT
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def inventory(request):

    products = ProductListing.objects.filter(

        seller=request.user

    )


    # First calculate statistics.

    statistics = get_inventory_statistics(

        products

    )


    # Calculate stock alerts after statistics exist.

    stock_attention_count = (

        statistics["low_stock_count"]

        + statistics["out_of_stock_count"]

    )


    # Apply inventory filters.

    products, filter_form, filter_query = (

        filter_inventory_products(

            products,

            request.GET

        )

    )


    paginator = Paginator(

        products,

        15

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )


    return render(

        request,

        "sellers/inventory.html",

        {

            **statistics,

            "stock_attention_count": stock_attention_count,

            "page_obj": page_obj,

            "filter_form": filter_form,

            "filter_query": filter_query,

            "filtered_count": paginator.count,

            "active_page": "inventory",

            "inventory_active": True

        }

    )

@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_http_methods(["GET", "POST"])
def adjust_product_stock(request, pk):

    product = get_object_or_404(

        ProductListing,

        pk=pk,

        seller=request.user

    )

    return_to = get_inventory_return_url(

        request,

        product.pk,

        request.POST.get("return_to", "")

        if request.method == "POST"

        else request.GET.get("return_to", "")

    )

    if request.method == "POST":

        form = StockAdjustmentForm(

            request.POST

        )

        if form.is_valid():

            try:

                movement = adjust_stock(

                    seller=request.user,

                    product_id=product.pk,

                    movement_type=form.cleaned_data[

                        "movement_type"

                    ],

                    quantity=form.cleaned_data["quantity"],

                    reason=form.cleaned_data["reason"]

                )

            except ValidationError as error:

                form.add_error(None, error)

                product.refresh_from_db()

            else:

                messages.success(

                    request,

                    f"Stock updated successfully. "
                    f"New balance: {movement.stock_after}"

                )

                return redirect(return_to)

    else:

        form = StockAdjustmentForm()

    return render(

        request,

        "sellers/adjust_stock.html",

        {

            "product": product,

            "form": form,

            "return_to": return_to,

            "active_page": "inventory",

            "inventory_active": True

        }

    )

# ==================================================
# ADVANCED STOCK MOVEMENT HISTORY
# ==================================================

@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def stock_history(request, pk=None):

    movements = StockMovement.objects.filter(

        product__seller=request.user

    ).select_related(

        "product",

        "performed_by"

    )


    product = None

    history_url = reverse(

        "sellers:stock_history"

    )


    if pk is not None:

        product = get_object_or_404(

            ProductListing,

            pk=pk,

            seller=request.user

        )

        movements = movements.filter(

            product=product

        )

        history_url = reverse(

            "sellers:product_stock_history",

            args=[product.pk]

        )


    movements, filter_form, filter_query = (

    filter_stock_movements(

        movements,

        request.GET

    )

)

    filter_query = ""


    if filter_form.is_valid():

        filters = filter_form.cleaned_data

        search = filters.get("q")

        movement_type = filters.get("movement_type")

        date_from = filters.get("date_from")

        date_to = filters.get("date_to")

        sort = filters.get("sort") or "latest"


        if search:

            movements = movements.filter(

                Q(product__product_name__icontains=search)

                | Q(product__sku__icontains=search)

                | Q(reason__icontains=search)

            )


        if movement_type:

            movements = movements.filter(

                movement_type=movement_type

            )


        if date_from:

            movements = movements.filter(

                created_at__date__gte=date_from

            )


        if date_to:

            movements = movements.filter(

                created_at__date__lte=date_to

            )


        sorting = {

            "latest": "-created_at",

            "oldest": "created_at",

            "quantity_high": "-quantity",

            "quantity_low": "quantity"

        }

        movements = movements.order_by(

            sorting[sort],

            "-pk"

        )


        filter_query = urlencode({

            key: value

            for key, value in filters.items()

            if value not in ("", None)

        })

    else:

        movements = movements.none()


    # Statistics for the selected history filters.

    statistics = movements.aggregate(

        opening_packages=Sum(

            "quantity",

            filter=Q(

                movement_type=StockMovement.MovementType.OPENING

            ),

            default=0

        ),

        added_packages=Sum(

            "quantity",

            filter=Q(

                movement_type=StockMovement.MovementType.ADD

            ),

            default=0

        ),

        removed_packages=Sum(

            "quantity",

            filter=Q(

                movement_type=StockMovement.MovementType.REMOVE

            ),

            default=0

        )

    )


    paginator = Paginator(

        movements,

        20

    )

    page_obj = paginator.get_page(

        request.GET.get("page")

    )


    return render(

        request,

        "sellers/stock_history.html",

        {

            **statistics,

            "product": product,

            "page_obj": page_obj,

            "total_movements": paginator.count,

            "filter_form": filter_form,

            "filter_query": filter_query,

            "history_url": history_url,

            "active_page": "inventory",

            "inventory_active": True

        }

    )
from django.core.paginator import Paginator
from django.core.exceptions import ValidationError
from django.db.models import Count, Q

from django.contrib import messages
from django.contrib.auth.decorators import login_required

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)

from django.views.decorators.http import (
    require_GET,
    require_POST,
)

from marketplace.models import ProductOrder

from marketplace.services.product_order_service import (
    get_allowed_order_actions,
    change_product_order_status,
)
@never_cache
@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def product_orders(request):

    orders = ProductOrder.objects.filter(

        seller=request.user

    ).select_related(

        "checkout",

        "checkout__customer"

    )

    stats = get_seller_order_statistics(orders)

    orders, filter_form, filter_query = filter_seller_orders(

        orders,

        request.GET

    )

    paginator = Paginator(orders, 12)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    return render(

        request,

        "sellers/product_orders.html",

        {

            "page_obj": page_obj,

            "stats": stats,

            "filter_form": filter_form,

            "filter_query": filter_query,

            "filtered_count": paginator.count,

            "product_orders_active": True,

            "active_page": "product_orders"

        }

    )
@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_GET
def product_order_detail(request, pk):

    order = get_object_or_404(

        ProductOrder.objects.filter(

            seller=request.user

        ).select_related(

            "checkout",

            "checkout__customer"

        ).prefetch_related(

            "items"

        ),

        pk=pk

    )

    summary = get_order_detail_summary(order)

    return_to = get_order_list_return_url(

        request,

        request.GET.get("return_to", "")

    )

    return render(

        request,

        "sellers/product_order_detail.html",

        {

            "order": order,

            "order_timeline": get_product_order_timeline(order),

            **summary,

            "order_progress": get_order_progress(order),

            "return_to": return_to,

            "allowed_actions": get_allowed_order_actions(order),

            "product_orders_active": True,

            "active_page": "product_orders"

        }

    )
@never_cache
@login_required
@role_required(CustomUser.Role.SELLER)
@require_POST
@csrf_protect
def update_product_order_status(request, pk):

    order = get_object_or_404(

        ProductOrder,

        pk=pk,

        seller=request.user

    )

    return_to = get_order_list_return_url(

        request,

        request.POST.get("return_to", "")

    )

    detail_url = reverse(

        "sellers:product_order_detail",

        kwargs={"pk": order.pk}

    )

    redirect_url = (

        detail_url + "?" + urlencode({

            "return_to": return_to

        })

    )

    new_status = request.POST.get("status", "")

    if new_status not in ProductOrder.Status.values:

        messages.error(

            request,

            "Please select a valid order status."

        )

        return redirect(redirect_url)

    try:

        updated_order = change_product_order_status(

            seller=request.user,

            order_id=order.pk,

            new_status=new_status

        )

        messages.success(

            request,

            f"Order status updated to "
            f"{updated_order.get_status_display()}."

        )

    except ValidationError as error:

        messages.error(

            request,

            " ".join(error.messages)

        )

    return redirect(redirect_url)
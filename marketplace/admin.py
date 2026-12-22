from django.contrib import admin

from .models import CropListing


@admin.register(CropListing)
class CropListingAdmin(admin.ModelAdmin):

    list_display = (

        "crop_name",

        "farmer",

        "category",

        "quantity_kg",

        "price_per_kg",

        "district",

        "status",

        "created_at"

    )

    list_filter = (

        "category",

        "status",

        "state",

        "district"

    )

    search_fields = (

        "crop_name",

        "variety",

        "district",

        "village"

    )

    readonly_fields = (

        "created_at",

        "updated_at"

    )

    ordering = ("-created_at",)

    list_per_page = 25
from .models import CropRequest


@admin.register(CropRequest)
class CropRequestAdmin(admin.ModelAdmin):

    list_display = (

        "crop_name",

        "buyer",

        "quantity_kg",

        "price_per_kg",

        "status",

        "created_at"

    )

    list_filter = (

        "status",

        "created_at"

    )

    search_fields = (

        "crop_name",

        "buyer__username"

    )

    readonly_fields = (

        "listing",

        "buyer",

        "crop_name",

        "quantity_kg",

        "price_per_kg",

        "message",

        "status",

        "created_at",

        "responded_at",

        "updated_at"

    )

    def has_add_permission(self, request):

        return False

    def has_delete_permission(self, request, obj=None):

        return False

from .models import CropOrder


@admin.register(CropOrder)
class CropOrderAdmin(admin.ModelAdmin):

    list_display = (

        "order_number",

        "crop_name",

        "buyer",

        "farmer",

        "quantity_kg",

        "total_amount",

        "status",

        "created_at"

    )

    list_filter = (

        "status",

        "created_at"

    )

    search_fields = (

        "purchase_request__crop_name",

        "purchase_request__buyer__username",

        "purchase_request__listing__farmer__username"

    )

    readonly_fields = (

        "purchase_request",

        "status",

        "created_at",

        "updated_at",

        "ready_at",

        "completed_at",

        "cancelled_at"

    )

    def has_add_permission(self, request):

        return False

    def has_delete_permission(self, request, obj=None):

        return False
from .models import ProductListing


@admin.register(ProductListing)
class ProductListingAdmin(admin.ModelAdmin):

    list_display = (

        "product_name",

        "sku",

        "seller",

        "category",

        "price_per_unit",

        "stock_quantity",

        "status",

        "created_at"

    )

    list_filter = (

        "category",

        "status",

        "created_at"

    )

    search_fields = (

        "product_name",

        "sku",

        "brand",

        "seller__username"

    )

    readonly_fields = (

        "created_at",

        "updated_at"

    )

    list_per_page = 25
    def get_readonly_fields(self, request, obj=None):

        fields = tuple(
            super().get_readonly_fields(request, obj)
        )

        fields += ("stock_quantity", "status")

        if obj:

            fields += ("seller", "sku")

        return fields
from .models import StockMovement


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):

    list_display = (

        "product",

        "movement_type",

        "quantity",

        "stock_before",

        "stock_after",

        "performed_by",

        "created_at"

    )

    list_filter = (

        "movement_type",

        "created_at"

    )

    search_fields = (

        "product__product_name",

        "product__sku",

        "performed_by__username"

    )

    def has_add_permission(self, request):

        return False

    def has_change_permission(self, request, obj=None):

        return False

    def has_delete_permission(self, request, obj=None):

        return False
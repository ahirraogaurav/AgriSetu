from django.contrib import admin

from .models import SellerProfile


@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):

    list_display = (

        "business_name",

        "user",

        "business_type",

        "district",

        "state",

        "created_at"

    )

    list_filter = (

        "business_type",

        "state",

        "district"

    )

    search_fields = (

        "business_name",

        "user__username",

        "district"

    )

    readonly_fields = (

        "created_at",

        "updated_at"

    )
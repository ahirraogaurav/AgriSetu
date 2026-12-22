from django.contrib import admin

from .models import BuyerProfile


@admin.register(BuyerProfile)
class BuyerProfileAdmin(admin.ModelAdmin):

    list_display = (

        "user",
        "business_name",
        "state",
        "district",
        "village",
        "updated_at"

    )

    list_filter = (

        "state",
        "district"

    )

    search_fields = (

        "user__username",
        "business_name",
        "state",
        "district",
        "village",
        "interested_crops"

    )

    readonly_fields = (

        "created_at",
        "updated_at"

    )
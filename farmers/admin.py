from django.contrib import admin

from .models import FarmerProfile


@admin.register(FarmerProfile)
class FarmerProfileAdmin(admin.ModelAdmin):

    list_display = (

        'user',

        'state',

        'district',

        'farm_size_acres',

        'irrigation_method',

    )

    search_fields = (

        'user__username',

        'state',

        'district',

        'village',

    )

    list_filter = (

        'state',

        'irrigation_method',

    )
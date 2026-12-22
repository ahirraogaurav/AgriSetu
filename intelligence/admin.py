from django.contrib import admin
from .models import PriceForecast
from .models import CropPrediction
from .models import FertilizerPrediction
from .models import YieldPrediction
from .models import ExportForecast
@admin.register(CropPrediction)
class CropPredictionAdmin(admin.ModelAdmin):

    list_display = (

        "user",

        "recommended_crop",

        "confidence",

        "created_at",
    )

    list_filter = (

        "recommended_crop",

        "created_at",
    )

    search_fields = (

        "user__username",

        "user__email",

        "recommended_crop",
    )

    readonly_fields = (

        "user",

        "nitrogen",

        "phosphorus",

        "potassium",

        "temperature",

        "humidity",

        "ph",

        "rainfall",

        "recommended_crop",

        "confidence",

        "top3",

        "created_at",

    )

    def has_add_permission(self, request):

        return False
from .models import DiseaseScan


@admin.register(DiseaseScan)
class DiseaseScanAdmin(admin.ModelAdmin):

    list_display = (

        "user",

        "predicted_class",

        "confidence",

        "leaf_score",

        "created_at"
    )

    list_filter = (

        "predicted_class",

        "created_at"
    )

    search_fields = (

        "user__username",

        "predicted_class"
    )

    readonly_fields = (

        "user",

        "image",

        "gradcam",

        "predicted_class",

        "confidence",

        "leaf_score",

        "top3",

        "created_at"
    )

    def has_add_permission(self, request):

        return False
@admin.register(FertilizerPrediction)
class FertilizerPredictionAdmin(admin.ModelAdmin):

    list_display = (

        "user",

        "crop_type",

        "soil_type",

        "recommended_fertilizer",

        "confidence",

        "created_at"

    )

    list_filter = (

        "soil_type",

        "crop_type",

        "recommended_fertilizer",

        "created_at"

    )

    search_fields = (

        "user__username",

        "crop_type",

        "recommended_fertilizer"

    )

    readonly_fields = (

        "user",

        "temperature",

        "humidity",

        "moisture",

        "nitrogen",

        "phosphorus",

        "potassium",

        "soil_type",

        "crop_type",

        "recommended_fertilizer",

        "confidence",

        "top3",

        "created_at"

    )

    ordering = ("-created_at",)

    def has_add_permission(self, request):

        return False

@admin.register(YieldPrediction)
class YieldPredictionAdmin(admin.ModelAdmin):

    list_display = (

        "user",

        "crop",

        "state",

        "season",

        "crop_year",

        "predicted_yield",

        "created_at"

    )

    list_filter = (

        "crop",

        "state",

        "season",

        "crop_year"

    )

    search_fields = (

        "user__username",

        "crop",

        "state"

    )

    readonly_fields = (

        "user",

        "crop",

        "state",

        "season",

        "crop_year",

        "area",

        "annual_rainfall",

        "fertilizer_per_ha",

        "pesticide_per_ha",

        "predicted_yield",

        "historical_records",

        "model_name",

        "model_status",

        "created_at"

    )

    ordering = ("-created_at",)

    def has_add_permission(self, request):

        return False
@admin.register(PriceForecast)
class PriceForecastAdmin(admin.ModelAdmin):

    list_display = (

        "user",

        "commodity",

        "district",

        "market",

        "current_price",

        "reference_price",

        "horizon_days",

        "forecast_date",

        "created_at"

    )

    list_filter = (

        "commodity",

        "district",

        "horizon_days",

        "created_at"

    )

    search_fields = (

        "commodity",

        "district",

        "market",

        "variety"

    )

    ordering = ("-created_at",)

    readonly_fields = tuple(

        field.name

        for field in PriceForecast._meta.fields

    )

    def has_add_permission(self, request):

        return False

    def has_change_permission(self, request, obj=None):

        return False
@admin.register(ExportForecast)
class ExportForecastAdmin(admin.ModelAdmin):

    list_display = (

        "user",

        "commodity_name",

        "latest_observed_year",

        "forecast_year",

        "predicted_exports_tonnes",

        "expected_change_percent",

        "method_name",

        "created_at"

    )

    list_filter = (

        "commodity_name",

        "forecast_year",

        "method",

        "created_at"

    )

    search_fields = (

        "commodity",

        "commodity_name"

    )

    readonly_fields = tuple(

        field.name

        for field in ExportForecast._meta.fields

    )

    ordering = ("-created_at",)

    def has_add_permission(self, request):

        return False

    def has_change_permission(self, request, obj=None):

        return False
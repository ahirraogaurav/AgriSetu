from django.db import models
from django.conf import settings
from django.db import models
from django.conf import settings

class CropPrediction(models.Model):

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="crop_predictions"
    )

    nitrogen = models.FloatField()

    phosphorus = models.FloatField()

    potassium = models.FloatField()

    temperature = models.FloatField()

    humidity = models.FloatField()

    ph = models.FloatField()

    rainfall = models.FloatField()

    recommended_crop = models.CharField(
        max_length=100
    )

    confidence = models.FloatField(
        null=True,
        blank=True
    )

    top3 = models.JSONField(

        default=list,

        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = ["-created_at"]

    def __str__(self):

        return (
            f"{self.user.username} - "
            f"{self.recommended_crop}"
        )

    def values(self):

        return {

            "N": self.nitrogen,

            "P": self.phosphorus,

            "K": self.potassium,

            "temperature": self.temperature,

            "humidity": self.humidity,

            "ph": self.ph,

            "rainfall": self.rainfall,
        }
class DiseaseScan(models.Model):

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="disease_scans"
    )

    image = models.ImageField(

        upload_to="disease_scans/%Y/%m/"
    )

    gradcam = models.ImageField(

        upload_to="disease_gradcam/%Y/%m/",

        blank=True
    )

    predicted_class = models.CharField(

        max_length=150
    )

    confidence = models.FloatField()

    leaf_score = models.FloatField()

    top3 = models.JSONField(

        default=list,

        blank=True
    )

    created_at = models.DateTimeField(

        auto_now_add=True
    )

    class Meta:

        ordering = ["-created_at"]

    def __str__(self):

        return (

            f"{self.user.username} - "

            f"{self.predicted_class}"
        )
class FertilizerPrediction(models.Model):

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="fertilizer_predictions"

    )

    # Environmental parameters

    temperature = models.FloatField()

    humidity = models.FloatField()

    moisture = models.FloatField()

    # Soil nutrients

    nitrogen = models.FloatField()

    phosphorus = models.FloatField()

    potassium = models.FloatField()

    # Soil and crop information

    soil_type = models.CharField(

        max_length=50

    )

    crop_type = models.CharField(

        max_length=50

    )

    # Prediction output

    recommended_fertilizer = models.CharField(

        max_length=100

    )

    confidence = models.FloatField()

    top3 = models.JSONField(

        default=list,

        blank=True

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    class Meta:

        ordering = ["-created_at"]

        verbose_name = "Fertilizer Prediction"

        verbose_name_plural = "Fertilizer Predictions"

    def __str__(self):

        return (

            f"{self.user.username} - "

            f"{self.recommended_fertilizer}"

        )

    def values(self):

        return {

            "Temperature": self.temperature,

            "Humidity": self.humidity,

            "Moisture": self.moisture,

            "Nitrogen": self.nitrogen,

            "Potassium": self.potassium,

            "Phosphorus": self.phosphorus,

            "Soil Type": self.soil_type,

            "Crop Type": self.crop_type

        }
class YieldPrediction(models.Model):

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="yield_predictions"

    )

    # Crop information

    crop = models.CharField(max_length=100)

    state = models.CharField(max_length=100)

    season = models.CharField(max_length=50)

    crop_year = models.PositiveIntegerField()

    # Input parameters

    area = models.FloatField()

    annual_rainfall = models.FloatField()

    fertilizer_per_ha = models.FloatField()

    pesticide_per_ha = models.FloatField()

    # Prediction output

    predicted_yield = models.FloatField()

    historical_records = models.PositiveIntegerField(
        default=0
    )

    model_name = models.CharField(

        max_length=100,

        default="Extra Trees Regressor"

    )

    model_status = models.CharField(

        max_length=100,

        default="historical_research_prototype"

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    class Meta:

        ordering = ["-created_at"]

        verbose_name = "Yield Prediction"

        verbose_name_plural = "Yield Predictions"

    def __str__(self):

        return (

            f"{self.user.username} - "

            f"{self.crop} - "

            f"{self.predicted_yield}"

        )

    def values(self):

        return {

            "Crop": self.crop,

            "State": self.state,

            "Season": self.season,

            "Crop_Year": self.crop_year,

            "Area": self.area,

            "Annual_Rainfall": self.annual_rainfall,

            "Fertilizer_per_ha": self.fertilizer_per_ha,

            "Pesticide_per_ha": self.pesticide_per_ha

        }
class PriceForecast(models.Model):

    HORIZON_CHOICES = [

        (1, "1 Day"),

        (7, "7 Days"),

        (15, "15 Days"),

        (30, "30 Days")

    ]

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="price_forecasts"

    )

    commodity = models.CharField(max_length=100)

    district = models.CharField(max_length=100)

    market = models.CharField(max_length=150)

    variety = models.CharField(max_length=150)

    grade = models.CharField(max_length=100)

    current_price = models.DecimalField(

        max_digits=14,

        decimal_places=2

    )

    reference_price = models.DecimalField(

        max_digits=14,

        decimal_places=2

    )

    lower_price = models.DecimalField(

        max_digits=14,

        decimal_places=2

    )

    upper_price = models.DecimalField(

        max_digits=14,

        decimal_places=2

    )

    horizon_days = models.PositiveSmallIntegerField(

        choices=HORIZON_CHOICES

    )

    price_date = models.DateField()

    forecast_date = models.DateField()

    last_historical_date = models.DateField()

    historical_records = models.PositiveIntegerField(

        default=0

    )

    historical_error_90 = models.DecimalField(

        max_digits=14,

        decimal_places=4

    )

    price_source = models.CharField(

        max_length=50,

        default="user_provided"

    )

    method = models.CharField(

        max_length=100,

        default="Persistence baseline"

    )

    independently_evaluated_crop = models.BooleanField(

        default=False

    )

    updated_range_independently_validated = models.BooleanField(

        default=False

    )

    price_unit_verified = models.BooleanField(

        default=False

    )

    model_status = models.CharField(

        max_length=100,

        default="Research prototype"

    )

    warning = models.TextField(blank=True)

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    class Meta:

        ordering = ["-created_at"]

        constraints = [

            models.CheckConstraint(

                condition=models.Q(

                    horizon_days__in=[1, 7, 15, 30]

                ),

                name="valid_price_forecast_horizon"

            ),

            models.CheckConstraint(

                condition=(

                    models.Q(current_price__gt=0)

                    & models.Q(lower_price__gte=0)

                    & models.Q(

                        reference_price__gte=models.F("lower_price")

                    )

                    & models.Q(

                        upper_price__gte=models.F("reference_price")

                    )

                ),

                name="valid_price_forecast_range"

            )

        ]

    def __str__(self):

        return (

            f"{self.commodity.title()} - "

            f"{self.market.title()} - "

            f"{self.horizon_days} Days"

        )
class ExportForecast(models.Model):

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="export_forecasts"

    )

    commodity = models.CharField(max_length=200)

    commodity_name = models.CharField(max_length=100)

    country = models.CharField(

        max_length=100,

        default="India"

    )

    source = models.CharField(

        max_length=100,

        default="FAOSTAT"

    )

    unit = models.CharField(

        max_length=30,

        default="tonnes"

    )

    latest_observed_year = models.PositiveIntegerField()

    forecast_year = models.PositiveIntegerField()

    horizon_years = models.PositiveSmallIntegerField()

    last_observed_exports_tonnes = models.DecimalField(

        max_digits=16,

        decimal_places=2

    )

    predicted_exports_tonnes = models.DecimalField(

        max_digits=16,

        decimal_places=2

    )

    baseline_exports_tonnes = models.DecimalField(

        max_digits=16,

        decimal_places=2

    )

    expected_change_percent = models.DecimalField(

        max_digits=12,

        decimal_places=2

    )

    method = models.CharField(max_length=100)

    method_name = models.CharField(max_length=100)

    period_type = models.CharField(max_length=100)

    performance = models.JSONField(

        default=dict,

        blank=True

    )

    performance_scope = models.CharField(

        max_length=100,

        default="All evaluated commodities"

    )

    historical_data = models.JSONField(

        default=list,

        blank=True

    )

    actual_export_observation_available = models.BooleanField(

        default=False

    )

    forecast_source = models.CharField(

        max_length=100,

        default="Saved experimental forecast"

    )

    model_status = models.CharField(

        max_length=100,

        default="Research prototype"

    )

    production_ready = models.BooleanField(

        default=False

    )

    warning = models.TextField(blank=True)

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    class Meta:

        ordering = ["-created_at"]

        constraints = [

            models.CheckConstraint(

                condition=models.Q(

                    horizon_years__in=[1, 2, 3]

                ),

                name="valid_export_horizon"

            ),

            models.CheckConstraint(

                condition=models.Q(

                    forecast_year=(

                        models.F("latest_observed_year")

                        + models.F("horizon_years")

                    )

                ),

                name="valid_export_forecast_year"

            ),

            models.CheckConstraint(

                condition=(

                    models.Q(last_observed_exports_tonnes__gte=0)

                    & models.Q(predicted_exports_tonnes__gte=0)

                    & models.Q(baseline_exports_tonnes__gte=0)

                ),

                name="nonnegative_export_quantities"

            )

        ]

    def __str__(self):

        return (

            f"{self.commodity_name} - "

            f"{self.forecast_year}"

        )

class CropQualityScan(models.Model):

    STATUS_CHOICES = [

        ("Accepted", "Accepted"),

        ("Uncertain", "Uncertain")

    ]

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="quality_scans"

    )

    selected_crop = models.CharField(
        max_length=50
    )

    predicted_crop = models.CharField(

        max_length=50,

        blank=True

    )

    freshness = models.CharField(

        max_length=30,

        blank=True

    )

    predicted_class = models.CharField(

        max_length=100,

        blank=True

    )

    confidence = models.FloatField(
        default=0
    )

    status = models.CharField(

        max_length=20,

        choices=STATUS_CHOICES

    )

    result_data = models.JSONField(
        default=dict
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = ["-created_at", "-pk"]

    def __str__(self):

        return (
            f"{self.selected_crop} - {self.status}"
        )

    @property
    def confidence_percent(self):

        return round(self.confidence * 100, 2)
class NutrientScan(models.Model):

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="nutrient_scans"

    )

    crop = models.CharField(

        max_length=30,

        default="maize"

    )

    predicted_class = models.CharField(

        max_length=100,

        blank=True

    )

    confidence = models.FloatField(
        default=0
    )

    accepted = models.BooleanField(
        default=False
    )

    result_data = models.JSONField(
        default=dict
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = ["-created_at", "-pk"]

    def __str__(self):

        return f"Maize scan - {self.created_at}"

    @property
    def confidence_percent(self):

        return round(
            self.confidence * 100,
            2
        )

class IrrigationPlan(models.Model):

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="irrigation_plans"

    )

    crop = models.CharField(
        max_length=50
    )

    district = models.CharField(
        max_length=100
    )

    soil_type = models.CharField(
        max_length=50
    )

    planting_date = models.DateField()

    harvest_date = models.DateField()

    area_acres = models.FloatField()

    daily_capacity_litres = models.FloatField()

    total_water_litres = models.FloatField(
        default=0
    )

    irrigation_events = models.PositiveIntegerField(
        default=0
    )

    water_stress_days = models.PositiveIntegerField(
        default=0
    )

    result_data = models.JSONField(
        default=dict
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = ["-created_at", "-pk"]

    def __str__(self):

        return (

            f"{self.crop} - "

            f"{self.district} - "

            f"{self.planting_date}"

        )
class SoilClassification(models.Model):

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="soil_classifications"

    )

    sand_pct = models.FloatField()

    silt_pct = models.FloatField()

    clay_pct = models.FloatField()

    soil_texture = models.CharField(
        max_length=50
    )

    status = models.CharField(

        max_length=20,

        choices=[

            ("Classified", "Classified"),

            ("Unclassified", "Unclassified")

        ]

    )

    result_data = models.JSONField(
        default=dict
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = ["-created_at", "-pk"]

    def __str__(self):

        return f"{self.soil_texture} - {self.created_at}"
class WeedScan(models.Model):

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="weed_scans"

    )

    annotated_image = models.BinaryField()

    original_filename = models.CharField(
        max_length=255
    )

    total_detections = models.PositiveIntegerField(
        default=0
    )

    image_width = models.PositiveIntegerField()

    image_height = models.PositiveIntegerField()

    confidence_threshold = models.FloatField(
        default=0.25
    )

    detections = models.JSONField(
        default=list
    )

    model_name = models.CharField(

        max_length=150,

        default="AgriSetu Weed Detection"

    )

    model_status = models.CharField(

        max_length=100,

        default="research_prototype"

    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = ["-created_at"]

    def __str__(self):

        return (

            f"Weed Scan #{self.pk} - "

            f"{self.total_detections} candidates"

        )
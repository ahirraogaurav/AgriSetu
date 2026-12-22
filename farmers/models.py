from decimal import Decimal

from django.conf import settings

from django.db import models

from django.core.validators import MinValueValidator

from django.utils import timezone
from django.core.validators import MaxValueValidator
from django.core.exceptions import ValidationError
class FarmerProfile(models.Model):

    class IrrigationMethod(models.TextChoices):

        RAINFED = "rainfed", "Rainfed"

        DRIP = "drip", "Drip Irrigation"

        SPRINKLER = "sprinkler", "Sprinkler Irrigation"

        FLOOD = "flood", "Flood Irrigation"

        OTHER = "other", "Other"


    user = models.OneToOneField(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name='farmer_profile'

    )

    state = models.CharField(
        max_length=100,
        blank=True
    )

    district = models.CharField(
        max_length=100,
        blank=True
    )

    village = models.CharField(
        max_length=100,
        blank=True
    )

    farm_size_acres = models.DecimalField(

        max_digits=10,

        decimal_places=2,

        null=True,

        blank=True,

        validators=[
            MinValueValidator(Decimal("0.01"))
        ]

    )

    crops_grown = models.CharField(
        max_length=250,
        blank=True
    )

    irrigation_method = models.CharField(

        max_length=20,

        choices=IrrigationMethod.choices,

        blank=True

    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):

        return f"{self.user.username} - Farmer Profile"
class FarmDiaryEntry(models.Model):

    class ActivityType(models.TextChoices):

        LAND_PREPARATION = (
            "land_preparation",
            "Land Preparation"
        )

        SOWING = "sowing", "Sowing"

        IRRIGATION = "irrigation", "Irrigation"

        FERTILIZER = (
            "fertilizer",
            "Fertilizer Application"
        )

        CROP_PROTECTION = (
            "crop_protection",
            "Crop Protection"
        )

        WEED_CONTROL = (
            "weed_control",
            "Weed Control"
        )

        HARVESTING = "harvesting", "Harvesting"

        OBSERVATION = "observation", "Farm Observation"

        OTHER = "other", "Other"


    farmer = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="farm_diary_entries",

        limit_choices_to={
            "role": "farmer"
        }

    )
    crop_season = models.ForeignKey(

        "CropSeason",

        on_delete=models.SET_NULL,

        related_name="diary_entries",

        null=True,

        blank=True

    )

    title = models.CharField(

        max_length=150

    )

    activity_type = models.CharField(

        max_length=30,

        choices=ActivityType.choices

    )

    activity_date = models.DateField(

        default=timezone.localdate,

        validators=[
            MaxValueValidator(
                timezone.localdate,
                message="Activity date cannot be in the future."
            )
        ]

    )

    crop_name = models.CharField(

        max_length=100,

        blank=True

    )

    field_name = models.CharField(

        max_length=100,

        blank=True

    )

    notes = models.TextField(

        max_length=2000,

        blank=True

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )


    class Meta:

        ordering = [
            "-activity_date",
            "-pk"
        ]

        verbose_name = "Farm Diary Entry"

        verbose_name_plural = "Farm Diary Entries"

        indexes = [

            models.Index(
                fields=[
                    "farmer",
                    "-activity_date",
                    "-id"
                ],
                name="farm_diary_user_date_idx"
            )

        ]

    def clean(self):

        super().clean()

        if self.crop_season_id and self.farmer_id:

            if not CropSeason.objects.filter(

                pk=self.crop_season_id,

                farmer_id=self.farmer_id

            ).exists():

                raise ValidationError({

                    "crop_season": (

                        "Select a crop season from "
                        "your own account."

                    )

                })
    def __str__(self):

        return (
            f"{self.title} - "
            f"{self.farmer.username}"
        )

class CropSeason(models.Model):

    class SeasonType(models.TextChoices):

        KHARIF = "kharif", "Kharif"

        RABI = "rabi", "Rabi"

        ZAID = "zaid", "Zaid"

        OTHER = "other", "Other / Perennial"


    class Status(models.TextChoices):

        PLANNED = "planned", "Planned"

        GROWING = "growing", "Growing"

        HARVESTED = "harvested", "Harvested"

        CANCELLED = "cancelled", "Cancelled"


    farmer = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="crop_seasons",

        limit_choices_to={
            "role": "farmer"
        }

    )

    crop_name = models.CharField(

        max_length=100

    )

    variety = models.CharField(

        max_length=100,

        blank=True

    )

    season_type = models.CharField(

        max_length=20,

        choices=SeasonType.choices

    )

    field_name = models.CharField(

        max_length=100,

        blank=True

    )

    area_acres = models.DecimalField(

        max_digits=10,

        decimal_places=2,

        validators=[
            MinValueValidator(
                Decimal("0.01")
            )
        ]

    )

    sowing_date = models.DateField(

        default=timezone.localdate

    )

    expected_harvest_date = models.DateField(

        null=True,

        blank=True

    )

    actual_harvest_date = models.DateField(

        null=True,

        blank=True

    )

    status = models.CharField(

        max_length=20,

        choices=Status.choices,

        default=Status.PLANNED

    )

    notes = models.TextField(

        max_length=2000,

        blank=True

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )


    class Meta:

        ordering = [

            "-sowing_date",

            "-pk"

        ]

        indexes = [

            models.Index(

                fields=[
                    "farmer",
                    "status"
                ],

                name="crop_season_user_status_idx"

            )

        ]

        constraints = [

            models.CheckConstraint(

                condition=models.Q(
                    area_acres__gt=0
                ),

                name="crop_season_positive_area"

            ),

            models.CheckConstraint(

                condition=(

                    models.Q(
                        expected_harvest_date__isnull=True
                    )

                    | models.Q(
                        expected_harvest_date__gte=(
                            models.F("sowing_date")
                        )
                    )

                ),

                name="crop_season_expected_date_valid"

            ),

            models.CheckConstraint(

                condition=(

                    models.Q(
                        actual_harvest_date__isnull=True
                    )

                    | models.Q(
                        actual_harvest_date__gte=(
                            models.F("sowing_date")
                        )
                    )

                ),

                name="crop_season_actual_date_valid"

            ),

            models.CheckConstraint(

                condition=(

                    models.Q(

                        status="harvested",

                        actual_harvest_date__isnull=False

                    )

                    | (

                        ~models.Q(status="harvested")

                        & models.Q(
                            actual_harvest_date__isnull=True
                        )

                    )

                ),

                name="crop_season_harvest_status_valid"

            ),

            models.CheckConstraint(

                condition=models.Q(

                    status__in=[

                        "planned",

                        "growing",

                        "harvested",

                        "cancelled"

                    ]

                ),

                name="crop_season_valid_status"

            )

        ]


    def clean(self):

        super().clean()

        today = timezone.localdate()

        errors = {}

        if (

            self.sowing_date

            and self.expected_harvest_date

            and self.expected_harvest_date < self.sowing_date

        ):

            errors["expected_harvest_date"] = (

                "Expected harvest date cannot be before "
                "the sowing date."

            )

        if (

            self.status in [

                self.Status.GROWING,

                self.Status.HARVESTED

            ]

            and self.sowing_date

            and self.sowing_date > today

        ):

            errors["sowing_date"] = (

                "Growing or harvested crops cannot have "
                "a future sowing date."

            )

        if self.status == self.Status.HARVESTED:

            if not self.actual_harvest_date:

                errors["actual_harvest_date"] = (

                    "Enter the actual harvest date."

                )

            elif self.actual_harvest_date > today:

                errors["actual_harvest_date"] = (

                    "Actual harvest date cannot be "
                    "in the future."

                )

            elif (

                self.sowing_date

                and self.actual_harvest_date < self.sowing_date

            ):

                errors["actual_harvest_date"] = (

                    "Actual harvest date cannot be "
                    "before sowing."

                )

        elif self.actual_harvest_date:

            errors["actual_harvest_date"] = (

                "Actual harvest date is only required "
                "for harvested crops."

            )

        if errors:

            raise ValidationError(errors)


    def __str__(self):

        return (

            f"{self.crop_name} - "

            f"{self.get_season_type_display()} - "

            f"{self.farmer.username}"

        )
FARM_FINANCE_INCOME_CATEGORIES = (

    "crop_sale",

    "livestock_sale",

    "subsidy",

    "other_income"

)


FARM_FINANCE_EXPENSE_CATEGORIES = (

    "seeds",

    "fertilizer",

    "crop_protection",

    "labour",

    "irrigation",

    "equipment",

    "transport",

    "land_rent",

    "other_expense"

)


class FarmFinanceRecord(models.Model):

    class TransactionType(models.TextChoices):

        INCOME = "income", "Income"

        EXPENSE = "expense", "Expense"


    class Category(models.TextChoices):

        CROP_SALE = "crop_sale", "Crop Sale"

        LIVESTOCK_SALE = "livestock_sale", "Livestock Sale"

        SUBSIDY = "subsidy", "Government Subsidy"

        OTHER_INCOME = "other_income", "Other Income"

        SEEDS = "seeds", "Seeds"

        FERTILIZER = "fertilizer", "Fertilizer"

        CROP_PROTECTION = (

            "crop_protection",

            "Crop Protection"

        )

        LABOUR = "labour", "Labour"

        IRRIGATION = "irrigation", "Irrigation"

        EQUIPMENT = "equipment", "Equipment"

        TRANSPORT = "transport", "Transport"

        LAND_RENT = "land_rent", "Land Rent"

        OTHER_EXPENSE = "other_expense", "Other Expense"


    farmer = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="farm_finance_records",

        limit_choices_to={
            "role": "farmer"
        }

    )

    crop_season = models.ForeignKey(

        CropSeason,

        on_delete=models.SET_NULL,

        related_name="finance_records",

        null=True,

        blank=True

    )

    title = models.CharField(

        max_length=150

    )

    transaction_type = models.CharField(

        max_length=20,

        choices=TransactionType.choices

    )

    category = models.CharField(

        max_length=30,

        choices=Category.choices

    )

    amount = models.DecimalField(

        max_digits=14,

        decimal_places=2,

        validators=[

            MinValueValidator(

                Decimal("0.01")

            )

        ]

    )

    transaction_date = models.DateField(

        default=timezone.localdate,

        validators=[

            MaxValueValidator(

                timezone.localdate,

                message=(
                    "Transaction date cannot be in the future."
                )

            )

        ]

    )

    notes = models.TextField(

        max_length=2000,

        blank=True

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )


    class Meta:

        ordering = [

            "-transaction_date",

            "-pk"

        ]

        indexes = [

            models.Index(

                fields=[

                    "farmer",

                    "-transaction_date"

                ],

                name="farm_finance_user_date_idx"

            ),

            models.Index(

                fields=[

                    "farmer",

                    "transaction_type"

                ],

                name="farm_finance_user_type_idx"

            )

        ]

        constraints = [

            models.CheckConstraint(

                condition=models.Q(
                    amount__gt=0
                ),

                name="farm_finance_positive_amount"

            ),

            models.CheckConstraint(

                condition=(

                    models.Q(

                        transaction_type="income",

                        category__in=(
                            FARM_FINANCE_INCOME_CATEGORIES
                        )

                    )

                    | models.Q(

                        transaction_type="expense",

                        category__in=(
                            FARM_FINANCE_EXPENSE_CATEGORIES
                        )

                    )

                ),

                name="farm_finance_valid_category"

            )

        ]


    def clean(self):

        super().clean()

        errors = {}

        if (

            self.transaction_type == self.TransactionType.INCOME

            and self.category not in FARM_FINANCE_INCOME_CATEGORIES

        ):

            errors["category"] = (

                "Select a valid income category."

            )

        elif (

            self.transaction_type == self.TransactionType.EXPENSE

            and self.category not in FARM_FINANCE_EXPENSE_CATEGORIES

        ):

            errors["category"] = (

                "Select a valid expense category."

            )

        if self.crop_season_id and self.farmer_id:

            if not CropSeason.objects.filter(

                pk=self.crop_season_id,

                farmer_id=self.farmer_id

            ).exists():

                errors["crop_season"] = (

                    "Select a crop season from your own account."

                )

        if errors:

            raise ValidationError(errors)


    def __str__(self):

        return (

            f"{self.title} - "

            f"{self.get_transaction_type_display()} - "

            f"INR {self.amount}"

        )

class FarmCalendarTask(models.Model):

    class ActivityType(models.TextChoices):

        LAND_PREPARATION = (
            "land_preparation",
            "Land Preparation"
        )

        SOWING = "sowing", "Sowing"

        IRRIGATION = "irrigation", "Irrigation"

        FERTILIZER = (
            "fertilizer",
            "Fertilizer Application"
        )

        PESTICIDE_SPRAY = (
            "pesticide_spray",
            "Pesticide Spray Review"
        )

        WEED_CONTROL = (
            "weed_control",
            "Weed Control"
        )

        CROP_INSPECTION = (
            "crop_inspection",
            "Crop Inspection"
        )

        SOIL_TESTING = (
            "soil_testing",
            "Soil Testing"
        )

        HARVESTING = "harvesting", "Harvesting"

        OTHER = "other", "Other"


    class Status(models.TextChoices):

        PENDING = "pending", "Pending"

        COMPLETED = "completed", "Completed"

        CANCELLED = "cancelled", "Cancelled"


    farmer = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="farm_calendar_tasks",

        limit_choices_to={
            "role": "farmer"
        }

    )

    crop_season = models.ForeignKey(

        CropSeason,

        on_delete=models.SET_NULL,

        related_name="calendar_tasks",

        null=True,

        blank=True

    )

    title = models.CharField(

        max_length=150

    )

    activity_type = models.CharField(

        max_length=30,

        choices=ActivityType.choices

    )

    scheduled_date = models.DateField()

    reminder_date = models.DateField(

        null=True,

        blank=True

    )

    status = models.CharField(

        max_length=20,

        choices=Status.choices,

        default=Status.PENDING

    )

    notes = models.TextField(

        max_length=2000,

        blank=True

    )

    completed_at = models.DateTimeField(

        null=True,

        blank=True

    )
    generation_key = models.CharField(

        max_length=64,

        blank=True,

        default="",

        editable=False

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    updated_at = models.DateTimeField(

        auto_now=True

    )


    class Meta:

        ordering = [

            "scheduled_date",

            "pk"

        ]

        indexes = [

            models.Index(

                fields=[

                    "farmer",

                    "scheduled_date"

                ],

                name="farm_task_user_date_idx"

            ),

            models.Index(

                fields=[

                    "status",

                    "reminder_date"

                ],

                name="farm_task_reminder_idx"

            )

        ]

        constraints = [
            models.UniqueConstraint(

                fields=["crop_season", "generation_key"],

                condition=(

                    models.Q(crop_season__isnull=False)

                    & ~models.Q(generation_key="")

                ),

                name="unique_generated_farm_task"

            ),

            models.CheckConstraint(

                condition=(

                    models.Q(
                        reminder_date__isnull=True
                    )

                    | models.Q(

                        reminder_date__lte=models.F(
                            "scheduled_date"
                        )

                    )

                ),

                name="farm_task_valid_reminder_date"

            ),

            models.CheckConstraint(

                condition=(

                    models.Q(

                        status="completed",

                        completed_at__isnull=False

                    )

                    | (

                        ~models.Q(status="completed")

                        & models.Q(
                            completed_at__isnull=True
                        )

                    )

                ),

                name="farm_task_valid_completion"

            ),

            models.CheckConstraint(

                condition=models.Q(

                    status__in=[

                        "pending",

                        "completed",

                        "cancelled"

                    ]

                ),

                name="farm_task_valid_status"

            )

        ]


    def clean(self):

        super().clean()

        errors = {}

        if (

            self.reminder_date

            and self.scheduled_date

            and self.reminder_date > self.scheduled_date

        ):

            errors["reminder_date"] = (

                "Reminder date cannot be after "
                "the scheduled activity date."

            )

        if self.crop_season_id and self.farmer_id:

            if not CropSeason.objects.filter(

                pk=self.crop_season_id,

                farmer_id=self.farmer_id

            ).exists():

                errors["crop_season"] = (

                    "Select a crop season from your own account."

                )

        if (

            self.status == self.Status.PENDING

            and self.activity_type in [

                self.ActivityType.FERTILIZER,

                self.ActivityType.PESTICIDE_SPRAY

            ]

            and not self.crop_season_id

        ):

            errors["crop_season"] = (

                "Select a crop season for this activity."

            )

        if errors:

            raise ValidationError(errors)


    def __str__(self):

        return (

            f"{self.title} - "

            f"{self.scheduled_date}"

        )
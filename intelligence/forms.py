from django import forms

import json

from django.conf import settings
from .services.yield_service import load_yield_config
from .services.fertilizer_service import (
    SOIL_TYPES,
    CROP_TYPES
)
from django import forms

from PIL import Image

from intelligence.services.quality_service import (
    get_supported_produce
)
from datetime import date

from decimal import Decimal

from .services.price_service import (

    get_price_choices,

    load_price_config

)
from .services.export_service import (

    get_export_commodities,

    get_export_years

)
from intelligence.services.irrigation_service import (
    get_irrigation_options
)
FIELDS = [

    ("nitrogen", "Nitrogen (N)", "kg/ha", 0, 140),

    ("phosphorus", "Phosphorus (P)", "kg/ha", 5, 145),

    ("potassium", "Potassium (K)", "kg/ha", 5, 205),

    ("temperature", "Temperature", "\u00b0C", 8, 44),

    ("humidity", "Humidity", "%", 14, 100),

    ("ph", "Soil pH", "", 3.5, 9.9),

    ("rainfall", "Rainfall", "mm/month", 20, 300),

]


class CropRecommendationForm(forms.Form):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for name, label, unit, minimum, maximum in FIELDS:

            self.fields[name] = forms.FloatField(

                label=f"{label} ({unit})" if unit else label,

                min_value=minimum,

                max_value=maximum,

                help_text=(
                    f"Accepted range: {minimum} to {maximum}"
                ),

                widget=forms.NumberInput(attrs={

                    "class": "form-control",

                    "placeholder": f"Enter {label}",

                    "step": "any",

                    "min": minimum,

                    "max": maximum,

                })
            )
class DiseaseUploadForm(forms.Form):

    image = forms.ImageField(

        label="Upload Crop Leaf Image",

        widget=forms.ClearableFileInput(attrs={

            "class": "form-control",

            "accept": "image/jpeg,image/png,image/webp",

            "id": "leafImage"

        })
    )

    def clean_image(self):

        image = self.cleaned_data["image"]

        if image.size > 8 * 1024 * 1024:

            raise forms.ValidationError(

                "Image size must not exceed 8 MB."
            )

        return image

FERTILIZER_INPUT_FIELDS = {

    "temperature": "Temperature",

    "humidity": "Humidity",

    "moisture": "Moisture",

    "nitrogen": "Nitrogen",

    "phosphorus": "Phosphorus",

    "potassium": "Potassium"

}


class FertilizerRecommendationForm(forms.Form):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        config_path = (

            settings.BASE_DIR

            / "ml_models"

            / "fertilizer_recommendation"

            / "fertilizer_input_ranges.json"

        )

        with open(

            config_path,

            encoding="utf-8"

        ) as file:

            config = json.load(file)

        self.dataset_records = config[
            "dataset_records"
        ]

        input_ranges = config["input_ranges"]

        for name, feature in FERTILIZER_INPUT_FIELDS.items():

            limits = input_ranges[feature]

            minimum = limits["minimum"]

            maximum = limits["maximum"]

            self.fields[name] = forms.FloatField(

                label=feature,

                min_value=minimum,

                max_value=maximum,

                help_text=(
                    f"Dataset range: "
                    f"{minimum:g} to {maximum:g}"
                ),

                widget=forms.NumberInput(

                    attrs={

                        "class": "form-control",

                        "placeholder": f"Enter {feature}",

                        "step": "any",

                        "min": minimum,

                        "max": maximum

                    }

                )

            )

        self.fields["soil_type"] = forms.ChoiceField(

            label="Soil Type",

            choices=[

                ("", "Select soil type")

            ] + [

                (value, value)

                for value in SOIL_TYPES

            ],

            widget=forms.Select(

                attrs={
                    "class": "form-select"
                }

            )

        )

        self.fields["crop_type"] = forms.ChoiceField(

            label="Crop Type",

            choices=[

                ("", "Select crop type")

            ] + [

                (value, value)

                for value in CROP_TYPES

            ],

            widget=forms.Select(

                attrs={
                    "class": "form-select"
                }

            )

        )

    def model_values(self):

        values = {

            feature: self.cleaned_data[name]

            for name, feature

            in FERTILIZER_INPUT_FIELDS.items()

        }

        values["Soil Type"] = (
            self.cleaned_data["soil_type"]
        )

        values["Crop Type"] = (
            self.cleaned_data["crop_type"]
        )

        return values
YIELD_NUMERIC_FIELDS = {

    "area": (

        "Area",

        "Reported Cultivated Area"

    ),

    "annual_rainfall": (

        "Annual_Rainfall",

        "Annual Rainfall"

    ),

    "fertilizer_per_ha": (

        "Fertilizer_per_ha",

        "Fertilizer per Hectare"

    ),

    "pesticide_per_ha": (

        "Pesticide_per_ha",

        "Pesticide per Hectare"

    )

}


class YieldPredictionForm(forms.Form):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.config = load_yield_config()

        categories = self.config["categories"]

        self.combinations = self.config[

            "supported_combinations"

        ]

        # Crop dropdown

        self.fields["crop"] = forms.ChoiceField(

            label="Select Crop",

            choices=[

                ("", "Select crop")

            ] + [

                (value, value)

                for value in categories["Crop"]

            ],

            widget=forms.Select(

                attrs={
                    "class": "form-select"
                }

            )

        )

        # State dropdown

        self.fields["state"] = forms.ChoiceField(

            label="Select State",

            choices=[

                ("", "Select state")

            ] + [

                (value, value)

                for value in categories["State"]

            ],

            widget=forms.Select(

                attrs={
                    "class": "form-select"
                }

            )

        )

        # Season dropdown

        self.fields["season"] = forms.ChoiceField(

            label="Growing Season",

            choices=[

                ("", "Select season")

            ] + [

                (value, value)

                for value in categories["Season"]

            ],

            widget=forms.Select(

                attrs={
                    "class": "form-select"
                }

            )

        )

        # Historical year dropdown

        years = range(

            self.config["minimum_year"],

            self.config["maximum_year"] + 1

        )

        self.fields["crop_year"] = forms.TypedChoiceField(

            label="Historical Crop Year",

            coerce=int,

            choices=[

                ("", "Select year")

            ] + [

                (year, str(year))

                for year in reversed(list(years))

            ],

            widget=forms.Select(

                attrs={
                    "class": "form-select"
                }

            )

        )

        # Numeric fields

        for name, (feature, label) in YIELD_NUMERIC_FIELDS.items():

            limits = self.config["numeric_ranges"][feature]

            minimum = limits["minimum"]

            maximum = limits["maximum"]

            self.fields[name] = forms.FloatField(

                label=label,

                min_value=minimum,

                max_value=maximum,

                help_text=(

                    f"Dataset range: "

                    f"{minimum:.6g} to {maximum:.6g}"

                ),

                widget=forms.NumberInput(

                    attrs={

                        "class": "form-control",

                        "placeholder": f"Enter {label}",

                        "step": "any"

                    }

                )

            )

    def clean(self):

        cleaned_data = super().clean()

        crop = cleaned_data.get("crop")

        state = cleaned_data.get("state")

        season = cleaned_data.get("season")

        year = cleaned_data.get("crop_year")

        if not all([crop, state, season, year]):

            return cleaned_data

        combination = next(

            (

                item

                for item in self.combinations

                if (

                    item["crop"] == crop

                    and item["state"] == state

                    and item["season"] == season

                )

            ),

            None

        )

        if combination is None:

            raise forms.ValidationError(

                "No historical data is available for "
                "this crop, state and season combination."

            )

        if year not in combination["years"]:

            self.add_error(

                "crop_year",

                "Historical data is unavailable for this year."

            )

        # Validate combination-specific numeric ranges.

        for name, (feature, label) in YIELD_NUMERIC_FIELDS.items():

            value = cleaned_data.get(name)

            if value is None:

                continue

            limits = combination["ranges"][feature]

            minimum = limits["minimum"]

            maximum = limits["maximum"]

            tolerance = 1e-9 * max(

                1,

                abs(minimum),

                abs(maximum)

            )

            if not (

                minimum - tolerance

                <= value

                <= maximum + tolerance

            ):

                self.add_error(

                    name,

                    f"Observed range for this combination: "
                    f"{minimum:.6g} to {maximum:.6g}"

                )

        return cleaned_data

    def model_values(self):

        return {

            "Crop": self.cleaned_data["crop"],

            "State": self.cleaned_data["state"],

            "Season": self.cleaned_data["season"],

            "Crop_Year": self.cleaned_data["crop_year"],

            "Area": self.cleaned_data["area"],

            "Annual_Rainfall": self.cleaned_data[
                "annual_rainfall"
            ],

            "Fertilizer_per_ha": self.cleaned_data[
                "fertilizer_per_ha"
            ],

            "Pesticide_per_ha": self.cleaned_data[
                "pesticide_per_ha"
            ]

        }
class PriceForecastForm(forms.Form):

    commodity = forms.ChoiceField(

        label="Select Crop"

    )

    district = forms.ChoiceField(

        label="Select District"

    )

    market = forms.ChoiceField(

        label="Select Mandi"

    )

    variety = forms.ChoiceField(

        label="Select Variety"

    )

    grade = forms.ChoiceField(

        label="Select Grade"

    )

    current_price = forms.DecimalField(

        label="Current Modal Price",

        max_digits=12,

        decimal_places=2,

        min_value=Decimal("0.01"),

        widget=forms.NumberInput(attrs={

            "class": "form-control",

            "placeholder": "Enter latest verified mandi price",

            "step": "0.01",

            "min": "0.01"

        }),

        help_text="Enter the price using the same measurement unit as the historical dataset."

    )

    price_date = forms.DateField(

        label="Price Observation Date",

        widget=forms.DateInput(attrs={

            "class": "form-control",

            "type": "date"

        }, format="%Y-%m-%d")

    )

    horizon_days = forms.TypedChoiceField(

        label="Forecast Period",

        coerce=int,

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        config = load_price_config()

        self.fields["commodity"].choices = [

            ("", "Choose crop")

        ] + [

            (crop, crop.title())

            for crop in config["supported_crops"]

        ]

        self.fields["horizon_days"].choices = [

            ("", "Choose forecast period")

        ] + [

            (

                horizon,

                f"{horizon} Day" if horizon == 1

                else f"{horizon} Days"

            )

            for horizon in config["horizons"]

        ]

        fields = [

            "commodity",

            "district",

            "market",

            "variety",

            "grade"

        ]

        selected = {}

        for field in fields:

            if self.is_bound:

                value = self.data.get(

                    self.add_prefix(field),

                    ""

                )

            else:

                value = self.initial.get(

                    field,

                    ""

                )

            if field != "commodity":

                choices = get_price_choices(

                    field,

                    **selected

                )

                self.fields[field].choices = [

                    ("", f"Choose {field}")

                ] + [

                    (item, item.title())

                    for item in choices

                ]

            selected[field] = value

            self.fields[field].widget.attrs.update({

                "class": "form-select"

            })

        self.fields["price_date"].widget.attrs[

            "max"

        ] = date.today().isoformat()

    def clean_price_date(self):

        price_date = self.cleaned_data["price_date"]

        if price_date > date.today():

            raise forms.ValidationError(

                "Price observation date cannot be in the future."

            )

        return price_date
class ExportForecastForm(forms.Form):

    commodity = forms.ChoiceField(

        label="Select Commodity",

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    forecast_year = forms.TypedChoiceField(

        label="Forecast Year",

        coerce=int,

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["commodity"].choices = [

            ("", "Choose commodity")

        ] + get_export_commodities()

        self.fields["forecast_year"].choices = [

            ("", "Choose forecast year")

        ] + [

            (year, str(year))

            for year in get_export_years()

        ]
class CropQualityForm(forms.Form):

    selected_crop = forms.ChoiceField(

        label="Select fruit or vegetable",

        widget=forms.Select(attrs={

            "class": "form-select",

            "id": "selectedCrop"

        })

    )

    image = forms.FileField(

        label="Upload produce image",

        widget=forms.ClearableFileInput(attrs={

            "class": "form-control",

            "accept": "image/jpeg,image/png,image/webp",

            "id": "qualityImage"

        })

    )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["selected_crop"].choices = [

            ("", "Select produce")

        ] + get_supported_produce()

    def clean_image(self):

        uploaded_image = self.cleaned_data["image"]

        max_size = 5 * 1024 * 1024

        if uploaded_image.size > max_size:

            raise forms.ValidationError(
                "Image size must not exceed 5 MB."
            )

        try:

            with Image.open(uploaded_image) as image:

                if image.format not in [

                    "JPEG",

                    "PNG",

                    "WEBP"

                ]:

                    raise forms.ValidationError(
                        "Only JPG, PNG and WEBP images are supported."
                    )

                if image.width * image.height > 25_000_000:

                    raise forms.ValidationError(
                        "Image resolution is too large."
                    )

                image.verify()

        except (
            OSError,
            SyntaxError,
            ValueError,
            Image.DecompressionBombError
        ):

            raise forms.ValidationError(
                "Please upload a valid image."
            )

        finally:

            uploaded_image.seek(0)

        return uploaded_image
class NutrientUploadForm(forms.Form):

    image = forms.FileField(

        label="Upload Maize Leaf Image",

        widget=forms.ClearableFileInput(attrs={

            "class": "form-control",

            "accept": "image/jpeg,image/png",

            "id": "qualityImage"

        })

    )

    confirm_maize = forms.BooleanField(

        required=True,

        label="I confirm that this image contains a maize leaf.",

        widget=forms.CheckboxInput(attrs={

            "class": "form-check-input"

        })

    )

    confirm_research = forms.BooleanField(

        required=True,

        label=(
            "I understand that this is an experimental "
            "prediction, not a confirmed diagnosis."
        ),

        widget=forms.CheckboxInput(attrs={

            "class": "form-check-input"

        })

    )

    def clean_image(self):

        uploaded_image = self.cleaned_data["image"]

        if uploaded_image.size > 5 * 1024 * 1024:

            raise forms.ValidationError(
                "Image size must not exceed 5 MB."
            )

        try:

            with Image.open(uploaded_image) as image:

                if image.format not in ["JPEG", "PNG"]:

                    raise forms.ValidationError(
                        "Only JPG and PNG images are supported."
                    )

                if image.width * image.height > 25_000_000:

                    raise forms.ValidationError(
                        "Image resolution is too large."
                    )

                image.verify()

        except (

            OSError,

            SyntaxError,

            ValueError,

            Image.DecompressionBombError

        ):

            raise forms.ValidationError(
                "Please upload a valid image."
            )

        finally:

            uploaded_image.seek(0)

        return uploaded_image
class IrrigationPlanForm(forms.Form):

    crop = forms.ChoiceField(
        label="Select Crop"
    )

    district = forms.ChoiceField(
        label="Select District"
    )

    soil_type = forms.ChoiceField(
        label="Soil Type"
    )

    planting_date = forms.DateField(

        label="Historical Planting Date",

        widget=forms.DateInput(attrs={

            "type": "date",

            "class": "form-control"

        }),

        initial="2024-10-01"

    )


    area_acres = forms.FloatField(

        label="Farm Area (Acres)",

        min_value=0.01,

        initial=1

    )


    # Crop growth stages

    initial_days = forms.IntegerField(

        label="Initial Stage (Days)",

        min_value=1,

        initial=20

    )

    development_days = forms.IntegerField(

        label="Development Stage (Days)",

        min_value=1,

        initial=35

    )

    mid_days = forms.IntegerField(

        label="Mid-season Stage (Days)",

        min_value=1,

        initial=40

    )

    late_days = forms.IntegerField(

        label="Late-season Stage (Days)",

        min_value=1,

        initial=30

    )


    # Soil properties

    field_capacity = forms.FloatField(

        label="Measured Field Capacity (%)",

        min_value=0,

        max_value=100,

        required=False

    )

    wilting_point = forms.FloatField(

        label="Measured Wilting Point (%)",

        min_value=0,

        max_value=100,

        required=False

    )

    initial_moisture = forms.FloatField(

        label="Initial Soil Moisture (%)",

        min_value=0,

        max_value=100,

        initial=24

    )


    # Root parameters

    initial_root_depth = forms.FloatField(

        label="Initial Root Depth (m)",

        min_value=0.01,

        initial=0.25

    )

    maximum_root_depth = forms.FloatField(

        label="Maximum Root Depth (m)",

        min_value=0.01,

        required=False,

        help_text=(
            "Leave blank to use the crop reference value."
        )

    )


    # Irrigation system parameters

    efficiency = forms.FloatField(

        label="Irrigation Efficiency (%)",

        min_value=0.01,

        max_value=100,

        initial=85

    )

    daily_capacity_litres = forms.FloatField(

        label="Maximum Daily Water Supply (Litres)",

        min_value=1,

        initial=50000

    )

    runoff_fraction = forms.FloatField(

        label="Estimated Runoff (%)",

        min_value=0,

        max_value=100,

        initial=10

    )


    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)


        options = get_irrigation_options()


        self.fields["crop"].choices = options["crops"]

        self.fields["district"].choices = options["districts"]

        self.fields["soil_type"].choices = options["soils"]


        self.fields["crop"].initial = "maize"

        if "pune" in dict(options["districts"]):

            self.fields["district"].initial = "pune"

        self.fields["soil_type"].initial = "silt"


        for name, field in self.fields.items():

            if isinstance(field, forms.ChoiceField):

                field.widget.attrs.update({

                    "class": "form-select"

                })

            else:

                field.widget.attrs.update({

                    "class": "form-control"

                })

            if isinstance(field, forms.FloatField):

                field.widget.attrs["step"] = "any"


        self.fields["planting_date"].widget.attrs.update({

            "min": options["first_date"],

            "max": options["last_date"]

        })


    def clean(self):

        cleaned_data = super().clean()


        soil_type = cleaned_data.get(
            "soil_type"
        )


        if soil_type == "custom":

            fc = cleaned_data.get(
                "field_capacity"
            )

            wp = cleaned_data.get(
                "wilting_point"
            )

            moisture = cleaned_data.get(
                "initial_moisture"
            )


            if fc is None:

                self.add_error(

                    "field_capacity",

                    "Measured field capacity is required."

                )


            if wp is None:

                self.add_error(

                    "wilting_point",

                    "Measured wilting point is required."

                )


            if fc is not None and wp is not None:

                if fc <= wp:

                    self.add_error(

                        "field_capacity",

                        "Field capacity must exceed wilting point."

                    )

                if moisture is not None:

                    if not wp <= moisture <= fc:

                        self.add_error(

                            "initial_moisture",

                            "Initial moisture must be between wilting point and field capacity."

                        )


        return cleaned_data


    def get_simulation_inputs(self):

        data = self.cleaned_data

        custom_soil = data["soil_type"] == "custom"

        return {

            "crop": data["crop"],

            "district": data["district"],

            "planting_date": data["planting_date"],

            "growth_stages": [

                data["initial_days"],

                data["development_days"],

                data["mid_days"],

                data["late_days"]

            ],

            "soil_type": data["soil_type"],

            "initial_moisture": data["initial_moisture"] / 100,

            "initial_root_depth": data["initial_root_depth"],

            "maximum_root_depth": data["maximum_root_depth"],

            "area_acres": data["area_acres"],

            "efficiency": data["efficiency"] / 100,

            "daily_capacity_litres": data["daily_capacity_litres"],

            "runoff_fraction": data["runoff_fraction"] / 100,

            "field_capacity": (

                data["field_capacity"] / 100

                if custom_soil

                else None

            ),

            "wilting_point": (

                data["wilting_point"] / 100

                if custom_soil

                else None

            )

        }
class SoilClassificationForm(forms.Form):

    sand_pct = forms.FloatField(

        label="Sand Percentage (%)",

        min_value=0,

        max_value=100,

        widget=forms.NumberInput(attrs={

            "class": "form-control",

            "placeholder": "Enter sand percentage",

            "step": "any",

            "id": "sandInput"

        })

    )

    silt_pct = forms.FloatField(

        label="Silt Percentage (%)",

        min_value=0,

        max_value=100,

        widget=forms.NumberInput(attrs={

            "class": "form-control",

            "placeholder": "Enter silt percentage",

            "step": "any",

            "id": "siltInput"

        })

    )

    clay_pct = forms.FloatField(

        label="Clay Percentage (%)",

        min_value=0,

        max_value=100,

        widget=forms.NumberInput(attrs={

            "class": "form-control",

            "placeholder": "Enter clay percentage",

            "step": "any",

            "id": "clayInput"

        })

    )


    def clean(self):

        cleaned_data = super().clean()


        sand = cleaned_data.get("sand_pct")

        silt = cleaned_data.get("silt_pct")

        clay = cleaned_data.get("clay_pct")


        if None in [sand, silt, clay]:

            return cleaned_data


        total = sand + silt + clay


        if abs(total - 100) > 1:

            raise forms.ValidationError(

                f"Your soil percentages total {total:.2f}%. "

                "The total should be 100%, with a maximum "

                "rounding difference of 1%."

            )


        return cleaned_data
class WeedDetectionForm(forms.Form):

    image = forms.FileField(

        label="Upload Field Image",

        widget=forms.ClearableFileInput(

            attrs={

                "class": "form-control",

                "accept": ".jpg,.jpeg,.png,.webp",

                "id": "weedImage"

            }

        ),

        help_text="JPG, PNG or WEBP. Maximum 5 MB."

    )

    research_consent = forms.BooleanField(

        required=True,

        label=(

            "I understand that this model provides "

            "experimental weed detections."

        ),

        widget=forms.CheckboxInput(

            attrs={"class": "form-check-input"}

        )

    )

    def clean_image(self):

        image = self.cleaned_data["image"]

        if image.size > 5 * 1024 * 1024:

            raise forms.ValidationError(

                "Image size must be below 5 MB."

            )

        return image
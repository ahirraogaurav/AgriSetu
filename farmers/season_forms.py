from django import forms

from .crop_varieties import CROP_VARIETIES
from .models import CropSeason
from .crop_choices import get_crop_choices

class CropSeasonForm(forms.ModelForm):

    class Meta:

        model = CropSeason

        fields = [

            "crop_name",

            "variety",

            "season_type",

            "field_name",

            "area_acres",

            "sowing_date",

            "expected_harvest_date",

            "actual_harvest_date",

            "status",

            "notes"

        ]

        widgets = {

            "crop_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Example: Wheat"
            }),

            "variety": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Crop variety"
            }),

            "season_type": forms.Select(attrs={
                "class": "form-select"
            }),

            "field_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Example: Field 1"
            }),

            "area_acres": forms.NumberInput(attrs={
                "class": "form-control",
                "placeholder": "Example: 2.50",
                "step": "0.01",
                "min": "0.01"
            }),

            "sowing_date": forms.DateInput(

                format="%Y-%m-%d",

                attrs={
                    "class": "form-control",
                    "type": "date"
                }

            ),

            "expected_harvest_date": forms.DateInput(

                format="%Y-%m-%d",

                attrs={
                    "class": "form-control",
                    "type": "date"
                }

            ),

            "actual_harvest_date": forms.DateInput(

                format="%Y-%m-%d",

                attrs={
                    "class": "form-control",
                    "type": "date"
                }

            ),

            "status": forms.Select(attrs={
                "class": "form-select"
            }),

            "notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Additional crop details..."
            })

        }

        labels = {

            "crop_name": "Crop Name",

            "variety": "Crop Variety",

            "season_type": "Growing Season",

            "field_name": "Field / Plot Name",

            "area_acres": "Land Area (Acres)",

            "sowing_date": "Planned / Actual Sowing Date",

            "expected_harvest_date": "Expected Harvest Date",

            "actual_harvest_date": "Actual Harvest Date",

            "status": "Crop Status",

            "notes": "Additional Notes"

        }


    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["actual_harvest_date"].help_text = (

            "Complete this field only when status "
            "is Harvested."

        )

        self.fields["expected_harvest_date"].help_text = (

            "Enter your estimated harvest date, if known."

        )
        current_crop = self.initial.get(
            "crop_name", ""
        )

        self.fields["crop_name"] = forms.ChoiceField(

            label="Select Crop",

            choices=get_crop_choices(current_crop),

            required=True,

            widget=forms.Select(attrs={

                "class": "form-select"

            })

        )
        self.crop_variety_options = CROP_VARIETIES

        self.fields["variety"].widget = forms.TextInput(

            attrs={

                "class": "form-control",

                "list": "crop-variety-options",

                "placeholder": "Select or enter crop variety",

                "autocomplete": "off",

            }

        )

class CropSeasonFilterForm(forms.Form):

    q = forms.CharField(

        required=False,

        max_length=100,

        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Search crop or field..."
        })

    )

    season_type = forms.ChoiceField(

        required=False,

        choices=[
            ("", "All Seasons"),
            *CropSeason.SeasonType.choices
        ],

        widget=forms.Select(attrs={
            "class": "form-select"
        })

    )

    status = forms.ChoiceField(

        required=False,

        choices=[
            ("", "All Statuses"),
            *CropSeason.Status.choices
        ],

        widget=forms.Select(attrs={
            "class": "form-select"
        })

    )
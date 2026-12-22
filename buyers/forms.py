from django import forms

from accounts.location_forms import LocationProfileForm

from farmers.crop_choices import CROPS

from .models import BuyerProfile


class BuyerProfileForm(LocationProfileForm):

    interested_crops = forms.MultipleChoiceField(

        label="Interested Crops",

        required=False,

        widget=forms.CheckboxSelectMultiple

    )

    other_crops = forms.CharField(

        label="Enter other crops",

        required=False,

        max_length=250,

        widget=forms.TextInput(attrs={

            "class": "form-control",

            "placeholder": "Enter crop names separated by commas"

        })

    )

    class Meta:

        model = BuyerProfile

        fields = [

            "state",
            "other_state",

            "district",
            "other_district",

            "village",
            "other_village",

            "interested_crops",
            "other_crops",

            "business_name",
            "business_address",
            "description"

        ]

        widgets = {

            "business_name": forms.TextInput(attrs={

                "class": "form-control",

                "placeholder": "Enter business name"

            }),

            "business_address": forms.Textarea(attrs={

                "class": "form-control",

                "rows": 3,

                "placeholder": "Enter business address"

            }),

            "description": forms.Textarea(attrs={

                "class": "form-control",

                "rows": 4,

                "placeholder": "Describe your crop requirements"

            })

        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        crop_options = sorted(
            set(CROPS),
            key=str.lower
        )

        self.fields["interested_crops"].choices = (

            [(crop, crop) for crop in crop_options]

            + [(self.OTHER, "Other")]

        )

        if not self.is_bound:

            existing = [

                crop.strip()

                for crop in (
                    self.instance.interested_crops or ""
                ).split(",")

                if crop.strip()

            ]

            crop_lookup = {

                crop.casefold(): crop

                for crop in crop_options

            }

            selected = []

            custom = []

            for crop in existing:

                if crop.casefold() in crop_lookup:

                    selected.append(
                        crop_lookup[crop.casefold()]
                    )

                else:

                    custom.append(crop)

            if custom:

                selected.append(self.OTHER)

            self.initial["interested_crops"] = selected

            self.initial["other_crops"] = ", ".join(custom)

    def clean(self):

        cleaned = super().clean()

        crops = cleaned.get("interested_crops")

        if crops is None:

            return cleaned

        if self.OTHER in crops:

            crops = [

                crop for crop in crops

                if crop != self.OTHER

            ]

            custom = [

                crop.strip()

                for crop in cleaned.get(
                    "other_crops", ""
                ).split(",")

                if crop.strip()

            ]

            if not custom:

                self.add_error(
                    "other_crops",
                    "Please enter your crop names."
                )

            crops.extend(custom)

        unique_crops = {}

        for crop in crops:

            unique_crops.setdefault(
                crop.casefold(),
                crop
            )

        crop_text = ", ".join(
            unique_crops.values()
        )

        if len(crop_text) > 250:

            self.add_error(
                "interested_crops",
                "Selected crop names are too long."
            )

        else:

            cleaned["interested_crops"] = crop_text

        return cleaned
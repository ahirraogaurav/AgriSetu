from django import forms

from django.core.files.uploadedfile import UploadedFile

from accounts.models import CustomUser

from django import forms

from .models import FarmerProfile
from .crop_choices import CROPS

from .location_service import (
    get_states,
    get_districts,
    get_villages
)

class UserProfileForm(forms.ModelForm):

    class Meta:

        model = CustomUser

        fields = (

            'first_name',

            'last_name',

            

            'phone',

            'profile_image',

        )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for field in self.fields.values():

            field.widget.attrs.update({
                'class': 'form-control'
            })

    def clean_profile_image(self):

        image = self.cleaned_data.get('profile_image')

        if isinstance(image, UploadedFile):

            if image.size > 2 * 1024 * 1024:

                raise forms.ValidationError(

                    "Profile image must be smaller than 2 MB."

                )

            if image.image.format not in [
                'JPEG', 'PNG', 'WEBP'
            ]:

                raise forms.ValidationError(

                    "Please upload a JPG, PNG or WEBP image."

                )

        return image


class FarmerProfileForm(forms.ModelForm):

    OTHER = "__other__"

    state = forms.ChoiceField(
        required=False,
        widget=forms.Select(
            attrs={"class": "form-select"}
        )
    )

    other_state = forms.CharField(
        required=False,
        max_length=100,
        label="Enter state name",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter your state"
        })
    )

    district = forms.ChoiceField(
        required=False,
        widget=forms.Select(
            attrs={"class": "form-select"}
        )
    )

    other_district = forms.CharField(
        required=False,
        max_length=100,
        label="Enter district name",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter your district"
        })
    )

    village = forms.ChoiceField(
        required=False,
        widget=forms.Select(
            attrs={"class": "form-select"}
        )
    )

    other_village = forms.CharField(
        required=False,
        max_length=100,
        label="Enter village name",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter your village"
        })
    )

    crops_grown = forms.MultipleChoiceField(
        required=False,
        widget=forms.CheckboxSelectMultiple
    )

    other_crops = forms.CharField(
        required=False,
        max_length=250,
        label="Enter other crops",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Example: Muskmelon, Broccoli"
        })
    )

    class Meta:

        model = FarmerProfile

        fields = [
            "state",
            "other_state",
            "district",
            "other_district",
            "village",
            "other_village",
            "farm_size_acres",
            "crops_grown",
            "other_crops",
            "irrigation_method"
        ]

        widgets = {

            "farm_size_acres": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter farm size in acres"
                }
            ),

            "irrigation_method": forms.Select(
                attrs={"class": "form-select"}
            )
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        def configure_location(field, options):

            options = list(options)

            self.fields[field].choices = (

                [("", f"Select {field.title()}")]

                + [(name, name) for name in options]

                + [(self.OTHER, "Other")]
            )

            if self.is_bound:

                return self.data.get(
                    self.add_prefix(field), ""
                )

            current = self.initial.get(field) or ""

            if current and current not in options:

                self.initial[f"other_{field}"] = current

                self.initial[field] = self.OTHER

            return self.initial.get(field, "")

        # State choices

        state = configure_location(
            "state",
            get_states()
        )

        # District choices

        districts = (

            get_districts(state)

            if state and state != self.OTHER

            else []
        )

        district = configure_location(
            "district",
            districts
        )

        # Village choices

        villages = (

            get_villages(state, district)

            if state and district

            and state != self.OTHER

            and district != self.OTHER

            else []
        )

        configure_location(
            "village",
            villages
        )

        # Crop choices

        crop_options = sorted(
            set(CROPS),
            key=str.lower
        )

        self.fields["crops_grown"].choices = (

            [(crop, crop) for crop in crop_options]

            + [(self.OTHER, "Other")]
        )

        # Restore saved crops

        if not self.is_bound:

            existing_crops = [

                crop.strip()

                for crop in (
                    self.instance.crops_grown or ""
                ).split(",")

                if crop.strip()
            ]

            crop_lookup = {

                crop.lower(): crop

                for crop in crop_options
            }

            selected = []

            custom = []

            for crop in existing_crops:

                if crop.lower() in crop_lookup:

                    selected.append(
                        crop_lookup[crop.lower()]
                    )

                else:

                    custom.append(crop)

            if custom:

                selected.append(self.OTHER)

            self.initial["crops_grown"] = selected

            self.initial["other_crops"] = ", ".join(
                custom
            )

    def clean(self):

        cleaned = super().clean()

        # Save custom location names

        for field in [
            "state",
            "district",
            "village"
        ]:

            if cleaned.get(field) == self.OTHER:

                custom_name = cleaned.get(
                    f"other_{field}", ""
                ).strip()

                if not custom_name:

                    self.add_error(
                        f"other_{field}",
                        f"Please enter your {field} name."
                    )

                else:

                    cleaned[field] = custom_name

        if cleaned.get("district") and not cleaned.get("state"):

            self.add_error(
                "state",
                "Please select your state."
            )

        if cleaned.get("village") and not cleaned.get("district"):

            self.add_error(
                "district",
                "Please select your district."
            )

        # Save multiple crops

        crops = cleaned.get("crops_grown")

        if crops is not None:

            if self.OTHER in crops:

                crops = [

                    crop for crop in crops

                    if crop != self.OTHER
                ]

                custom_crops = [

                    crop.strip()

                    for crop in cleaned.get(
                        "other_crops", ""
                    ).split(",")

                    if crop.strip()
                ]

                if not custom_crops:

                    self.add_error(
                        "other_crops",
                        "Please enter the crop names."
                    )

                crops.extend(custom_crops)

            crops = list(dict.fromkeys(crops))

            crop_text = ", ".join(crops)

            if len(crop_text) > 250:

                self.add_error(
                    "crops_grown",
                    "Selected crop names are too long."
                )

            else:

                cleaned["crops_grown"] = crop_text

        return cleaned
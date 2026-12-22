from django import forms

from django.utils import timezone

from .models import FarmDiaryEntry, CropSeason


class FarmDiaryEntryForm(forms.ModelForm):

    class Meta:

        model = FarmDiaryEntry

        fields = [

            "title",

            "activity_type",

            "activity_date",

            "crop_season",

            "crop_name",

            "field_name",

            "notes"

        ]

        widgets = {

            "title": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Example: Wheat irrigation"
            }),

            "activity_type": forms.Select(attrs={
                "class": "form-select"
            }),

            "activity_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={
                    "class": "form-control",
                    "type": "date"
                }
            ),

            "crop_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Example: Wheat"
            }),

            "field_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Example: Field 1"
            }),

            "notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": (
                    "Record activity details, observations "
                    "or important information..."
                )
            }),
                        "crop_season": forms.Select(attrs={

                "class": "form-select"

            }),

        }

        labels = {

            "title": "Activity Title",

            "activity_type": "Activity Type",

            "activity_date": "Activity Date",

            "crop_name": "Crop Name",

            "field_name": "Field / Plot Name",

            "notes": "Activity Notes",

            "crop_season": "Related Crop Season",

        }


    def __init__(self, *args, farmer, **kwargs):

        super().__init__(*args, **kwargs)

        if (

            self.instance.pk

            and self.instance.farmer_id != farmer.pk

        ):

            raise ValueError(

                "Cannot edit another farmer's diary entry."

            )

        self.instance.farmer = farmer

        self.fields["crop_season"].queryset = (

            CropSeason.objects.filter(

                farmer=farmer

            )

        )

        self.fields["crop_season"].empty_label = (

            "No crop season selected"

        )

        self.fields["activity_date"].widget.attrs["max"] = (

            timezone.localdate().isoformat()

        )

        self.fields["notes"].help_text = (

            "Maximum 2,000 characters."

        )

class FarmDiaryFilterForm(forms.Form):

    q = forms.CharField(

        required=False,

        max_length=100,

        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Search diary entries..."
        })

    )

    activity_type = forms.ChoiceField(

        required=False,

        choices=[
            ("", "All Activities"),
            *FarmDiaryEntry.ActivityType.choices
        ],

        widget=forms.Select(attrs={
            "class": "form-select"
        })

    )

    date_from = forms.DateField(

        required=False,

        widget=forms.DateInput(
            format="%Y-%m-%d",
            attrs={
                "class": "form-control",
                "type": "date"
            }
        )

    )

    date_to = forms.DateField(

        required=False,

        widget=forms.DateInput(
            format="%Y-%m-%d",
            attrs={
                "class": "form-control",
                "type": "date"
            }
        )

    )


    def clean(self):

        cleaned_data = super().clean()

        date_from = cleaned_data.get("date_from")

        date_to = cleaned_data.get("date_to")

        if (
            date_from
            and date_to
            and date_from > date_to
        ):

            raise forms.ValidationError(
                "Start date cannot be after the end date."
            )

        return cleaned_data
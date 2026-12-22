from django import forms

from django.db.models import F

from .models import CropSeason


class CropSeasonChoiceField(forms.ModelChoiceField):

    def label_from_instance(self, obj):

        return (
            f"{obj.crop_name} - "
            f"{obj.variety or 'Variety not specified'} - "
            f"{obj.sowing_date:%d %b %Y}"
        )


class CropScheduleForm(forms.Form):

    crop_season = CropSeasonChoiceField(

        queryset=CropSeason.objects.none(),

        label="Select Crop Season",

        empty_label="Select your crop",

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    preparation_days = forms.IntegerField(

        label="Land Preparation Days Before Sowing",

        min_value=1,

        max_value=90,

        initial=14,

        widget=forms.NumberInput(attrs={

            "class": "form-control"

        })

    )

    reminder_days = forms.IntegerField(

        label="Reminder Days Before Activity",

        min_value=0,

        max_value=30,

        initial=1,

        widget=forms.NumberInput(attrs={

            "class": "form-control"

        })

    )


    def __init__(self, *args, farmer, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["crop_season"].queryset = (

            CropSeason.objects.filter(

                farmer=farmer,

                status__in=[

                    CropSeason.Status.PLANNED,

                    CropSeason.Status.GROWING,

                ],

                expected_harvest_date__gt=F("sowing_date")

            ).order_by("-sowing_date", "crop_name")

        )
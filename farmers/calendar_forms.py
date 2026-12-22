from django import forms

from django.utils import timezone

from .models import (
    CropSeason,
    FarmCalendarTask
)


class FarmCalendarTaskForm(forms.ModelForm):

    class Meta:

        model = FarmCalendarTask

        fields = [

            "title",

            "activity_type",

            "crop_season",

            "scheduled_date",

            "reminder_date",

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

            "crop_season": forms.Select(attrs={

                "class": "form-select"

            }),

            "scheduled_date": forms.DateInput(

                format="%Y-%m-%d",

                attrs={

                    "class": "form-control",

                    "type": "date"

                }

            ),

            "reminder_date": forms.DateInput(

                format="%Y-%m-%d",

                attrs={

                    "class": "form-control",

                    "type": "date"

                }

            ),

            "notes": forms.Textarea(attrs={

                "class": "form-control",

                "rows": 5,

                "placeholder": (
                    "Enter planned activity details..."
                )

            })

        }

        labels = {

            "title": "Activity Title",

            "activity_type": "Activity Type",

            "crop_season": "Related Crop Season",

            "scheduled_date": "Scheduled Date",

            "reminder_date": "Reminder Date",

            "notes": "Additional Notes"

        }


    def __init__(self, *args, farmer, **kwargs):

        super().__init__(*args, **kwargs)

        if (

            self.instance.pk

            and self.instance.farmer_id != farmer.pk

        ):

            raise ValueError(

                "Cannot edit another farmer's task."

            )

        self.instance.farmer = farmer

        self.fields["crop_season"].queryset = (

            CropSeason.objects.filter(

                farmer=farmer,

                status__in=[

                    CropSeason.Status.PLANNED,

                    CropSeason.Status.GROWING

                ]

            )

        )

        self.fields["crop_season"].empty_label = (

            "General farm activity"

        )

        if not self.instance.pk:

            self.initial.setdefault(

                "scheduled_date",

                timezone.localdate()

            )

        self.fields["crop_season"].help_text = (

            "Required for fertilizer and pesticide tasks."

        )

        self.fields["reminder_date"].help_text = (

            "Choose the date you want to receive a reminder. "
            "Leave empty if no reminder is needed."

        )

        self.fields["notes"].help_text = (

            "Record your planned activity details. "
            "Chemical application decisions must follow "
            "appropriate product instructions and "
            "agricultural guidance."

        )


    def clean_crop_season(self):

        season = self.cleaned_data.get(

            "crop_season"

        )

        if season and season.status not in [

            CropSeason.Status.PLANNED,

            CropSeason.Status.GROWING

        ]:

            raise forms.ValidationError(

                "Select a planned or growing crop season."

            )

        return season
    def clean_scheduled_date(self):

        scheduled_date = self.cleaned_data["scheduled_date"]

        if not 2000 <= scheduled_date.year <= 2100:

            raise forms.ValidationError(

                "Select a scheduled date between "
                "2000 and 2100."

            )

        return scheduled_date


    def clean_reminder_date(self):

        reminder_date = self.cleaned_data.get(

            "reminder_date"

        )

        if (

            reminder_date

            and not 2000 <= reminder_date.year <= 2100

        ):

            raise forms.ValidationError(

                "Select a reminder date between "
                "2000 and 2100."

            )

        return reminder_date


# ==================================================
# MONTHLY CALENDAR FILTER
# ==================================================

class FarmCalendarFilterForm(forms.Form):

    month = forms.DateField(

        input_formats=["%Y-%m"],

        widget=forms.DateInput(

            format="%Y-%m",

            attrs={

                "class": "form-control",

                "type": "month",

                "min": "2000-01",

                "max": "2100-12"

            }

        )

    )

    crop_season = forms.ModelChoiceField(

        queryset=CropSeason.objects.none(),

        required=False,

        empty_label="All Crop Seasons",

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )


    def __init__(self, *args, farmer, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["crop_season"].queryset = (

            CropSeason.objects.filter(

                farmer=farmer

            )

        )


    def clean_month(self):

        month = self.cleaned_data["month"]

        if not 2000 <= month.year <= 2100:

            raise forms.ValidationError(

                "Select a year between 2000 and 2100."

            )

        return month.replace(day=1)
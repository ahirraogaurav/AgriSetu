from django import forms

from .models import CropRequest


class PurchaseRequestFilterForm(forms.Form):

    q = forms.CharField(

        required=False,

        max_length=100,

        label="Search Requests",

        widget=forms.TextInput(attrs={

            "class": "form-control",

            "placeholder": "Crop, farmer or location"

        })

    )

    status = forms.ChoiceField(

        required=False,

        label="Request Status",

        choices=[

            ("", "All Statuses"),

            *CropRequest.Status.choices

        ],

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    date_from = forms.DateField(

        required=False,

        label="From Date",

        widget=forms.DateInput(attrs={

            "type": "date",

            "class": "form-control"

        }, format="%Y-%m-%d")

    )

    date_to = forms.DateField(

        required=False,

        label="To Date",

        widget=forms.DateInput(attrs={

            "type": "date",

            "class": "form-control"

        }, format="%Y-%m-%d")

    )

    sort = forms.ChoiceField(

        required=False,

        label="Sort By",

        choices=[

            ("latest", "Latest Requests"),

            ("oldest", "Oldest Requests"),

            ("quantity_high", "Highest Quantity"),

            ("quantity_low", "Lowest Quantity"),

            ("price_high", "Highest Price per kg"),

            ("price_low", "Lowest Price per kg")

        ],

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    def clean(self):

        cleaned_data = super().clean()

        date_from = cleaned_data.get("date_from")

        date_to = cleaned_data.get("date_to")

        if date_from and date_to and date_from > date_to:

            self.add_error(

                "date_to",

                "The end date must not be before the start date."

            )

        return cleaned_data
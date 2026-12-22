from django import forms

from .models import CropOrder


class CropOrderFilterForm(forms.Form):

    q = forms.CharField(
        required=False,
        max_length=100,
        label="Search Orders",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Order ID, crop or username"
        })
    )

    status = forms.ChoiceField(
        required=False,
        label="Order Status",
        choices=[
            ("", "All Orders"),
            *CropOrder.Status.choices
        ],
        widget=forms.Select(attrs={
            "class": "form-select"
        })
    )

    date_from = forms.DateField(
        required=False,
        label="From Date",
        widget=forms.DateInput(attrs={
            "class": "form-control",
            "type": "date"
        }, format="%Y-%m-%d")
    )

    date_to = forms.DateField(
        required=False,
        label="To Date",
        widget=forms.DateInput(attrs={
            "class": "form-control",
            "type": "date"
        }, format="%Y-%m-%d")
    )

    sort = forms.ChoiceField(
        required=False,
        label="Sort By",
        choices=[
            ("latest", "Latest Orders"),
            ("oldest", "Oldest Orders"),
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
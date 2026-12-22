from django import forms

from marketplace.models import StockMovement


class StockHistoryFilterForm(forms.Form):

    q = forms.CharField(
        required=False,
        max_length=150,
        label="Search Stock History",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Product name, SKU or reason"
        })
    )

    movement_type = forms.ChoiceField(
        required=False,
        label="Movement Type",
        choices=[
            ("", "All Movements"),
            *StockMovement.MovementType.choices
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
            ("latest", "Latest Movements"),
            ("oldest", "Oldest Movements"),
            ("quantity_high", "Highest Quantity"),
            ("quantity_low", "Lowest Quantity")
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
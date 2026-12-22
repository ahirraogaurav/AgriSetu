from datetime import timedelta

from django import forms
from django.utils import timezone


def get_default_sales_parameters():

    today = timezone.localdate()

    return {

        "date_from": (today - timedelta(days=29)).isoformat(),

        "date_to": today.isoformat()

    }


class SellerSalesFilterForm(forms.Form):

    date_from = forms.DateField(

        label="From Date",

        widget=forms.DateInput(

            format="%Y-%m-%d",

            attrs={

                "type": "date",

                "class": "form-control"

            }

        )

    )

    date_to = forms.DateField(

        label="To Date",

        widget=forms.DateInput(

            format="%Y-%m-%d",

            attrs={

                "type": "date",

                "class": "form-control"

            }

        )

    )

    def clean(self):

        cleaned_data = super().clean()

        date_from = cleaned_data.get("date_from")

        date_to = cleaned_data.get("date_to")

        today = timezone.localdate()

        if not date_from or not date_to:

            return cleaned_data

        if date_from > date_to:

            self.add_error(

                "date_to",

                "To date cannot be earlier than from date."

            )

        elif date_to > today:

            self.add_error(

                "date_to",

                "Future dates are not allowed."

            )

        elif (date_to - date_from).days > 365:

            self.add_error(

                "date_to",

                "Select a date range of up to 366 days."

            )

        return cleaned_data
from django import forms

from marketplace.models import ProductOrder, ProductCheckout


class SellerOrderFilterForm(forms.Form):

    SORT_CHOICES = [

        ("latest", "Newest Orders"),

        ("oldest", "Oldest Orders"),

        ("amount_high", "Amount: High to Low"),

        ("amount_low", "Amount: Low to High"),

    ]

    q = forms.CharField(

        required=False,

        max_length=100,

        label="Search Orders",

        widget=forms.TextInput(attrs={

            "class": "form-control",

            "placeholder": "Order number, customer, product or SKU"

        })

    )

    status = forms.ChoiceField(

        required=False,

        label="Order Status",

        choices=[

            ("", "All Statuses"),

            *ProductOrder.Status.choices

        ],

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    fulfillment = forms.ChoiceField(

        required=False,

        label="Collection Method",

        choices=[

            ("", "All Methods"),

            *ProductCheckout._meta.get_field(
                "fulfillment_method"
            ).choices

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

        })

    )

    date_to = forms.DateField(

        required=False,

        label="To Date",

        widget=forms.DateInput(attrs={

            "type": "date",

            "class": "form-control"

        })

    )

    sort = forms.ChoiceField(

        required=False,

        label="Sort By",

        choices=SORT_CHOICES,

        initial="latest",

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

                "To date cannot be earlier than from date."

            )

        return cleaned_data
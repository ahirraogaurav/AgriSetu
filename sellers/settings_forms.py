from django import forms


class SellerPreferenceForm(forms.Form):

    unread_auto_refresh = forms.BooleanField(

        required=False,

        label="Automatic notification refresh",

        widget=forms.CheckboxInput(

            attrs={

                "class": "form-check-input",

                "role": "switch"

            }

        )

    )


class SellerBusinessPreferenceForm(forms.Form):

    seller_default_low_stock_threshold = forms.IntegerField(

        label="Default Low Stock Threshold",

        min_value=0,

        max_value=2147483647,

        required=True,

        widget=forms.NumberInput(

            attrs={

                "class": "form-control",

                "min": "0",

                "step": "1"

            }

        ),

        help_text=(

            "Default low-stock threshold for newly added products."

        )

    )
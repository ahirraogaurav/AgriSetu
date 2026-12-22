from django import forms

from accounts.models import CustomUser


class UserFilterForm(forms.Form):

    q = forms.CharField(

        required=False,

        max_length=100,

        widget=forms.TextInput(attrs={

            "class": "form-control",

            "placeholder": "Search name, username or email"

        })

    )

    role = forms.ChoiceField(

        required=False,

        choices=[

            ("", "All Roles"),

            (CustomUser.Role.FARMER, "Farmer"),

            (CustomUser.Role.BUYER, "Buyer"),

            (CustomUser.Role.SELLER, "Seller"),

        ],

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    status = forms.ChoiceField(

        required=False,

        choices=[

            ("", "All Statuses"),

            ("active", "Active"),

            ("inactive", "Inactive"),

        ],

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )
    verification = forms.ChoiceField(

        required=False,

        choices=[

            ("", "All Verification Statuses"),

            ("verified", "Verified"),

            ("unverified", "Not Verified"),

        ],

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )


class AccountStatusForm(forms.Form):

    action = forms.ChoiceField(

        choices=[

            ("activate", "Activate Account"),

            ("deactivate", "Deactivate Account"),

        ]

    )

    reason = forms.CharField(

        max_length=300,

        required=True,

        strip=True,

        widget=forms.Textarea(attrs={

            "class": "form-control",

            "rows": 3,

            "placeholder": "Enter the reason for this action"

        })

    )
    
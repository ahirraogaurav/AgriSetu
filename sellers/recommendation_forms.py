from django import forms


class SellerRecommendationFilterForm(forms.Form):

    q = forms.CharField(

        required=False,

        max_length=100,

        label="Search Product",

        widget=forms.TextInput(attrs={

            "class": "form-control",

            "placeholder": "Product name, SKU or brand"

        })

    )

    kind = forms.ChoiceField(

        required=False,

        label="Recommendation Type",

        choices=[

            ("", "All Recommendations"),

            ("out_of_stock", "Out of Stock"),

            ("low_stock", "Low Stock"),

            ("growing_demand", "Growing Demand"),

            ("slow_movement", "Products to Review"),

            ("recent_activity", "Recent Order Activity")

        ],

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    priority = forms.ChoiceField(

        required=False,

        label="Priority",

        choices=[

            ("", "All Priorities"),

            ("3", "High Priority"),

            ("2", "Medium Priority"),

            ("1", "Normal Priority")

        ],

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    sort = forms.ChoiceField(

        required=False,

        label="Sort By",

        choices=[

            ("priority", "Highest Priority"),

            ("recent_high", "Highest Recent Demand"),

            ("stock_low", "Lowest Available Stock"),

            ("name", "Product Name")

        ],

        initial="priority",

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )
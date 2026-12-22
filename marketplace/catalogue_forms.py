from decimal import Decimal

from django import forms

from .models import CropListing


class CropCatalogueFilterForm(forms.Form):

    SORT_CHOICES = [

        ("latest", "Latest Listings"),

        ("oldest", "Oldest Listings"),

        ("price_low", "Price: Low to High"),

        ("price_high", "Price: High to Low"),

        ("quantity", "Highest Available Quantity"),

        ("recent_harvest", "Recently Harvested"),

    ]


    q = forms.CharField(

        label="Search Crops",

        required=False,

        max_length=100,

        widget=forms.TextInput(attrs={

            "class": "form-control",

            "type": "search",

            "placeholder": "Crop, variety or location",

        })

    )


    category = forms.ChoiceField(

        required=False,

        choices=[("", "All Categories")]
            + list(CropListing.Category.choices),

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )


    state = forms.ChoiceField(

        required=False,

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )


    district = forms.ChoiceField(

        required=False,

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )


    min_price = forms.DecimalField(

        label="Minimum Price (INR/kg)",

        required=False,

        min_value=Decimal("0.00"),

        max_digits=10,

        decimal_places=2,

        widget=forms.NumberInput(attrs={

            "class": "form-control",

            "placeholder": "No minimum",

            "step": "0.01"

        })

    )


    max_price = forms.DecimalField(

        label="Maximum Price (INR/kg)",

        required=False,

        min_value=Decimal("0.00"),

        max_digits=10,

        decimal_places=2,

        widget=forms.NumberInput(attrs={

            "class": "form-control",

            "placeholder": "No maximum",

            "step": "0.01"

        })

    )


    min_quantity = forms.DecimalField(

        label="Minimum Quantity (kg)",

        required=False,

        min_value=Decimal("0.00"),

        max_digits=12,

        decimal_places=2,

        widget=forms.NumberInput(attrs={

            "class": "form-control",

            "placeholder": "Any quantity",

            "step": "0.01"

        })

    )


    sort = forms.ChoiceField(

        label="Sort By",

        required=False,

        choices=SORT_CHOICES,

        initial="latest",

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )


    def __init__(self, *args, states=None, districts=None, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["state"].choices = [

            ("", "All States")

        ] + [

            (state, state) for state in (states or [])

        ]

        self.fields["district"].choices = [

            ("", "All Districts")

        ] + [

            (district, district) for district in (districts or [])

        ]


    def clean(self):

        cleaned_data = super().clean()

        min_price = cleaned_data.get("min_price")

        max_price = cleaned_data.get("max_price")

        if (

            min_price is not None

            and max_price is not None

            and min_price > max_price

        ):

            self.add_error(

                "max_price",

                "Maximum price must be greater than or equal to minimum price."

            )

        return cleaned_data
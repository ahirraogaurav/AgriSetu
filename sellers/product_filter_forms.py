from decimal import Decimal

from django import forms

from marketplace.models import ProductListing


class SellerProductFilterForm(forms.Form):

    q = forms.CharField(
        required=False,
        max_length=150,
        label="Search Products",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Product name, SKU or brand"
        })
    )

    category = forms.ChoiceField(
        required=False,
        label="Category",
        choices=[
            ("", "All Categories"),
            *ProductListing.Category.choices
        ],
        widget=forms.Select(attrs={
            "class": "form-select"
        })
    )

    status = forms.ChoiceField(
        required=False,
        label="Product Status",
        choices=[
            ("", "All Statuses"),
            *ProductListing.Status.choices
        ],
        widget=forms.Select(attrs={
            "class": "form-select"
        })
    )

    stock = forms.ChoiceField(
        required=False,
        label="Stock Availability",
        choices=[
            ("", "All Stock Levels"),
            ("available", "In Stock"),
            ("low", "Low Stock"),
            ("out", "Out of Stock"),
            ("healthy", "Above Low-Stock Threshold")
        ],
        widget=forms.Select(attrs={
            "class": "form-select"
        })
    )

    min_price = forms.DecimalField(
        required=False,
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.00"),
        label="Minimum Price (INR)",
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "placeholder": "No minimum",
            "step": "0.01"
        })
    )

    max_price = forms.DecimalField(
        required=False,
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.00"),
        label="Maximum Price (INR)",
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "placeholder": "No maximum",
            "step": "0.01"
        })
    )

    sort = forms.ChoiceField(
        required=False,
        label="Sort By",
        choices=[
            ("latest", "Latest Products"),
            ("oldest", "Oldest Products"),
            ("name", "Product Name: A-Z"),
            ("price_low", "Price: Low to High"),
            ("price_high", "Price: High to Low"),
            ("stock_low", "Stock: Low to High"),
            ("stock_high", "Stock: High to Low")
        ],
        widget=forms.Select(attrs={
            "class": "form-select"
        })
    )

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

                "Maximum price must not be less than minimum price."

            )

        return cleaned_data
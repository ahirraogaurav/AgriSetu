from django import forms

from marketplace.models import ProductListing


class InventoryFilterForm(forms.Form):

    q = forms.CharField(
        required=False,
        max_length=150,
        label="Search Inventory",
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
        label="Stock Level",
        choices=[
            ("", "All Stock Levels"),
            ("attention", "Requires Attention"),
            ("low", "Low Stock"),
            ("out", "Out of Stock"),
            ("available", "Sufficient Stock"),
            ("in_stock", "All Products In Stock")
        ],
        widget=forms.Select(attrs={
            "class": "form-select"
        })
    )

    sort = forms.ChoiceField(
        required=False,
        label="Sort By",
        choices=[
            ("stock_low", "Lowest Stock First"),
            ("stock_high", "Highest Stock First"),
            ("value_high", "Highest Stock Value"),
            ("value_low", "Lowest Stock Value"),
            ("name", "Product Name: A-Z"),
            ("latest", "Recently Updated")
        ],
        widget=forms.Select(attrs={
            "class": "form-select"
        })
    )
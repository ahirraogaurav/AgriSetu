from django import forms

from marketplace.models import ProductListing


class DemandProductChoiceField(forms.ModelChoiceField):

    def label_from_instance(self, product):

        return f"{product.product_name} | {product.sku}"


class SellerDemandForecastForm(forms.Form):

    product = DemandProductChoiceField(

        queryset=ProductListing.objects.none(),

        label="Select Product",

        empty_label="Choose a product",

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    def __init__(self, *args, seller, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["product"].queryset = (

            ProductListing.objects.filter(

                seller=seller

            ).order_by(

                "product_name",

                "pk"

            )

        )
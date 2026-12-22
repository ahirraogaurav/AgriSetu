from django import forms

from django.core.validators import RegexValidator

from .models import SellerProfile

from accounts.location_forms import LocationProfileForm
class SellerProfileForm(LocationProfileForm):

    contact_phone = forms.CharField(

        required=False,

        max_length=20,

        validators=[

            RegexValidator(

                regex=r"^\+?[0-9]{10,15}$",

                message="Enter a valid contact number."

            )

        ]

    )

    class Meta:

        model = SellerProfile

        fields = [

    "business_name",

    "business_type",

    "contact_phone",

    "state",

    "other_state",

    "district",

    "other_district",

    "village",

    "other_village",

    "business_address",

    "description"

]

        widgets = {

            "business_address": forms.Textarea(

                attrs={"rows": 3}

            ),

            "description": forms.Textarea(

                attrs={"rows": 4}

            )

        }


    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for name, field in self.fields.items():

            if isinstance(field.widget, forms.Select):

                field.widget.attrs["class"] = "form-select"

            else:

                field.widget.attrs["class"] = "form-control"

        self.fields["business_name"].widget.attrs[
            "placeholder"
        ] = "Enter shop or business name"

        self.fields["contact_phone"].widget.attrs[
            "placeholder"
        ] = "Enter business contact number"

        self.fields["description"].widget.attrs[
            "placeholder"
        ] = "Describe your agricultural business"
        self.fields["business_address"].label = (
        "Store / Business Address"
        )

        self.fields["business_address"].widget.attrs[
            "placeholder"
        ] = "Enter shop number, street and nearby landmark"
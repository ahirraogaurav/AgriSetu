import io
import uuid

from PIL import Image, ImageOps

from django import forms

from django.core.files.base import ContentFile

from django.core.files.uploadedfile import UploadedFile

from .models import CropListing

import re
import uuid

from io import BytesIO

from PIL import Image, ImageOps

from django import forms

from django.core.files.base import ContentFile

from django.core.files.uploadedfile import UploadedFile

from .models import ProductListing
class CropListingForm(forms.ModelForm):
    def clean(self):

        cleaned_data = super().clean()

        status = cleaned_data.get("status")

        quantity = cleaned_data.get("quantity_kg")

        if quantity is not None:

            if status == CropListing.Status.ACTIVE and quantity <= 0:

                self.add_error(

                    "quantity_kg",

                    "Active listings must have available stock."

                )

            if status == CropListing.Status.SOLD_OUT and quantity > 0:

                self.add_error(

                    "status",

                    "A sold-out listing cannot have available stock."

                )

        return cleaned_data
    listing_version = forms.CharField(

        required=False,

        widget=forms.HiddenInput()

    )
    class Meta:

        model = CropListing

        fields = [

            "crop_name",

            "category",

            "variety",

            "quantity_kg",

            "price_per_kg",

            "harvest_date",

            "state",

            "district",

            "village",

            "description",

            "image",

            "status"

        ]

        labels = {

            "crop_name": "Crop Name",

            "quantity_kg": "Available Quantity (kg)",

            "price_per_kg": "Price per kg (₹)",

            "harvest_date": "Harvest Date",

            "image": "Crop Image",

            "status": "Listing Status"

        }

        widgets = {

            "harvest_date": forms.DateInput(

                format="%Y-%m-%d",

                attrs={"type": "date"}

            ),

            "description": forms.Textarea(

                attrs={

                    "rows": 4,

                    "placeholder": "Describe your crop quality and variety."

                }

            ),

            "quantity_kg": forms.NumberInput(

                attrs={

                    "min": "0",

                    "step": "0.01"

                }

            ),

            "price_per_kg": forms.NumberInput(

                attrs={

                    "min": "0.01",

                    "step": "0.01"

                }

            ),

            "image": forms.ClearableFileInput(

                attrs={

                    "accept": ".jpg,.jpeg,.png,.webp"

                }

            )

        }


    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for name, field in self.fields.items():

            if isinstance(field.widget, forms.Select):

                field.widget.attrs["class"] = "form-select"

            else:

                field.widget.attrs["class"] = "form-control"

        self.fields["crop_name"].widget.attrs[
            "placeholder"
        ] = "Example: Tomato"

        self.fields["variety"].widget.attrs[
            "placeholder"
        ] = "Example: Hybrid"

        self.fields["image"].help_text = (

            "JPG, PNG or WEBP. Maximum 5 MB."

        )

        if not self.instance.pk:

            self.fields["status"].choices = [

                ("draft", "Save as Draft"),

                ("active", "Publish Listing")

            ]
        if self.instance.pk:

            self.fields["listing_version"].required = True

            self.fields["listing_version"].initial = (

                self.instance.updated_at.isoformat()

            )


    def clean_image(self):

        image = self.cleaned_data.get("image")

        if not isinstance(image, UploadedFile):

            return image

        if image.size > 5 * 1024 * 1024:

            raise forms.ValidationError(

                "Image size must not exceed 5 MB."

            )

        try:

            image.seek(0)

            with Image.open(image) as img:

                if img.format not in {"JPEG", "PNG", "WEBP"}:

                    raise forms.ValidationError(
                        "Unsupported image format."
                    )

                if img.width * img.height > 25_000_000:

                    raise forms.ValidationError(
                        "Image resolution is too large."
                    )

                img = ImageOps.exif_transpose(img)

                img = img.convert("RGB")

                img.thumbnail((1600, 1600))

                buffer = io.BytesIO()

                img.save(

                    buffer,

                    format="JPEG",

                    quality=85

                )

            return ContentFile(

                buffer.getvalue(),

                name=f"{uuid.uuid4().hex}.jpg"

            )

        except (

            OSError,

            Image.DecompressionBombError

        ) as error:

            raise forms.ValidationError(

                "Invalid or damaged image."

            ) from error
    def clean_listing_version(self):

        version = self.cleaned_data.get("listing_version")

        if self.instance.pk:

            if version != self.instance.updated_at.isoformat():

                raise forms.ValidationError(

                    "This listing has changed. Reload the page before editing."

                )

        return version

from decimal import Decimal


class CropRequestForm(forms.Form):
    quoted_price = forms.DecimalField(

    max_digits=10,

    decimal_places=2,

    min_value=Decimal("0.01"),

    widget=forms.HiddenInput()

)

    quantity_kg = forms.DecimalField(

        label="Required Quantity (kg)",

        min_value=Decimal("0.01"),

        max_digits=12,

        decimal_places=2,

        widget=forms.NumberInput(

            attrs={

                "class": "form-control",

                "placeholder": "Enter required quantity",

                "step": "0.01",

                "min": "0.01"

            }

        )

    )

    message = forms.CharField(

        label="Message to Farmer",

        required=False,

        max_length=1000,

        widget=forms.Textarea(

            attrs={

                "class": "form-control",

                "rows": 4,

                "placeholder": (
                    "Enter any requirements regarding "
                    "delivery, packaging or crop quality."
                )

            }

        )

    )
class ProductListingForm(forms.ModelForm):

    class Meta:

        model = ProductListing

        fields = [

            "product_name",

            "sku",

            "category",

            "brand",

            "package_size",

            "price_per_unit",

            "stock_quantity",

            "low_stock_threshold",

            "description",

            "image"

        ]

        widgets = {

            "product_name": forms.TextInput(attrs={
                "placeholder": "Enter product name"
            }),

            "sku": forms.TextInput(attrs={
                "placeholder": "Example: UREA-45KG-001"
            }),

            "brand": forms.TextInput(attrs={
                "placeholder": "Enter brand name"
            }),

            "package_size": forms.TextInput(attrs={
                "placeholder": "Example: 45 kg bag"
            }),

            "price_per_unit": forms.NumberInput(attrs={

                "min": "0.01",

                "step": "0.01",

                "placeholder": "Enter selling price"

            }),

            "stock_quantity": forms.NumberInput(attrs={

                "min": "0",

                "step": "1"

            }),

            "low_stock_threshold": forms.NumberInput(attrs={

                "min": "0",

                "step": "1"

            }),

            "description": forms.Textarea(attrs={

                "rows": 5,

                "placeholder": "Describe your agricultural product"

            }),

            "image": forms.ClearableFileInput(attrs={

                "accept": "image/jpeg,image/png,image/webp"

            })

        }


    def __init__(self, *args, seller, **kwargs):

        super().__init__(*args, **kwargs)

        self.seller = seller

        if (

            self.instance.pk

            and self.instance.seller_id != seller.pk

        ):

            raise ValueError(
                "Product does not belong to this seller."
            )

        self.instance.seller = seller
        if self.instance._state.adding and not self.is_bound:

            self.initial.setdefault(

                "low_stock_threshold",

                seller.seller_default_low_stock_threshold

            )

        for name, field in self.fields.items():

            if isinstance(field.widget, forms.Select):

                field.widget.attrs["class"] = "form-select"

            else:

                field.widget.attrs["class"] = "form-control"

        self.fields["price_per_unit"].label = (
            "Selling Price (₹ per package)"
        )

        self.fields["stock_quantity"].label = (
            "Available Stock (Number of Packages)"
        )

        self.fields["sku"].label = (
            "Product SKU"
        )

        self.fields["image"].help_text = (
            "Upload JPG, PNG or WEBP. Maximum size: 5 MB."
        )

        self.fields["low_stock_threshold"].help_text = (
            "Receive a low-stock alert at this quantity."
        )

        if self.instance.pk:

            self.fields["sku"].disabled = True

            self.fields.pop("stock_quantity")


    def clean_sku(self):

        sku = self.cleaned_data["sku"].strip().upper()

        if not re.fullmatch(r"[A-Z0-9_-]+", sku):

            raise forms.ValidationError(

                "Use only letters, numbers, hyphens and underscores."

            )

        exists = ProductListing.objects.filter(

            seller=self.seller,

            sku__iexact=sku

        ).exclude(

            pk=self.instance.pk

        ).exists()

        if exists:

            raise forms.ValidationError(

                "A product with this SKU already exists."

            )

        return sku


    def clean_image(self):

        image = self.cleaned_data.get("image")

        if not isinstance(image, UploadedFile):

            return image

        if image.size > 5 * 1024 * 1024:

            raise forms.ValidationError(

                "Product image must be smaller than 5 MB."

            )

        try:

            image.seek(0)

            with Image.open(image) as img:

                if img.format not in [

                    "JPEG",

                    "PNG",

                    "WEBP"

                ]:

                    raise forms.ValidationError(

                        "Only JPG, PNG and WEBP images are allowed."

                    )

                if img.width * img.height > 25_000_000:

                    raise forms.ValidationError(

                        "Image resolution is too large."

                    )

                img = ImageOps.exif_transpose(img)

                img = img.convert("RGB")

                img.thumbnail(

                    (1600, 1600),

                    Image.Resampling.LANCZOS

                )

                buffer = BytesIO()

                img.save(

                    buffer,

                    format="JPEG",

                    quality=85,

                    optimize=True

                )

        except (OSError, ValueError, Image.DecompressionBombError):

            raise forms.ValidationError(

                "Unable to process this image."

            )

        return ContentFile(

            buffer.getvalue(),

            name=f"{uuid.uuid4().hex}.jpg"

        )

class StockAdjustmentForm(forms.Form):

    movement_type = forms.ChoiceField(

        label="Adjustment Type",

        choices=[

            ("add", "Add Stock"),

            ("remove", "Remove Stock")

        ],

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    quantity = forms.IntegerField(

        label="Number of Packages",

        min_value=1,

        max_value=2_147_483_647,

        widget=forms.NumberInput(attrs={

            "class": "form-control",

            "min": 1,

            "step": 1,

            "placeholder": "Enter quantity"

        })

    )

    reason = forms.CharField(

        label="Reason for Adjustment",

        max_length=250,

        widget=forms.Textarea(attrs={

            "class": "form-control",

            "rows": 3,

            "placeholder": "Example: New delivery, damaged stock, inventory correction"

        })

    )

class ProductCartQuantityForm(forms.Form):

    quantity = forms.IntegerField(

        label="Quantity",

        min_value=1,

        max_value=2_147_483_647,

        initial=1,

        widget=forms.NumberInput(attrs={

            "class": "form-control",

            "min": 1,

            "step": 1

        })

    )

from marketplace.models import ProductCheckout
class ProductCheckoutForm(forms.Form):

    checkout_token = forms.CharField(

        widget=forms.HiddenInput()

    )

    fulfillment_method = forms.ChoiceField(

        label="Order Collection Method",

        choices=ProductCheckout.Fulfillment.choices,

        initial=ProductCheckout.Fulfillment.PICKUP,

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    delivery_address = forms.CharField(

        label="Delivery Address",

        required=False,

        max_length=500,

        widget=forms.Textarea(attrs={

            "class": "form-control",

            "rows": 4,

            "placeholder": (
                "Enter house number, village, "
                "district, state and PIN code"
            )

        })

    )

    def clean(self):

        cleaned_data = super().clean()

        method = cleaned_data.get(
            "fulfillment_method"
        )

        address = cleaned_data.get(
            "delivery_address", ""
        ).strip()

        if method == ProductCheckout.Fulfillment.DELIVERY:

            if len(address) < 10:

                self.add_error(

                    "delivery_address",

                    "Please enter a complete delivery address."

                )

        else:

            cleaned_data["delivery_address"] = ""

        return cleaned_data
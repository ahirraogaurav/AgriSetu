from django import forms
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.forms import (
    UserCreationForm,
    AuthenticationForm
)
from django.db.models.functions import Lower, Trim
from .models import CustomUser
import io
import uuid

from PIL import Image, ImageOps

from django.core.files.base import ContentFile

from django.core.files.uploadedfile import UploadedFile

from .models import CustomUser

PUBLIC_ROLES = [

    (CustomUser.Role.FARMER, "Farmer"),

    (CustomUser.Role.SELLER, "Seller"),

    (CustomUser.Role.BUYER, "Buyer / Exporter"),

]


class RegisterForm(UserCreationForm):
    def clean_email(self):

        email = self.cleaned_data["email"].strip().lower()

        exists = CustomUser.objects.annotate(

            normalized_email=Lower(Trim("email"))

        ).filter(

            normalized_email=email

        ).exists()

        if exists:

            raise forms.ValidationError(

                "This email address cannot be registered. "
                "If you already have an account, please log in "
                "or use account recovery."

            )

        return email

    email = forms.EmailField(required=True)

    role = forms.ChoiceField(
        choices=PUBLIC_ROLES
    )

    class Meta:

        model = CustomUser

        fields = (
            'username',
            'first_name',
            'last_name',
            'email',
            'phone',
            'role',
            'password1',
            'password2',
        )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for name, field in self.fields.items():

            if name == 'role':

                field.widget.attrs.update({
                    'class': 'form-select',
                })

            else:

                field.widget.attrs.update({
                    'class': 'form-control',
                    'placeholder': field.label,
                })

        self.fields['password1'].label = 'Password'

        self.fields['password2'].label = 'Confirm Password'


class LoginForm(AuthenticationForm):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Enter your username',
            'autocomplete': 'username',
        })

        self.fields['password'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Enter your password',
            'autocomplete': 'current-password',
        })
USER_FIELD_NAMES = {

    field.name

    for field in CustomUser._meta.concrete_fields

}


PHONE_FIELD = next(

    (

        name

        for name in [

            "phone_number",

            "phone",

            "mobile_number",

            "mobile"

        ]

        if name in USER_FIELD_NAMES

    ),

    None

)


PERSONAL_PROFILE_FIELDS = [

    name

    for name in [

        "first_name",

        "last_name",

        PHONE_FIELD,

        "profile_image"

    ]

    if name in USER_FIELD_NAMES

]


class PersonalProfileForm(forms.ModelForm):

    class Meta:

        model = CustomUser

        fields = PERSONAL_PROFILE_FIELDS


    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for field in self.fields.values():

            field.widget.attrs["class"] = "form-control"

        if PHONE_FIELD and PHONE_FIELD in self.fields:

            self.fields[PHONE_FIELD].label = "Mobile Number"

        if "profile_image" in self.fields:

            self.fields["profile_image"].widget.attrs.update({

                "accept": ".jpg,.jpeg,.png,.webp"

            })

            self.fields["profile_image"].help_text = (

                "JPG, PNG or WEBP. Maximum 5 MB."

            )


    def clean_profile_image(self):

        uploaded_image = self.cleaned_data.get("profile_image")

        if not isinstance(uploaded_image, UploadedFile):

            return uploaded_image

        if uploaded_image.size > 5 * 1024 * 1024:

            raise forms.ValidationError(

                "Profile image must not exceed 5 MB."

            )

        try:

            uploaded_image.seek(0)

            with Image.open(uploaded_image) as image:

                if image.format not in {"JPEG", "PNG", "WEBP"}:

                    raise forms.ValidationError(

                        "Unsupported image format."

                    )

                if image.width * image.height > 25_000_000:

                    raise forms.ValidationError(

                        "Image resolution is too large."

                    )

                image = ImageOps.exif_transpose(image)

                image = image.convert("RGB")

                image.thumbnail((800, 800))

                buffer = io.BytesIO()

                image.save(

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

                "Invalid profile image."

            ) from error

class UsernameRecoveryForm(forms.Form):

    email = forms.EmailField(

        max_length=254,

        label="Registered Email Address",

        widget=forms.EmailInput(attrs={

            "class": "form-control",

            "placeholder": "Enter your registered email",

            "autocomplete": "email"

        })

    )


class PasswordRecoveryForm(UsernameRecoveryForm):

    username = forms.CharField(

        max_length=150,

        label="Username",

        widget=forms.TextInput(attrs={

            "class": "form-control",

            "placeholder": "Enter your username",

            "autocomplete": "username"

        })

    )

    field_order = [

        "username",

        "email"

    ]

class EmailCorrectionForm(forms.Form):

    new_email = forms.EmailField(

        max_length=254,

        label="New Email Address",

        widget=forms.EmailInput(attrs={

            "class": "form-control",

            "placeholder": "Enter your correct email address",

            "autocomplete": "email"

        })

    )

    current_password = forms.CharField(

        label="Current Password",

        widget=forms.PasswordInput(attrs={

            "class": "form-control",

            "placeholder": "Enter your current password",

            "autocomplete": "current-password"

        })

    )

    def clean_new_email(self):

        return self.cleaned_data["new_email"].strip().lower()
class AccountPasswordChangeForm(PasswordChangeForm):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for field in self.fields.values():

            field.widget.attrs.update({

                "class": "form-control",

                "placeholder": field.label,

            })

        self.fields["old_password"].label = "Current Password"

        self.fields["new_password1"].label = "New Password"

        self.fields["new_password2"].label = "Confirm New Password"

        self.fields["old_password"].widget.attrs.update({

            "autocomplete": "current-password"

        })

        for name in ["new_password1", "new_password2"]:

            self.fields[name].widget.attrs.update({

                "autocomplete": "new-password"

            })

class VerifiedEmailChangeForm(forms.Form):

    new_email = forms.EmailField(

        label="New Email Address",

        max_length=254,

        widget=forms.EmailInput(attrs={

            "class": "form-control",

            "placeholder": "Enter your new email address",

            "autocomplete": "email"

        })

    )

    current_password = forms.CharField(

        label="Current Password",

        strip=False,

        widget=forms.PasswordInput(attrs={

            "class": "form-control",

            "placeholder": "Enter your current password",

            "autocomplete": "current-password"

        })

    )

    def clean_new_email(self):

        return self.cleaned_data["new_email"].strip().lower()
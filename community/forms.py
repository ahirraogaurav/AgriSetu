from django import forms

from .models import CommunityProfile
from .services import get_user_location
from .models import CommunityReport
from io import BytesIO

from uuid import uuid4

from PIL import Image, ImageOps

from django.core.files.base import ContentFile

from django.core.files.uploadedfile import UploadedFile

from .models import CommunityPost
class CommunityProfileForm(forms.ModelForm):

    class Meta:

        model = CommunityProfile

        fields = [

            "display_name",

            "bio",

            "interests",

            "is_visible",

            "show_state",

            "show_district",

            "show_village",

            "allow_connection_requests"

        ]

        labels = {

            "display_name": "Display Name",

            "bio": "About You",

            "interests": "Agricultural Interests",

            "is_visible": "Show my profile in the community",

            "show_state": "Share my state",

            "show_district": "Share my district",

            "show_village": "Share my village",

            "allow_connection_requests":
                "Allow connection requests"

        }

        widgets = {

            "display_name": forms.TextInput(attrs={

                "class": "form-control",

                "placeholder": "Enter your display name"

            }),

            "bio": forms.Textarea(attrs={

                "class": "form-control",

                "rows": 4,

                "placeholder": "Tell the community about yourself"

            }),

            "interests": forms.TextInput(attrs={

                "class": "form-control",

                "placeholder": "Wheat, Dairy Farming, Organic Farming"

            })

        }

    def __init__(self, *args, user, **kwargs):

        super().__init__(*args, **kwargs)

        self.user = user

        self.location = get_user_location(user)

        checkbox_fields = [

            "is_visible",

            "show_state",

            "show_district",

            "show_village",

            "allow_connection_requests"

        ]

        for field in checkbox_fields:

            self.fields[field].widget.attrs.update({

                "class": "form-check-input"

            })

    def clean(self):

        cleaned_data = super().clean()

        if not cleaned_data.get("is_visible"):

            cleaned_data["show_state"] = False

            cleaned_data["show_district"] = False

            cleaned_data["show_village"] = False

            cleaned_data["allow_connection_requests"] = False

            return cleaned_data

        if (

            cleaned_data.get("show_district")

            and not cleaned_data.get("show_state")

        ):

            self.add_error(

                "show_district",

                "Please share your state as well."

            )

        if (

            cleaned_data.get("show_village")

            and not cleaned_data.get("show_district")

        ):

            self.add_error(

                "show_village",

                "Please share your district as well."

            )

        for field in ["state", "district", "village"]:

            if (

                cleaned_data.get(f"show_{field}")

                and not self.location[field]

            ):

                self.add_error(

                    f"show_{field}",

                    f"Please add your {field} to your main profile first."

                )

        return cleaned_data

class CommunityPostForm(forms.ModelForm):

    class Meta:

        model = CommunityPost

        fields = [

            "category",

            "content",

            "image"

        ]

        labels = {

            "category": "Discussion Category",

            "content": "Write Your Post",

            "image": "Attach Photo (Optional)"

        }

        widgets = {

            "category": forms.Select(attrs={

                "class": "form-select"

            }),

            "content": forms.Textarea(attrs={

                "class": "form-control",

                "rows": 5,

                "maxlength": 2000,

                "placeholder": (

                    "Ask a question, share an experience "
                    "or start an agricultural discussion..."

                )

            }),

            "image": forms.FileInput(attrs={

                "class": "form-control",

                "accept": "image/jpeg,image/png,image/webp"

            })

        }

    def clean_content(self):

        content = self.cleaned_data["content"].strip()

        if not content:

            raise forms.ValidationError(

                "Please write something before publishing."

            )

        return content

    def clean_image(self):

        uploaded = self.cleaned_data.get("image")

        if not uploaded:

            return uploaded

        if not isinstance(uploaded, UploadedFile):

            return uploaded

        if uploaded.size > 5 * 1024 * 1024:

            raise forms.ValidationError(

                "Image size cannot exceed 5 MB."

            )

        try:

            uploaded.seek(0)

            with Image.open(uploaded) as image:

                if image.format not in {

                    "JPEG", "PNG", "WEBP"

                }:

                    raise forms.ValidationError(

                        "Only JPEG, PNG and WEBP images are allowed."

                    )

                if image.width * image.height > 25000000:

                    raise forms.ValidationError(

                        "Image resolution is too large."

                    )

                image = ImageOps.exif_transpose(image)

                image = image.convert("RGB")

                image.thumbnail(

                    (1600, 1600),

                    Image.Resampling.LANCZOS

                )

                buffer = BytesIO()

                image.save(

                    buffer,

                    format="JPEG",

                    quality=85

                )

                return ContentFile(

                    buffer.getvalue(),

                    name=f"{uuid4().hex}.jpg"

                )

        except (

            OSError,

            ValueError,

            Image.DecompressionBombError

        ):

            raise forms.ValidationError(

                "Please upload a valid image."

            )
class CommunityGroupForm(forms.Form):

    name = forms.CharField(

        label="Group Name",

        min_length=3,

        max_length=100,

        widget=forms.TextInput(attrs={

            "class": "form-control",

            "placeholder": "e.g. Pune Farmers Network"

        })

    )

    description = forms.CharField(

        label="Group Description",

        required=False,

        max_length=500,

        widget=forms.Textarea(attrs={

            "class": "form-control",

            "rows": 5,

            "placeholder": "Describe the purpose of your group..."

        })

    )
class CommunityGroupInvitationForm(forms.Form):

    profile_id = forms.IntegerField(

        min_value=1,

        max_value=9223372036854775807,

        widget=forms.HiddenInput()

    )
class CommunityCommentForm(forms.Form):

    content = forms.CharField(

        min_length=1,

        max_length=1000,

        widget=forms.Textarea(attrs={

            "class": "form-control",

            "rows": 3,

            "placeholder": "Write a comment..."

        })

    )

    parent_id = forms.IntegerField(

        required=False,

        min_value=1,

        max_value=9223372036854775807,

        widget=forms.HiddenInput()

    )
class CommunityReportForm(forms.Form):

    reason = forms.ChoiceField(

        choices=CommunityReport.Reason.choices,

        label="Reason for Reporting",

        widget=forms.RadioSelect()

    )

    details = forms.CharField(

        required=False,

        max_length=500,

        label="Additional Details",

        widget=forms.Textarea(attrs={

            "class": "form-control",

            "rows": 4,

            "placeholder": "Provide additional information..."

        })

    )

class GroupReportReviewForm(forms.Form):

    report_id = forms.IntegerField(

        min_value=1,

        max_value=9223372036854775807

    )

    action = forms.ChoiceField(

        choices=[

            ("hide", "Hide Content"),

            ("dismiss", "Dismiss Report")

        ]

    )
class CommunityMessageForm(forms.Form):

    content = forms.CharField(

        max_length=2000,

        strip=True,

        label="Message",

        widget=forms.Textarea(attrs={

            "class": "form-control chat-message-input",

            "rows": 2,

            "placeholder": "Type your message...",

            "maxlength": 2000,

            "autocomplete": "off"

        })

    )


class CommunityMessageReadForm(forms.Form):

    through_message_id = forms.IntegerField(

        min_value=1,

        max_value=9223372036854775807,

        widget=forms.HiddenInput()

    )
class CommunityMessageForm(forms.Form):

    content = forms.CharField(

        max_length=2000,

        strip=True,

        widget=forms.Textarea(attrs={

            "class": "chat-message-input",

            "placeholder": "Type your message...",

            "rows": 2,

            "maxlength": 2000

        })

    )


class CommunityMessageReadForm(forms.Form):

    through_message_id = forms.IntegerField(

        min_value=1,

        max_value=9223372036854775807

    )
    
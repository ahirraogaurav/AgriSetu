from django import forms

from .models import SupportTicket


class SupportTicketForm(forms.Form):

    category = forms.ChoiceField(

        choices=SupportTicket.Category.choices,

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    subject = forms.CharField(

        max_length=200,

        widget=forms.TextInput(attrs={

            "class": "form-control",

            "placeholder": "Enter the subject"

        })

    )

    message = forms.CharField(

        min_length=10,

        max_length=5000,

        widget=forms.Textarea(attrs={

            "class": "form-control",

            "rows": 6,

            "placeholder": "Describe your problem or question"

        })

    )


class GuestContactForm(SupportTicketForm):

    contact_name = forms.CharField(

        label="Your Name",

        max_length=150,

        widget=forms.TextInput(attrs={

            "class": "form-control",

            "placeholder": "Enter your name"

        })

    )

    contact_email = forms.EmailField(

        label="Email Address",

        max_length=254,

        widget=forms.EmailInput(attrs={

            "class": "form-control",

            "placeholder": "Enter your email address"

        })

    )

    field_order = [

        "contact_name",

        "contact_email",

        "category",

        "subject",

        "message"

    ]


class SupportReplyForm(forms.Form):

    message = forms.CharField(

        min_length=2,

        max_length=5000,

        widget=forms.Textarea(attrs={

            "class": "form-control",

            "rows": 4,

            "placeholder": "Write your reply..."

        })

    )


class SupportStatusForm(forms.Form):

    status = forms.ChoiceField(

        choices=SupportTicket.Status.choices,

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )
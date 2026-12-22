from django import forms
from marketplace.models import ReviewReport

class PurchaseReviewForm(forms.Form):

    rating = forms.IntegerField(

        label="Your Rating",

        min_value=1,

        max_value=5,

        widget=forms.RadioSelect(

            choices=[

                (1, "1 - Very Poor"),

                (2, "2 - Poor"),

                (3, "3 - Average"),

                (4, "4 - Good"),

                (5, "5 - Excellent")

            ]

        )

    )

    comment = forms.CharField(

        label="Write a Review",

        max_length=1000,

        required=False,

        strip=True,

        widget=forms.Textarea(

            attrs={

                "class": "form-control",

                "rows": 5,

                "placeholder": "Share your experience with this purchase..."

            }

        )

    )

class ReviewReportForm(forms.Form):

    reason = forms.ChoiceField(

        choices=[

            ("", "Select report reason"),

            *ReviewReport.Reason.choices

        ],

        widget=forms.Select(

            attrs={

                "class": "form-select"

            }

        )

    )

    details = forms.CharField(

        max_length=500,

        required=False,

        widget=forms.Textarea(

            attrs={

                "class": "form-control",

                "rows": 4,

                "placeholder": "Explain the issue with this review..."

            }

        )

    )

    def clean(self):

        cleaned_data = super().clean()

        if (

            cleaned_data.get("reason") == ReviewReport.Reason.OTHER

            and not cleaned_data.get("details")

        ):

            self.add_error(

                "details",

                "Please explain why you are reporting this review."

            )

        return cleaned_data
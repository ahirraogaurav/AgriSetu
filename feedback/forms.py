from django import forms

from .models import UserFeedback


class UserFeedbackForm(forms.Form):

    feedback_type = forms.ChoiceField(

        choices=UserFeedback.FeedbackType.choices,

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    category = forms.ChoiceField(

        choices=UserFeedback.Category.choices,

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    rating = forms.TypedChoiceField(

        label="Your Rating",

        choices=[

            ("", "No rating"),

            ("1", "Very Poor"),

            ("2", "Poor"),

            ("3", "Average"),

            ("4", "Good"),

            ("5", "Excellent")

        ],

        required=False,

        coerce=int,

        empty_value=None,

        widget=forms.RadioSelect

    )

    subject = forms.CharField(

        max_length=200,

        widget=forms.TextInput(attrs={

            "class": "form-control",

            "placeholder": "Enter feedback subject"

        })

    )

    message = forms.CharField(

        label="Your Feedback or Suggestion",

        min_length=10,

        max_length=3000,

        widget=forms.Textarea(attrs={

            "class": "form-control",

            "rows": 5,

            "placeholder": "Tell us how we can improve AgriSetu..."

        })

    )

    def clean(self):

        cleaned_data = super().clean()

        if (

            cleaned_data.get("feedback_type")
            == UserFeedback.FeedbackType.FEEDBACK

            and cleaned_data.get("rating") is None

            and "rating" not in self.errors

        ):

            self.add_error(

                "rating",

                "Please select a rating for your feedback."

            )

        return cleaned_data
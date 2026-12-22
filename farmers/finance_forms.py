from django import forms

from django.utils import timezone

from .models import (
    CropSeason,
    FarmFinanceRecord
)


class FarmFinanceRecordForm(forms.ModelForm):

    class Meta:

        model = FarmFinanceRecord

        fields = [

            "transaction_type",

            "category",

            "title",

            "amount",

            "transaction_date",

            "crop_season",

            "notes"

        ]

        widgets = {

            "transaction_type": forms.Select(attrs={

                "class": "form-select"

            }),

            "category": forms.Select(attrs={

                "class": "form-select"

            }),

            "title": forms.TextInput(attrs={

                "class": "form-control",

                "placeholder": "Example: Wheat seed purchase"

            }),

            "amount": forms.NumberInput(attrs={

                "class": "form-control",

                "placeholder": "Enter amount in rupees",

                "step": "0.01",

                "min": "0.01"

            }),

            "transaction_date": forms.DateInput(

                format="%Y-%m-%d",

                attrs={

                    "class": "form-control",

                    "type": "date"

                }

            ),

            "crop_season": forms.Select(attrs={

                "class": "form-select"

            }),

            "notes": forms.Textarea(attrs={

                "class": "form-control",

                "rows": 5,

                "placeholder": "Additional transaction details..."

            })

        }

        labels = {

            "transaction_type": "Transaction Type",

            "category": "Category",

            "title": "Transaction Title",

            "amount": "Amount (₹)",

            "transaction_date": "Transaction Date",

            "crop_season": "Related Crop Season",

            "notes": "Additional Notes"

        }


    def __init__(self, *args, farmer, **kwargs):

        super().__init__(*args, **kwargs)

        if (

            self.instance.pk

            and self.instance.farmer_id != farmer.pk

        ):

            raise ValueError(

                "Cannot edit another farmer's financial record."

            )

        self.instance.farmer = farmer

        self.fields["crop_season"].queryset = (

            CropSeason.objects.filter(

                farmer=farmer

            ).order_by("-sowing_date")

        )

        self.fields["crop_season"].empty_label = (

            "No crop season selected"

        )

        self.fields["crop_season"].required = False

        self.fields["transaction_date"].widget.attrs["max"] = (

            timezone.localdate().isoformat()

        )

        self.fields["crop_season"].help_text = (

            "Optionally link this transaction to one "
            "of your crop seasons."

        )

class FarmFinanceFilterForm(forms.Form):

    period = forms.ChoiceField(

        choices=[

            ("month", "This Month"),

            ("year", "This Year"),

            ("all", "All Time"),

            ("custom", "Custom Date Range")

        ],

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    transaction_type = forms.ChoiceField(

        required=False,

        choices=[

            ("", "All Transactions"),

            *FarmFinanceRecord.TransactionType.choices

        ],

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    crop_season = forms.ModelChoiceField(

        queryset=CropSeason.objects.none(),

        required=False,

        empty_label="All Crop Seasons",

        widget=forms.Select(attrs={

            "class": "form-select"

        })

    )

    date_from = forms.DateField(

        required=False,

        widget=forms.DateInput(

            format="%Y-%m-%d",

            attrs={

                "class": "form-control",

                "type": "date"

            }

        )

    )

    date_to = forms.DateField(

        required=False,

        widget=forms.DateInput(

            format="%Y-%m-%d",

            attrs={

                "class": "form-control",

                "type": "date"

            }

        )

    )

    q = forms.CharField(

        required=False,

        max_length=100,

        widget=forms.TextInput(attrs={

            "class": "form-control",

            "placeholder": "Search transactions..."

        })

    )


    def __init__(self, *args, farmer, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["crop_season"].queryset = (

            CropSeason.objects.filter(

                farmer=farmer

            )

        )


    def clean(self):

        cleaned_data = super().clean()

        period = cleaned_data.get("period")

        date_from = cleaned_data.get("date_from")

        date_to = cleaned_data.get("date_to")

        if period == "custom":

            if not date_from:

                self.add_error(

                    "date_from",

                    "Enter a start date."

                )

            if not date_to:

                self.add_error(

                    "date_to",

                    "Enter an end date."

                )

            if (

                date_from

                and date_to

                and date_from > date_to

            ):

                raise forms.ValidationError(

                    "Start date cannot be after end date."

                )

        return cleaned_data
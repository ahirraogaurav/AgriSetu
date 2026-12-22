from django import forms

from farmers.location_service import (
    get_states,
    get_districts,
    get_villages
)


class LocationProfileForm(forms.ModelForm):

    OTHER = "__other__"

    state = forms.ChoiceField(
        label="State",
        widget=forms.Select(
            attrs={"class": "form-select"}
        )
    )

    other_state = forms.CharField(
        label="Enter state name",
        required=False,
        max_length=100,
        widget=forms.TextInput(
            attrs={"class": "form-control"}
        )
    )

    district = forms.ChoiceField(
        label="District",
        widget=forms.Select(
            attrs={"class": "form-select"}
        )
    )

    other_district = forms.CharField(
        label="Enter district name",
        required=False,
        max_length=100,
        widget=forms.TextInput(
            attrs={"class": "form-control"}
        )
    )

    village = forms.ChoiceField(
        label="Village / City",
        widget=forms.Select(
            attrs={"class": "form-select"}
        )
    )

    other_village = forms.CharField(
        label="Enter village or city name",
        required=False,
        max_length=100,
        widget=forms.TextInput(
            attrs={"class": "form-control"}
        )
    )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        def configure_location(field, options):

            options = list(options)

            self.fields[field].choices = (

                [("", f"Select {field.title()}")]

                + [(name, name) for name in options]

                + [(self.OTHER, "Other")]

            )

            if self.is_bound:

                return self.data.get(
                    self.add_prefix(field), ""
                )

            current = self.initial.get(field) or ""

            if current and current not in options:

                self.initial[field] = self.OTHER

                self.initial[f"other_{field}"] = current

            return self.initial.get(field, "")

        states = list(get_states())

        state = configure_location(
            "state",
            states
        )

        districts = (

            list(get_districts(state))

            if state in states

            else []
        )

        district = configure_location(
            "district",
            districts
        )

        villages = (

            get_villages(state, district)

            if state in states
            and district in districts

            else []
        )

        configure_location(
            "village",
            villages
        )

    def clean(self):

        cleaned = super().clean()

        for field in ["state", "district", "village"]:

            if cleaned.get(field) == self.OTHER:

                custom_name = cleaned.get(
                    f"other_{field}", ""
                ).strip()

                if not custom_name or custom_name == self.OTHER:

                    self.add_error(
                        f"other_{field}",
                        f"Please enter your {field} name."
                    )

                else:

                    cleaned[field] = custom_name

        return cleaned
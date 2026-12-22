import re


def clean_name(name):

    return re.sub(

        r"\s+",

        " ",

        name.replace("_", " ")

    ).strip()


def describe(class_name):

    crop, separator, condition = class_name.partition("___")

    crop = clean_name(crop)

    condition = clean_name(condition)

    healthy = condition.lower() == "healthy"

    if healthy:

        advice = (

            "The image matches a healthy class. "

            "Continue regular crop monitoring and "

            "inspect any new symptoms."

        )

    else:

        advice = (

            "Inspect other leaves and affected plants. "

            "Record the symptoms and consult your local "

            "Krishi Vigyan Kendra or agricultural expert "

            "to confirm the condition before treatment."

        )

    return {

        "crop": crop,

        "condition": condition or "Unknown",

        "healthy": healthy,

        "advice": advice
    }
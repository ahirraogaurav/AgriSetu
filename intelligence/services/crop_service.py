import pickle

from functools import lru_cache

import numpy as np
import pandas as pd

from django.conf import settings


MODEL_PATH = (

    settings.BASE_DIR

    / "ml_models"

    / "crop_recommendation"

    / "Crop_recommender_Rf.pkl"
)


@lru_cache(maxsize=1)
def load_model():

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            "Crop recommendation model not found."
        )

    with open(MODEL_PATH, "rb") as file:

        bundle = pickle.load(file)

    model = bundle["model"]

    columns = list(bundle["feature_cols"])

    expected = {

        "N", "P", "K",

        "temperature",

        "humidity",

        "ph",

        "rainfall"
    }

    if len(columns) != 7 or set(columns) != expected:

        raise ValueError(
            "Unexpected model input features."
        )

    if hasattr(model, "feature_names_in_"):

        if list(model.feature_names_in_) != columns:

            raise ValueError(
                "Model feature order does not match."
            )

    return bundle


def predict_crop(values, top=3):

    bundle = load_model()

    model = bundle["model"]

    columns = list(bundle["feature_cols"])

    row = [[

        float(values[column])

        for column in columns

    ]]

    if not np.isfinite(row).all():

        raise ValueError(
            "Invalid input parameters."
        )

    if hasattr(model, "feature_names_in_"):

        X = pd.DataFrame(
            row,
            columns=columns
        )

    else:

        X = np.array(row)

    probabilities = model.predict_proba(X)[0]

    order = np.argsort(
        probabilities
    )[::-1][:top]

    return [

        (

            str(model.classes_[index]),

            float(probabilities[index])

        )

        for index in order
    ]


def soil_notes(values):

    notes = []

    if values["ph"] < 5.5:

        notes.append((
            "warning",
            "Soil is acidic. Consult an expert about pH correction."
        ))

    elif values["ph"] > 7.8:

        notes.append((
            "warning",
            "Soil is alkaline. Further soil testing is recommended."
        ))

    else:

        notes.append((
            "success",
            "Soil pH is within a suitable range for many crops."
        ))

    if values["N"] < 40:

        notes.append((
            "warning",
            "Nitrogen level is low according to the reference range."
        ))

    if values["P"] < 30:

        notes.append((
            "warning",
            "Phosphorus level is low according to the reference range."
        ))

    if values["K"] < 30:

        notes.append((
            "warning",
            "Potassium level is low according to the reference range."
        ))

    if values["rainfall"] < 60:

        notes.append((
            "info",
            "Review irrigation requirements."
        ))

    if values["rainfall"] > 250:

        notes.append((
            "info",
            "Check field drainage."
        ))

    if values["humidity"] > 85:

        notes.append((
            "info",
            "High humidity may increase fungal disease risk."
        ))

    if values["temperature"] > 35:

        notes.append((
            "warning",
            "High temperature may cause crop heat stress."
        ))

    return notes
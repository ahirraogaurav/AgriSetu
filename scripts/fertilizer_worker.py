import sys
import json
import math
import warnings

from pathlib import Path

import joblib
import pandas as pd
import numpy as np

from sklearn.exceptions import InconsistentVersionWarning


warnings.filterwarnings(
    "error",
    category=InconsistentVersionWarning
)

ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = (
    ROOT
    / "ml_models"
    / "fertilizer_recommendation"
    / "fertilizer_model.pkl"
)


def predict(values):

    bundle = joblib.load(MODEL_PATH)

    model = bundle["model"]

    features = bundle["feature_cols"]

    soil_types = bundle["soil_types"]

    crop_types = bundle["crop_types"]

    if set(values) != set(features):

        raise ValueError("Incorrect input features")

    if values["Soil Type"] not in soil_types:

        raise ValueError("Unsupported soil type")

    if values["Crop Type"] not in crop_types:

        raise ValueError("Unsupported crop type")

    numeric_features = [

        "Temperature",
        "Humidity",
        "Moisture",
        "Nitrogen",
        "Potassium",
        "Phosphorus"

    ]

    for feature in numeric_features:

        value = float(values[feature])

        if not math.isfinite(value):

            raise ValueError(
                f"Invalid value for {feature}"
            )

        values[feature] = value

    X = pd.DataFrame(

        [values],

        columns=features

    )

    probabilities = model.predict_proba(X)[0]

    if (
        not np.isfinite(probabilities).all()
        or (probabilities < 0).any()
        or (probabilities > 1).any()
        or not np.isclose(probabilities.sum(), 1)
    ):

        raise ValueError("Invalid prediction scores")

    indices = np.argsort(
        probabilities
    )[::-1][:3]

    predictions = []

    for index in indices:

        predictions.append({

            "fertilizer": str(
                model.classes_[index]
            ),

            "confidence": float(
                probabilities[index]
            ),

            "percentage": round(
                float(probabilities[index]) * 100,
                2
            )

        })

    return {

        "status": "success",

        "recommended_fertilizer": (
            predictions[0]["fertilizer"]
        ),

        "confidence": (
            predictions[0]["confidence"]
        ),

        "top_predictions": predictions

    }


if __name__ == "__main__":

    try:

        values = json.load(sys.stdin)

        result = predict(values)

        print(
            json.dumps(result)
        )

    except Exception as error:

        print(
            str(error),
            file=sys.stderr
        )

        sys.exit(1)
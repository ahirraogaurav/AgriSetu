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

MODEL_DIR = (

    ROOT

    / "ml_models"

    / "yield_prediction"

)


class InvalidInputError(ValueError):

    pass


def predict_yield(values):

    with open(

        MODEL_DIR / "yield_model_config.json",

        encoding="utf-8"

    ) as file:

        config = json.load(file)

    features = config["features"]

    if not isinstance(values, dict):

        raise InvalidInputError(
            "Invalid input format"
        )

    if set(values) != set(features):

        raise InvalidInputError(
            "Incorrect input features"
        )

    # Validate categorical inputs.

    for feature in ["Crop", "Season", "State"]:

        if values[feature] not in config["categories"][feature]:

            raise InvalidInputError(

                f"Unsupported {feature}"

            )

    # Verify the historical combination.

    combination = next(

        (

            item

            for item in config["supported_combinations"]

            if (

                item["crop"] == values["Crop"]

                and item["season"] == values["Season"]

                and item["state"] == values["State"]

            )

        ),

        None

    )

    if combination is None:

        raise InvalidInputError(

            "No historical data for the selected "
            "crop, state and season."

        )

    # Validate the crop year.

    try:

        year = float(values["Crop_Year"])

    except (ValueError, TypeError):

        raise InvalidInputError("Invalid crop year")

    if not math.isfinite(year) or not year.is_integer():

        raise InvalidInputError("Invalid crop year")

    if int(year) not in combination["years"]:

        raise InvalidInputError(

            "No historical data for the selected year."

        )

    values["Crop_Year"] = int(year)

    # Validate numeric values.

    for feature, limits in combination["ranges"].items():

        try:

            value = float(values[feature])

        except (ValueError, TypeError):

            raise InvalidInputError(

                f"Invalid value for {feature}"

            )

        if not math.isfinite(value):

            raise InvalidInputError(

                f"Invalid value for {feature}"

            )

        minimum = limits["minimum"]

        maximum = limits["maximum"]

        tolerance = 1e-9 * max(

            1,

            abs(minimum),

            abs(maximum)

        )

        if not (

            minimum - tolerance

            <= value

            <= maximum + tolerance

        ):

            raise InvalidInputError(

                f"{feature} is outside the observed range "
                f"({minimum:.6g} to {maximum:.6g}) "
                "for this historical combination."

            )

        values[feature] = value

    model = joblib.load(

        MODEL_DIR / "yield_model.pkl"

    )

    if model.feature_names_in_.tolist() != features:

        raise RuntimeError(

            "Model feature configuration mismatch"

        )

    # Limit CPU threads during website requests.

    model.named_steps["model"].n_jobs = 2

    X = pd.DataFrame(

        [values],

        columns=features

    )

    # Convert the prediction back to original scale.

    prediction_log = float(

        model.predict(X)[0]

    )

    prediction = float(

        np.expm1(prediction_log)

    )

    if not math.isfinite(prediction) or prediction < 0:

        raise RuntimeError(

            "Invalid yield prediction"

        )

    return {

        "status": "success",

        "predicted_yield": round(
            prediction, 4
        ),

        "historical_records": combination["records"],

        "model_name": "Extra Trees Regressor",

        "model_status": "historical_research_prototype"

    }


if __name__ == "__main__":

    try:

        values = json.load(sys.stdin)

        result = predict_yield(values)

        print(json.dumps(result, allow_nan=False))

    except InvalidInputError as error:

        print(json.dumps({

            "status": "invalid",

            "message": str(error)

        }))

    except Exception as error:

        print(str(error), file=sys.stderr)

        sys.exit(1)
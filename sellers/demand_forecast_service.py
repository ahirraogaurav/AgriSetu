from datetime import timedelta
from statistics import mean

from .demand_data_service import (
    get_product_demand_history,
    MIN_HISTORY_WEEKS
)


MOVING_AVERAGE_WINDOW = 4

MODEL_SELECTION_WEEKS = 4

EVALUATION_WEEKS = 4

FORECAST_WEEKS = 4


MODEL_NAMES = {

    "naive": "Naive Forecast",

    "moving_average": "4-Week Moving Average"

}


def predict_next(values, model):

    if not values:

        return 0.0

    if model == "naive":

        return float(values[-1])

    if model == "moving_average":

        return float(

            mean(values[-MOVING_AVERAGE_WINDOW:])

        )

    raise ValueError("Unsupported forecasting model.")


def calculate_mae(values, model, start_index, end_index):

    errors = []

    for index in range(start_index, end_index):

        prediction = predict_next(

            values[:index],

            model

        )

        actual = values[index]

        errors.append(

            abs(actual - prediction)

        )

    return mean(errors) if errors else 0.0


def get_demand_trend(values):

    recent_average = mean(values[-4:])

    previous_average = mean(values[-8:-4])

    if recent_average > previous_average:

        direction = "increasing"

    elif recent_average < previous_average:

        direction = "decreasing"

    else:

        direction = "stable"

    percentage_change = (

        (

            (recent_average - previous_average)

            / previous_average

        ) * 100

        if previous_average > 0

        else None

    )

    return {

        "direction": direction,

        "recent_average": round(recent_average, 2),

        "previous_average": round(previous_average, 2),

        "percentage_change": (

            round(percentage_change, 2)

            if percentage_change is not None

            else None

        )

    }


def build_demand_forecast(history_data):

    history = history_data["history"]

    values = [

        item["packages"]

        for item in history

    ]

    if (

        not history_data["sufficient_data"]

        or len(values) < MIN_HISTORY_WEEKS

    ):

        return {

            **history_data,

            "forecast_available": False,

            "forecast": [],

            "evaluation": [],

            "model_name": None,

            "mae": None,

            "baseline_mae": None,

            "total_forecast": None,

            "average_forecast": None,

            "trend": None

        }

    # Reserve the latest four weeks for evaluation

    evaluation_start = (

        len(values) - EVALUATION_WEEKS

    )

    # Use the preceding four weeks for model selection

    selection_start = (

        evaluation_start - MODEL_SELECTION_WEEKS

    )

    model_scores = {

        model: calculate_mae(

            values,

            model,

            selection_start,

            evaluation_start

        )

        for model in MODEL_NAMES

    }

    # Select the model with lower validation error

    selected_model = min(

        model_scores,

        key=model_scores.get

    )

    # Evaluate selected model on separate recent weeks

    selected_mae = calculate_mae(

        values,

        selected_model,

        evaluation_start,

        len(values)

    )

    baseline_mae = calculate_mae(

        values,

        "naive",

        evaluation_start,

        len(values)

    )

    evaluation = []

    for index in range(

        evaluation_start,

        len(values)

    ):

        prediction = predict_next(

            values[:index],

            selected_model

        )

        actual = values[index]

        evaluation.append({

            "week_start": history[index]["week_start"],

            "actual": actual,

            "predicted": round(prediction, 2),

            "absolute_error": round(

                abs(actual - prediction),

                2

            )

        })

    # Generate upcoming weekly forecasts

    forecast_values = list(values)

    forecast = []

    for index in range(FORECAST_WEEKS):

        prediction = max(

            0.0,

            predict_next(

                forecast_values,

                selected_model

            )

        )

        week_start = (

            history_data["current_week_start"]

            + timedelta(weeks=index)

        )

        forecast.append({

            "week_start": week_start,

            "week_end": week_start + timedelta(days=6),

            "packages": round(prediction, 2)

        })

        forecast_values.append(prediction)

    total_forecast = sum(

        item["packages"]

        for item in forecast

    )

    return {

        **history_data,

        "forecast_available": True,

        "selected_model": selected_model,

        "model_name": MODEL_NAMES[selected_model],

        "model_scores": {

            MODEL_NAMES[model]: round(score, 2)

            for model, score in model_scores.items()

        },

        "forecast": forecast,

        "evaluation": evaluation,

        "mae": round(selected_mae, 2),

        "baseline_mae": round(baseline_mae, 2),

        "total_forecast": round(total_forecast, 2),

        "average_forecast": round(

            total_forecast / FORECAST_WEEKS,

            2

        ),

        "evaluation_weeks": EVALUATION_WEEKS,

        "trend": get_demand_trend(values)

    }


def get_product_demand_forecast(seller, product_id):

    history_data = get_product_demand_history(

        seller,

        product_id

    )

    return build_demand_forecast(history_data)
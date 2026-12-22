import json

from datetime import date

from functools import lru_cache

from django.conf import settings


CONFIG_PATH = (

    settings.BASE_DIR

    / "ml_models"

    / "export_forecasting"

    / "export_forecast_config.json"

)


@lru_cache(maxsize=1)
def load_export_config():

    with open(

        CONFIG_PATH,

        encoding="utf-8"

    ) as file:

        return json.load(file)


def get_export_commodities():

    config = load_export_config()

    return [

        (

            commodity,

            config["commodity_labels"][commodity]

        )

        for commodity in config["supported_commodities"]

    ]


def get_export_years():

    config = load_export_config()

    return config["forecast_years"]


def get_export_history(commodity):

    config = load_export_config()

    if commodity not in config["supported_commodities"]:

        raise ValueError("Unsupported commodity.")

    records = [

        {

            "year": row["year"],

            "export_quantity_tonnes": (

                row["export_quantity_tonnes"]

            )

        }

        for row in config["historical_data"]

        if row["item"] == commodity

    ]

    return sorted(

        records,

        key=lambda row: row["year"]

    )
def predict_export(commodity, forecast_year):

    config = load_export_config()

    if commodity not in config["supported_commodities"]:

        raise ValueError("Unsupported commodity.")

    year_text = str(forecast_year).strip()

    if year_text not in [

        str(year) for year in config["forecast_years"]

    ]:

        raise ValueError("Unsupported forecasting year.")

    forecast_year = int(year_text)

    forecast = next(

        (

            row

            for row in config["forecasts"]

            if row["commodity"] == commodity

            and row["forecast_year"] == forecast_year

        ),

        None

    )

    if forecast is None:

        raise ValueError(

            "Forecast not available."

        )

    current_year = date.today().year

    if forecast_year < current_year:

        period_type = "Past-year estimate"

    elif forecast_year == current_year:

        period_type = "Current-year estimate"

    else:

        period_type = "Future experimental forecast"

    performance = next(

        (

            row

            for row in config["performance"]

            if row["horizon_years"] == forecast["horizon_years"]

        ),

        None

    )

    return {

        "status": "success",

        "commodity": commodity,

        "commodity_name": (

            config["commodity_labels"][commodity]

        ),

        "country": config["country"],

        "source": config["source"],

        "unit": config["unit"],

        "latest_observed_year": forecast["latest_observed_year"],

        "forecast_year": forecast_year,

        "horizon_years": forecast["horizon_years"],

        "last_observed_exports_tonnes": (

            forecast["last_observed_exports_tonnes"]

        ),

        "predicted_exports_tonnes": (

            forecast["predicted_exports_tonnes"]

        ),

        "baseline_exports_tonnes": (

            forecast["baseline_exports_tonnes"]

        ),

        "expected_change_percent": (

            forecast["expected_change_percent"]

        ),

        "method": forecast["method"],

        "method_name": (

            config["method_labels"][forecast["method"]]

        ),

        "period_type": period_type,

        "performance": performance,

        "performance_scope": "All evaluated commodities",

        "actual_export_observation_available": False,

        "forecast_source": "Saved experimental forecast",

        "model_status": "Research prototype",

        "production_ready": False,

        "warning": config["warning"]

    }
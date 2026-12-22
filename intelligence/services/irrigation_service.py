import json
import math

from pathlib import Path
from functools import lru_cache

import numpy as np
import pandas as pd

from django.conf import settings


MODEL_DIR = (

    Path(settings.BASE_DIR)

    / "ml_models"

    / "smart_irrigation"

)


@lru_cache(maxsize=1)
def load_irrigation_config():

    with open(

        MODEL_DIR / "irrigation_model_config.json",

        encoding="utf-8-sig"

    ) as file:

        return json.load(file)


@lru_cache(maxsize=1)
def load_weather_metadata():

    with open(

        MODEL_DIR / "weather_integration_metadata.json",

        encoding="utf-8-sig"

    ) as file:

        return json.load(file)


def get_irrigation_options():

    from . import irrigation_core as core

    config = load_irrigation_config()

    weather = load_weather_metadata()

    return {

        "crops": [

            (crop, crop.title())

            for crop in config["supported_irrigation_crops"]

        ],

        "districts": [

            (district, district.title())

            for district in weather["supported_districts"]

        ],

        "soils": [

            (soil, soil.title())

            for soil in core.soil_properties["soil_type"]

        ] + [

            ("custom", "Enter Measured Soil Properties")

        ],

        "first_date": weather["first_date"],

        "last_date": weather["last_date"],

        "district_count": weather["district_count"],

        "weather_records": weather["total_records"]

    }


def get_crop_parameters(crop):

    from . import irrigation_core as core

    crop = str(crop).lower().strip()

    config = load_irrigation_config()

    if crop not in config["supported_irrigation_crops"]:

        raise ValueError("Unsupported irrigation crop.")

    row = core.crop_root_parameters.loc[

        core.crop_root_parameters["crop"] == crop

    ]

    if row.empty:

        raise ValueError(
            "Root parameters are unavailable."
        )

    row = row.iloc[0]

    return {

        "crop": crop,

        "maximum_root_depth": float(
            row["maximum_root_depth"]
        ),

        "depletion_fraction": float(
            row["depletion_fraction"]
        )

    }


def get_soil_parameters(soil_type):

    from . import irrigation_core as core

    soil_type = str(soil_type).lower().strip()

    row = core.soil_properties.loc[

        core.soil_properties["soil_type"] == soil_type

    ]

    if row.empty:

        raise ValueError("Unsupported soil type.")

    row = row.iloc[0]

    return {

        "soil_type": soil_type,

        "field_capacity": float(
            row["field_capacity"]
        ),

        "wilting_point": float(
            row["wilting_point"]
        ),

        "available_water_mm_per_m": float(
            row["available_water_mm_per_m"]
        ),

        "source": "Reference soil properties"

    }


def finite_number(value, name):

    try:

        result = float(value)

    except (TypeError, ValueError):

        raise ValueError(
            f"{name} must be numeric."
        )

    if not math.isfinite(result):

        raise ValueError(
            f"{name} must be finite."
        )

    return result


def generate_irrigation_plan(

    crop,

    district,

    planting_date,

    growth_stages,

    soil_type,

    initial_moisture,

    initial_root_depth,

    area_acres,

    efficiency,

    daily_capacity_litres,

    runoff_fraction,

    maximum_root_depth=None,

    field_capacity=None,

    wilting_point=None

):

    from . import irrigation_core as core

    config = load_irrigation_config()

    weather_metadata = load_weather_metadata()


    crop = str(crop).strip().lower()

    district = str(district).strip().lower()

    soil_type = str(soil_type).strip().lower()


    crop_parameters = get_crop_parameters(crop)


    if district not in weather_metadata["supported_districts"]:

        raise ValueError(
            "Historical weather is unavailable for this district."
        )


    # Validate growth stages

    if len(growth_stages) != 4:

        raise ValueError(
            "Four growth stages are required."
        )

    stage_days = []

    for value in growth_stages:

        days = finite_number(
            value,
            "Growth stage duration"
        )

        if days <= 0 or not days.is_integer():

            raise ValueError(
                "Growth stages must contain positive whole days."
            )

        stage_days.append(int(days))


    total_days = sum(stage_days)

    if total_days > 730:

        raise ValueError(
            "Maximum supported simulation period is 730 days."
        )


    initial_days, development_days, mid_days, late_days = stage_days


    # Validate historical date range

    try:

        start = pd.Timestamp(
            planting_date
        ).normalize()

    except (TypeError, ValueError):

        raise ValueError("Invalid planting date.")


    if pd.isna(start) or start.tzinfo is not None:

        raise ValueError("Invalid planting date.")


    first_date = pd.Timestamp(
        weather_metadata["first_date"]
    )

    last_date = pd.Timestamp(
        weather_metadata["last_date"]
    )


    if start < first_date or start > last_date:

        raise ValueError(
            "Planting date is outside the historical weather period."
        )


    end = start + pd.Timedelta(
        days=total_days - 1
    )


    if end > last_date:

        raise ValueError(
            "The selected season extends beyond available weather data."
        )


    # Load soil parameters

    if soil_type == "custom":

        fc = finite_number(
            field_capacity,
            "Field capacity"
        )

        wp = finite_number(
            wilting_point,
            "Wilting point"
        )

        soil_source = "User-provided measured soil properties"

    else:

        soil = get_soil_parameters(soil_type)

        fc = soil["field_capacity"]

        wp = soil["wilting_point"]

        soil_source = soil["source"]


    # Validate remaining numeric inputs

    initial_moisture = finite_number(
        initial_moisture,
        "Initial soil moisture"
    )

    initial_root_depth = finite_number(
        initial_root_depth,
        "Initial root depth"
    )

    area_acres = finite_number(
        area_acres,
        "Farm area"
    )

    efficiency = finite_number(
        efficiency,
        "Irrigation efficiency"
    )

    daily_capacity_litres = finite_number(
        daily_capacity_litres,
        "Daily water capacity"
    )

    runoff_fraction = finite_number(
        runoff_fraction,
        "Runoff fraction"
    )


    if maximum_root_depth is None:

        maximum_root_depth = crop_parameters[
            "maximum_root_depth"
        ]

    else:

        maximum_root_depth = finite_number(

            maximum_root_depth,

            "Maximum root depth"

        )


    if not 0 <= wp < fc <= 1:

        raise ValueError(
            "Invalid field capacity or wilting point."
        )


    if not wp <= initial_moisture <= fc:

        raise ValueError(
            "Initial moisture must be between wilting point and field capacity."
        )


    if not 0 < initial_root_depth <= maximum_root_depth:

        raise ValueError(
            "Invalid initial or maximum root depth."
        )


    if area_acres <= 0:

        raise ValueError(
            "Farm area must be positive."
        )


    if daily_capacity_litres <= 0:

        raise ValueError(
            "Daily water capacity must be positive."
        )


    if not 0 < efficiency <= 1:

        raise ValueError(
            "Irrigation efficiency must be between 0 and 1."
        )


    if not 0 <= runoff_fraction <= 1:

        raise ValueError(
            "Runoff fraction must be between 0 and 1."
        )


    # Load historical weather for the complete season

    field = core.maharashtra_et0.loc[

        (core.maharashtra_et0["district"] == district)

        & (core.maharashtra_et0["date"] >= start)

        & (core.maharashtra_et0["date"] <= end)

    ].copy()


    field = field.sort_values("date")


    expected_dates = pd.date_range(

        start,

        end,

        freq="D"

    )


    if (

        len(field) != total_days

        or set(field["date"]) != set(expected_dates)

    ):

        raise ValueError(
            "Incomplete historical weather data."
        )


    # Calculate crop age and growth stages

    field["crop_age"] = (

        field["date"] - start

    ).dt.days + 1


    field[["kc", "growth_stage"]] = pd.DataFrame(

        [

            core.get_crop_kc(

                crop,

                age,

                initial_days,

                development_days,

                mid_days,

                late_days

            )

            for age in field["crop_age"]

        ],

        index=field.index

    )


    field["etc_mm"] = (

        field["et0_mm"]

        * field["kc"]

    )


    # Calculate dynamic root depth

    field["root_depth_m"] = field["crop_age"].apply(

        lambda age: core.calculate_root_depth(

            age,

            initial_root_depth,

            maximum_root_depth,

            initial_days + development_days

        )

    )


    # Run the original capacity-limited irrigation simulation

    results = core.simulate_limited_irrigation(

        season=field,

        fc=fc,

        wp=wp,

        initial_moisture=initial_moisture,

        depletion_fraction=crop_parameters[
            "depletion_fraction"
        ],

        efficiency=efficiency,

        runoff_fraction=runoff_fraction,

        area_acres=area_acres,

        daily_capacity_litres=daily_capacity_litres,

        trigger_fraction=config["trigger_fraction"],

        target_fraction=config["refill_target_fraction"]

    )


    # Verify physical consistency

    numeric = results.select_dtypes(
        include="number"
    )


    if not np.isfinite(numeric.to_numpy()).all():

        raise RuntimeError(
            "Simulation produced invalid numeric values."
        )


    expected_depletion = (

        results["added_root_depletion_mm"].sum()

        + results["simulated_et_mm"].sum()

        - results["effective_rainfall_mm"].sum()

        - results["applied_net_mm"].sum()

    )


    actual_depletion = results[
        "soil_depletion_mm"
    ].iloc[-1]


    water_balance_error = abs(

        expected_depletion - actual_depletion

    )


    if not np.isclose(

        expected_depletion,

        actual_depletion,

        atol=1e-6,

        rtol=0

    ):

        raise RuntimeError(
            "Water balance verification failed."
        )


    if (

        results["water_required_litres"].max()

        > daily_capacity_litres + 1e-6

    ):

        raise RuntimeError(
            "Daily irrigation capacity exceeded."
        )


    # Prepare summary

    summary = {

        "season_days": int(len(results)),

        "crop_water_demand_mm": round(

            float(results["crop_water_demand_mm"].sum()),

            2

        ),

        "simulated_et_mm": round(

            float(results["simulated_et_mm"].sum()),

            2

        ),

        "effective_rainfall_mm": round(

            float(results["effective_rainfall_mm"].sum()),

            2

        ),

        "net_irrigation_mm": round(

            float(results["applied_net_mm"].sum()),

            2

        ),

        "total_water_litres": round(

            float(results["water_required_litres"].sum()),

            2

        ),

        "maximum_daily_litres": round(

            float(results["water_required_litres"].max()),

            2

        ),

        "irrigation_events": int(

            results["irrigation_required"].sum()

        ),

        "capacity_limited_days": int(

            results["capacity_limited"].sum()

        ),

        "water_stress_days": int(

            (results["ks"] < 1).sum()

        ),

        "days_above_stress_threshold": int(

            results["above_stress_threshold"].sum()

        ),

        "final_depletion_mm": round(

            float(actual_depletion),

            2

        ),

        "water_balance_error": float(
            water_balance_error
        )

    }


    # Prepare JSON-compatible daily schedule

    results["date"] = pd.to_datetime(

        results["date"]

    ).dt.strftime("%Y-%m-%d")


    daily_schedule = json.loads(

        results.to_json(

            orient="records",

            double_precision=10

        )

    )


    return {

        "status": "success",

        "crop": crop,

        "district": district,

        "planting_date": start.strftime("%Y-%m-%d"),

        "harvest_date": end.strftime("%Y-%m-%d"),

        "area_acres": area_acres,

        "soil_type": soil_type,

        "soil_source": soil_source,

        "field_capacity": fc,

        "wilting_point": wp,

        "initial_moisture": initial_moisture,

        "initial_root_depth": initial_root_depth,

        "maximum_root_depth": maximum_root_depth,

        "growth_stages": stage_days,

        "efficiency": efficiency,

        "runoff_fraction": runoff_fraction,

        "daily_capacity_litres": daily_capacity_litres,

        "summary": summary,

        "daily_schedule": daily_schedule,

        "irrigation_schedule": [

            row for row in daily_schedule

            if row["irrigation_required"]

        ],

        "model_name": config["model_name"],

        "method": config["method"],

        "weather_source": "NASA POWER",

        "historical_simulation": True,

        "field_validated": False,

        "production_ready": False,

        "warning": (

            "Historical irrigation simulation only. "

            "Actual irrigation requirements depend on current weather, "

            "measured soil moisture and local field conditions."

        )

    }
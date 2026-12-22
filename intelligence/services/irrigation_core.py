"""Original AgriSetu irrigation simulation functions."""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

MODEL_DIR = ROOT / "ml_models" / "smart_irrigation"


# Load crop coefficients

crop_coefficients = pd.read_csv(

    MODEL_DIR / "crop_coefficients.csv"

)


# Load crop root parameters

crop_root_parameters = pd.read_csv(

    MODEL_DIR / "crop_root_parameters.csv"

)


# Load soil properties

soil_properties = pd.read_csv(

    MODEL_DIR / "soil_properties.csv"

)


# Load historical weather

maharashtra_et0 = pd.read_csv(

    MODEL_DIR / "irrigation_weather.csv",

    parse_dates=["date"]

)


# Restore original notebook rainfall column

maharashtra_et0 = maharashtra_et0.rename(columns={

    "rainfall_mm": "PRECTOTCORR"

})

# Original notebook cell 36

def get_crop_kc(

    crop,

    crop_age,

    initial_days,

    development_days,

    mid_days,

    late_days

):

    crop = crop.lower().strip()

    row = crop_coefficients[

        crop_coefficients["crop"] == crop

    ]

    if row.empty:

        raise ValueError("Unsupported crop")

    durations = [

        initial_days,

        development_days,

        mid_days,

        late_days

    ]

    if any(

        int(value) != value or value <= 0

        for value in durations

    ):

        raise ValueError("Invalid growth stage duration")

    if int(crop_age) != crop_age or crop_age < 1:

        raise ValueError(
            "Crop age must be a positive whole number"
        )

    kc_initial = float(
        row.iloc[0]["kc_initial"]
    )

    kc_mid = float(
        row.iloc[0]["kc_mid"]
    )

    kc_end = float(
        row.iloc[0]["kc_end"]
    )

    total_days = sum(durations)

    if crop_age > total_days:

        raise ValueError(
            "Crop age exceeds the specified growing season"
        )

    if crop_age <= initial_days:

        return kc_initial, "Initial"

    elif crop_age <= initial_days + development_days:

        progress = (

            crop_age - initial_days

        ) / development_days

        kc = kc_initial + (

            kc_mid - kc_initial

        ) * progress

        return kc, "Development"

    elif crop_age <= (

        initial_days

        + development_days

        + mid_days

    ):

        return kc_mid, "Mid-season"

    else:

        progress = (

            crop_age

            - initial_days

            - development_days

            - mid_days

        ) / late_days

        kc = kc_mid + (

            kc_end - kc_mid

        ) * progress

        return kc, "Late-season"

# Original notebook cell 48

def calculate_root_depth(

    crop_age,

    initial_depth,

    maximum_depth,

    root_growth_days

):

    if crop_age < 1:

        raise ValueError("Invalid crop age")

    if initial_depth <= 0 or maximum_depth < initial_depth:

        raise ValueError("Invalid root depth")

    if root_growth_days <= 1:

        raise ValueError("Invalid root growth duration")

    progress = np.clip(

        (crop_age - 1) / (root_growth_days - 1),

        0,

        1

    )

    return initial_depth + (

        maximum_depth - initial_depth

    ) * progress

# Original notebook cell 50

def calculate_available_water(

    field_capacity,

    wilting_point,

    root_depth,

    depletion_fraction

):

    if not 0 <= wilting_point < field_capacity <= 1:

        raise ValueError("Invalid soil moisture parameters")

    if root_depth <= 0:

        raise ValueError("Invalid root depth")

    if not 0 < depletion_fraction < 1:

        raise ValueError("Invalid depletion fraction")

    taw = (

        1000

        * (field_capacity - wilting_point)

        * root_depth

    )

    raw = taw * depletion_fraction

    return taw, raw

# Original notebook cell 59

def simulate_limited_irrigation(

    season,

    fc,

    wp,

    initial_moisture,

    depletion_fraction,

    efficiency,

    runoff_fraction,

    area_acres,

    daily_capacity_litres,

    trigger_fraction=0.80,

    target_fraction=0.40

):

    if not 0 <= wp <= initial_moisture <= fc <= 1:

        raise ValueError("Invalid soil parameters")

    if fc <= wp:

        raise ValueError("Field capacity must exceed wilting point")

    if not 0 < efficiency <= 1:

        raise ValueError("Invalid efficiency")

    if not 0 <= runoff_fraction <= 1:

        raise ValueError("Invalid runoff fraction")

    if not 0 < depletion_fraction < 1:

        raise ValueError("Invalid depletion fraction")

    if area_acres <= 0 or daily_capacity_litres <= 0:

        raise ValueError("Invalid area or irrigation capacity")

    if not 0 <= target_fraction < trigger_fraction <= 1:

        raise ValueError("Invalid irrigation thresholds")

    results = []

    previous_depth = 0.0

    depletion = 0.0

    area_m2 = area_acres * 4046.8564224

    max_net_mm = (

        daily_capacity_litres

        / area_m2

        * efficiency

    )

    for _, row in season.iterrows():

        root_depth = float(row["root_depth_m"])

        etc = float(row["etc_mm"])

        rainfall = float(row["PRECTOTCORR"])

        new_root_depth = max(

            root_depth - previous_depth,

            0

        )

        added_depletion = (

            1000

            * (fc - initial_moisture)

            * new_root_depth

        )

        depletion += added_depletion

        p = np.clip(

            depletion_fraction

            + 0.04 * (5 - etc),

            0.1,

            0.8

        )

        taw, raw = calculate_available_water(

            fc,

            wp,

            root_depth,

            p

        )

        runoff = rainfall * runoff_fraction

        infiltration = rainfall - runoff

        effective_rainfall = min(

            infiltration,

            depletion

        )

        drainage = (

            infiltration - effective_rainfall

        )

        depletion -= effective_rainfall

        if depletion <= raw:

            ks = 1.0

        else:

            ks = np.clip(

                (taw - depletion)

                / (taw - raw),

                0,

                1

            )

        simulated_et = min(

            etc * ks,

            max(taw - depletion, 0)

        )

        depletion += simulated_et

        trigger = raw * trigger_fraction

        target = raw * target_fraction

        # Determine estimated irrigation requirement

        if depletion >= trigger:

            required_net = max(

                depletion - target,

                0

            )

        else:

            required_net = 0.0

        # Apply daily system capacity limit

        applied_net = min(

            required_net,

            max_net_mm

        )

        depletion -= applied_net

        gross_irrigation = (

            applied_net / efficiency

        )

        water_litres = (

            gross_irrigation * area_m2

        )

        results.append({

            "date": row["date"],

            "crop_age": row["crop_age"],

            "growth_stage": row["growth_stage"],

            "root_depth_m": root_depth,

            "added_root_depletion_mm": added_depletion,

            "crop_water_demand_mm": etc,

            "simulated_et_mm": simulated_et,

            "effective_rainfall_mm": effective_rainfall,

            "runoff_mm": runoff,

            "drainage_mm": drainage,

            "taw_mm": taw,

            "raw_mm": raw,

            "ks": ks,

            "required_net_mm": required_net,

            "applied_net_mm": applied_net,

            "gross_irrigation_mm": gross_irrigation,

            "water_required_litres": water_litres,

            "soil_depletion_mm": depletion,

            "capacity_limited": required_net > max_net_mm,

            "above_stress_threshold": depletion > raw,

            "irrigation_required": applied_net > 0

        })

        previous_depth = root_depth

    return pd.DataFrame(results)

# Original notebook cell 68

def estimate_irrigation(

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

    maximum_root_depth=None

):

    crop = crop.lower().strip()

    district = district.lower().strip()

    soil_type = soil_type.lower().strip()

    if crop == "rice":

        raise ValueError(
            "Flooded rice requires a separate irrigation model"
        )

    root_row = crop_root_parameters.loc[

        crop_root_parameters["crop"] == crop

    ]

    if root_row.empty:

        raise ValueError("Unsupported crop")

    soil_row = soil_properties.loc[

        soil_properties["soil_type"] == soil_type

    ]

    if soil_row.empty:

        raise ValueError("Unsupported soil type")

    if len(growth_stages) != 4:

        raise ValueError("Four growth stages are required")

    if any(

        days <= 0 or int(days) != days

        for days in growth_stages

    ):

        raise ValueError("Invalid growth stage durations")

    initial_days, development_days, mid_days, late_days = (

        int(days) for days in growth_stages

    )

    total_days = sum(growth_stages)

    start = pd.Timestamp(
        planting_date
    ).normalize()

    end = start + pd.Timedelta(

        days=total_days - 1

    )

    field = maharashtra_et0.loc[

        (maharashtra_et0["district"] == district)

        & (maharashtra_et0["date"] >= start)

        & (maharashtra_et0["date"] <= end)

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
            "Incomplete historical weather data"
        )

    field["crop_age"] = (

        field["date"] - start

    ).dt.days + 1

    field[["kc", "growth_stage"]] = pd.DataFrame(

        [

            get_crop_kc(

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

    if maximum_root_depth is None:

        maximum_root_depth = float(

            root_row.iloc[0]["maximum_root_depth"]

        )

    field["root_depth_m"] = field["crop_age"].apply(

        lambda age: calculate_root_depth(

            age,

            initial_root_depth,

            maximum_root_depth,

            initial_days + development_days

        )

    )

    results = simulate_limited_irrigation(

        season=field,

        fc=float(
            soil_row.iloc[0]["field_capacity"]
        ),

        wp=float(
            soil_row.iloc[0]["wilting_point"]
        ),

        initial_moisture=initial_moisture,

        depletion_fraction=float(
            root_row.iloc[0]["depletion_fraction"]
        ),

        efficiency=efficiency,

        runoff_fraction=runoff_fraction,

        area_acres=area_acres,

        daily_capacity_litres=daily_capacity_litres

    )

    results["crop"] = crop

    results["district"] = district

    return results

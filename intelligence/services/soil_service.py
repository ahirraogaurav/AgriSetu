import json
import importlib.util

from pathlib import Path
from functools import lru_cache

import numpy as np

from django.conf import settings


MODEL_DIR = (

    Path(settings.BASE_DIR)

    / "ml_models"

    / "soil_classification"

)


CONFIG_PATH = MODEL_DIR / "soil_model_config.json"

RULE_PATH = MODEL_DIR / "soil_texture_rules.py"


@lru_cache(maxsize=1)
def load_soil_config():

    with open(

        CONFIG_PATH,

        encoding="utf-8-sig"

    ) as file:

        return json.load(file)


@lru_cache(maxsize=1)
def load_soil_rules():

    spec = importlib.util.spec_from_file_location(

        "agrisetu_soil_texture_rules",

        RULE_PATH

    )


    if spec is None or spec.loader is None:

        raise RuntimeError(
            "Unable to load soil texture rules."
        )


    module = importlib.util.module_from_spec(
        spec
    )


    spec.loader.exec_module(module)


    return module.classify_soil_texture


def get_supported_soil_textures():

    config = load_soil_config()


    return [

        (texture, texture.title())

        for texture in config["supported_soil_textures"]

    ]


def get_soil_model_info():

    config = load_soil_config()

    ml_model = config["ml_model"]


    return {

        "primary_method": "USDA texture rules",

        "supported_textures": len(
            config["supported_soil_textures"]
        ),

        "ml_model_name": ml_model["algorithm"],

        "ml_enabled": False,

        "ml_test_accuracy_percent": round(

            ml_model["test_accuracy"] * 100,

            2

        ),

        "ml_test_macro_f1": ml_model["test_macro_f1"],

        "ml_status": ml_model["status"]

    }


def classify_soil(sand_pct, silt_pct, clay_pct):

    config = load_soil_config()


    try:

        values = np.array(

            [

                sand_pct,

                silt_pct,

                clay_pct

            ],

            dtype=float

        )


    except (ValueError, TypeError):

        raise ValueError(

            "Sand, silt and clay must be numeric."

        )


    if not np.isfinite(values).all():

        raise ValueError(
            "Soil composition must contain finite values."
        )


    if (values < 0).any() or (values > 100).any():

        raise ValueError(

            "Each soil percentage must be between 0 and 100."

        )


    total = float(values.sum())


    if abs(total - 100) > 1:

        raise ValueError(

            "Sand, silt and clay should total 100%. "

            "A maximum rounding difference of 1% is allowed."

        )


    normalized = values / total * 100


    normalized_sand = float(normalized[0])

    normalized_silt = float(normalized[1])

    normalized_clay = float(normalized[2])


    rules = load_soil_rules()


    texture = rules(

        float(values[0]),

        float(values[1]),

        float(values[2])

    )


    result = {

        "original_sand_pct": float(values[0]),

        "original_silt_pct": float(values[1]),

        "original_clay_pct": float(values[2]),

        "original_total_pct": round(total, 6),

        "sand_pct": round(normalized_sand, 6),

        "silt_pct": round(normalized_silt, 6),

        "clay_pct": round(normalized_clay, 6),

        "normalized_total_pct": 100.0,

        "normalization_applied": bool(

            not np.isclose(
                total,
                100.0,
                atol=1e-8,
                rtol=0
            )

        ),

        "method": "USDA texture rules",

        "ml_used": False,

        "warning": (

            "Classification depends on the accuracy of the measured "

            "sand, silt and clay percentages. Soil texture alone "

            "does not establish nutrient levels, field capacity "

            "or fertilizer requirements."

        )

    }


    if texture == "invalid":

        raise ValueError(
            "Invalid soil composition."
        )


    if texture not in config["supported_soil_textures"]:

        return {

            **result,

            "status": "Unclassified",

            "soil_texture": "unclassified",

            "soil_texture_name": "Unclassified",

            "message": (

                "The supplied composition could not be "

                "classified using the saved texture rules."

            )

        }


    return {

        **result,

        "status": "Classified",

        "soil_texture": texture,

        "soil_texture_name": texture.title()

    }
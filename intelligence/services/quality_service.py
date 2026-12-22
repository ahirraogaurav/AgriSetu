import json
from pathlib import Path
from functools import lru_cache

import numpy as np

from PIL import Image, ImageOps, UnidentifiedImageError

from django.conf import settings


MODEL_DIR = (
    Path(settings.BASE_DIR)
    / "ml_models"
    / "crop_quality"
)

MODEL_PATH = MODEL_DIR / "crop_quality_model.keras"

CLASS_PATH = MODEL_DIR / "class_names.json"

CONFIG_PATH = MODEL_DIR / "quality_model_config.json"


PRODUCE_NAMES = {

    "banana": "Banana",
    "bittermelon": "Bitter Melon",
    "cucumber": "Cucumber",
    "eggplant": "Eggplant",
    "orange": "Orange",
    "papaya": "Papaya",
    "pineapple": "Pineapple",
    "tomato": "Tomato"

}


FRESHNESS_NAMES = {

    "fresh": "Fresh",
    "semi_fresh": "Semi-fresh",
    "rotten": "Rotten"

}


@lru_cache(maxsize=1)
def load_quality_config():

    with open(CONFIG_PATH, encoding="utf-8-sig") as file:

        config = json.load(file)

    with open(CLASS_PATH, encoding="utf-8-sig") as file:

        class_names = json.load(file)

    if class_names != config["class_names"]:

        raise RuntimeError(
            "Quality model class mapping does not match."
        )

    return config


@lru_cache(maxsize=1)
def load_quality_model():

    from keras.models import load_model

    config = load_quality_config()

    model = load_model(
        MODEL_PATH,
        compile=False
    )

    if tuple(model.input_shape[-3:]) != tuple(config["input_size"]):

        raise RuntimeError(
            "Invalid quality model input shape."
        )

    if model.output_shape[-1] != len(config["class_names"]):

        raise RuntimeError(
            "Invalid quality model output shape."
        )

    return model


def get_supported_produce():

    config = load_quality_config()

    return [

        (crop, PRODUCE_NAMES[crop])

        for crop in config["supported_produce"]

    ]


def preprocess_quality_image(image_path):

    try:

        with Image.open(image_path) as image:

            if image.width * image.height > 25_000_000:

                raise ValueError("Image resolution is too large.")

            image = ImageOps.exif_transpose(image)

            image = image.convert("RGB")

            image = image.resize(
                (224, 224),
                Image.Resampling.BILINEAR
            )

            image_array = np.asarray(
                image,
                dtype=np.float32
            )

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError
    ) as error:

        raise ValueError(
            "Please upload a valid image."
        ) from error

    return np.expand_dims(
        image_array,
        axis=0
    )


def predict_quality(image_path, selected_crop):

    config = load_quality_config()

    selected_crop = str(selected_crop).strip().lower()

    if selected_crop not in config["supported_produce"]:

        raise ValueError(
            "Unsupported fruit or vegetable."
        )

    model = load_quality_model()

    image_array = preprocess_quality_image(image_path)

    probabilities = model.predict(
        image_array,
        verbose=0
    )[0]

    if (

        not np.isfinite(probabilities).all()

        or (probabilities < 0).any()

        or (probabilities > 1).any()

        or not np.isclose(probabilities.sum(), 1.0, atol=0.001)

    ):

        raise RuntimeError("Invalid model prediction.")

    index = int(np.argmax(probabilities))

    confidence = float(probabilities[index])

    predicted_class = config["class_names"][index]

    predicted_crop = config[
        "class_to_produce"
    ][predicted_class]

    predicted_freshness = config[
        "class_to_freshness"
    ][predicted_class]

    threshold = float(config["confidence_threshold"])

    warning = (
        "This is an experimental visual freshness assessment. "
        "It does not certify food safety or detect all contamination."
    )

    result = {

        "selected_crop": selected_crop,

        "selected_crop_name": PRODUCE_NAMES[selected_crop],

        "confidence": confidence,

        "confidence_percent": round(confidence * 100, 2),

        "confidence_threshold": threshold,

        "model_name": config["model_name"],

        "model_status": "Research prototype",

        "production_ready": False,

        "validator_enabled": False,

        "warning": warning

    }

    if confidence < threshold:

        return {

            **result,

            "status": "Uncertain",

            "reason": "low_confidence",

            "message": (
                "Prediction confidence is low. "
                "Please upload another clear image."
            )

        }

    if predicted_crop != selected_crop:

        return {

            **result,

            "status": "Uncertain",

            "reason": "crop_mismatch",

            "message": (
                "The predicted produce does not match "
                "your selected produce."
            )

        }

    return {

        **result,

        "status": "Accepted",

        "produce": predicted_crop,

        "produce_name": PRODUCE_NAMES[predicted_crop],

        "freshness": predicted_freshness,

        "freshness_name": FRESHNESS_NAMES[predicted_freshness],

        "predicted_class": predicted_class

    }
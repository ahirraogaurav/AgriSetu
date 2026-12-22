import json

from pathlib import Path

from functools import lru_cache

import numpy as np

from django.conf import settings


MODEL_DIR = (

    Path(settings.BASE_DIR)

    / "ml_models"

    / "nutrient_deficiency"

)

MODEL_PATH = MODEL_DIR / "nutrient_model.keras"

CLASS_PATH = MODEL_DIR / "class_names.json"

CONFIG_PATH = MODEL_DIR / "nutrient_model_config.json"


CLASS_DISPLAY_NAMES = {

    "healthy": "Healthy",

    "magnesium_deficiency": "Magnesium Deficiency",

    "nitrogen_deficiency": "Nitrogen Deficiency",

    "phosphorus_deficiency": "Phosphorus Deficiency",

    "potassium_deficiency": "Potassium Deficiency"

}


@lru_cache(maxsize=1)
def load_nutrient_config():

    with open(CONFIG_PATH, encoding="utf-8-sig") as file:

        config = json.load(file)

    with open(CLASS_PATH, encoding="utf-8-sig") as file:

        class_names = json.load(file)

    if class_names != config["class_names"]:

        raise RuntimeError(
            "Nutrient model class mapping mismatch."
        )

    return config


@lru_cache(maxsize=1)
def load_nutrient_model():

    from keras.models import load_model

    config = load_nutrient_config()

    model = load_model(
        MODEL_PATH,
        compile=False
    )

    if tuple(model.input_shape[-3:]) != tuple(config["input_size"]):

        raise RuntimeError(
            "Invalid model input shape."
        )

    if model.output_shape[-1] != len(config["class_names"]):

        raise RuntimeError(
            "Invalid model output shape."
        )

    return model


def get_nutrient_classes():

    config = load_nutrient_config()

    return [

        (name, CLASS_DISPLAY_NAMES[name])

        for name in config["class_names"]

    ]


def preprocess_nutrient_image(image_source):

    import tensorflow as tf

    MAX_SIZE = 5 * 1024 * 1024

    if hasattr(image_source, "read"):

        image_source.seek(0)

        image_bytes = image_source.read(MAX_SIZE + 1)

        image_source.seek(0)

        if len(image_bytes) > MAX_SIZE:

            raise ValueError(
                "Image size must not exceed 5 MB."
            )

        image = tf.convert_to_tensor(
            image_bytes,
            dtype=tf.string
        )

    else:

        image_path = Path(image_source)

        if not image_path.is_file():

            raise ValueError(
                "Image file not found."
            )

        image = tf.io.read_file(
            str(image_path)
        )

    try:

        image = tf.io.decode_image(

            image,

            channels=3,

            expand_animations=False

        )

    except tf.errors.InvalidArgumentError as error:

        raise ValueError(
            "Unable to decode the image."
        ) from error


    image.set_shape([None, None, 3])

    image = tf.image.resize(

        image,

        (224, 224)

    )

    image = tf.cast(
        image,
        tf.float32
    )

    return tf.expand_dims(
        image,
        axis=0
    )


def predict_nutrient_research(image_path):

    config = load_nutrient_config()

    model = load_nutrient_model()

    image_array = preprocess_nutrient_image(
        image_path
    )

    probabilities = model(

        image_array,

        training=False

    ).numpy()[0]


    if (

        not np.isfinite(probabilities).all()

        or (probabilities < 0).any()

        or (probabilities > 1).any()

        or not np.isclose(
            probabilities.sum(),
            1.0,
            atol=0.001
        )

    ):

        raise RuntimeError(
            "Invalid model prediction."
        )


    index = int(np.argmax(probabilities))

    confidence = float(probabilities[index])

    predicted_class = config["class_names"][index]

    threshold = config["confidence_threshold"]


    top_indices = np.argsort(
        probabilities
    )[::-1][:3]


    top_predictions = []

    for i in top_indices:

        class_name = config["class_names"][int(i)]

        top_predictions.append({

            "class_name": class_name,

            "display_name": CLASS_DISPLAY_NAMES[
                class_name
            ],

            "confidence_percent": round(
                float(probabilities[i]) * 100,
                2
            )

        })


    accepted = confidence >= threshold


    return {

        "status": (

            "Experimental prediction"

            if accepted

            else "Uncertain"

        ),

        "accepted": bool(accepted),

        "crop": "Maize",

        "predicted_class": predicted_class,

        "prediction_name": (

            CLASS_DISPLAY_NAMES[predicted_class]

            if accepted

            else "Uncertain"

        ),

        "confidence": confidence,

        "confidence_percent": round(
            confidence * 100,
            2
        ),

        "confidence_threshold": threshold,

        "top_predictions": top_predictions,

        "model_name": config["model_name"],

        "model_status": "Research prototype",

        "production_ready": False,

        "automatic_diagnosis_enabled": False,

        "warning": config["warning"]

    }
@lru_cache(maxsize=1)
def load_nutrient_demo():

    catalog_path = (

        MODEL_DIR

        / "nutrient_demo_catalog.json"

    )

    with open(catalog_path, encoding="utf-8") as file:

        catalog = json.load(file)

    return {

        sample["sample_id"]: sample

        for sample in catalog["samples"]

    }


def get_nutrient_demo_samples():

    return list(
        load_nutrient_demo().values()
    )


def get_nutrient_demo_sample(sample_id):

    samples = load_nutrient_demo()

    if sample_id not in samples:

        raise ValueError(
            "Unknown demonstration sample."
        )

    return samples[sample_id]


def get_nutrient_demo_image(sample_id):

    sample = get_nutrient_demo_sample(
        sample_id
    )

    path = (

        MODEL_DIR

        / "demo_images"

        / f"{sample['sample_id']}.jpg"

    )

    if not path.is_file():

        raise ValueError(
            "Demonstration image not found."
        )

    return path
from functools import lru_cache

from django.conf import settings

import numpy as np


MODEL_PATH = (

    settings.BASE_DIR

    / "ml_models"

    / "plant_disease"

    / "leaf_validator.keras"
)

IMG_SIZE = (224, 224)

LEAF_THRESHOLD = 0.80


@lru_cache(maxsize=1)
def load_validator():

    import tensorflow as tf

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            "Leaf validation model not found."
        )

    return tf.keras.models.load_model(

        MODEL_PATH,

        compile=False
    )


def validate_leaf(image):

    import tensorflow as tf

    array = np.asarray(

        image.convert("RGB"),

        dtype=np.float32
    )

    array = tf.image.resize(

        array,

        IMG_SIZE,

        method="bilinear"
    )

    array = tf.expand_dims(

        array,

        axis=0
    )

    model = load_validator()

    probability = float(

        model(array, training=False).numpy()[0][0]
    )

    if not np.isfinite(probability) or not 0 <= probability <= 1:

        raise ValueError("Invalid leaf validation score.")

    return {

        "is_leaf": probability >= LEAF_THRESHOLD,

        "confidence": probability,

        "percentage": round(probability * 100, 2)
    }
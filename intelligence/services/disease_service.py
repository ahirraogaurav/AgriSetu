import json
import logging

from io import BytesIO

from functools import lru_cache

from django.conf import settings

import numpy as np

from PIL import Image, ImageOps

from .leaf_validator import validate_leaf

from .disease_info import describe


logger = logging.getLogger(__name__)


MODEL_DIR = (

    settings.BASE_DIR

    / "ml_models"

    / "plant_disease"
)

MODEL_PATH = MODEL_DIR / "trained_model.keras"

CLASSES_PATH = MODEL_DIR / "class_names.json"

IMG_SIZE = (128, 128)

SHOW_SIZE = (256, 256)

MAX_UPLOAD_BYTES = 8 * 1024 * 1024

MAX_PIXELS = 40_000_000


@lru_cache(maxsize=1)
def load_disease_model():

    import tensorflow as tf

    model = tf.keras.models.load_model(

        MODEL_PATH,

        compile=False
    )

    with open(

        CLASSES_PATH,

        encoding="utf-8"

    ) as file:

        classes = json.load(file)

    if len(classes) != model.output_shape[-1]:

        raise ValueError(
            "Disease class count does not match model output."
        )

    return model, classes


def open_image(uploaded_file):

    uploaded_file.seek(0)

    try:

        content = uploaded_file.read(MAX_UPLOAD_BYTES + 1)

        if len(content) > MAX_UPLOAD_BYTES:

            raise ValueError(
                "Image size must be below 8 MB."
            )

        with Image.open(BytesIO(content)) as image:

            if image.format not in ["JPEG", "PNG", "WEBP"]:

                raise ValueError(
                    "Please upload a JPG, PNG or WEBP image."
                )

            if image.width * image.height > MAX_PIXELS:

                raise ValueError(
                    "Image dimensions are too large."
                )

            if getattr(image, "n_frames", 1) != 1:

                raise ValueError(
                    "Animated images are not supported."
                )

            return ImageOps.exif_transpose(
                image
            ).convert("RGB")

    finally:

        uploaded_file.seek(0)


def preprocess_image(image):

    import tensorflow as tf

    display_image = ImageOps.fit(

        image,

        SHOW_SIZE,

        method=Image.Resampling.LANCZOS
    )

    array = np.asarray(

        display_image,

        dtype=np.float32
    )

    array = tf.image.resize(

        array[None],

        IMG_SIZE,

        method="bilinear"
    )

    return display_image, array


def predict_disease(array, top=3):

    model, classes = load_disease_model()

    probabilities = model(

        array,

        training=False

    ).numpy()[0]

    if (

        not np.isfinite(probabilities).all()

        or (probabilities < 0).any()

        or (probabilities > 1).any()

        or not np.isclose(probabilities.sum(), 1.0, atol=0.01)

    ):

        raise ValueError("Invalid disease model scores.")

    order = np.argsort(

        probabilities

    )[::-1][:top]

    return [

        {

            "label": classes[index],

            "confidence": float(probabilities[index]),

            "percentage": round(

                float(probabilities[index]) * 100,

                2
            )
        }

        for index in order
    ]


def generate_gradcam(array, display_image, class_index):

    import tensorflow as tf

    model, classes = load_disease_model()

    layers = [

        layer

        for layer in model.layers

        if not isinstance(

            layer,

            tf.keras.layers.InputLayer
        )
    ]

    last_conv = model.get_layer("conv2d_25")

    with tf.GradientTape() as tape:

        output = tf.convert_to_tensor(array)

        for layer in layers:

            output = layer(

                output,

                training=False
            )

            if layer is last_conv:

                feature_maps = output

                tape.watch(feature_maps)

        score = output[:, class_index]

    gradients = tape.gradient(

        score,

        feature_maps
    )

    if gradients is None:

        return None

    weights = tf.reduce_mean(

        gradients,

        axis=(1, 2)
    )

    heatmap = tf.nn.relu(

        tf.reduce_sum(

            feature_maps * weights[:, None, None, :],

            axis=-1

        )

    )[0].numpy()

    maximum = float(np.max(heatmap))

    if not np.isfinite(heatmap).all() or maximum <= 0:

        return None

    heatmap = heatmap / maximum

    heatmap_image = Image.fromarray(

        (heatmap * 255).astype("uint8")

    ).resize(

        display_image.size,

        Image.Resampling.BICUBIC
    )

    x = np.asarray(

        heatmap_image,

        dtype=np.float32

    ) / 255.0

    red = np.clip(

        1.5 - np.abs(4 * x - 3),

        0, 1
    )

    green = np.clip(

        1.5 - np.abs(4 * x - 2),

        0, 1
    )

    blue = np.clip(

        1.5 - np.abs(4 * x - 1),

        0, 1
    )

    heat_colors = np.stack(

        [red, green, blue],

        axis=-1
    )

    original = np.asarray(

        display_image,

        dtype=np.float32

    ) / 255.0

    overlay = (

        0.55 * original

        + 0.45 * heat_colors
    )

    overlay = (

        np.clip(overlay, 0, 1) * 255

    ).astype("uint8")

    return Image.fromarray(overlay)


def scan_leaf(uploaded_file):

    image = open_image(uploaded_file)

    leaf_result = validate_leaf(image)

    if not leaf_result["is_leaf"]:

        return {

            "is_leaf": False,

            "leaf_score": leaf_result["confidence"],

            "leaf_percentage": leaf_result["percentage"],

            "message": (
                "Please upload a clear crop leaf image."
            )
        }

    display_image, array = preprocess_image(image)

    predictions = predict_disease(array)

    best = predictions[0]

    model, classes = load_disease_model()

    class_index = classes.index(best["label"])

    gradcam = None

    try:

        gradcam = generate_gradcam(

            array,

            display_image,

            class_index
        )

    except Exception:

        logger.exception("Grad-CAM generation failed")

    return {

        "is_leaf": True,

        "leaf_score": leaf_result["confidence"],

        "leaf_percentage": leaf_result["percentage"],

        "label": best["label"],

        "confidence": best["confidence"],

        "percentage": best["percentage"],

        "predictions": predictions,

        "description": describe(best["label"]),

        "original_image": display_image,

        "gradcam_image": gradcam
    }
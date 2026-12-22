import io
import json
import logging
import subprocess
import tempfile

from pathlib import Path
from functools import lru_cache

from PIL import Image, ImageOps, UnidentifiedImageError

from django.conf import settings


logger = logging.getLogger(__name__)


ROOT = Path(settings.BASE_DIR)

MODEL_DIR = ROOT / "ml_models" / "weed_detection"

CONFIG_PATH = MODEL_DIR / "weed_model_config.json"

WORKER_PATH = ROOT / "scripts" / "weed_inference_worker.py"

MAX_IMAGE_SIZE = 5 * 1024 * 1024

MAX_IMAGE_PIXELS = 25_000_000

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


class WeedInputError(ValueError):

    pass


class WeedInferenceError(RuntimeError):

    pass


@lru_cache(maxsize=1)
def load_weed_config():

    with open(CONFIG_PATH, encoding="utf-8") as file:

        return json.load(file)


def prepare_weed_image(uploaded_image, destination):

    uploaded_image.seek(0)

    content = uploaded_image.read(MAX_IMAGE_SIZE + 1)

    if not content:

        raise WeedInputError("Please upload an image.")

    if len(content) > MAX_IMAGE_SIZE:

        raise WeedInputError(
            "Image size must be below 5 MB."
        )

    try:

        with Image.open(io.BytesIO(content)) as image:

            if image.format not in ALLOWED_FORMATS:

                raise WeedInputError(
                    "Upload a JPG, PNG or WEBP image."
                )

            if image.width * image.height > MAX_IMAGE_PIXELS:

                raise WeedInputError(
                    "Image resolution is too large."
                )

            image.verify()

        with Image.open(io.BytesIO(content)) as image:

            image = ImageOps.exif_transpose(image)

            image = image.convert("RGB")

            image.thumbnail((2048, 2048))

            image.save(

                destination,

                format="JPEG",

                quality=95

            )

    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        OSError
    ) as error:

        raise WeedInputError(
            "Invalid or damaged image."
        ) from error


def predict_weed(uploaded_image):

    config = load_weed_config()

    if not config["research_upload_enabled"]:

        raise WeedInferenceError(
            "Weed detection is currently unavailable."
        )

    python_path = settings.WEED_PYTHON

    if not python_path or not Path(python_path).is_file():

        raise WeedInferenceError(
            "Weed detection environment is not configured."
        )

    with tempfile.TemporaryDirectory(
        prefix="agrisetu_weed_"
    ) as temporary_folder:

        folder = Path(temporary_folder)

        input_path = folder / "input.jpg"

        output_image = folder / "annotated.jpg"

        output_json = folder / "result.json"

        prepare_weed_image(

            uploaded_image,

            input_path

        )

        command = [

            python_path,

            str(WORKER_PATH),

            str(input_path),

            str(output_image),

            str(output_json)

        ]

        try:

            process = subprocess.run(

                command,

                cwd=str(ROOT),

                capture_output=True,

                text=True,

                encoding="utf-8",

                errors="replace",

                timeout=120,

                check=True

            )

        except subprocess.TimeoutExpired as error:

            raise WeedInferenceError(
                "Detection timed out. Please try again."
            ) from error

        except subprocess.CalledProcessError as error:

            logger.error(
                "Weed worker failed: %s",
                error.stderr
            )

            raise WeedInferenceError(
                "Unable to complete weed detection."
            ) from error

        except OSError as error:

            logger.exception("Unable to start weed worker")

            raise WeedInferenceError(
                "Weed detection service is unavailable."
            ) from error

        if not output_json.exists() or not output_image.exists():

            raise WeedInferenceError(
                "Detection results were not generated."
            )

        with open(output_json, encoding="utf-8") as file:

            result = json.load(file)

        if result.get("status") != "success":

            raise WeedInferenceError(
                "Unable to process detection results."
            )

        if output_image.stat().st_size > 2 * 1024 * 1024:

            raise WeedInferenceError(
                "Generated preview is too large."
            )

        annotated_image = output_image.read_bytes()

        return result, annotated_image
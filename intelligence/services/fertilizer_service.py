import os
import json
import logging
import subprocess

from django.conf import settings


logger = logging.getLogger(__name__)


FERTILIZER_ENV = (
    settings.BASE_DIR
    / ".venv_fertilizer"
)

if os.name == "nt":

    FERTILIZER_PYTHON = (

        FERTILIZER_ENV

        / "Scripts"

        / "python.exe"

    )

else:

    FERTILIZER_PYTHON = (

        FERTILIZER_ENV

        / "bin"

        / "python"

    )


WORKER_PATH = (

    settings.BASE_DIR

    / "scripts"

    / "fertilizer_worker.py"

)


SOIL_TYPES = [

    "Black",

    "Clayey",

    "Loamy",

    "Red",

    "Sandy"

]


CROP_TYPES = [

    "Barley",

    "Cotton",

    "Ground Nuts",

    "Maize",

    "Millets",

    "Oil seeds",

    "Paddy",

    "Pulses",

    "Sugarcane",

    "Tobacco",

    "Wheat"

]


def predict_fertilizer(values):

    if not FERTILIZER_PYTHON.exists():

        raise RuntimeError(
            "Fertilizer environment is missing."
        )

    if not WORKER_PATH.exists():

        raise RuntimeError(
            "Fertilizer worker is missing."
        )

    try:

        process = subprocess.run(

            [

                str(FERTILIZER_PYTHON),

                str(WORKER_PATH)

            ],

            input=json.dumps(
                values,
                allow_nan=False
            ),

            capture_output=True,

            text=True,

            encoding="utf-8",

            timeout=30,

            cwd=settings.BASE_DIR,

            check=True

        )

        result = json.loads(
            process.stdout
        )

        if result.get("status") != "success":

            raise RuntimeError(
                "Fertilizer prediction failed."
            )

        return result

    except subprocess.TimeoutExpired:

        logger.exception(
            "Fertilizer prediction timed out"
        )

        raise RuntimeError(
            "Prediction timed out. Please try again."
        )

    except subprocess.CalledProcessError as error:

        logger.error(

            "Fertilizer worker error: %s",

            error.stderr

        )

        raise RuntimeError(
            "Fertilizer prediction failed."
        )

    except json.JSONDecodeError:

        logger.exception(
            "Invalid fertilizer worker response"
        )

        raise RuntimeError(
            "Invalid prediction response."
        )
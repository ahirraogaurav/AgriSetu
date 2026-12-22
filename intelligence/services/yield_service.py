import os
import json
import logging
import subprocess

from django.conf import settings


logger = logging.getLogger(__name__)


MODEL_CONFIG_PATH = (

    settings.BASE_DIR

    / "ml_models"

    / "yield_prediction"

    / "yield_model_config.json"

)

ML_ENV = (

    settings.BASE_DIR

    / ".venv_fertilizer"

)

if os.name == "nt":

    YIELD_PYTHON = (

        ML_ENV

        / "Scripts"

        / "python.exe"

    )

else:

    YIELD_PYTHON = (

        ML_ENV

        / "bin"

        / "python"

    )


WORKER_PATH = (

    settings.BASE_DIR

    / "scripts"

    / "yield_worker.py"

)


def load_yield_config():

    with open(

        MODEL_CONFIG_PATH,

        encoding="utf-8"

    ) as file:

        return json.load(file)


def predict_yield(values):

    if not YIELD_PYTHON.exists():

        raise RuntimeError(

            "Yield model environment is missing"

        )

    if not WORKER_PATH.exists():

        raise RuntimeError(

            "Yield prediction worker is missing"

        )

    try:

        process = subprocess.run(

            [

                str(YIELD_PYTHON),

                str(WORKER_PATH)

            ],

            input=json.dumps(values, allow_nan=False),

            text=True,

            encoding="utf-8",

            capture_output=True,

            timeout=30,

            check=True,

            cwd=settings.BASE_DIR

        )

        result = json.loads(

            process.stdout

        )

        if result.get("status") == "invalid":

            raise ValueError(

                result["message"]

            )

        if result.get("status") != "success":

            raise RuntimeError(

                "Yield prediction failed"

            )

        return result

    except subprocess.TimeoutExpired:

        logger.exception(

            "Yield prediction timeout"

        )

        raise RuntimeError(

            "Prediction timed out. Please try again."

        )

    except subprocess.CalledProcessError as error:

        logger.error(

            "Yield worker error: %s",

            error.stderr

        )

        raise RuntimeError(

            "Yield prediction is unavailable."

        )

    except json.JSONDecodeError:

        logger.exception(

            "Invalid yield worker response"

        )

        raise RuntimeError(

            "Invalid prediction response."

        )
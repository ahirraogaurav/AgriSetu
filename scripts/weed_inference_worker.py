import sys
import json
import math

from pathlib import Path

from PIL import Image

from ultralytics import YOLO


ROOT = Path(__file__).resolve().parent.parent

MODEL_DIR = (
    ROOT / "ml_models" / "weed_detection"
)

MODEL_PATH = MODEL_DIR / "weed_model.pt"

CONFIG_PATH = MODEL_DIR / "weed_model_config.json"


def run_detection(image_path, output_image_path):

    with open(
        CONFIG_PATH,
        encoding="utf-8"
    ) as file:

        config = json.load(file)

    if not config["research_upload_enabled"]:

        raise RuntimeError(
            "Research weed detection is disabled."
        )

    model = YOLO(str(MODEL_PATH))

    model_classes = [

        model.names[index]

        for index in range(len(model.names))

    ]

    if model_classes != config["class_names"]:

        raise RuntimeError(
            "Model class mapping mismatch."
        )

    results = model.predict(

        source=str(image_path),

        imgsz=config["image_size"],

        conf=config["experimental_confidence_threshold"],

        device=config["device"],

        max_det=config["maximum_detections"],

        verbose=False

    )

    prediction = results[0]

    height, width = prediction.orig_shape

    detections = []

    for index, box in enumerate(
        prediction.boxes,
        start=1
    ):

        class_id = int(box.cls.item())

        confidence = float(box.conf.item())

        coordinates = [

            float(value)

            for value in box.xyxy[0].tolist()

        ]

        if not all(
            math.isfinite(value)
            for value in [confidence, *coordinates]
        ):

            continue

        x1, y1, x2, y2 = coordinates

        detections.append({

            "detection_id": index,

            "class_id": class_id,

            "class_name": model.names[class_id],

            "confidence": confidence,

            "confidence_percent": round(
                confidence * 100, 2
            ),

            "bounding_box": {

                "x1": round(x1, 2),

                "y1": round(y1, 2),

                "x2": round(x2, 2),

                "y2": round(y2, 2)

            }

        })

    annotated_array = prediction.plot()

    annotated_image = Image.fromarray(

        annotated_array[:, :, ::-1]

    )

    annotated_image.thumbnail((1280, 1280))

    annotated_image.save(

        output_image_path,

        format="JPEG",

        quality=85

    )

    return {

        "status": "success",

        "model_name": config["model_name"],

        "model_status": config["status"],

        "image_width": int(width),

        "image_height": int(height),

        "total_detections": len(detections),

        "confidence_threshold": config[
            "experimental_confidence_threshold"
        ],

        "detections": detections,

        "automatic_detection_enabled": False,

        "production_ready": False,

        "warning": (

            "Experimental candidate detections only. "
            "Weed species identification is not verified. "
            "No detections does not mean the field is weed-free. "
            "Do not use these results for automatic spraying."

        )

    }


def main():

    if len(sys.argv) != 4:

        raise ValueError(

            "Expected input image, output image "
            "and output JSON paths."

        )

    image_path = Path(sys.argv[1])

    output_image_path = Path(sys.argv[2])

    output_json_path = Path(sys.argv[3])

    if not image_path.is_file():

        raise FileNotFoundError("Input image not found")

    result = run_detection(

        image_path,

        output_image_path

    )

    with open(

        output_json_path,

        "w",

        encoding="utf-8"

    ) as file:

        json.dump(

            result,

            file,

            indent=4,

            allow_nan=False

        )

    print("Weed inference worker completed successfully")


if __name__ == "__main__":

    main()
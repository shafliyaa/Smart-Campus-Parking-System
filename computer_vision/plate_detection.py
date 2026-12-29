
from ultralytics import YOLO
from pathlib import Path


# Load the dedicated number plate detection model
MODEL_PATH = Path(__file__).resolve().parent.parent / "alpr_26n.pt"

model = YOLO(str(MODEL_PATH))


def detect_number_plates(image):
    """
    Detect number plates and return their bounding boxes and image crops.
    """

    if image is None:
        raise ValueError("Input image cannot be empty.")

    if image.size == 0:
        raise ValueError("Input image has no pixels.")

    height, width = image.shape[:2]

    results = model(
        image,
        conf=0.25,
        imgsz=1280,
        verbose=False
    )

    detections = []

    for result in results:
        for box in result.boxes:

            x1, y1, x2, y2 = box.xyxy[0].tolist()

            # Keep coordinates inside the image
            x1 = max(0, min(int(x1), width))
            y1 = max(0, min(int(y1), height))
            x2 = max(0, min(int(x2), width))
            y2 = max(0, min(int(y2), height))

            if x2 <= x1 or y2 <= y1:
                continue

            plate_crop = image[y1:y2, x1:x2].copy()

            detections.append({
                "bbox": {
                    "x1": x1,
                    "y1": y1,
                    "x2": x2,
                    "y2": y2
                },
                "confidence": round(float(box.conf[0]), 2),
                "crop": plate_crop
            })

    return detections

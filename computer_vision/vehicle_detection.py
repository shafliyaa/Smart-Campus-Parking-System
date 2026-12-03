
from ultralytics import YOLO
from pathlib import Path


# Load the YOLO model
MODEL_PATH = "yolo26n.pt"

model = YOLO(MODEL_PATH)


def detect_vehicles(image):
    """
    Detect vehicle categories and return anonymous aggregate counts.
    No registration plates or individual vehicle identities are stored.
    """

    if image is None:
        raise ValueError("Input image cannot be empty.")

    results = model(image, verbose=False)

    vehicle_classes = ["car", "motorcycle", "bus", "truck"]

    vehicle_counts = {
        "car": 0,
        "motorcycle": 0,
        "bus": 0,
        "truck": 0
    }

    for result in results:
        for box in result.boxes:
            class_id = int(box.cls[0])
            object_name = model.names[class_id]

            if object_name in vehicle_classes:
                vehicle_counts[object_name] += 1

    total_vehicles = sum(vehicle_counts.values())

    return {
        "vehicle_counts": vehicle_counts,
        "total_vehicles": total_vehicles
    }


def detect_vehicles_from_file(image_path):
    """
    Load an image and calculate anonymous vehicle counts.
    """

    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    import cv2

    image = cv2.imread(str(image_path))

    if image is None:
        raise ValueError("Unable to read the image.")

    return detect_vehicles(image)

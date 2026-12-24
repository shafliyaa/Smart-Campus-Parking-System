
from ultralytics import YOLO
from pathlib import Path


# Load the YOLO model
MODEL_PATH = "yolo26n.pt"

model = YOLO(MODEL_PATH)



def detect_vehicles(image):
    """
    Detect vehicle categories, positions and confidence.
    Returns anonymous vehicle detection information.
    """

    if image is None:
        raise ValueError("Input image cannot be empty.")

    results = model(
        image,
        conf=0.50,
        imgsz=1280,
        verbose=False
    )

    vehicle_classes = ["car", "motorcycle", "bus", "truck"]

    vehicle_counts = {
        "car": 0,
        "motorcycle": 0,
        "bus": 0,
        "truck": 0
    }

    detections = []

    for result in results:

        for box in result.boxes:

            class_id = int(box.cls[0])
            object_name = model.names[class_id]

            if object_name in vehicle_classes:

                vehicle_counts[object_name] += 1

                # Extract bounding box coordinates
                x1, y1, x2, y2 = box.xyxy[0].tolist()

                confidence = float(box.conf[0])

                detections.append({
                    "category": object_name,
                    "confidence": round(confidence, 2),
                    "bbox": {
                        "x1": int(x1),
                        "y1": int(y1),
                        "x2": int(x2),
                        "y2": int(y2)
                    }
                })

    total_vehicles = sum(vehicle_counts.values())

    return {
        "vehicle_counts": vehicle_counts,
        "total_vehicles": total_vehicles,
        "detections": detections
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

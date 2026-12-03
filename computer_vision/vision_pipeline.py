
import cv2

from computer_vision.image_processing import preprocess_image
from computer_vision.vehicle_detection import detect_vehicles


def process_parking_image(image_path):
    """
    Preprocess an image and return anonymous vehicle counts.
    """

    image = cv2.imread(str(image_path))

    if image is None:
        raise ValueError("Unable to load image.")

    # Step 1: Preprocess image
    processed_image = preprocess_image(image)

    # Step 2: Keep the original colour image for YOLO
    result = detect_vehicles(image)

    return {
        "vehicle_counts": result["vehicle_counts"],
        "total_vehicles": result["total_vehicles"],
        "preprocessing_completed": processed_image is not None
    }

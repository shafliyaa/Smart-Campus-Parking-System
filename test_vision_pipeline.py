
import cv2
import numpy as np

from computer_vision.vision_pipeline import process_parking_image


def main():
    # Create a synthetic image
    image = np.ones((480, 640, 3), dtype=np.uint8) * 255

    # Save synthetic image
    image_path = "synthetic_test.jpg"
    cv2.imwrite(image_path, image)

    # Run pipeline
    result = process_parking_image(image_path)

    print("\n===== VISION PIPELINE TEST =====")
    print("Preprocessing completed:",
          result["preprocessing_completed"])
    print("Vehicle counts:", result["vehicle_counts"])
    print("Total vehicles:", result["total_vehicles"])


if __name__ == "__main__":
    main()


import cv2
from computer_vision.plate_detection import detect_number_plates

image_path = "test_car.jpeg"

image = cv2.imread(image_path)

if image is None:
    print("ERROR: Cannot load test_car.jpeg")
    exit()

plates = detect_number_plates(image)

print("Number plates detected:", len(plates))

for i, plate in enumerate(plates):
    print(f"Plate {i + 1}")
    print("Confidence:", plate["confidence"])

    cv2.imwrite(
        f"detected_plate_{i + 1}.jpeg",
        plate["crop"]
    )

print("Test completed.")


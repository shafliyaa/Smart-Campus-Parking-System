import cv2
from computer_vision.live_text_ocr import recognize_camera_text

# Generate a sample image with alphabetic text
image = 255 * __import__("numpy").ones(
    (150, 600, 3), dtype="uint8"
)

cv2.putText(
    image,
    "HELLO SCPS",
    (40, 100),
    cv2.FONT_HERSHEY_SIMPLEX,
    2,
    (0, 0, 0),
    4
)

results = recognize_camera_text(image)

print("\n===== LIVE TEXT OCR TEST =====")

for result in results:
    print("Detected Text:", result["text"])
    print("Confidence:", result["confidence"])
    print("Source:", result["source"])

assert any(
    "HELLO" in result["text"].upper()
    for result in results
), "Expected alphabetic text was not detected."

print("\nALPHABET OCR TEST PASSED!")
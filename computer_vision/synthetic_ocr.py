
import cv2
import easyocr
import numpy as np


# Initialise OCR reader
reader = easyocr.Reader(['en'], gpu=False)


def generate_synthetic_plate(text="DEMO123"):
    """
    Generate a synthetic plate-like image
    for OCR demonstration only.
    """

    image = np.ones((120, 400, 3), dtype=np.uint8) * 255

    cv2.rectangle(
        image,
        (5, 5),
        (395, 115),
        (0, 0, 0),
        3
    )

    cv2.putText(
        image,
        text,
        (35, 80),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.8,
        (0, 0, 0),
        3
    )

    return image


def run_synthetic_ocr():

    image = generate_synthetic_plate()

    results = reader.readtext(image)

    if results:
        detected_text = results[0][1]
        confidence = float(results[0][2])

        ocr_result = {
            "demonstration_text": detected_text,
            "confidence": round(confidence, 2),
            "status": "SUCCESS",
            "source": "SYNTHETIC"
        }

    else:
        ocr_result = {
            "demonstration_text": None,
            "confidence": 0.0,
            "status": "NO_TEXT_DETECTED",
            "source": "SYNTHETIC"
        }

    return image, ocr_result


if __name__ == "__main__":

    image, result = run_synthetic_ocr()

    print("\n===== SCPS SYNTHETIC OCR =====")
    print("Demonstration Text:", result["demonstration_text"])
    print("Confidence:", result["confidence"])
    print("Status:", result["status"])
    print("Source:", result["source"])

    cv2.imshow("Synthetic OCR Demonstration", image)

    cv2.waitKey(0)
    cv2.destroyAllWindows()


import cv2
import easyocr
import numpy as np
from computer_vision.synthetic_format import validate_synthetic_format

reader = easyocr.Reader(['en'], gpu=False)


def generate_synthetic_plate(text="DEMO123"):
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
        detected_text = results[0][1].strip()
        confidence = float(results[0][2])

        format_valid = validate_synthetic_format(
            detected_text
        )

        ocr_result = {
            "demonstration_text": detected_text,
            "confidence": round(confidence, 2),
            "status": "SUCCESS",
            "source": "SYNTHETIC",
            "format_valid": format_valid,
            "format_status": (
                "VALID" if format_valid else "INVALID"
            )
        }

    else:
        ocr_result = {
            "demonstration_text": None,
            "confidence": 0.0,
            "status": "NO_TEXT_DETECTED",
            "source": "SYNTHETIC",
            "format_valid": False,
            "format_status": "INVALID"
        }

    return image, ocr_result

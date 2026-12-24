
import easyocr
import re

reader = easyocr.Reader(['en'], gpu=False)

MIN_OCR_CONFIDENCE = 0.50


def recognize_camera_text(vehicle_crop):

    if vehicle_crop is None:
        raise ValueError("Vehicle image is empty.")

    if vehicle_crop.size == 0:
        raise ValueError("Vehicle image has no pixels.")

    # OCR reads only the detected vehicle region.
    results = reader.readtext(vehicle_crop)

    detected_text = []

    for result in results:

        raw_text = result[1].strip().upper()
        confidence = float(result[2])

        # Remove spaces and special characters for plate matching.
        normalised_text = re.sub(
            r"[^A-Z0-9]",
            "",
            raw_text
        )

        # Ignore low-confidence and unsuitable text.
        if confidence < MIN_OCR_CONFIDENCE:
            continue

        if not 4 <= len(normalised_text) <= 10:
            continue

        # Avoid accepting text containing letters only or digits only.
        if not re.search(r"[A-Z]", normalised_text):
            continue

        if not re.search(r"\d", normalised_text):
            continue

        detected_text.append({
            "text": normalised_text,
            "raw_text": raw_text,
            "confidence": round(confidence, 2),
            "bbox": result[0],
            "source": "LIVE_ANPR"
        })

    return detected_text

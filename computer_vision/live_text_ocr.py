import cv2
import easyocr
import re

reader = easyocr.Reader(['en'], gpu=False)


def recognize_camera_text(frame):

    if frame is None:
        raise ValueError("Camera frame is empty.")

    results = reader.readtext(frame)

    detected_text = []

    for result in results:

        text = result[1].strip()
        confidence = float(result[2])

        # Accept alphabetic words only
        if re.fullmatch(r"[A-Za-z ]+", text):

            detected_text.append({
                "text": text,
                "confidence": round(confidence, 2),
                "source": "LIVE_TEXT_DEMO"
            })

    return detected_text
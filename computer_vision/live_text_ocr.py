
import easyocr

from computer_vision.synthetic_format import validate_synthetic_format

reader = easyocr.Reader(['en'], gpu=False)


def recognize_camera_text(frame):

    if frame is None:
        raise ValueError("Camera frame is empty.")

    results = reader.readtext(frame)

    detected_text = []

    for result in results:

        text = result[1].strip().upper()
        confidence = float(result[2])

        # Accept fabricated SCPS demonstration IDs only
        if validate_synthetic_format(text):

            detected_text.append({
                "text": text,
                "confidence": round(confidence, 2),
                "source": "LIVE_TEXT_DEMO"
            })

    return detected_text

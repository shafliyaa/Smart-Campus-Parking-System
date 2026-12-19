
import cv2
from computer_vision.demo_vehicle_lookup import classify_demo_vehicle
from computer_vision.synthetic_format import validate_synthetic_format
from computer_vision.live_text_ocr import recognize_camera_text
from computer_vision.live_text_database import save_live_text


def run_live_text_camera(camera_index=0):

    camera = cv2.VideoCapture(
        camera_index,
        cv2.CAP_DSHOW
    )

    if not camera.isOpened():
        raise RuntimeError("Unable to access camera.")

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    frame_count = 0
    detected_results = []
    saved_texts = set()
    candidate_counts = {}

    print("SCPS Live Text OCR Started")
    print("Show your alphabetic demonstration card.")
    print("Press Q to stop.")

    try:
        while True:

            ret, frame = camera.read()

            if not ret or frame is None:
                print("Unable to retrieve camera frame.")
                break

            frame_count += 1

            # Run OCR every 15 frames
            if frame_count % 15 == 0:

                detected_results = recognize_camera_text(frame)

                for result in detected_results:

                    text = result["text"].strip().upper()
                    confidence = result["confidence"]

                    # Only accept synthetic demonstration IDs
                    if confidence < 0.90:
                        continue

                    if not validate_synthetic_format(text):
                        continue

                    # Require repeated recognition
                    candidate_counts[text] = (
                        candidate_counts.get(text, 0) + 1
                    )

                    if candidate_counts[text] >= 2 and text not in saved_texts:

                        try:
                            record_id = save_live_text(text, confidence)

                            vehicle_result = classify_demo_vehicle(text)

                            saved_texts.add(text)

                            print("\n===== SYNTHETIC VEHICLE IDENTIFICATION =====")
                            print("Demo Vehicle ID:", vehicle_result["demo_vehicle_id"])
                            print("Role:", vehicle_result["role"])
                            print("Registered:", vehicle_result["registered"])
                            print("OCR Record ID:", record_id)

                        except Exception as error:
                            print("Database integration failed:", error)

            # Display recognised demonstration text
            y_position = 35

            for result in detected_results:

                display_text = (
                    f'{result["text"]} '
                    f'({result["confidence"]:.2f})'
                )

                cv2.putText(
                    frame,
                    display_text,
                    (15, y_position),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )

                y_position += 35

            cv2.imshow(
                "SCPS Live Text OCR Demonstration",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()

    print("Live text OCR stopped.")


if __name__ == "__main__":
    run_live_text_camera()

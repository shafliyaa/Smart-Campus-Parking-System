
import cv2

from computer_vision.vehicle_detection import detect_vehicles
from computer_vision.live_vehicle_database import save_live_vehicle_counts


def run_live_camera(camera_index=0):

    camera = cv2.VideoCapture(
        camera_index,
        cv2.CAP_DSHOW
    )

    if not camera.isOpened():
        raise RuntimeError("Unable to access camera.")

    camera.set(
        cv2.CAP_PROP_FOURCC,
        cv2.VideoWriter_fourcc(*"MJPG")
    )

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    frame_count = 0

    vehicle_counts = {
        "car": 0,
        "motorcycle": 0,
        "bus": 0,
        "truck": 0
    }

    print("SCPS Live Vehicle Detection Started")
    print("Database integration enabled.")
    print("Press Q to stop.")

    try:
        while True:

            ret, frame = camera.read()

            if not ret or frame is None:
                print("Unable to retrieve camera frame.")
                break

            frame_count += 1

            # Run YOLO every 5 frames
            if frame_count % 5 == 0:

                result = detect_vehicles(frame)

                vehicle_counts = result["vehicle_counts"]

            # Save anonymous counts every 25 frames
            if frame_count % 25 == 0:

                try:
                    record_id = save_live_vehicle_counts(
                        vehicle_counts
                    )

                    print(
                        "Vehicle counts saved. Record ID:",
                        record_id
                    )

                except Exception as error:
                    print("Database save failed:", error)

            # Display anonymous vehicle counts
            y_position = 30

            for category, count in vehicle_counts.items():

                text = f"{category.title()}: {count}"

                cv2.putText(
                    frame,
                    text,
                    (15, y_position),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )

                y_position += 30

            cv2.imshow("SCPS Live Vehicle Detection", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()

    print("Live camera stopped.")


if __name__ == "__main__":
    run_live_camera()

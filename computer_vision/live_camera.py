
import cv2
import time

from computer_vision.live_text_ocr import recognize_camera_text
from computer_vision.vehicle_detection import detect_vehicles
from computer_vision.live_vehicle_database import save_live_vehicle_counts
from computer_vision.live_text_database import save_live_text

from computer_vision import parking_regions

from vehicle_database import find_registered_vehicle

from departure_monitor import (
    start_grace_period,
    monitor_grace_period
)

from enforcement.parking_rules import check_parking


# ==================================================
# CAMERA CONFIGURATION
# ==================================================

CAMERA_ZONE = "Staff"
CAMERA_LOCATION = "Mock Staff Zone"
CAMERA_NAME = "SCPS_WEBCAM_01"

CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

MOCK_CAMERA_REGION = (
    0,
    0,
    CAMERA_WIDTH,
    CAMERA_HEIGHT
)


# ==================================================
# PARKING REGION IMPORTS
# ==================================================

# Load these optionally so a missing LIVE_PARKING_REGIONS
# variable does not prevent the webcam from starting.

LIVE_PARKING_REGIONS = getattr(
    parking_regions,
    "LIVE_PARKING_REGIONS",
    {}
)

OccupancyConfirmationTracker = getattr(
    parking_regions,
    "OccupancyConfirmationTracker",
    None
)

DepartureConfirmationTracker = getattr(
    parking_regions,
    "DepartureConfirmationTracker",
    None
)


# ==================================================
# OCR CONFIGURATION
# ==================================================

OCR_COOLDOWN_SECONDS = 15

REQUIRED_OCR_OBSERVATIONS = 3
OCR_CONFIRMATION_WINDOW = 5

MIN_ENFORCEMENT_OCR_CONFIDENCE = 0.80


# ==================================================
# DEPARTURE / ENFORCEMENT CONFIGURATION
# ==================================================

DEPARTURE_REQUIRED_OBSERVATIONS = 5

ENFORCEMENT_MONITOR_INTERVAL = 5


# ==================================================
# MAIN CAMERA FUNCTION
# ==================================================

def run_live_camera(camera_index=0):

    # ----------------------------------------------
    # Check required tracker
    # ----------------------------------------------

    if DepartureConfirmationTracker is None:

        raise ImportError(
            "DepartureConfirmationTracker was not found "
            "in computer_vision.parking_regions."
        )

    # ----------------------------------------------
    # Open camera
    # ----------------------------------------------

    camera = cv2.VideoCapture(
        camera_index,
        cv2.CAP_DSHOW
    )

    if not camera.isOpened():

        raise RuntimeError(
            "Unable to access camera."
        )

    camera.set(
        cv2.CAP_PROP_FOURCC,
        cv2.VideoWriter_fourcc(*"MJPG")
    )

    camera.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        CAMERA_WIDTH
    )

    camera.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        CAMERA_HEIGHT
    )

    frame_count = 0

    # ----------------------------------------------
    # OCR tracking
    # ----------------------------------------------

    processed_candidates = {}
    candidate_observations = {}

    # ----------------------------------------------
    # Enforcement tracking
    # ----------------------------------------------

    active_enforcement_plate = None

    last_enforcement_monitor = 0

    departure_tracker = DepartureConfirmationTracker(
        region=MOCK_CAMERA_REGION,
        required_observations=DEPARTURE_REQUIRED_OBSERVATIONS
    )

    departure_result = departure_tracker.get_status()

    # ----------------------------------------------
    # Vehicle counting
    # ----------------------------------------------

    vehicle_counts = {
        "car": 0,
        "motorcycle": 0,
        "bus": 0,
        "truck": 0
    }

    detections = []

    # ----------------------------------------------
    # Camera resolution
    # ----------------------------------------------

    camera_width = int(
        camera.get(cv2.CAP_PROP_FRAME_WIDTH)
    )

    camera_height = int(
        camera.get(cv2.CAP_PROP_FRAME_HEIGHT)
    )

    # ----------------------------------------------
    # Existing six-bay calibration check
    # ----------------------------------------------

    occupancy_tracker = None

    regions_calibrated = False

    if isinstance(LIVE_PARKING_REGIONS, dict) and LIVE_PARKING_REGIONS:

        regions_calibrated = all(
            x2 <= camera_width and y2 <= camera_height
            for x1, y1, x2, y2 in LIVE_PARKING_REGIONS.values()
        )

    if (
        regions_calibrated
        and OccupancyConfirmationTracker is not None
    ):

        occupancy_tracker = OccupancyConfirmationTracker(
            regions=LIVE_PARKING_REGIONS,
            required_frames=5
        )

        print("Six-bay parking region calibration: VALID")

    else:

        print("Six-bay parking region calibration: DISABLED")

        print(
            "Camera resolution:",
            camera_width,
            "x",
            camera_height
        )

        print(
            "Mock camera departure monitoring remains enabled."
        )

    # No six-bay occupancy result is displayed until its
    # tracker update interface is integrated and verified.

    # ----------------------------------------------
    # Startup information
    # ----------------------------------------------

    print("\n======================================")
    print("SCPS LIVE CAMERA STARTED")
    print("======================================")

    print("Camera:", CAMERA_NAME)
    print("Zone:", CAMERA_ZONE)
    print("Location:", CAMERA_LOCATION)

    print("YOLO vehicle detection: ENABLED")
    print("Live ANPR: ENABLED")
    print("Registered vehicle lookup: ENABLED")
    print("Grace period monitoring: ENABLED")
    print("Departure confirmation: ENABLED")

    print("\nPress Q to stop.")
    print("Press S to save a calibration image.")

    try:

        while True:

            # ======================================
            # READ CAMERA FRAME
            # ======================================

            ret, frame = camera.read()

            if not ret or frame is None:

                print("Unable to retrieve camera frame.")
                break

            frame_count += 1

            # ======================================
            # RUN YOLO EVERY 5 CAMERA FRAMES
            # ======================================

            if frame_count % 5 == 0:

                inference_valid = False

                try:

                    result = detect_vehicles(frame)

                    vehicle_counts = result["vehicle_counts"]

                    detections = result["detections"]

                    inference_valid = True

                except Exception as error:

                    print(
                        "YOLO detection failed:",
                        error
                    )

                    # Invalid inference must not be counted
                    # as evidence that a vehicle has departed.

                    departure_result = departure_tracker.update(
                        [],
                        observation_valid=False
                    )

                # ==================================
                # DEPARTURE CONFIRMATION
                # ==================================

                if inference_valid:

                    departure_result = departure_tracker.update(
                        detections,
                        observation_valid=True
                    )

                    print(
                        "Departure Status:",
                        departure_result["status"],
                        "| Absence:",
                        departure_result["absence_count"],
                        "/",
                        DEPARTURE_REQUIRED_OBSERVATIONS
                    )

                # ==================================
                # OCR AND VEHICLE REGISTRATION
                # ==================================

                if inference_valid:

                    observed_candidates = set()

                    for detection in detections:

                        bbox = detection["bbox"]

                        # Keep crop coordinates inside the frame.

                        x1 = max(0, int(bbox["x1"]))
                        y1 = max(0, int(bbox["y1"]))

                        x2 = min(
                            frame.shape[1],
                            int(bbox["x2"])
                        )

                        y2 = min(
                            frame.shape[0],
                            int(bbox["y2"])
                        )

                        vehicle_crop = frame[y1:y2, x1:x2]

                        if vehicle_crop.size == 0:
                            continue

                        # ----------------------------------
                        # OCR
                        # ----------------------------------

                        try:

                            text_results = recognize_camera_text(
                                vehicle_crop
                            )

                        except Exception as error:

                            print("OCR failed:", error)
                            continue

                        for text_result in text_results:

                            plate_candidate = text_result["text"]

                            confidence = float(
                                text_result["confidence"]
                            )

                            current_time = time.monotonic()

                            if (
                                confidence
                                < MIN_ENFORCEMENT_OCR_CONFIDENCE
                            ):
                                continue

                            # ----------------------------------
                            # Count one observation per candidate
                            # in each successful YOLO cycle.
                            # ----------------------------------

                            if plate_candidate not in observed_candidates:

                                observed_candidates.add(
                                    plate_candidate
                                )

                                previous = candidate_observations.get(
                                    plate_candidate
                                )

                                if (
                                    previous is not None
                                    and current_time
                                    - previous["last_seen"]
                                    <= OCR_CONFIRMATION_WINDOW
                                ):

                                    previous["count"] += 1

                                else:

                                    candidate_observations[
                                        plate_candidate
                                    ] = {
                                        "count": 1
                                    }

                                candidate_observations[
                                    plate_candidate
                                ]["last_seen"] = current_time

                            candidate_count = candidate_observations[
                                plate_candidate
                            ]["count"]

                            print(
                                "OCR confirmation:",
                                plate_candidate,
                                f"{candidate_count}/"
                                f"{REQUIRED_OCR_OBSERVATIONS}"
                            )

                            if (
                                candidate_count
                                < REQUIRED_OCR_OBSERVATIONS
                            ):
                                continue

                            # ==================================
                            # OCR COOLDOWN
                            # ==================================

                            last_processed = processed_candidates.get(
                                plate_candidate,
                                0
                            )

                            if (
                                current_time - last_processed
                                < OCR_COOLDOWN_SECONDS
                            ):
                                continue

                            processed_candidates[
                                plate_candidate
                            ] = current_time

                            print("\n===== LIVE ANPR RESULT =====")

                            print("Camera:", CAMERA_NAME)
                            print("Zone:", CAMERA_ZONE)

                            print(
                                "Vehicle:",
                                detection["category"]
                            )

                            print(
                                "OCR Candidate:",
                                plate_candidate
                            )

                            print(
                                "Confidence:",
                                confidence
                            )

                            # ==================================
                            # SAVE OCR DATABASE RECORD
                            # ==================================

                            try:

                                record_id = save_live_text(
                                    plate_candidate,
                                    confidence,
                                    detection["category"]
                                )

                                print(
                                    "OCR Database Record ID:",
                                    record_id
                                )

                            except Exception as error:

                                print(
                                    "OCR database save failed:",
                                    error
                                )

                            # ==================================
                            # REGISTERED VEHICLE LOOKUP
                            # ==================================

                            try:

                                vehicle = find_registered_vehicle(
                                    plate_candidate
                                )

                                if vehicle:

                                    print(
                                        "Registration Status: REGISTERED"
                                    )

                                    print(
                                        "Owner:",
                                        vehicle["full_name"]
                                    )

                                    print(
                                        "Role:",
                                        vehicle["role"]
                                    )

                                    print(
                                        "Vehicle Type:",
                                        vehicle["vehicle_type"]
                                        or "Not specified"
                                    )

                                    # ==========================
                                    # PARKING RULE VALIDATION
                                    # ==========================

                                    parking_status = check_parking(
                                        vehicle["role"],
                                        CAMERA_ZONE
                                    )

                                    print(
                                        "Parking Permission:",
                                        parking_status
                                    )

                                    if parking_status == "Violation":

                                        if vehicle["role"] not in (
                                            "Student",
                                            "Staff"
                                        ):

                                            print(
                                                "Unsupported user role. "
                                                "Enforcement skipped."
                                            )

                                        elif (
                                            active_enforcement_plate
                                            is not None
                                            and active_enforcement_plate
                                            != plate_candidate
                                        ):

                                            print(
                                                "Another vehicle already "
                                                "has active enforcement."
                                            )

                                        else:

                                            enforcement_status = (
                                                start_grace_period(
                                                    plate_candidate,
                                                    vehicle["role"],
                                                    CAMERA_ZONE,
                                                    CAMERA_LOCATION
                                                )
                                            )

                                            print(
                                                "Grace Period Result:",
                                                enforcement_status
                                            )

                                            if enforcement_status in (
                                                "GRACE_PERIOD_STARTED",
                                                "GRACE_PERIOD_ALREADY_ACTIVE"
                                            ):

                                                # Only reset the tracker
                                                # when beginning to monitor
                                                # a new active plate.

                                                if (
                                                    active_enforcement_plate
                                                    is None
                                                ):

                                                    active_enforcement_plate = (
                                                        plate_candidate
                                                    )

                                                    departure_tracker = (
                                                        DepartureConfirmationTracker(
                                                            region=MOCK_CAMERA_REGION,
                                                            required_observations=(
                                                                DEPARTURE_REQUIRED_OBSERVATIONS
                                                            )
                                                        )
                                                    )

                                                    departure_result = (
                                                        departure_tracker.get_status()
                                                    )

                                                    last_enforcement_monitor = 0

                                                elif (
                                                    active_enforcement_plate
                                                    == plate_candidate
                                                ):

                                                    print(
                                                        "Existing enforcement "
                                                        "tracking continues."
                                                    )

                                    else:

                                        print(
                                            "No enforcement required."
                                        )

                                else:

                                    print(
                                        "Registration Status: UNREGISTERED"
                                    )

                                    print(
                                        "Verification Required: YES"
                                    )

                            except Exception as error:

                                print(
                                    "Vehicle/enforcement processing failed:",
                                    error
                                )

                            print("============================\n")

                # ======================================
                # GRACE PERIOD MONITORING
                # ======================================

                if active_enforcement_plate is not None:

                    current_time = time.monotonic()

                    # ----------------------------------
                    # Confirmed departure
                    # ----------------------------------

                    if departure_result["departure_confirmed"]:

                        print(
                            "\n===== DEPARTURE CONFIRMED ====="
                        )

                        enforcement_status = monitor_grace_period(
                            active_enforcement_plate,
                            False
                        )

                        print(
                            "Enforcement Result:",
                            enforcement_status
                        )

                        active_enforcement_plate = None

                        departure_tracker = (
                            DepartureConfirmationTracker(
                                region=MOCK_CAMERA_REGION,
                                required_observations=(
                                    DEPARTURE_REQUIRED_OBSERVATIONS
                                )
                            )
                        )

                        departure_result = departure_tracker.get_status()

                        last_enforcement_monitor = 0

                    # ----------------------------------
                    # Continue grace period monitoring
                    # ----------------------------------

                    elif (
                        inference_valid
                        and current_time
                        - last_enforcement_monitor
                        >= ENFORCEMENT_MONITOR_INTERVAL
                    ):

                        enforcement_status = monitor_grace_period(
                            active_enforcement_plate,
                            True
                        )

                        last_enforcement_monitor = current_time

                        print(
                            "Enforcement Monitoring:",
                            active_enforcement_plate,
                            enforcement_status
                        )

                        if enforcement_status in (
                            "VIOLATION_RECORDED",
                            "ENFORCEMENT_ALREADY_PENDING",
                            "NO_ACTIVE_GRACE_PERIOD",
                            "VEHICLE_NOT_REGISTERED",
                            "DEPARTURE_DETECTED"
                        ):

                            active_enforcement_plate = None

                            departure_tracker = (
                                DepartureConfirmationTracker(
                                    region=MOCK_CAMERA_REGION,
                                    required_observations=(
                                        DEPARTURE_REQUIRED_OBSERVATIONS
                                    )
                                )
                            )

                            departure_result = departure_tracker.get_status()

                            last_enforcement_monitor = 0

            # ======================================
            # DRAW VEHICLE BOUNDING BOXES
            # ======================================

            for detection in detections:

                bbox = detection["bbox"]

                x1 = max(0, int(bbox["x1"]))
                y1 = max(0, int(bbox["y1"]))

                x2 = min(
                    frame.shape[1],
                    int(bbox["x2"])
                )

                y2 = min(
                    frame.shape[0],
                    int(bbox["y2"])
                )

                category = detection["category"]

                confidence = detection["confidence"]

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

                label = (
                    f"{category.title()}: "
                    f"{confidence:.2f}"
                )

                cv2.putText(
                    frame,
                    label,
                    (x1, max(20, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2
                )

            # ======================================
            # DISPLAY ENFORCEMENT STATUS
            # ======================================

            if active_enforcement_plate is not None:

                cv2.putText(
                    frame,
                    f"ENFORCEMENT: {active_enforcement_plate}",
                    (15, camera_height - 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 0, 255),
                    2
                )

            # ======================================
            # SAVE VEHICLE COUNTS EVERY 25 FRAMES
            # ======================================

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

                    print(
                        "Vehicle count database save failed:",
                        error
                    )

            # ======================================
            # DISPLAY VEHICLE COUNTS
            # ======================================

            y_position = 30

            for category, count in vehicle_counts.items():

                display_text = (
                    f"{category.title()}: {count}"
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

                y_position += 30

            # ======================================
            # DISPLAY CAMERA
            # ======================================

            cv2.imshow(
                "SCPS Live Vehicle Detection",
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

            elif key == ord("s"):

                output_path = (
                    "computer_vision/test_images/"
                    "live_parking_calibration.jpg"
                )

                saved = cv2.imwrite(
                    output_path,
                    frame
                )

                if saved:

                    print(
                        "Calibration image saved:",
                        output_path
                    )

                else:

                    print(
                        "Unable to save calibration image. "
                        "Check whether the directory exists."
                    )

    finally:

        camera.release()

        cv2.destroyAllWindows()

    print("Live camera stopped.")


# ==================================================
# RUN CAMERA
# ==================================================

if __name__ == "__main__":

    run_live_camera()

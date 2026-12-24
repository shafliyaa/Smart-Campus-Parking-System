
import cv2
import time

from computer_vision.live_text_ocr import recognize_camera_text
from computer_vision.vehicle_detection import detect_vehicles

from computer_vision.live_vehicle_database import (
    save_live_vehicle_counts
)

from computer_vision.live_text_database import (
    save_live_text
)

from vehicle_database import find_registered_vehicle

from departure_monitor import (
    start_grace_period,
    monitor_grace_period
)

from enforcement.parking_rules import check_parking

from parking_map_module import (
    get_zone_by_camera,
    toggle_or_update_slot
)


# ==================================================
# CAMERA CONFIGURATION
# ==================================================

CAMERA_ID = "CAM-03"
CAMERA_NAME = "SCPS_WEBCAM_01"

MOCK_CAMERA_SLOT = "CS-02"

CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480


# ==================================================
# OCR CONFIGURATION
# ==================================================

OCR_COOLDOWN_SECONDS = 15

REQUIRED_OCR_OBSERVATIONS = 3
OCR_CONFIRMATION_WINDOW = 5

MIN_ENFORCEMENT_OCR_CONFIDENCE = 0.80


# ==================================================
# PARKING OCCUPANCY CONFIGURATION
# ==================================================

OCCUPANCY_REQUIRED_OBSERVATIONS = 3
DEPARTURE_REQUIRED_OBSERVATIONS = 5

ENFORCEMENT_MONITOR_INTERVAL = 5


# ==================================================
# SINGLE MOCK CAMERA OCCUPANCY TRACKER
# ==================================================

class MockParkingOccupancyTracker:

    def __init__(
        self,
        required_present_observations=3,
        required_absent_observations=5
    ):

        self.required_present_observations = (
            required_present_observations
        )

        self.required_absent_observations = (
            required_absent_observations
        )

        self.status = "UNKNOWN"

        self.present_count = 0
        self.absence_count = 0

        self.vehicle_previously_confirmed = False

    def update(self, detections, observation_valid=True):

        # Invalid YOLO inference is not evidence
        # of vehicle presence or departure.

        if not observation_valid:
            return self.get_status()

        vehicle_present = len(detections) > 0

        if vehicle_present:

            self.present_count += 1
            self.absence_count = 0

            if (
                self.present_count
                >= self.required_present_observations
            ):

                self.status = "OCCUPIED"

                self.vehicle_previously_confirmed = True

            else:

                self.status = "OCCUPANCY_PENDING"

        else:

            self.present_count = 0

            if self.status == "OCCUPIED":

                self.absence_count += 1

                if (
                    self.absence_count
                    >= self.required_absent_observations
                ):

                    self.absence_count = (
                        self.required_absent_observations
                    )

                    self.status = "AVAILABLE"

            elif self.status == "DEPARTURE_PENDING":

                self.absence_count += 1

                if (
                    self.absence_count
                    >= self.required_absent_observations
                ):

                    self.absence_count = (
                        self.required_absent_observations
                    )

                    self.status = "AVAILABLE"

            elif self.status == "OCCUPANCY_PENDING":

                self.status = "UNKNOWN"

                self.absence_count = 0

            # UNKNOWN remains UNKNOWN until a vehicle
            # is confirmed present.

        if (
            self.status == "OCCUPIED"
            and self.absence_count > 0
        ):

            self.status = "DEPARTURE_PENDING"

        return self.get_status()

    def get_status(self):

        return {
            "status": self.status,

            "present_count": self.present_count,

            "absence_count": self.absence_count,

            "vehicle_previously_confirmed": (
                self.vehicle_previously_confirmed
            ),

            "departure_confirmed": (
                self.status == "AVAILABLE"
                and self.vehicle_previously_confirmed
            )
        }


# ==================================================
# MAIN CAMERA FUNCTION
# ==================================================

def run_live_camera(camera_index=0):

    # ----------------------------------------------
    # CAMERA ZONE LOOKUP
    # ----------------------------------------------

    camera_zone = get_zone_by_camera(CAMERA_ID)

    if camera_zone is None:

        raise ValueError(
            f"Unknown camera ID: {CAMERA_ID}"
        )

    camera_location = camera_zone["location_name"]
    camera_zone_role = camera_zone["zone_role"]

    print("Camera ID:", CAMERA_ID)
    print("Camera Location:", camera_location)
    print("Camera Zone:", camera_zone_role)

    # ----------------------------------------------
    # OPEN CAMERA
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
    # OCR TRACKING
    # ----------------------------------------------

    processed_candidates = {}
    candidate_observations = {}

    # ----------------------------------------------
    # PARKING MAP TRACKING
    # ----------------------------------------------

    occupancy_tracker = MockParkingOccupancyTracker(
        required_present_observations=(
            OCCUPANCY_REQUIRED_OBSERVATIONS
        ),

        required_absent_observations=(
            DEPARTURE_REQUIRED_OBSERVATIONS
        )
    )

    # None means this session has not yet established
    # a parking-map status through camera observations.

    parking_slot_status = None

    occupancy_result = occupancy_tracker.get_status()

    # ----------------------------------------------
    # ENFORCEMENT TRACKING
    # ----------------------------------------------

    active_enforcement_plate = None

    last_enforcement_monitor = 0

    # ----------------------------------------------
    # VEHICLE COUNTING
    # ----------------------------------------------

    vehicle_counts = {
        "car": 0,
        "motorcycle": 0,
        "bus": 0,
        "truck": 0
    }

    detections = []

    # ----------------------------------------------
    # CAMERA RESOLUTION
    # ----------------------------------------------

    camera_width = int(
        camera.get(cv2.CAP_PROP_FRAME_WIDTH)
    )

    camera_height = int(
        camera.get(cv2.CAP_PROP_FRAME_HEIGHT)
    )

    # ----------------------------------------------
    # STARTUP INFORMATION
    # ----------------------------------------------

    print("\n======================================")
    print("SCPS LIVE CAMERA STARTED")
    print("======================================")

    print("Camera:", CAMERA_NAME)
    print("Camera ID:", CAMERA_ID)

    print("Zone:", camera_zone_role)
    print("Location:", camera_location)

    print("Mock Parking Slot:", MOCK_CAMERA_SLOT)

    print("YOLO vehicle detection: ENABLED")
    print("Live ANPR: ENABLED")
    print("Registered vehicle lookup: ENABLED")
    print("Parking map integration: ENABLED")
    print("Grace period monitoring: ENABLED")

    print(
        "Occupancy confirmation:",
        OCCUPANCY_REQUIRED_OBSERVATIONS
    )

    print(
        "Departure confirmation:",
        DEPARTURE_REQUIRED_OBSERVATIONS
    )

    print("\nCamera Resolution:",
          camera_width, "x", camera_height)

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

            inference_valid = False

            if frame_count % 5 == 0:

                # Clear previous detections so failed
                # inference does not display stale boxes.

                detections = []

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

                # ==================================
                # PARKING OCCUPANCY TRACKING
                # ==================================

                occupancy_result = occupancy_tracker.update(
                    detections,
                    observation_valid=inference_valid
                )

                if inference_valid:

                    print(
                        "Parking Occupancy:",
                        occupancy_result["status"],
                        "| Present:",
                        occupancy_result["present_count"],
                        "| Absence:",
                        occupancy_result["absence_count"]
                    )

                # ==================================
                # UPDATE PARKING MAP IN TIDB
                # ==================================

                desired_slot_status = None

                if occupancy_result["status"] == "OCCUPIED":

                    desired_slot_status = "Occupied"

                elif occupancy_result["status"] == "AVAILABLE":

                    desired_slot_status = "Available"

                if (
                    inference_valid
                    and desired_slot_status is not None
                    and desired_slot_status != parking_slot_status
                ):

                    try:

                        toggle_or_update_slot(
                            MOCK_CAMERA_SLOT,
                            new_status=desired_slot_status
                        )

                        parking_slot_status = desired_slot_status

                        print(
                            "\n===== PARKING MAP UPDATE ====="
                        )

                        print("Camera ID:", CAMERA_ID)

                        print("Parking Slot:", MOCK_CAMERA_SLOT)

                        print(
                            "New Status:",
                            desired_slot_status
                        )

                        print("==============================\n")

                    except Exception as error:

                        print(
                            "Parking map database update failed:",
                            error
                        )

                # ==================================
                # OCR AND VEHICLE REGISTRATION
                # ==================================

                if inference_valid:

                    observed_candidates = set()

                    for detection in detections:

                        bbox = detection["bbox"]

                        # ----------------------------------
                        # SAFE VEHICLE CROP
                        # ----------------------------------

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
                            # OCR OBSERVATION COUNTING
                            # ----------------------------------

                            if (
                                plate_candidate
                                not in observed_candidates
                            ):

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

                            candidate_count = (
                                candidate_observations[
                                    plate_candidate
                                ]["count"]
                            )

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

                            last_processed = (
                                processed_candidates.get(
                                    plate_candidate,
                                    0
                                )
                            )

                            if (
                                current_time - last_processed
                                < OCR_COOLDOWN_SECONDS
                            ):

                                continue

                            processed_candidates[
                                plate_candidate
                            ] = current_time

                            print(
                                "\n===== LIVE ANPR RESULT ====="
                            )

                            print("Camera:", CAMERA_NAME)
                            print("Camera ID:", CAMERA_ID)

                            print("Zone:", camera_zone_role)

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
                                    # SAVE VERIFIED PLATE
                                    # TO THE OCCUPIED MOCK SLOT
                                    # ==========================

                                    if (
                                        occupancy_result["status"]
                                        == "OCCUPIED"
                                    ):

                                        try:

                                            toggle_or_update_slot(
                                                MOCK_CAMERA_SLOT,
                                                new_status="Occupied",
                                                plate_number=plate_candidate
                                            )

                                            parking_slot_status = "Occupied"

                                            print(
                                                "Parking Map: "
                                                "Verified plate associated "
                                                "with CS-02."
                                            )

                                        except Exception as error:

                                            print(
                                                "Parking plate update failed:",
                                                error
                                            )

                                    # ==========================
                                    # PARKING RULE VALIDATION
                                    # ==========================

                                    parking_status = check_parking(
                                        vehicle["role"],
                                        camera_zone_role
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
                                                    camera_zone_role,
                                                    camera_location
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

                                                active_enforcement_plate = (
                                                    plate_candidate
                                                )

                                                last_enforcement_monitor = 0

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

                                    print(
                                        "Parking occupancy remains "
                                        "independent of registration."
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
                    # CONFIRMED DEPARTURE
                    # ----------------------------------

                    if occupancy_result["departure_confirmed"]:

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

                        last_enforcement_monitor = 0

                    # ----------------------------------
                    # CONTINUE GRACE PERIOD MONITORING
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
            # DISPLAY PARKING MAP STATUS
            # ======================================

            cv2.putText(
                frame,
                f"CAMERA: {CAMERA_ID}",
                (15, camera_height - 65),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )

            cv2.putText(
                frame,
                f"SLOT {MOCK_CAMERA_SLOT}: "
                f"{occupancy_result['status']}",
                (15, camera_height - 35),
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
                    (15, 60),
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

import cv2
import time
import queue
import threading
from datetime import datetime
from pathlib import Path
from cctv.movement_database import (
    save_vehicle_movement_event,
    attach_recording_to_movement_events
)
from computer_vision.live_text_ocr import recognize_camera_text
from computer_vision.vehicle_detection import detect_vehicles
from computer_vision.plate_detection import detect_number_plates

from computer_vision.live_vehicle_database import (
    save_live_vehicle_counts
)

from computer_vision.live_text_database import (
    save_live_text
)
from main import (
    start_grace_period,
    monitor_grace_period
)
from vehicle_database import find_registered_vehicle

from main import enforce_parking, monitor_grace_period

from parking_map_module import (
    get_zone_by_camera,
    sync_camera_slot_occupancy
)

from cctv.video_recorder import convert_to_h264
from cctv.recording_database import save_recording

from enforcement.violations import record_violation
from enforcement.parking_rules import check_parking

# ==================================================
# CAMERA CONFIGURATION
# ==================================================

CAMERA_NAME = "SCPS_WEBCAM_01"

MOCK_CAMERA_SLOTS = {
    "HRP-01": {
        "location_name": "Desasiswa Harapan",
        "zone_role": "Student"
    },
    "HRP-02": {
        "location_name": "Desasiswa Harapan",
        "zone_role": "Student"
    },
    "HRP-03": {
        "location_name": "Desasiswa Harapan",
        "zone_role": "Student"
    },
    "HRP-04": {
        "location_name": "Desasiswa Harapan",
        "zone_role": "Student"
    },
    "HRP-05": {
        "location_name": "Desasiswa Harapan",
        "zone_role": "Student"
    },
    "HRP-06": {
        "location_name": "Desasiswa Harapan",
        "zone_role": "Student"
    },
    "MSJ-01": {
        "location_name": "Mosque Area",
        "zone_role": "Student"
    },
    "MSJ-02": {
        "location_name": "Mosque Area",
        "zone_role": "Student"
    },
    "MSJ-03": {
        "location_name": "Mosque Area",
        "zone_role": "Student"
    },
    "MSJ-04": {
        "location_name": "Mosque Area",
        "zone_role": "Student"
    },
    "T01": {
        "location_name": "School CS",
        "zone_role": "Staff"
    },
    "T02": {
        "location_name": "School CS",
        "zone_role": "Staff"
    },
    "T03": {
        "location_name": "School CS",
        "zone_role": "Staff"
    },
    "T04": {
        "location_name": "School CS",
        "zone_role": "Staff"
    }
}


def select_mock_camera_slot():

    print("\n======================================")
    print("SCPS MOCK CAMERA CONFIGURATION")
    print("======================================")

    slot_ids = list(MOCK_CAMERA_SLOTS.keys())

    for index, slot_id in enumerate(slot_ids, start=1):

        slot = MOCK_CAMERA_SLOTS[slot_id]

        print(
            f"{index}. {slot_id} - "
            f"{slot['location_name']} "
            f"({slot['zone_role']})"
        )

    while True:

        try:
            selection = int(input("\nSelect parking slot: "))

            if 1 <= selection <= len(slot_ids):
                selected_slot_id = slot_ids[selection - 1]
                break

            print("Invalid selection. Try again.")

        except ValueError:
            print("Please enter a valid number.")

    selected_slot = MOCK_CAMERA_SLOTS[selected_slot_id]

    print("\nSelected Parking Configuration:")
    print("Slot ID:", selected_slot_id)
    print("Location:", selected_slot["location_name"])
    print("Zone Role:", selected_slot["zone_role"])

    return selected_slot_id, selected_slot

CAMERA_WIDTH = 1920
CAMERA_HEIGHT = 1080

# CCTV recording uses the same camera stream as live analysis.
CCTV_CAMERA_ID = CAMERA_NAME
RECORDING_FPS = 20.0
RECORDING_OUTPUT_DIRECTORY = Path("recordings/pending_upload")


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
        departure_confirmation_seconds=30
    ):

        self.required_present_observations = (
            required_present_observations
        )

        self.departure_confirmation_seconds = (
            departure_confirmation_seconds
        )

        self.status = "UNKNOWN"

        self.present_count = 0
        self.absence_started_monotonic = None
        self.absence_started_datetime = None

        self.vehicle_previously_confirmed = False

    def update(self, detections, observation_valid=True):

        # A failed inference must not count as absence.
        if not observation_valid:
            return self.get_status()

        now_monotonic = time.monotonic()
        now_datetime = datetime.now()

        vehicle_present = len(detections) > 0

        if vehicle_present:

            self.present_count += 1

            self.absence_started_monotonic = None
            self.absence_started_datetime = None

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

            if self.vehicle_previously_confirmed:

                if self.absence_started_monotonic is None:

                    self.absence_started_monotonic = now_monotonic
                    self.absence_started_datetime = now_datetime

                absence_duration = (
                    now_monotonic
                    - self.absence_started_monotonic
                )

                if (
                    absence_duration
                    >= self.departure_confirmation_seconds
                ):

                    self.status = "AVAILABLE"

                else:
                    self.status = "DEPARTURE_PENDING"

            elif self.status == "OCCUPANCY_PENDING":

                self.status = "UNKNOWN"

        return self.get_status()

    def get_status(self):

        absence_duration = 0

        if self.absence_started_monotonic is not None:

            absence_duration = (
                time.monotonic()
                - self.absence_started_monotonic
            )

        return {
            "status": self.status,
            "present_count": self.present_count,
            "absence_seconds": round(absence_duration, 1),
            "vehicle_previously_confirmed": (
                self.vehicle_previously_confirmed
            ),
            "departure_confirmed": (
                self.status == "AVAILABLE"
                and self.vehicle_previously_confirmed
            ),
            "departure_event_time": self.absence_started_datetime
        }

# ==================================================
# MAIN CAMERA FUNCTION
# ==================================================

def run_live_camera(camera_index=0):

    # Movement tracking for this camera session.
    tracked_slot_plate = None
    tracked_slot_confidence = None

    movement_event_ids = []

    # ----------------------------------------------
    # SELECT MOCK PARKING SLOT
    # ----------------------------------------------

    MOCK_CAMERA_SLOT, camera_zone = select_mock_camera_slot()

    CAMERA_ID = f"MOCK-CAM-{MOCK_CAMERA_SLOT}"

    camera_location = camera_zone["location_name"]
    camera_zone_role = camera_zone["zone_role"]

    print("\nCamera ID:", CAMERA_ID)
    print("Camera Name:", CAMERA_NAME)
    print("Parking Slot:", MOCK_CAMERA_SLOT)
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

    camera.set(
        cv2.CAP_PROP_FPS,
        RECORDING_FPS
    )

    # ----------------------------------------------
    # CCTV CAPTURE WORKER STATE
    # One thread owns camera.read() and writes every
    # captured frame to disk. The analysis loop consumes
    # a small queue independently, dropping stale frames
    # when AI processing falls behind.
    # ----------------------------------------------

    RECORDING_OUTPUT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    recording_timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    original_recording_path = (
        RECORDING_OUTPUT_DIRECTORY
        / f"{CCTV_CAMERA_ID}_{recording_timestamp}.mp4"
    )

    frame_queue = queue.Queue(maxsize=2)
    capture_stop_event = threading.Event()

    recording_state = {
        "writer": None,
        "start_time": None,
        "end_time": None,
        "monotonic_start": None,
        "monotonic_end": None,
        "frame_count": 0,
        "error": None
    }

    def capture_and_record():
        writer = None

        try:
            while not capture_stop_event.is_set():
                ret, captured_frame = camera.read()

                if not ret or captured_frame is None:
                    recording_state["error"] = (
                        "Camera frame capture failed."
                    )
                    break

                if writer is None:
                    frame_height, frame_width = (
                        captured_frame.shape[:2]
                    )

                    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

                    writer = cv2.VideoWriter(
                        str(original_recording_path),
                        fourcc,
                        RECORDING_FPS,
                        (frame_width, frame_height)
                    )

                    if not writer.isOpened():
                        writer.release()
                        writer = None
                        recording_state["error"] = (
                            "Unable to initialise CCTV video writer."
                        )
                        break

                    recording_state["start_time"] = datetime.now()
                    recording_state["monotonic_start"] = time.monotonic()

                    print("\nCCTV recording started.")
                    print("Recording file:", original_recording_path)
                    print("Recording FPS:", RECORDING_FPS)

                # Record every captured frame, regardless of AI speed.
                writer.write(captured_frame)
                recording_state["frame_count"] += 1

                # Keep only recent frames for live AI processing.
                try:
                    frame_queue.put_nowait(captured_frame)
                except queue.Full:
                    try:
                        frame_queue.get_nowait()
                    except queue.Empty:
                        pass

                    try:
                        frame_queue.put_nowait(captured_frame)
                    except queue.Full:
                        pass

        except Exception as capture_error:
            recording_state["error"] = str(capture_error)

        finally:
            if writer is not None:
                writer.release()

            recording_state["end_time"] = datetime.now()

            if recording_state["monotonic_start"] is not None:
                recording_state["monotonic_end"] = time.monotonic()

    frame_count = 0

    # ----------------------------------------------
    # OCR TRACKING
    # ----------------------------------------------

    processed_candidates = {}
    candidate_observations = {}

    # ----------------------------------------------
    # VEHICLE MOVEMENT TRACKING
    # ----------------------------------------------

    tracked_slot_plate = None
    tracked_slot_plate_confidence = None

    # ----------------------------------------------
    # PARKING MAP TRACKING
    # ----------------------------------------------

    occupancy_tracker = MockParkingOccupancyTracker(
        required_present_observations=3,
        departure_confirmation_seconds=20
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
    print("CCTV recording: ENABLED")
    print("CCTV database upload: AFTER CAMERA SHUTDOWN")

    capture_thread = threading.Thread(
        target=capture_and_record,
        name="SCPS-CCTV-Capture",
        daemon=True
    )

    capture_thread.start()

    try:

        while True:

            # ======================================
            # READ CAMERA FRAME
            # ======================================

            try:
                frame = frame_queue.get(timeout=1.0)
            except queue.Empty:
                if not capture_thread.is_alive():
                    break
                continue

            frame_count += 1

            # ======================================
            # RUN YOLO EVERY 5 ANALYSIS FRAMES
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


                # ======================================
                # VEHICLE DEPARTURE MONITORING
                # Runs independently of OCR
                # ======================================

                if (
                    inference_valid
                    and occupancy_result["departure_confirmed"]
                ):

                    print("\n===== VEHICLE DEPARTURE CONFIRMED =====")

                    departure_time = (
                        occupancy_result["departure_event_time"]
                        or datetime.now()
                    )

                    # Save EXIT movement event
                    if tracked_slot_plate is not None:

                        try:
                            movement_id = save_vehicle_movement_event(
                                camera_id=CAMERA_ID,
                                plate_number=tracked_slot_plate,
                                movement_type="EXIT",
                                confidence=tracked_slot_confidence,
                                event_time=departure_time
                            )

                            movement_event_ids.append(movement_id)

                            print("Vehicle EXIT recorded.")
                            print("Plate:", tracked_slot_plate)
                            print("Movement Event ID:", movement_id)
                            print("Departure timestamp:", departure_time)

                            tracked_slot_plate = None
                            tracked_slot_confidence = None

                        except Exception as error:
                            print("EXIT movement save failed:", error)

                    else:
                        print("Departure confirmed, but no tracked plate was available.")

                    # Cancel active Student grace period
                    if active_enforcement_plate is not None:

                        enforcement_status = monitor_grace_period(
                            active_enforcement_plate,
                            False
                        )

                        print(
                            "Grace Period Cancelled:",
                            active_enforcement_plate,
                            enforcement_status
                        )

                        active_enforcement_plate = None
                        last_enforcement_monitor = 0

                
                    elif active_enforcement_plate is not None:

                        current_time = time.monotonic()

                        if (
                            current_time - last_enforcement_monitor
                            >= ENFORCEMENT_MONITOR_INTERVAL
                        ):

                            enforcement_status = monitor_grace_period(
                                active_enforcement_plate,
                                True
                            )

                            last_enforcement_monitor = current_time

                            print(
                                "Grace Period Monitoring:",
                                active_enforcement_plate,
                                enforcement_status
                            )

                            if enforcement_status in (
                                "VIOLATION_RECORDED",
                                "NO_ACTIVE_GRACE_PERIOD",
                                "DEPARTURE_DETECTED"
                            ):

                                active_enforcement_plate = None
                                last_enforcement_monitor = 0



                if inference_valid:

                    print(
                        "Parking Occupancy:",
                        occupancy_result["status"],
                        "| Present:",
                        occupancy_result["present_count"],
                        "| Absence:",
                        occupancy_result["absence_seconds"],
                        "seconds"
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

                        sync_camera_slot_occupancy(
                            slot_id=MOCK_CAMERA_SLOT,
                            location_name=camera_location,
                            zone_role=camera_zone_role,
                            status=desired_slot_status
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

                        x2 = min(frame.shape[1], int(bbox["x2"]))
                        y2 = min(frame.shape[0], int(bbox["y2"]))

                        vehicle_crop = frame[y1:y2, x1:x2]

                        if vehicle_crop.size == 0:
                            continue

                        # ----------------------------------
                        # NUMBER PLATE DETECTION
                        # ----------------------------------

                        try:

                            plate_detections = detect_number_plates(vehicle_crop)

                            if not plate_detections:
                                continue

                            # ----------------------------------
                            # OCR ON DETECTED PLATE CROPS
                            # ----------------------------------

                            text_results = []

                            for plate_detection in plate_detections:

                                plate_crop = plate_detection["crop"]

                                plate_text_results = recognize_camera_text(
                                    plate_crop
                                )

                                text_results.extend(plate_text_results)

                        except Exception as error:

                            print("Plate detection / OCR failed:", error)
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

                                    previous["count"] = min(
                                        previous["count"] + 1,
                                        REQUIRED_OCR_OBSERVATIONS
                                    )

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
                            # RECORD VEHICLE ENTRY
                            # ==================================

                            if occupancy_result["status"] == "OCCUPIED":

                                if tracked_slot_plate is None:

                                    try:

                                        movement_id = save_vehicle_movement_event(
                                            camera_id=CAMERA_ID,
                                            plate_number=plate_candidate,
                                            movement_type="ENTRY",
                                            confidence=confidence,
                                            recording_id=None
                                        )

                                        tracked_slot_plate = plate_candidate
                                        tracked_slot_confidence = confidence
                                        movement_event_ids.append(movement_id)

                                        print(
                                            "Vehicle ENTRY recorded.",
                                            "Event ID:",
                                            movement_id
                                        )

                                    except Exception as error:

                                        print(
                                            "Vehicle ENTRY database save failed:",
                                            error
                                        )

                                elif tracked_slot_plate == plate_candidate:

                                    print(
                                        "Vehicle already tracked. "
                                        "Duplicate ENTRY skipped."
                                    )

                                else:

                                    print(
                                        "Another plate is already associated "
                                        "with this camera's occupied slot:",
                                        tracked_slot_plate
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
                                vehicle = find_registered_vehicle(plate_candidate)

                                if vehicle:
                                    user_role = vehicle["role"]

                                    print("Registration Status: REGISTERED")
                                    print("Owner:", vehicle["full_name"])
                                    print("Role:", user_role)
                                    print(
                                        "Vehicle Type:",
                                        vehicle["vehicle_type"] or "Not specified"
                                    )

                                else:
                                    user_role = "Visitor"

                                    print("Registration Status: UNREGISTERED")
                                    print("Assigned User Role: Visitor")

                                # Associate the confirmed plate with the occupied slot.
                                if occupancy_result["status"] == "OCCUPIED":
                                    try:
                                        sync_camera_slot_occupancy(
                                            slot_id=MOCK_CAMERA_SLOT,
                                            location_name=camera_location,
                                            zone_role=camera_zone_role,
                                            status="Occupied",
                                            plate_number=plate_candidate
                                        )

                                        parking_slot_status = "Occupied"

                                        print(
                                            "Parking Map: Plate associated with",
                                            MOCK_CAMERA_SLOT
                                        )

                                    except Exception as error:
                                        print("Parking plate update failed:", error)

                                
                                    # ==========================================
                                    # PARKING RULES AND ENFORCEMENT
                                    # ==========================================

                                    parking_status = check_parking(
                                        user_role,
                                        camera_zone_role
                                    )

                                    print("Parking Permission:", parking_status)

                                    if parking_status == "Violation":

                                        # Only registered Students receive grace periods.
                                        if user_role == "Student" and vehicle is not None:

                                            try:
                                                enforcement_status = start_grace_period(
                                                    plate_candidate,
                                                    user_role,
                                                    camera_zone_role,
                                                    camera_location
                                                )

                                                print(
                                                    "Student Grace Period:",
                                                    enforcement_status
                                                )

                                                # The current main.py function may return None
                                                # because it does not return a status string.
                                                if enforcement_status in (
                                                    "GRACE_PERIOD_STARTED",
                                                    "GRACE_PERIOD_ALREADY_ACTIVE"
                                                ) or enforcement_status is None:

                                                    active_enforcement_plate = plate_candidate
                                                    last_enforcement_monitor = time.monotonic()

                                                    print(
                                                        "Student grace monitoring activated:",
                                                        plate_candidate
                                                    )

                                            except Exception as error:
                                                print(
                                                    "Student grace period failed:",
                                                    error
                                                )

                                        else:

                                            # Visitors and other non-Student roles do not
                                            # receive grace periods.
                                            try:
                                                record_violation(
                                                    plate_candidate,
                                                    user_role,
                                                    camera_zone_role,
                                                    camera_location,
                                                    "Unauthorized parking"
                                                )

                                                print(
                                                    "Immediate violation recorded:",
                                                    plate_candidate,
                                                    "| Role:",
                                                    user_role
                                                )

                                            except Exception as error:
                                                print(
                                                    "Immediate violation database save failed:",
                                                    error
                                                )

                                    else:
                                        print("No enforcement required.")

                            except Exception as error:
                                print("Vehicle/enforcement processing failed:", error)


                            except Exception as error:

                                print(
                                    "Vehicle/enforcement processing failed:",
                                    error
                                )

                            print("============================\n")

                        # ======================================
                        # VEHICLE DEPARTURE MONITORING
                        # ======================================

                        if occupancy_result["departure_confirmed"]:

                            print("\n===== VEHICLE DEPARTURE CONFIRMED =====")

                            departure_time = (
                                occupancy_result["departure_event_time"]
                                or datetime.now()
                            )

                            # ----------------------------------
                            # SAVE EXIT MOVEMENT
                            # ----------------------------------

                            if tracked_slot_plate is not None:

                                try:

                                    movement_id = save_vehicle_movement_event(
                                        camera_id=CAMERA_ID,
                                        plate_number=tracked_slot_plate,
                                        movement_type="EXIT",
                                        confidence=tracked_slot_confidence,
                                        event_time=departure_time
                                    )

                                    movement_event_ids.append(movement_id)

                                    print("Vehicle EXIT recorded.")
                                    print("Plate:", tracked_slot_plate)
                                    print("Movement Event ID:", movement_id)
                                    print("Departure timestamp:", departure_time)

                                    tracked_slot_plate = None
                                    tracked_slot_confidence = None

                                except Exception as error:

                                    print("EXIT movement save failed:", error)

                            else:

                                print(
                                    "Departure confirmed, but no plate was "
                                    "associated with this parking session."
                                )

                            # ----------------------------------
                            # END STUDENT GRACE PERIOD
                            # ----------------------------------

                            if active_enforcement_plate is not None:

                                enforcement_status = monitor_grace_period(
                                    active_enforcement_plate,
                                    False
                                )

                                print("Grace Period Result:", enforcement_status)

                                active_enforcement_plate = None
                                last_enforcement_monitor = 0


                        
                            # ======================================
                            # CONTINUE STUDENT GRACE MONITORING
                            # ======================================

                            elif active_enforcement_plate is not None:

                                current_time = time.monotonic()

                                if (
                                    current_time - last_enforcement_monitor
                                    >= ENFORCEMENT_MONITOR_INTERVAL
                                ):

                                    enforcement_status = monitor_grace_period(
                                        active_enforcement_plate,
                                        True
                                    )

                                    last_enforcement_monitor = current_time

                                    print(
                                        "Grace Period Monitoring:",
                                        active_enforcement_plate,
                                        enforcement_status
                                    )

                                    if enforcement_status in (
                                        "VIOLATION_RECORDED",
                                        "NO_ACTIVE_GRACE_PERIOD",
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

            cv2.putText(
                frame,
                "CCTV: RECORDING",
                (15, camera_height - 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 0, 255),
                2
            )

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

        capture_stop_event.set()
        capture_thread.join(timeout=5.0)

        # Release the camera if the backend is still blocked in read().
        if capture_thread.is_alive():
            camera.release()
            capture_thread.join(timeout=2.0)
        else:
            camera.release()

        if capture_thread.is_alive():
            recording_state["error"] = (
                "Capture worker did not stop cleanly; "
                "recording finalisation was skipped."
            )

        cv2.destroyAllWindows()

    # ==============================================
    # FINALISE CCTV RECORDING AND UPLOAD TO TIDB
    # ==============================================

    recording_frame_count = recording_state["frame_count"]

    if recording_state["error"]:
        print(
            "\nCamera capture warning:",
            recording_state["error"]
        )

    if recording_frame_count > 0 and not capture_thread.is_alive():
        recording_start_time = recording_state["start_time"]
        recording_end_time = recording_state["end_time"]

        monotonic_start = recording_state["monotonic_start"]
        monotonic_end = recording_state["monotonic_end"]

        actual_duration = (
            monotonic_end - monotonic_start
            if monotonic_start is not None and monotonic_end is not None
            else 0
        )

        try:
            print("\n======================================")
            print("FINALISING CCTV RECORDING")
            print("======================================")

            h264_recording_path = Path(
                convert_to_h264(original_recording_path)
            )

            if not h264_recording_path.exists():
                raise FileNotFoundError(
                    "H.264 recording was not created."
                )

            recording_info = {
                "camera_id": CCTV_CAMERA_ID,
                "file_path": str(h264_recording_path),
                "original_file_path": str(original_recording_path),
                "start_time": recording_start_time,
                "end_time": recording_end_time,
                "duration_seconds": round(actual_duration, 2),
                "frame_count": recording_frame_count,
                "file_size_bytes": h264_recording_path.stat().st_size,
                "recording_status": "COMPLETED",
                "video_codec": "H.264"
            }

            print("Recording frames:", recording_frame_count)
            print("Recording duration:", actual_duration)
            print("H.264 file:", h264_recording_path)

            print("\nUploading CCTV recording to TiDB...")
            recording_id = save_recording(recording_info)

            if recording_id is not None:

                try:

                    updated_count = attach_recording_to_movement_events(
                        movement_event_ids,
                        recording_id
                    )

                    print(
                        "Movement events linked to CCTV recording:",
                        updated_count
                    )

                except Exception as error:

                    print(
                        "Unable to link movement events to recording:",
                        error
                    )

            if recording_id is not None:
                print("\nCCTV recording stored successfully.")
                print("Recording ID:", recording_id)
            else:
                print(
                    "\nCCTV upload failed. "
                    "The local H.264 recording has been retained:"
                )
                print(h264_recording_path)

        except Exception as error:
            print("\nCCTV finalisation/upload failed:", error)
            print("Original recording retained:", original_recording_path)

    else:
        print("\nCCTV finalisation skipped: no frames were recorded or capture did not stop cleanly.")

    print("\nSCPS unified camera stopped.")


# ==================================================
# RUN CAMERA
# ==================================================

if __name__ == "__main__":

    run_live_camera()
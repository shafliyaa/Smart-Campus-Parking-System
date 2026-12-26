from datetime import datetime, timedelta
from database import connect_db
from enforcement import cancel_grace_period

def start_demo_grace_period(demo_vehicle_id, slot_id):
    """
    Start a simulated 10-minute grace period.
    Uses fabricated demonstration IDs only.
    """

    if not isinstance(demo_vehicle_id, str):
        raise ValueError("Invalid demonstration vehicle ID.")

    if not demo_vehicle_id.strip().upper().startswith("DEMO"):
        raise ValueError("Only synthetic demonstration IDs are allowed.")

    if not isinstance(slot_id, str) or not slot_id.strip():
        raise ValueError("Invalid parking slot ID.")

    demo_vehicle_id = demo_vehicle_id.strip().upper()
    slot_id = slot_id.strip().upper()

    return {
        "demo_vehicle_id": demo_vehicle_id,
        "slot_id": slot_id,
        "start_time": datetime.now(),
        "status": "ACTIVE"
    }


def check_demo_departure(grace_record, slot_status):
    """
    Simulate departure monitoring using parking-slot status.
    """

    if slot_status not in ["Occupied", "Available"]:
        raise ValueError("Invalid parking slot status.")

    if slot_status == "Available":
        grace_record["status"] = "CANCELLED"
        return "DEPARTURE_DETECTED"

    elapsed = datetime.now() - grace_record["start_time"]

    if elapsed >= timedelta(minutes=10):
        grace_record["status"] = "EXPIRED"
        return "GRACE_PERIOD_EXPIRED"

    return "ACTIVE"

def get_demo_slot_status(slot_id):
    """
    Retrieve parking-slot status for synthetic demonstration.
    """

    if not isinstance(slot_id, str) or not slot_id.strip():
        raise ValueError("Invalid slot ID.")

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor()

        cursor.execute(
            """
            SELECT status
            FROM campus_parking_slots
            WHERE slot_id = %s
            """,
            (slot_id.strip().upper(),)
        )

        result = cursor.fetchone()

        if result is None:
            return None

        return result[0]

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()

def monitor_demo_departure(grace_record):
    """
    Check synthetic departure using the latest database slot status.
    """

    if grace_record.get("status") != "ACTIVE":
        raise ValueError("Grace period is not active.")

    slot_status = get_demo_slot_status(
        grace_record["slot_id"]
    )

    if slot_status is None:
        raise ValueError("Parking slot not found.")

    result = check_demo_departure(
        grace_record,
        slot_status
    )

    if result == "DEPARTURE_DETECTED":
        cancel_grace_period(grace_record["demo_vehicle_id"])

    print(
        f"Demo vehicle: {grace_record['demo_vehicle_id']} | "
        f"Slot: {grace_record['slot_id']} | "
        f"Slot status: {slot_status} | "
        f"Result: {result}"
    )

    return result
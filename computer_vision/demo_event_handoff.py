from computer_vision.demo_vehicle_lookup import classify_demo_vehicle
from computer_vision.demo_parking_zone import get_parking_zone

def prepare_demo_event(demo_vehicle_id, role, parking_zone, parking_location):
    """
    Prepare a synthetic parking event for Person 3.
    """

    if not isinstance(demo_vehicle_id, str):
        raise ValueError("Invalid demonstration vehicle ID.")

    if not demo_vehicle_id.strip().upper().startswith("DEMO"):
        raise ValueError("Only synthetic demonstration IDs are allowed.")

    valid_roles = ["Student", "Staff", "Visitor"]

    if role not in valid_roles:
        raise ValueError("Invalid user role.")

    if not isinstance(parking_zone, str) or not parking_zone.strip():
        raise ValueError("Invalid parking zone.")

    return {
        "demo_vehicle_id": demo_vehicle_id,
        "role": role,
        "parking_zone": parking_zone,
        "parking_location": parking_location
    }

def generate_demo_event(demo_vehicle_id, slot_id):
    """
    Integrate synthetic role classification,
    parking-zone retrieval and Person 3 handoff.
    """

    vehicle = classify_demo_vehicle(demo_vehicle_id)

    zone = get_parking_zone(slot_id)

    if not zone["found"]:
        raise ValueError("Parking zone not found.")

    return prepare_demo_event(
        vehicle["demo_vehicle_id"],
        vehicle["role"],
        zone["zone_role"],
        zone["location_name"]
    )
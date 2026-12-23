from computer_vision.demo_event_handoff import generate_demo_event
from main import enforce_parking


def record_demo_violation(demo_vehicle_id, slot_id):

    demo_event = generate_demo_event(demo_vehicle_id, slot_id)

    vehicle_id = demo_event["demo_vehicle_id"]
    user_role = demo_event["role"]
    parking_zone = demo_event["parking_zone"]

    result = enforce_parking(
        vehicle_id,
        user_role,
        parking_zone,
        demo_event["parking_location"]
    )

    print("Enforcement Result:", result)
    return result

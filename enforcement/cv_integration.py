from main import enforce_parking

def record_demo_violation(
    plate_number,
    user_role,
    parking_zone,
    parking_location
):

    result = enforce_parking(
        plate_number,
        user_role,
        parking_zone,
        parking_location
    )

    print("Enforcement Result:", result)

    return result
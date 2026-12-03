
def calculate_occupancy(parking_slots):
    """
    Calculates parking occupancy from mock slot data
    after validating the input records.
    """

    if not isinstance(parking_slots, list):
        raise TypeError("Parking slots must be a list.")

    total_slots = len(parking_slots)
    occupied_slots = 0
    slot_ids = set()

    for slot in parking_slots:

        if not isinstance(slot, dict):
            raise TypeError("Each slot must be a dictionary.")

        if "slot_id" not in slot or "status" not in slot:
            raise ValueError("Missing required slot fields.")

        slot_id = slot["slot_id"]
        status = slot["status"]

        if not isinstance(slot_id, str) or not slot_id.strip():
            raise ValueError("Slot ID must be a non-empty string.")

        if slot_id in slot_ids:
            raise ValueError("Duplicate slot ID detected.")

        slot_ids.add(slot_id)

        if status not in ["occupied", "available"]:
            raise ValueError("Invalid slot status.")

        if status == "occupied":
            occupied_slots += 1

    available_slots = total_slots - occupied_slots

    occupancy_percentage = (
        (occupied_slots / total_slots) * 100
        if total_slots > 0
        else 0.0
    )

    return {
        "total_slots": total_slots,
        "occupied_slots": occupied_slots,
        "available_slots": available_slots,
        "occupancy_percentage": round(occupancy_percentage, 2)
    }

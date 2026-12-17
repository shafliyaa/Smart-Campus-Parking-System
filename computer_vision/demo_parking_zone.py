from database import connect_db


def get_parking_zone(slot_id):
    """
    Retrieve parking-zone information using a parking slot ID.
    """

    if not isinstance(slot_id, str) or not slot_id.strip():
        raise ValueError("Invalid parking slot ID.")

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                slot_id,
                location_name,
                zone_role,
                status
            FROM campus_parking_slots
            WHERE slot_id = %s
        """, (slot_id.strip().upper(),))

        result = cursor.fetchone()

        if result is None:
            return {
                "found": False,
                "message": "Parking slot not found."
            }

        return {
            "found": True,
            "slot_id": result["slot_id"],
            "location_name": result["location_name"],
            "zone_role": result["zone_role"],
            "status": result["status"]
        }

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()
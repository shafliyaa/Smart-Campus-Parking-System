from database import connect_db


def classify_demo_vehicle(demo_vehicle_id):
    """
    Classify a fabricated demonstration vehicle identifier.

    Unknown identifiers are classified as Visitor.
    """

    if not isinstance(demo_vehicle_id, str):
        raise ValueError("Invalid demonstration vehicle ID.")

    demo_vehicle_id = demo_vehicle_id.strip().upper()

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor()

        cursor.execute("""
            SELECT role
            FROM synthetic_demo_registry
            WHERE demo_vehicle_id = %s
        """, (demo_vehicle_id,))

        result = cursor.fetchone()

        if result:
            return {
                "demo_vehicle_id": demo_vehicle_id,
                "role": result[0],
                "registered": True
            }

        return {
            "demo_vehicle_id": demo_vehicle_id,
            "role": "Visitor",
            "registered": False
        }

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()
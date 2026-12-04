from database import connect_db


def save_live_vehicle_counts(vehicle_counts):

    categories = ["car", "motorcycle", "bus", "truck"]

    # Validate vehicle counts
    for category in categories:
        count = vehicle_counts.get(category)

        if (
            not isinstance(count, int)
            or isinstance(count, bool)
            or count < 0
        ):
            raise ValueError(f"Invalid count for {category}")

    total_detected = sum(
        vehicle_counts[category]
        for category in categories
    )

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO live_vehicle_detections (
                car_count,
                motorcycle_count,
                bus_count,
                truck_count,
                total_detected,
                source
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            vehicle_counts["car"],
            vehicle_counts["motorcycle"],
            vehicle_counts["bus"],
            vehicle_counts["truck"],
            total_detected,
            "LIVE_CAMERA"
        ))

        db.commit()

        return cursor.lastrowid

    except Exception:
        if db is not None:
            db.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()
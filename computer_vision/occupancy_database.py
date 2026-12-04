
from datetime import datetime

from database import connect_db


def save_occupancy_to_database(report):
    """
    Save an aggregate parking occupancy report to MySQL.
    """

    if not isinstance(report, dict):
        raise TypeError("Report must be a dictionary.")

    required_fields = [
        "total_slots",
        "occupied_slots",
        "available_slots",
        "occupancy_percentage",
        "vehicle_counts",
        "total_detected_vehicles",
        "generated_at"
    ]

    for field in required_fields:
        if field not in report:
            raise ValueError(f"Missing report field: {field}")

    vehicle_counts = report["vehicle_counts"]

    db = connect_db()
    cursor = db.cursor()

    try:
        generated_at = datetime.fromisoformat(
            report["generated_at"]
        ).astimezone().replace(tzinfo=None)

        sql = """
            INSERT INTO parking_occupancy (
                total_slots,
                occupied_slots,
                available_slots,
                occupancy_percentage,
                car_count,
                motorcycle_count,
                bus_count,
                truck_count,
                total_detected_vehicles,
                generated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            report["total_slots"],
            report["occupied_slots"],
            report["available_slots"],
            report["occupancy_percentage"],
            vehicle_counts["car"],
            vehicle_counts["motorcycle"],
            vehicle_counts["bus"],
            vehicle_counts["truck"],
            report["total_detected_vehicles"],
            generated_at
        )

        cursor.execute(sql, values)
        db.commit()

        print("Occupancy report saved to MySQL!")
        print("Report ID:", cursor.lastrowid)

        return cursor.lastrowid

    except Exception:
        db.rollback()
        raise

    finally:
        cursor.close()
        db.close()

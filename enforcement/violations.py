from database import connect_db
from computer_vision.demo_event_handoff import generate_demo_event

def record_violation(plate_number, user_role, parking_zone, parking_location, violation_type):
    db = connect_db()
    cursor = db.cursor()

    try:
        cursor.execute("""
            INSERT INTO parking_violations
            (plate_number, user_role, parking_zone, parking_location, violation_type)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            plate_number,
            user_role,
            parking_zone,
            parking_location,
            violation_type
        ))

        db.commit()
        print("Violation recorded successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        cursor.close()
        db.close()


def view_violations():
    db = connect_db()
    cursor = db.cursor(dictionary=True)

    try:
        cursor.execute("SELECT * FROM parking_violations")
        records = cursor.fetchall()

        print("========== PARKING VIOLATIONS ==========")

        for row in records:
            print("Plate Number:", row["plate_number"])
            print("Role:", row["user_role"])
            print("Zone:", row["parking_zone"])
            print("Parking Location:", row["parking_location"])
            print("Violation:", row["violation_type"])
            print("========================================")

    finally:
        cursor.close()
        db.close()


def update_violations(violation_id, new_status):
    db = connect_db()
    cursor = db.cursor()

    try:
        cursor.execute(
            "UPDATE parking_violations SET violation_status = %s WHERE violation_id = %s",
            (new_status, violation_id)
        )
        db.commit()
        print("Violation status updated successfully!")

    finally:
        cursor.close()
        db.close()


def delete_violation(violation_id):
    db = connect_db()
    cursor = db.cursor()

    try:
        cursor.execute(
            "DELETE FROM parking_violations WHERE violation_id = %s",
            (violation_id,)
        )
        db.commit()
        print("The records deleted successfully")

    finally:
        cursor.close()
        db.close()

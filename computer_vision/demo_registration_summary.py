
from database import connect_db


def generate_registration_summary():

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor(dictionary=True)

        # Registered vehicle totals by role
        cursor.execute("""
            SELECT u.role, COUNT(*) AS total
            FROM vehicles v
            JOIN users u ON v.user_id = u.user_id
            GROUP BY u.role
        """)

        role_summary = cursor.fetchall()

        # Total registered vehicles
        cursor.execute("SELECT COUNT(*) AS total FROM vehicles")
        vehicle_total = cursor.fetchone()["total"]

        # Parking slot summary
        cursor.execute("""
            SELECT status, COUNT(*) AS total
            FROM campus_parking_slots
            GROUP BY status
        """)

        parking_summary = cursor.fetchall()

        print("\n===== SCPS DEMONSTRATION SUMMARY =====")

        print("\nREGISTERED VEHICLES")
        print("Total:", vehicle_total)

        for row in role_summary:
            print(f"{row['role']}: {row['total']}")

        print("\nPARKING AVAILABILITY")

        for row in parking_summary:
            print(f"{row['status']}: {row['total']}")

        print("\n===== DEMONSTRATION COMPLETED =====")

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()


if __name__ == "__main__":
    generate_registration_summary()

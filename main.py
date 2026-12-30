from database import connect_db
from enforcement.parking_rules import check_parking
from enforcement.violations import record_violation, view_violations, update_violations, delete_violation
from datetime import datetime, timedelta
from parking_map_module import send_student_expiry_email
import time 
import threading

grace_periods = {}
grace_lock = threading.RLock()

DEMO_MODE = True

def start_grace_period(plate_number, role, zone, location=None):
    curr_time = datetime.now()

    grace_minutes = 2 if DEMO_MODE else 10

    db = connect_db()
    cursor = db.cursor()

    cursor.execute(
        "SELECT * FROM grace_periods WHERE plate_number = %s",
        (plate_number,)
    )

    existing_record = cursor.fetchone()

    if existing_record:
        existing_zone = existing_record[2]

        if existing_zone == zone:
            print("Vehicle already has an active grace period in this zone.")

        else:
            cursor.execute(
                """UPDATE grace_periods
                   SET start_time = %s,
                       user_role = %s,
                       parking_zone = %s,
                       parking_location = %s,
                       final_warning_sent = %s
                   WHERE plate_number = %s""",
                (curr_time, role, zone, location, False, plate_number)
            )

            db.commit()

            grace_periods[plate_number] = {
                "start_time": curr_time,
                "role": role,
                "zone": zone,
                "location": location,
                "final_warning_sent": False
            }

            print(
                f"WARNING: Vehicle {plate_number} has entered "
                f"a different restricted zone. "
                f"New {grace_minutes}-minute grace period started."
            )

    else:
        cursor.execute("""
            INSERT INTO grace_periods
            (plate_number, user_role, parking_zone,
             parking_location, start_time, final_warning_sent)
            VALUES (%s, %s, %s, %s, NOW(), FALSE)
        """, (plate_number, role, zone, location))

        db.commit()

        grace_periods[plate_number] = {
            "start_time": curr_time,
            "role": role,
            "zone": zone,
            "location": location,
            "final_warning_sent": False
        }

        print(
            f"WARNING: Unauthorised parking detected! "
            f"Vehicle {plate_number} has {grace_minutes} minutes to move."
        )

    cursor.close()
    db.close()


def check_grace_period(plate_number):

    # Demo ON = 2 minutes
    # Demo OFF = 10 minutes
    grace_period = timedelta(
        minutes=2 if DEMO_MODE else 10
    )

    # Final warning at 80% of the grace period
    warning_time = grace_period * 0.8

    start_time = grace_periods[plate_number]["start_time"]
    elapsed_time = datetime.now() - start_time

    if (
        elapsed_time >= warning_time
        and not grace_periods[plate_number]["final_warning_sent"]
    ):
        grace_periods[plate_number]["final_warning_sent"] = True

        db = connect_db()
        cursor = db.cursor()

        cursor.execute(
            """UPDATE grace_periods
            SET final_warning_sent = TRUE
            WHERE plate_number = %s""",
            (plate_number,)
        )

        db.commit()
        cursor.close()
        db.close()

        print(
            f"FINAL WARNING: Vehicle {plate_number} "
            f"has only {int((grace_period - elapsed_time).total_seconds())} "
            "seconds remaining to move!"
        )

    if elapsed_time < grace_period:
        return "Active"
    else:
        return "Expired"


def cancel_grace_period(plate_number):

    with grace_lock:

        db = connect_db()
        cursor = db.cursor()

        cursor.execute(
            "DELETE FROM grace_periods WHERE plate_number = %s",
            (plate_number,)
        )

        deleted = cursor.rowcount

        db.commit()
        cursor.close()
        db.close()

        grace_periods.pop(plate_number, None)

        if deleted > 0:
            print(
                f"Grace period cancelled for {plate_number}. "
                "Vehicle has departed."
            )
        else:
            print(
                f"No active database grace period for {plate_number}."
            )

def enforce_parking(plate_number, role, zone, parking_location=None):
    result = check_parking(role, zone)

    if result == "Allowed":
        return "Parking Allowed"

    elif role == "Visitor":
        record_violation(
            plate_number,
            role,
            zone,
            parking_location,
            "Unauthorized parking"
        )
        return "Visitor parking violation detected. JK will clamp the vehicle immediately."

    else:
        print("Restricted parking detected!")
        start_grace_period(plate_number, role, zone, parking_location)
        grace_minutes = 2 if DEMO_MODE else 10
        return f"Parking Violation! A {grace_minutes}-minute grace period applies."



#Check expired grace period
'''def enforce_grace_parking(plate_number):
    result = check_grace_period(plate_number)

    if result == "Expired":
        details = grace_periods[plate_number]

        record_violation(
            plate_number,
            details["role"],
            details["zone"],
            details["location"],
            "Unauthorized parking"
        )

        if details["role"] == "Student":
            send_student_expiry_email(
                plate_number,
                details["zone"]
            )

        db = connect_db()
        cursor = db.cursor()

        cursor.execute(
            "DELETE FROM grace_periods WHERE plate_number = %s",
            (plate_number,)
        )

        db.commit()
        cursor.close()
        db.close()

        grace_periods.pop(plate_number)'''

def enforce_grace_parking(plate_number):

    db = connect_db()
    cursor = db.cursor()

    try:
        db.start_transaction()

        # Lock this plate's grace-period record.
        cursor.execute("""
            SELECT user_role, parking_zone, start_time,
                   parking_location
            FROM grace_periods
            WHERE plate_number = %s
            FOR UPDATE
        """, (plate_number,))

        details = cursor.fetchone()

        if not details:
            db.rollback()
            print("No active grace period:", plate_number)
            return

        role, zone, start_time, location = details

        grace_minutes = 2 if DEMO_MODE else 10
        elapsed_time = datetime.now() - start_time

        if elapsed_time < timedelta(minutes=grace_minutes):
            db.rollback()
            print("Grace period has not expired:", plate_number)
            return

        # Record the violation in the same transaction.
        cursor.execute("""
            INSERT INTO parking_violations
            (plate_number, user_role, parking_zone,
             parking_location, violation_type)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            plate_number,
            role,
            zone,
            location,
            "Unauthorized parking"
        ))

        # Remove the grace-period record.
        cursor.execute("""
            DELETE FROM grace_periods
            WHERE plate_number = %s
        """, (plate_number,))

        db.commit()

        # Update local memory after successful commit.
        with grace_lock:
            grace_periods.pop(plate_number, None)

        print(
            "Grace period expired. Violation recorded:",
            plate_number
        )

        if role == "Student":
            try:
                send_student_expiry_email(plate_number, zone)
            except Exception as error:
                print("Expiry email failed:", error)

    except Exception as error:
        db.rollback()
        print("Grace enforcement failed:", error)
        raise

    finally:
        cursor.close()
        db.close()

def check_all_grace_periods():

    with grace_lock:

        db = connect_db()
        cursor = db.cursor()

        cursor.execute("""
            SELECT plate_number, start_time, user_role,
                   parking_zone, parking_location, final_warning_sent
            FROM grace_periods
        """)

        records = cursor.fetchall()

        cursor.close()
        db.close()

        # Get currently active plates from database
        active_plates = {row[0] for row in records}

        # Remove cancelled/expired records from Python dictionary
        for plate_number in list(grace_periods):

            if plate_number not in active_plates:
                grace_periods.pop(plate_number, None)
                print(
                    f"Removed inactive grace period: {plate_number}"
                )

        # Synchronise dictionary with database
        for row in records:

            plate_number = row[0]

            grace_periods[plate_number] = {
                "start_time": row[1],
                "role": row[2],
                "zone": row[3],
                "location": row[4],
                "final_warning_sent": bool(row[5])
            }

        # Check only active database records
        for plate_number in list(active_plates):

            if plate_number not in grace_periods:
                continue

            result = check_grace_period(plate_number)

            if result == "Expired":
                enforce_grace_parking(plate_number)

def automatic_grace_monitor():

    while True:

        try:
            check_all_grace_periods()

        except Exception as e:
            print("Grace monitor error:", e)
            print("Retrying in 5 seconds...")

        time.sleep(5)


def load_grace_periods():
    db = connect_db()
    cursor = db.cursor()

    cursor.execute("""
        SELECT plate_number, start_time, user_role,
               parking_zone, parking_location, final_warning_sent
        FROM grace_periods
    """)

    records = cursor.fetchall()

    for row in records:
        plate_number = row[0]

        grace_periods[plate_number] = {
            "start_time": row[1],
            "role": row[2],
            "zone": row[3],
            "location": row[4],
            "final_warning_sent": bool(row[5])
        }

    cursor.close()
    db.close()

    print(f"{len(grace_periods)} active grace period(s) loaded from database.")

def monitor_grace_period(plate_number, vehicle_present=True):

    if not vehicle_present:
        cancel_grace_period(plate_number)
        return "DEPARTURE_DETECTED"

    if plate_number not in grace_periods:
        return "NO_ACTIVE_GRACE_PERIOD"

    result = check_grace_period(plate_number)

    if result == "Expired":
        enforce_grace_parking(plate_number)
        return "VIOLATION_RECORDED"

    return "GRACE_PERIOD_ACTIVE"


if __name__ == "__main__":

    load_grace_periods()

    monitor_thread = threading.Thread(
        target=automatic_grace_monitor,
        daemon=True
    )
    monitor_thread.start()

   
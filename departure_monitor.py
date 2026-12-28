
from database import connect_db


GRACE_PERIOD_MINUTES = 10
FINAL_WARNING_MINUTES = 8

SUPPORTED_ROLES = ("Student", "Staff", "Visitor")


def lock_registered_vehicle(cursor, plate_number):
    """Lock a registered vehicle row, if one exists."""
    cursor.execute("""
        SELECT vehicle_id
        FROM vehicles
        WHERE UPPER(REPLACE(REPLACE(plate_number, ' ', ''), '-', '')) = %s
        LIMIT 1
        FOR UPDATE
    """, (plate_number,))

    return cursor.fetchone()


def start_grace_period(
    plate_number,
    user_role,
    parking_zone,
    parking_location
):
    """Start one grace period for an unauthorised vehicle."""

    if not isinstance(plate_number, str) or not plate_number.strip():
        raise ValueError("Invalid plate number.")

    if user_role not in SUPPORTED_ROLES:
        raise ValueError("Unsupported user role.")

    if not all(
        isinstance(value, str) and value.strip()
        for value in (parking_zone, parking_location)
    ):
        raise ValueError("Invalid parking information.")

    plate_number = plate_number.strip().upper()

    db = None
    cursor = None

    try:
        db = connect_db()
        db.start_transaction()
        cursor = db.cursor(dictionary=True)

        # Student and Staff must be registered.
        # Visitor may be an unregistered vehicle.
        if user_role in ("Student", "Staff"):
            vehicle = lock_registered_vehicle(cursor, plate_number)

            if vehicle is None:
                db.rollback()
                return "VEHICLE_NOT_REGISTERED"

        # Avoid creating another violation when one is
        # already pending for this plate and parking zone.
        cursor.execute("""
            SELECT violation_id
            FROM parking_violations
            WHERE plate_number = %s
              AND parking_zone = %s
              AND violation_status = 'Pending'
            LIMIT 1
            FOR UPDATE
        """, (plate_number, parking_zone))

        if cursor.fetchone():
            db.commit()
            return "ENFORCEMENT_ALREADY_PENDING"

        # Do not reset an existing grace-period timer.
        cursor.execute("""
            SELECT plate_number
            FROM grace_periods
            WHERE plate_number = %s
            FOR UPDATE
        """, (plate_number,))

        if cursor.fetchone():
            db.commit()
            return "GRACE_PERIOD_ALREADY_ACTIVE"

        cursor.execute("""
            INSERT INTO grace_periods (
                plate_number,
                user_role,
                parking_zone,
                start_time,
                final_warning_sent,
                parking_location
            )
            VALUES (%s, %s, %s, NOW(), 0, %s)
        """, (
            plate_number,
            user_role,
            parking_zone,
            parking_location
        ))

        db.commit()
        return "GRACE_PERIOD_STARTED"

    except Exception as error:
        if db is not None:
            db.rollback()

        # Another camera/process may have inserted the same
        # plate's grace record at nearly the same time.
        if getattr(error, "errno", None) == 1062:
            return "GRACE_PERIOD_ALREADY_ACTIVE"

        raise

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()


def monitor_grace_period(plate_number, vehicle_present):
    """
    Monitor a Student, Staff or Visitor grace period.

    At 8 minutes: return FINAL_WARNING once.
    At 10 minutes: insert one Pending violation.
    On confirmed departure: cancel the grace period.
    """

    if not isinstance(plate_number, str) or not plate_number.strip():
        raise ValueError("Invalid plate number.")

    if not isinstance(vehicle_present, bool):
        raise ValueError("Invalid vehicle presence status.")

    plate_number = plate_number.strip().upper()

    db = None
    cursor = None

    try:
        db = connect_db()
        db.start_transaction()
        cursor = db.cursor(dictionary=True)

        # The grace_periods row is the enforcement record.
        # Do not reject a Visitor just because the plate is
        # absent from the vehicles table.
        cursor.execute("""
            SELECT
                plate_number,
                user_role,
                parking_zone,
                parking_location,
                start_time,
                final_warning_sent,
                TIMESTAMPDIFF(
                    SECOND,
                    start_time,
                    NOW()
                ) AS elapsed_seconds
            FROM grace_periods
            WHERE plate_number = %s
            FOR UPDATE
        """, (plate_number,))

        grace_record = cursor.fetchone()

        if grace_record is None:
            db.commit()
            return "NO_ACTIVE_GRACE_PERIOD"

        if grace_record["user_role"] not in SUPPORTED_ROLES:
            raise ValueError("Unsupported role in grace-period record.")

        # Cancel enforcement only after confirmed departure.
        if not vehicle_present:
            cursor.execute("""
                DELETE FROM grace_periods
                WHERE plate_number = %s
            """, (plate_number,))

            db.commit()
            return "DEPARTURE_DETECTED"

        elapsed_seconds = grace_record["elapsed_seconds"]

        if elapsed_seconds is None:
            raise ValueError("Unable to calculate grace period.")

        # Grace period expired.
        if elapsed_seconds >= GRACE_PERIOD_MINUTES * 60:

            cursor.execute("""
                SELECT violation_id
                FROM parking_violations
                WHERE plate_number = %s
                  AND parking_zone = %s
                  AND violation_status = 'Pending'
                LIMIT 1
                FOR UPDATE
            """, (
                plate_number,
                grace_record["parking_zone"]
            ))

            if cursor.fetchone():
                cursor.execute("""
                    DELETE FROM grace_periods
                    WHERE plate_number = %s
                """, (plate_number,))

                db.commit()
                return "ENFORCEMENT_ALREADY_PENDING"

            violation_type = (
                "Unauthorized parking in "
                + grace_record["parking_zone"]
                + " zone"
            )

            cursor.execute("""
                INSERT INTO parking_violations (
                    plate_number,
                    user_role,
                    parking_zone,
                    violation_type,
                    violation_status
                )
                VALUES (%s, %s, %s, %s, 'Pending')
            """, (
                plate_number,
                grace_record["user_role"],
                grace_record["parking_zone"],
                violation_type
            ))

            cursor.execute("""
                DELETE FROM grace_periods
                WHERE plate_number = %s
            """, (plate_number,))

            db.commit()
            return "VIOLATION_RECORDED"

        # Send final warning once at 8 minutes.
        if (
            elapsed_seconds >= FINAL_WARNING_MINUTES * 60
            and not grace_record["final_warning_sent"]
        ):
            cursor.execute("""
                UPDATE grace_periods
                SET final_warning_sent = 1
                WHERE plate_number = %s
            """, (plate_number,))

            db.commit()
            return "FINAL_WARNING"

        db.commit()
        return "ACTIVE"

    except Exception:
        if db is not None:
            db.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()

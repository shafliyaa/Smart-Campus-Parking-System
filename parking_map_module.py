import os
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv
from database import connect_db

load_dotenv()

def ensure_campus_slots_table():
    """Create campus_parking_slots table if it does not exist and seed initial USM zones."""
    db = connect_db()
    cursor = db.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS campus_parking_slots (
            slot_id VARCHAR(20) PRIMARY KEY,
            location_name VARCHAR(50) NOT NULL,
            zone_role VARCHAR(20) NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'Available',
            plate_number VARCHAR(20) DEFAULT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )
    """)
    db.commit()

    # Update legacy Malay location name if already inserted in DB
    cursor.execute("""
        UPDATE campus_parking_slots
        SET location_name = 'Mosque Area'
        WHERE location_name = 'Depan Masjid'
    """)
    db.commit()

    # Seed initial slots if table is empty
    cursor.execute("SELECT COUNT(*) FROM campus_parking_slots")
    if cursor.fetchone()[0] == 0:
        initial_slots = [
            # Mosque Area -> Visitor
            ("MSJ-01", "Mosque Area", "Visitor", "Available", None),
            ("MSJ-02", "Mosque Area", "Visitor", "Occupied", "PQA1234"),
            ("MSJ-03", "Mosque Area", "Visitor", "Available", None),
            ("MSJ-04", "Mosque Area", "Visitor", "Available", None),
            # Desasiswa Harapan -> Student
            ("HRP-01", "Desasiswa Harapan", "Student", "Occupied", "VAB5678"),
            ("HRP-02", "Desasiswa Harapan", "Student", "Available", None),
            ("HRP-03", "Desasiswa Harapan", "Student", "Occupied", "WXY9012"),
            ("HRP-04", "Desasiswa Harapan", "Student", "Available", None),
            # School CS -> Staff
            ("CS-01", "School CS", "Staff", "Occupied", "PNG1111"),
            ("CS-02", "School CS", "Staff", "Available", None),
            ("CS-03", "School CS", "Staff", "Available", None),
            ("CS-04", "School CS", "Staff", "Available", None),
        ]  
        cursor.executemany("""
            INSERT INTO campus_parking_slots (slot_id, location_name, zone_role, status, plate_number)
            VALUES (%s, %s, %s, %s, %s)
        """, initial_slots)
        db.commit()

    cursor.close()
    db.close()

def get_campus_map_status():
    """Retrieve latest slot statuses grouped by the 3 USM zones (Green/Red)."""
    ensure_campus_slots_table()
    db = connect_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT slot_id, location_name, zone_role, status, plate_number
        FROM campus_parking_slots
        ORDER BY location_name, slot_id
    """)
    rows = cursor.fetchall()
    cursor.close()
    db.close()

    zones = {
        "Mosque Area": {"role": "Visitor", "available": 0, "occupied": 0, "slots": []},
        "Desasiswa Harapan": {"role": "Student", "available": 0, "occupied": 0, "slots": []},
        "School CS": {"role": "Staff", "available": 0, "occupied": 0, "slots": []},
    }

    for row in rows:
        loc = row["location_name"]
        if loc in zones:
            zones[loc]["slots"].append(row)
            if row["status"] == "Available":
                zones[loc]["available"] += 1
            else:
                zones[loc]["occupied"] += 1

    return zones

def toggle_or_update_slot(slot_id, new_status=None, plate_number=None):
    """Update parking slot status without unnecessarily clearing plate data."""

    db = connect_db()
    cursor = db.cursor(dictionary=True)

    try:

        if new_status is None:
            cursor.execute("""
                SELECT status
                FROM campus_parking_slots
                WHERE slot_id = %s
            """, (slot_id,))

            row = cursor.fetchone()

            if not row:
                raise ValueError(f"Parking slot not found: {slot_id}")

            new_status = (
                "Occupied"
                if row["status"] == "Available"
                else "Available"
            )

        if new_status not in ("Available", "Occupied"):
            raise ValueError("Invalid parking status.")

        if new_status == "Available":

            cursor.execute("""
                UPDATE campus_parking_slots
                SET status = 'Available',
                    plate_number = NULL
                WHERE slot_id = %s
            """, (slot_id,))

        elif plate_number is None:

            cursor.execute("""
                UPDATE campus_parking_slots
                SET status = 'Occupied'
                WHERE slot_id = %s
            """, (slot_id,))

        else:

            cursor.execute("""
                UPDATE campus_parking_slots
                SET status = 'Occupied',
                    plate_number = %s
                WHERE slot_id = %s
            """, (plate_number, slot_id))

        if cursor.rowcount == 0:

            cursor.execute("""
                SELECT slot_id
                FROM campus_parking_slots
                WHERE slot_id = %s
            """, (slot_id,))

            if cursor.fetchone() is None:
                raise ValueError(f"Parking slot not found: {slot_id}")

        db.commit()

        return True

    except Exception:

        db.rollback()
        raise

    finally:

        cursor.close()
        db.close()


def sync_camera_slot_occupancy(
    slot_id,
    location_name,
    zone_role,
    status,
    plate_number=None
):
    """
    Synchronise one existing campus-map slot with confirmed camera occupancy.

    The slot ID, location and role must all match. Occupied updates preserve
    an existing plate when OCR has not verified one; Available clears it.
    No slot is created and no other slot is modified.
    """
    if status not in ("Available", "Occupied"):
        raise ValueError("Invalid parking status.")

    db = connect_db()
    cursor = db.cursor()

    try:
        if status == "Available":
            cursor.execute("""
                UPDATE campus_parking_slots
                SET status = 'Available',
                    plate_number = NULL
                WHERE slot_id = %s
                  AND location_name = %s
                  AND zone_role = %s
            """, (slot_id, location_name, zone_role))
        elif plate_number:
            cursor.execute("""
                UPDATE campus_parking_slots
                SET status = 'Occupied',
                    plate_number = %s
                WHERE slot_id = %s
                  AND location_name = %s
                  AND zone_role = %s
            """, (plate_number.strip().upper(), slot_id, location_name, zone_role))
        else:
            cursor.execute("""
                UPDATE campus_parking_slots
                SET status = 'Occupied'
                WHERE slot_id = %s
                  AND location_name = %s
                  AND zone_role = %s
            """, (slot_id, location_name, zone_role))

        if cursor.rowcount == 0:
            cursor.execute("""
                SELECT slot_id
                FROM campus_parking_slots
                WHERE slot_id = %s
                  AND location_name = %s
                  AND zone_role = %s
            """, (slot_id, location_name, zone_role))
            if cursor.fetchone() is None:
                raise ValueError(
                    f"Parking slot/location/role mismatch: "
                    f"{slot_id} / {location_name} / {zone_role}"
                )

        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
    finally:
        cursor.close()
        db.close()


def send_student_expiry_email(plate_number, zone, student_email=None):
    """Send an automated email alert to the student when their parking grace period expires."""
    sender = os.getenv("SMTP_EMAIL")
    password = os.getenv("SMTP_PASSWORD")

    if not student_email:
        try:
            db = connect_db()
            cursor = db.cursor(dictionary=True)
            cursor.execute("SELECT email FROM users WHERE plate_number = %s LIMIT 1", (plate_number,))
            user_row = cursor.fetchone()
            cursor.close()
            db.close()
            if user_row and user_row.get("email"):
                student_email = user_row["email"]
        except Exception:
            pass

    if not student_email:
        student_email = sender

    if not sender or not password:
        print(f"[EMAIL SKIPPED] SMTP not configured. Expiry warning for {plate_number}.")
        return False

    if not student_email:
        student_email = get_owner_email_by_plate(plate_number)

    if not student_email:
        print(f"[EMAIL SKIPPED] No emails found for the plate {plate_number}.")
        return False

    subject = f"[USM Smart Parking] Parking Time Expired Notice - {plate_number}"
    body = (
        f"Dear Student,\n\n"
        f"Please be informed that the allowed parking grace period (10 minutes) for your vehicle "
        f"({plate_number}) in the {zone} zone has EXPIRED.\n\n"
        f"Please move your vehicle immediately to avoid wheel clamping enforcement and demerit points.\n\n"
        f"Thank you,\n"
        f"USM Campus Security & Smart Parking System"
    )

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = student_email

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, password)
            server.send_message(msg)
        print(f"[EMAIL SENT] Expiry notice sent to {student_email} ({plate_number}).")
        return True
    except Exception as e:
        print(f"[EMAIL ERROR] Failed to send email to {student_email}: {e}")
        return False

CAMERA_ZONE_MAP = {
    "CAM-01": {"location_name": "Mosque Area", "zone_role": "Visitor"},
    "CAM-02": {"location_name": "Desasiswa Harapan", "zone_role": "Student"},
    "CAM-03": {"location_name": "School CS", "zone_role": "Staff"},
}

def get_zone_by_camera(camera_id):
    """Return information on parking zones monitored by a specific camera_id."""
    return CAMERA_ZONE_MAP.get(camera_id.upper())


# Computer vision parking region to existing database slot mapping
CAMERA_BAY_SLOT_MAP = {
    "BAY-01": "MSJ-01",
    "BAY-02": "MSJ-02",
    "BAY-03": "MSJ-03",
    "BAY-04": "MSJ-04"
}


def update_camera_occupancy(occupancy):
    """
    Update existing parking slot statuses using computer vision results.

    Only updates status. Existing plate numbers and other fields
    remain unchanged.
    """

    db = connect_db()
    cursor = db.cursor()

    updated_slots = []

    try:
        for bay_id, slot_id in CAMERA_BAY_SLOT_MAP.items():

            status = occupancy.get(bay_id)

            # Ignore missing or invalid detection results
            if status not in ("Available", "Occupied"):
                continue

            cursor.execute("""
                UPDATE campus_parking_slots
                SET status = %s
                WHERE slot_id = %s
                  AND location_name = 'Mosque Area'
            """, (status, slot_id))

            if cursor.rowcount > 0:
                updated_slots.append({
                    "bay_id": bay_id,
                    "slot_id": slot_id,
                    "status": status
                })

        db.commit()

        print("\n===== DATABASE PARKING UPDATE =====")

        for slot in updated_slots:
            print(
                f"{slot['bay_id']} -> "
                f"{slot['slot_id']}: {slot['status']}"
            )

        return updated_slots

    except Exception:
        db.rollback()
        raise

    finally:
        cursor.close()
        db.close()


def get_owner_email_by_plate(plate_number):
    """Dapatkan emel pemilik kenderaan daripada TiDB Cloud menggunakan plate_number."""
    db = connect_db()
    cur = db.cursor(dictionary=True)
    try:
        query = """
            SELECT u.email, u.full_name, u.role
            FROM vehicles v
            JOIN users u ON v.user_id = u.user_id
            WHERE UPPER(TRIM(v.plate_number)) = UPPER(TRIM(%s))
            LIMIT 1
        """
        cur.execute(query, (plate_number,))
        result = cur.fetchone()
        return result["email"] if result else None
    finally:
        cur.close()
        db.close()
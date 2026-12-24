
import re
from database import connect_db


def find_registered_vehicle(plate_number):

    if not isinstance(plate_number, str) or not plate_number.strip():
        return None

    # Normalise OCR output before database matching.
    normalised_plate = re.sub(
        r"[^A-Z0-9]",
        "",
        plate_number.upper()
    )

    if not normalised_plate:
        return None

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                v.vehicle_id,
                v.user_id,
                v.plate_number,
                v.vehicle_type,
                v.vehicle_brand,
                v.vehicle_model,
                v.vehicle_color,
                u.full_name,
                u.role,
                u.faculty,
                u.matric_number
            FROM vehicles v
            INNER JOIN users u
                ON v.user_id = u.user_id
            WHERE
                UPPER(
                    REPLACE(
                        REPLACE(v.plate_number, ' ', ''),
                        '-',
                        ''
                    )
                ) = %s
            LIMIT 1
        """, (normalised_plate,))

        return cursor.fetchone()

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()


from database import connect_db


def save_live_text(detected_text, confidence, vehicle_category=None):

    if not isinstance(detected_text, str) or not detected_text.strip():
        raise ValueError("Invalid detected text.")

    if (
        not isinstance(confidence, (int, float))
        or isinstance(confidence, bool)
        or not 0 <= confidence <= 1
    ):
        raise ValueError("Invalid confidence value.")

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO live_text_ocr (
                detected_text,
                confidence,
                source,
                vehicle_category
            )
            VALUES (%s, %s, %s, %s)
        """, (
            detected_text.strip().upper(),
            confidence,
            "LIVE_ANPR",
            vehicle_category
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

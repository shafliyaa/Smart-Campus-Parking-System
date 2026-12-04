
from app import app
from database import connect_db


def test_ocr_database_integrity():

    # Count records before invalid requests
    db = connect_db()
    cursor = db.cursor()

    try:
        cursor.execute(
            "SELECT COUNT(*) FROM synthetic_ocr_demo"
        )
        before_count = cursor.fetchone()[0]

    finally:
        cursor.close()
        db.close()

    # Submit invalid requests
    invalid_data = [
        {
            "demonstration_text": "INVALID123",
            "confidence": 0.91,
            "status": "SUCCESS",
            "source": "LIVE_CAMERA"
        },
        {
            "demonstration_text": "INVALID456",
            "confidence": 1.5,
            "status": "SUCCESS",
            "source": "SYNTHETIC"
        },
        {
            "demonstration_text": "INVALID789",
            "confidence": -0.5,
            "status": "SUCCESS",
            "source": "SYNTHETIC"
        }
    ]

    with app.test_client() as client:

        for data in invalid_data:
            response = client.post(
                "/api/synthetic-ocr",
                json=data
            )

            assert response.status_code == 400

    # Count records after invalid requests
    db = connect_db()
    cursor = db.cursor()

    try:
        cursor.execute(
            "SELECT COUNT(*) FROM synthetic_ocr_demo"
        )
        after_count = cursor.fetchone()[0]

    finally:
        cursor.close()
        db.close()

    print("\n===== DATABASE INTEGRITY TEST =====")
    print("Records before:", before_count)
    print("Records after:", after_count)

    assert before_count == after_count

    print("\nDatabase integrity test passed!")
    print("Invalid requests did not create database records.")


if __name__ == "__main__":
    test_ocr_database_integrity()
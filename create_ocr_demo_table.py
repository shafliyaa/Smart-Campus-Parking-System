
from database import connect_db


def create_ocr_demo_table():

    db = connect_db()
    cursor = db.cursor()

    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS synthetic_ocr_demo (
                demo_id INT AUTO_INCREMENT PRIMARY KEY,
                demonstration_text VARCHAR(100),
                confidence DECIMAL(5, 2),
                status VARCHAR(30),
                source VARCHAR(30),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.commit()
        print("Synthetic OCR demo table created successfully!")

    except Exception as error:
        db.rollback()
        print("Error:", error)

    finally:
        cursor.close()
        db.close()


if __name__ == "__main__":
    create_ocr_demo_table()

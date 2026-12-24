from database import connect_db

def test_connection():
    db = None

    try:
        print("Testing TiDB connection...")

        db = connect_db()

        cursor = db.cursor()
        cursor.execute("SELECT VERSION()")

        result = cursor.fetchone()

        print("Connected successfully!")
        print("TiDB Version:", result[0])

        cursor.close()

    except Exception as e:
        print("Connection failed!")
        print("Error:", e)

    finally:
        if db is not None:
            db.close()
            print("Database connection closed.")

if __name__ == "__main__":
    test_connection()

from database import connect_db


def create_occupancy_table():
    db = connect_db()
    cursor = db.cursor()

    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS parking_occupancy (
                report_id INT AUTO_INCREMENT PRIMARY KEY,
                total_slots INT NOT NULL,
                occupied_slots INT NOT NULL,
                available_slots INT NOT NULL,
                occupancy_percentage DECIMAL(5,2) NOT NULL,

                car_count INT DEFAULT 0,
                motorcycle_count INT DEFAULT 0,
                bus_count INT DEFAULT 0,
                truck_count INT DEFAULT 0,

                total_detected_vehicles INT DEFAULT 0,
                generated_at DATETIME NOT NULL
            )
        """)

        db.commit()

        print("Parking occupancy table created successfully!")

    except Exception as error:
        db.rollback()
        print("Error creating table:", error)

    finally:
        cursor.close()
        db.close()


if __name__ == "__main__":
    create_occupancy_table()


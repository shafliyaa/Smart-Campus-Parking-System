from database import connect_db

db = connect_db()
cursor = db.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS live_text_ocr (
        id INT AUTO_INCREMENT PRIMARY KEY,
        detected_text VARCHAR(255) NOT NULL,
        confidence DECIMAL(5,2) NOT NULL,
        source VARCHAR(50) NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
""")

db.commit()

print("live_text_ocr table created successfully!")

cursor.close()
db.close()
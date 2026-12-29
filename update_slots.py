from database import connect_db

db = connect_db()
cursor = db.cursor()

# 1. Masukkan semula 4 petak Mosque Area dengan zone_role = 'Student'
cursor.execute("""
    INSERT INTO campus_parking_slots (slot_id, location_name, zone_role, status)
    VALUES
        ('MSJ-01', 'Mosque Area', 'Student', 'Available'),
        ('MSJ-02', 'Mosque Area', 'Student', 'Occupied'),
        ('MSJ-03', 'Mosque Area', 'Student', 'Available'),
        ('MSJ-04', 'Mosque Area', 'Student', 'Occupied')
    ON DUPLICATE KEY UPDATE
        location_name = 'Mosque Area',
        zone_role = 'Student'
""")

# 2. Pastikan mana-mana rekod 'Visitor' lain (jika ada) ditukar kepada 'Student'
cursor.execute("""
    UPDATE campus_parking_slots
    SET zone_role = 'Student'
    WHERE zone_role = 'Visitor'
""")

# 3. Pastikan ID Staff selari dengan Dashboard (T01..T04 di School CS)
rename_staff = [
    ('T01', 'CS-01'),
    ('T02', 'CS-02'),
    ('T03', 'CS-03'),
    ('T04', 'CS-04'),
]
for new_id, old_id in rename_staff:
    cursor.execute("""
        UPDATE campus_parking_slots
        SET slot_id = %s
        WHERE slot_id = %s
    """, (new_id, old_id))

db.commit()

# 4. Paparkan senarai terkini untuk semakan
cursor.execute("""
    SELECT slot_id, location_name, zone_role, status
    FROM campus_parking_slots
    ORDER BY zone_role, location_name, slot_id
""")
print("=== DATA TERKINI DI TiDB CLOUD ===")
for row in cursor.fetchall():
    print(row)

cursor.close()
db.close()
print("\nSelesai kemas kini TiDB Cloud!")
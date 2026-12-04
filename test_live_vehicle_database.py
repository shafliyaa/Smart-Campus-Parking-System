from computer_vision.live_vehicle_database import (
    save_live_vehicle_counts
)

test_counts = {
    "car": 3,
    "motorcycle": 2,
    "bus": 0,
    "truck": 1
}

record_id = save_live_vehicle_counts(test_counts)

print("Database insertion successful!")
print("Record ID:", record_id)
print("Total detected:", sum(test_counts.values()))
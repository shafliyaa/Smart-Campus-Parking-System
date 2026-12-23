from enforcement.cv_integration import record_demo_violation
from enforcement.violations import view_violations

# Sample demo data
demo_data = [
    {
        "demo_vehicle_id": "DEMO888",
        "slot_id": "HRP-01"
    },
    {
        "demo_vehicle_id": "DEMO999",
        "slot_id": "CS-04"
    },
    {
        "demo_vehicle_id": "DEMO777",
        "slot_id": "MSJ-01"
    }
]

# Record demo violations
for data in demo_data:
    try:
        record_demo_violation(
            data["demo_vehicle_id"],
            data["slot_id"]
        )
    except Exception as e:
        print(f"Failed to record {data['demo_vehicle_id']}: {e}")

# Display all violations
print("\n========== ALL PARKING VIOLATIONS ==========")
view_violations()
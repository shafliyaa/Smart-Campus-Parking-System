
from pathlib import Path

from computer_vision.occupancy_integration import (
    generate_occupancy_report,
    save_occupancy_report
)


def main():
    # Mock parking slot information
    parking_slots = [
        {"slot_id": "A01", "status": "occupied"},
        {"slot_id": "A02", "status": "occupied"},
        {"slot_id": "A03", "status": "available"},
        {"slot_id": "A04", "status": "available"},
        {"slot_id": "A05", "status": "occupied"},
        {"slot_id": "A06", "status": "available"}
    ]

    # Mock anonymous vehicle detection results
    vision_result = {
        "vehicle_counts": {
            "car": 2,
            "motorcycle": 1,
            "bus": 0,
            "truck": 0
        }
    }

    # Generate combined report
    report = generate_occupancy_report(
        parking_slots,
        vision_result
    )

    print("\n===== COMBINED OCCUPANCY REPORT =====")
    print("Total Slots:", report["total_slots"])
    print("Occupied Slots:", report["occupied_slots"])
    print("Available Slots:", report["available_slots"])
    print("Occupancy Rate:", report["occupancy_percentage"], "%")
    print("Vehicle Counts:", report["vehicle_counts"])
    print("Total Detected Vehicles:",
          report["total_detected_vehicles"])

    # Save report
    output_path = (
        Path(__file__).resolve().parent
        / "computer_vision"
        / "output"
        / "combined_occupancy_report.json"
    )

    saved_path = save_occupancy_report(
        parking_slots,
        vision_result,
        output_path
    )

    print("\nReport saved to:", saved_path)


if __name__ == "__main__":
    main()

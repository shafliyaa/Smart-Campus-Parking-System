
import json
from pathlib import Path

from computer_vision.parking_occupancy import calculate_occupancy
from computer_vision.report_writer import save_report


def main():

    project_path = Path(__file__).resolve().parent

    data_path = (
        project_path
        / "computer_vision"
        / "data"
        / "mock_parking_slots.json"
    )

    output_path = (
        project_path
        / "computer_vision"
        / "output"
        / "occupancy_report.json"
    )

    # Load parking data
    with open(data_path, "r", encoding="utf-8") as file:
        parking_slots = json.load(file)

    # Calculate occupancy
    result = calculate_occupancy(parking_slots)

    # Save report
    saved_path = save_report(result, output_path)

    # Display result
    print("\n===== PARKING OCCUPANCY REPORT =====")
    print(f"Total Slots     : {result['total_slots']}")
    print(f"Occupied Slots  : {result['occupied_slots']}")
    print(f"Available Slots : {result['available_slots']}")
    print(f"Occupancy Rate  : {result['occupancy_percentage']}%")
    print(f"Generated At    : {result['generated_at']}")

    print(f"\nReport saved to: {saved_path}")


if __name__ == "__main__":
    main()

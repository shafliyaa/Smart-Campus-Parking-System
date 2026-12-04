
from computer_vision.parking_occupancy import calculate_occupancy
from computer_vision.report_writer import save_report
from computer_vision.occupancy_database import (
    save_occupancy_to_database
)

def generate_occupancy_report(parking_slots, vision_result):
    """
    Combines parking slot occupancy with anonymous
    vehicle detection counts.
    """

    # Calculate occupancy using parking slot data
    report = calculate_occupancy(parking_slots)

    # Validate and add supplementary vision information
    if not isinstance(vision_result, dict):
        raise TypeError("Vision result must be a dictionary.")

    vehicle_counts = vision_result.get("vehicle_counts")

    if not isinstance(vehicle_counts, dict):
        raise ValueError("Missing vehicle count information.")

    expected_categories = ["car", "motorcycle", "bus", "truck"]

    for category in expected_categories:
        count = vehicle_counts.get(category)

        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            raise ValueError(f"Invalid count for {category}.")

    report["vehicle_counts"] = vehicle_counts.copy()
    report["total_detected_vehicles"] = sum(
        vehicle_counts.values()
    )

    return report



def save_occupancy_report(parking_slots, vision_result, output_path):
    """
    Generate, save locally, and store the combined
    occupancy report in MySQL.
    """

    report = generate_occupancy_report(
        parking_slots,
        vision_result
    )

    # Step 1: Save report as JSON
    saved_path = save_report(report, output_path)

    # Step 2: Save the same report to MySQL
    report_id = save_occupancy_to_database(report)

    print("JSON report saved to:", saved_path)
    print("MySQL report ID:", report_id)

    return saved_path


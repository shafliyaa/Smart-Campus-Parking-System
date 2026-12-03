
from computer_vision.parking_occupancy import calculate_occupancy
from computer_vision.report_writer import save_report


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
    Generate and save the combined occupancy report.
    """

    report = generate_occupancy_report(
        parking_slots,
        vision_result
    )

    return save_report(report, output_path)

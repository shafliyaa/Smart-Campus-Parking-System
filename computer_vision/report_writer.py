import json
from pathlib import Path
from datetime import datetime


def save_report(report, output_path):
    """
    Saves an occupancy summary report to a JSON file.
    """

    if not isinstance(report, dict):
        raise TypeError("Report must be a dictionary.")

    required_fields = [
        "total_slots",
        "occupied_slots",
        "available_slots",
        "occupancy_percentage"
    ]

    for field in required_fields:
        if field not in report:
            raise ValueError(f"Missing report field: {field}")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    report["generated_at"] = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    return output_path
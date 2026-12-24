
import cv2

PARKING_REGIONS = {
    "BAY-01": (35, 20, 290, 600),
    "BAY-02": (300, 20, 540, 600),
    "BAY-03": (550, 20, 790, 600),
    "BAY-04": (800, 20, 1040, 600),
    "BAY-05": (1050, 20, 1290, 600),
    "BAY-06": (1300, 20, 1530, 600)
}


LIVE_PARKING_REGIONS = {
    "BAY-01": (34, 18, 292, 603),
    "BAY-02": (299, 18, 542, 603),
    "BAY-03": (549, 18, 792, 603),
    "BAY-04": (799, 18, 1041, 603),
    "BAY-05": (1049, 18, 1291, 603),
    "BAY-06": (1298, 18, 1532, 603)
}


def draw_parking_regions(image_path):

    image = cv2.imread(image_path)

    if image is None:
        raise ValueError("Unable to load parking image.")

    for bay_id, coordinates in PARKING_REGIONS.items():

        x1, y1, x2, y2 = coordinates

        cv2.rectangle(
            image,
            (x1, y1),
            (x2, y2),
            (255, 0, 0),
            3
        )

        cv2.putText(
            image,
            bay_id,
            (x1 + 10, y1 + 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 0, 0),
            2
        )

    output_path = (
        "computer_vision/test_images/parking_regions_result.jpg"
    )

    cv2.imwrite(output_path, image)

    print("Parking regions saved:", output_path)


def draw_live_parking_regions(image_path):

    image = cv2.imread(image_path)

    if image is None:
        raise ValueError("Unable to load webcam image.")

    for bay_id, coordinates in LIVE_PARKING_REGIONS.items():

        x1, y1, x2, y2 = coordinates

        cv2.rectangle(
            image,
            (x1, y1),
            (x2, y2),
            (255, 0, 0),
            2
        )

        cv2.putText(
            image,
            bay_id,
            (x1 + 5, y1 + 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 0, 0),
            2
        )

    output_path = (
        "computer_vision/test_images/live_parking_regions.jpg"
    )

    cv2.imwrite(output_path, image)

    print("Live parking regions saved:", output_path)


if __name__ == "__main__":

    draw_live_parking_regions(
        "computer_vision/test_images/live_parking_frame.jpg"
    )



def classify_parking_occupancy(
    detections,
    regions=PARKING_REGIONS
):

    occupancy = {
        bay_id: "Available"
        for bay_id in regions
    }

    for detection in detections:

        bbox = detection["bbox"]

        # Calculate the centre of the detected vehicle
        center_x = (
            bbox["x1"] + bbox["x2"]
        ) // 2

        center_y = (
            bbox["y1"] + bbox["y2"]
        ) // 2

        # Match vehicle centre to parking region
        for bay_id, coordinates in regions.items():

            x1, y1, x2, y2 = coordinates

            if (
                x1 <= center_x <= x2
                and y1 <= center_y <= y2
            ):

                occupancy[bay_id] = "Occupied"
                break

    return occupancy


class OccupancyConfirmationTracker:
    """
    Confirm parking occupancy only after consecutive
    consistent observations.

    An inconsistent observation resets the confirmation
    counter. The last confirmed status is retained.
    """

    def __init__(
        self,
        regions,
        initial_status=None,
        required_frames=5
    ):

        self.regions = regions
        self.required_frames = required_frames

        # Last confirmed status for each parking bay
        self.confirmed_status = {
            bay_id: "Unknown"
            for bay_id in regions
        }

        if initial_status:
            for bay_id, status in initial_status.items():

                if (
                    bay_id in self.confirmed_status
                    and status in ("Available", "Occupied")
                ):
                    self.confirmed_status[bay_id] = status

        # Candidate status and consecutive observation count
        self.pending_status = {
            bay_id: None
            for bay_id in regions
        }

        self.frame_count = {
            bay_id: 0
            for bay_id in regions
        }

    def update(self, detections):

        # Get raw occupancy from the current observation
        raw_occupancy = classify_parking_occupancy(
            detections,
            self.regions
        )

        for bay_id, detected_status in raw_occupancy.items():

            # Same observation as previous frame
            if self.pending_status[bay_id] == detected_status:

                self.frame_count[bay_id] += 1

            else:

                # New candidate status
                self.pending_status[bay_id] = detected_status
                self.frame_count[bay_id] = 1

            # Confirm only after the required consecutive frames
            if self.frame_count[bay_id] >= self.required_frames:

                self.confirmed_status[bay_id] = detected_status

        return {
            "raw_occupancy": raw_occupancy,
            "confirmed_occupancy": self.confirmed_status.copy(),
            "confirmation_counts": self.frame_count.copy()
        }

class DepartureConfirmationTracker:
    """
    Confirm departure after consecutive successful YOLO observations
    show that the vehicle is absent from the monitored parking region.

    A departure cannot be confirmed until a vehicle has first
    been observed in the region.
    """

    def __init__(self, region, required_observations=5):
        if required_observations < 1:
            raise ValueError("required_observations must be at least 1.")

        self.region = region
        self.required_observations = required_observations

        self.vehicle_previously_seen = False
        self.absence_count = 0
        self.departure_confirmed = False

    def update(self, detections, observation_valid=True):

        # Invalid camera/inference observations do not count.
        if not observation_valid:
            return self.get_status()

        x1, y1, x2, y2 = self.region

        vehicle_present = False

        for detection in detections:

            bbox = detection["bbox"]

            center_x = (bbox["x1"] + bbox["x2"]) // 2
            center_y = (bbox["y1"] + bbox["y2"]) // 2

            if (
                x1 <= center_x <= x2
                and y1 <= center_y <= y2
            ):
                vehicle_present = True
                break

        if vehicle_present:

            self.vehicle_previously_seen = True
            self.absence_count = 0
            self.departure_confirmed = False

        elif self.vehicle_previously_seen:

            if not self.departure_confirmed:

                self.absence_count += 1

                if self.absence_count >= self.required_observations:

                    self.absence_count = self.required_observations
                    self.departure_confirmed = True

        return self.get_status()

    def get_status(self):

        if self.departure_confirmed:
            status = "DEPARTURE_CONFIRMED"

        elif self.vehicle_previously_seen and self.absence_count > 0:
            status = "ABSENCE_PENDING"

        elif self.vehicle_previously_seen:
            status = "VEHICLE_PRESENT"

        else:
            status = "WAITING_FOR_VEHICLE"

        return {
            "status": status,
            "vehicle_previously_seen": self.vehicle_previously_seen,
            "absence_count": self.absence_count,
            "required_observations": self.required_observations,
            "departure_confirmed": self.departure_confirmed
        }

if __name__ == "__main__":

    draw_parking_regions(
        "computer_vision/test_images/parking_top_view.webp"
    )



from app import app


def test_occupancy_history():

    with app.test_client() as client:

        response = client.get("/occupancy")

        print("Status Code:", response.status_code)

        print(
            "History heading:",
            b"Occupancy History" in response.data
        )

        print(
            "Report ID 1 found:",
            b">30001</td>" in response.data
        )

        print(
            "History table found:",
            b"<table" in response.data
        )


if __name__ == "__main__":
    test_occupancy_history()

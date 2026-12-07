
from unittest.mock import patch
import app as app_module


def test_ocr_get_database_error():

    with patch.object(
        app_module,
        "connect_db",
        side_effect=Exception("Simulated database connection failure")
    ):

        with app_module.app.test_client() as client:

            response = client.get("/api/synthetic-ocr")

            print("\n===== OCR GET DATABASE ERROR TEST =====")
            print("Status Code:", response.status_code)
            print("Response:", response.get_json())

            assert response.status_code == 500

            response_data = response.get_json()

            assert response_data["status"] == "ERROR"

            assert (
                response_data["message"]
                == "Unable to retrieve OCR demonstration records."
            )

    print("\nOCR GET database error handling test passed!")


if __name__ == "__main__":
    test_ocr_get_database_error()

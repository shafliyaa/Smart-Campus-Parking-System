
from unittest.mock import patch
import app as app_module


def test_ocr_database_error():

    with patch.object(
        app_module,
        "connect_db",
        side_effect=Exception("Simulated database connection failure")
    ):

        with app_module.app.test_client() as client:

            response = client.post(
                "/api/synthetic-ocr",
                json={
                    "demonstration_text": "DEMO123",
                    "confidence": 0.91,
                    "status": "SUCCESS",
                    "source": "SYNTHETIC"
                }
            )

            print("\n===== OCR DATABASE ERROR TEST =====")
            print("Status Code:", response.status_code)
            print("Response:", response.get_json())

            assert response.status_code == 500

            response_data = response.get_json()

            assert response_data["status"] == "ERROR"
            assert (
                response_data["message"]
                == "Unable to save OCR demonstration result."
            )

    print("\nOCR database error handling test passed!")


if __name__ == "__main__":
    test_ocr_database_error()

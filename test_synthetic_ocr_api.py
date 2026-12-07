
from app import app


def test_invalid_synthetic_ocr_api():

    invalid_cases = [
        {
            "name": "Missing required field",
            "data": {
                "demonstration_text": "DEMO123",
                "confidence": 0.91,
                "status": "SUCCESS"
            },
            "expected_status": 400
        },
        {
            "name": "Invalid source",
            "data": {
                "demonstration_text": "DEMO123",
                "confidence": 0.91,
                "status": "SUCCESS",
                "source": "LIVE_CAMERA"
            },
            "expected_status": 400
        },
        {
            "name": "Invalid status",
            "data": {
                "demonstration_text": "DEMO123",
                "confidence": 0.91,
                "status": "FAILED",
                "source": "SYNTHETIC"
            },
            "expected_status": 400
        },
        {
            "name": "Confidence above 1",
            "data": {
                "demonstration_text": "DEMO123",
                "confidence": 1.5,
                "status": "SUCCESS",
                "source": "SYNTHETIC"
            },
            "expected_status": 400
        },
        {
            "name": "Negative confidence",
            "data": {
                "demonstration_text": "DEMO123",
                "confidence": -0.5,
                "status": "SUCCESS",
                "source": "SYNTHETIC"
            },
            "expected_status": 400
        }
    ]

    with app.test_client() as client:

        print("\n===== INVALID SYNTHETIC OCR API TEST =====")

        for case in invalid_cases:

            response = client.post(
                "/api/synthetic-ocr",
                json=case["data"]
            )

            print(
                case["name"],
                "-> Status Code:",
                response.status_code
            )

            assert response.status_code == case["expected_status"]

    print("\nAll invalid API validation tests passed!")


if __name__ == "__main__":
    test_invalid_synthetic_ocr_api()

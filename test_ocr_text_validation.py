
from app import app


def test_ocr_text_validation():

    invalid_cases = [
        {
            "name": "Empty text",
            "text": "",
        },
        {
            "name": "Whitespace-only text",
            "text": "   ",
        },
        {
            "name": "Non-string text",
            "text": 12345,
        },
        {
            "name": "Text exceeding 100 characters",
            "text": "A" * 101,
        }
    ]

    with app.test_client() as client:

        print("\n===== OCR TEXT VALIDATION TEST =====")

        for case in invalid_cases:

            response = client.post(
                "/api/synthetic-ocr",
                json={
                    "demonstration_text": case["text"],
                    "confidence": 0.91,
                    "status": "SUCCESS",
                    "source": "SYNTHETIC"
                }
            )

            print(
                case["name"],
                "-> Status Code:",
                response.status_code
            )

            assert response.status_code == 400

        # Test valid text
        valid_response = client.post(
            "/api/synthetic-ocr",
            json={
                "demonstration_text": "DEMO123",
                "confidence": 0.91,
                "status": "SUCCESS",
                "source": "SYNTHETIC"
            }
        )

        print(
            "Valid text -> Status Code:",
            valid_response.status_code
        )

        assert valid_response.status_code == 200

    print("\nAll OCR text validation tests passed!")


if __name__ == "__main__":
    test_ocr_text_validation()

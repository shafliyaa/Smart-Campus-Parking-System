
from app import app


def test_ocr_boundary_values():

    test_cases = [
        {
            "name": "Minimum confidence (0.0)",
            "text": "DEMO123",
            "confidence": 0.0,
            "expected": 200
        },
        {
            "name": "Maximum confidence (1.0)",
            "text": "DEMO123",
            "confidence": 1.0,
            "expected": 200
        },
        {
            "name": "Confidence below minimum",
            "text": "DEMO123",
            "confidence": -0.01,
            "expected": 400
        },
        {
            "name": "Confidence above maximum",
            "text": "DEMO123",
            "confidence": 1.01,
            "expected": 400
        },
        {
            "name": "Text exactly 100 characters",
            "text": "A" * 100,
            "confidence": 0.91,
            "expected": 200
        },
        {
            "name": "Text exactly 101 characters",
            "text": "A" * 101,
            "confidence": 0.91,
            "expected": 400
        }
    ]

    with app.test_client() as client:

        print("\n===== OCR BOUNDARY VALUE TEST =====")

        for case in test_cases:

            response = client.post(
                "/api/synthetic-ocr",
                json={
                    "demonstration_text": case["text"],
                    "confidence": case["confidence"],
                    "status": "SUCCESS",
                    "source": "SYNTHETIC"
                }
            )

            print(
                case["name"],
                "-> Status Code:",
                response.status_code
            )

            assert response.status_code == case["expected"], (
                f"Failed: {case['name']}"
            )

    print("\nAll OCR boundary value tests passed!")


if __name__ == "__main__":
    test_ocr_boundary_values()

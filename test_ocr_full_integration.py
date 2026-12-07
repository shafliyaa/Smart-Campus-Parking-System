
from app import app
from computer_vision.synthetic_ocr import run_synthetic_ocr


def test_ocr_full_integration():

    # 1. Generate synthetic OCR result
    image, ocr_result = run_synthetic_ocr()

    assert image is not None

    print("\n===== STEP 1: SYNTHETIC OCR =====")
    print("OCR Result:", ocr_result)

    # 2. Submit result through POST API
    with app.test_client() as client:

        post_response = client.post(
            "/api/synthetic-ocr",
            json=ocr_result
        )

        assert post_response.status_code == 200

        post_data = post_response.get_json()

        assert post_data["status"] == "SUCCESS"

        demo_id = post_data["demo_id"]

        print("\n===== STEP 2: POST API =====")
        print("Status Code:", post_response.status_code)
        print("Demo ID:", demo_id)

        # 3. Retrieve records through GET API
        get_response = client.get("/api/synthetic-ocr")

        assert get_response.status_code == 200

        get_data = get_response.get_json()

        assert get_data["status"] == "SUCCESS"

        print("\n===== STEP 3: GET API =====")
        print("Status Code:", get_response.status_code)
        print("Total Records:", get_data["total_records"])

        # 4. Verify the exact record created by POST
        saved_record = next(
            (
                record for record in get_data["records"]
                if record["demo_id"] == demo_id
            ),
            None
        )

        assert saved_record is not None
        assert (
            saved_record["demonstration_text"]
            == ocr_result["demonstration_text"]
        )
        assert saved_record["source"] == "SYNTHETIC"
        assert saved_record["status"] == "SUCCESS"
        assert abs(
            saved_record["confidence"] - ocr_result["confidence"]
        ) < 0.01

        print("\n===== STEP 4: RECORD VERIFICATION =====")
        print("Demo ID:", saved_record["demo_id"])
        print("Text:", saved_record["demonstration_text"])
        print("Confidence:", saved_record["confidence"])
        print("Status:", saved_record["status"])
        print("Source:", saved_record["source"])

    print("\n====================================")
    print("FULL OCR INTEGRATION TEST PASSED!")
    print("Synthetic OCR -> Flask -> MySQL -> Flask GET")
    print("====================================")


if __name__ == "__main__":
    test_ocr_full_integration()

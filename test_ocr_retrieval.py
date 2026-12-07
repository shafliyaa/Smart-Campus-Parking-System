
from app import app


def test_ocr_retrieval():

    with app.test_client() as client:

        response = client.get("/api/synthetic-ocr")

        print("\n===== OCR RETRIEVAL API TEST =====")
        print("Status Code:", response.status_code)

        assert response.status_code == 200

        response_data = response.get_json()

        assert response_data["status"] == "SUCCESS"
        assert "total_records" in response_data
        assert "records" in response_data
        assert isinstance(response_data["records"], list)

        print("Total Records:", response_data["total_records"])

        if response_data["records"]:
            print("\nLatest OCR Record:")

            latest_record = response_data["records"][0]

            print("Demo ID:", latest_record["demo_id"])
            print("Text:", latest_record["demonstration_text"])
            print("Confidence:", latest_record["confidence"])
            print("Status:", latest_record["status"])
            print("Source:", latest_record["source"])
            print("Created At:", latest_record["created_at"])

        print("\nOCR retrieval API test passed!")


if __name__ == "__main__":
    test_ocr_retrieval()


from unittest.mock import patch
import app as app_module


class MockCursor:

    def execute(self, query):
        pass

    def fetchall(self):
        return []

    def close(self):
        pass


class MockDatabase:

    def cursor(self, dictionary=False):
        return MockCursor()

    def close(self):
        pass


def test_empty_ocr_retrieval():

    with patch.object(
        app_module,
        "connect_db",
        return_value=MockDatabase()
    ):

        with app_module.app.test_client() as client:

            response = client.get("/api/synthetic-ocr")

            print("\n===== EMPTY OCR RETRIEVAL TEST =====")
            print("Status Code:", response.status_code)
            print("Response:", response.get_json())

            assert response.status_code == 200

            response_data = response.get_json()

            assert response_data["status"] == "SUCCESS"
            assert response_data["total_records"] == 0
            assert response_data["records"] == []

            print("\nEmpty OCR retrieval test passed!")


if __name__ == "__main__":
    test_empty_ocr_retrieval()

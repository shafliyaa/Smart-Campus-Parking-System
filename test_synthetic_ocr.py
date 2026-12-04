
from computer_vision.synthetic_ocr import run_synthetic_ocr


def test_synthetic_ocr():

    image, result = run_synthetic_ocr()

    assert image is not None
    assert isinstance(result, dict)

    assert "demonstration_text" in result
    assert "confidence" in result
    assert "status" in result
    assert "source" in result

    assert result["demonstration_text"] == "DEMO123"
    assert 0 <= result["confidence"] <= 1
    assert result["status"] == "SUCCESS"
    assert result["source"] == "SYNTHETIC"

    print("All synthetic OCR tests passed!")
    print("OCR Result:", result)


if __name__ == "__main__":
    test_synthetic_ocr()

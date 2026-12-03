
import cv2


def preprocess_image(image):
    """
    Convert an image to grayscale, reduce noise,
    and improve contrast.
    """

    if image is None:
        raise ValueError("Input image cannot be empty.")

    # Convert image to grayscale
    if len(image.shape) == 2:
        gray = image
    elif image.shape[2] == 4:
        gray = cv2.cvtColor(image, cv2.COLOR_BGRA2GRAY)
    else:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Reduce image noise
    denoised = cv2.GaussianBlur(gray, (3, 3), 0)

    # Improve contrast using CLAHE
    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    enhanced = clahe.apply(denoised)

    return enhanced

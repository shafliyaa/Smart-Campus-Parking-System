
import cv2
import time


def capture_camera_frame(camera_index=0):

    camera = cv2.VideoCapture(
        camera_index,
        cv2.CAP_DSHOW
    )

    if not camera.isOpened():
        raise RuntimeError("Unable to access camera.")

    # Request MJPG video format
    camera.set(
        cv2.CAP_PROP_FOURCC,
        cv2.VideoWriter_fourcc(*"MJPG")
    )

    # Request 640 x 480 resolution
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    try:
        time.sleep(2)

        frame = None

        # Allow the camera to stabilise
        for _ in range(10):
            ret, frame = camera.read()

        if not ret or frame is None:
            raise RuntimeError("Unable to capture camera frame.")

        return frame

    finally:
        camera.release()


if __name__ == "__main__":

    frame = capture_camera_frame()

    print("Camera frame captured!")
    print("Frame dimensions:", frame.shape)

    cv2.imshow("SCPS Live Camera", frame)

    cv2.waitKey(0)
    cv2.destroyAllWindows()


import cv2
import time

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():
    print("ERROR: Unable to access camera.")
else:
    print("Camera connected successfully!")

    time.sleep(2)

    ret, frame = camera.read()

    if ret and frame is not None:
        print("Frame captured successfully!")
        print("Frame dimensions:", frame.shape)
    else:
        print("ERROR: Unable to capture frame.")

camera.release()

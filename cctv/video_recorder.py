
import cv2
import time
import subprocess
from pathlib import Path

FFMPEG_EXE = (
    r"C:\Users\fairu\SCPS PROJECT"
    r"\ffmpeg-2026-12-24-git-2e805fa820-essentials_build"
    r"\bin\ffmpeg.exe"
)

from datetime import datetime


# ==========================================
# SCPS CCTV CONFIGURATION
# ==========================================

CAMERA_ID = "SCPS_WEBCAM_01"

CAMERA_INDEX = 0

CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

RECORDING_FPS = 20.0

# Initial test duration: 30 seconds
TEST_DURATION_SECONDS = 30

OUTPUT_DIRECTORY = Path("recordings/pending_upload")


# ==========================================
# VIDEO RECORDER
# ==========================================


def record_video(
    camera_index=CAMERA_INDEX,
    camera_id=CAMERA_ID,
    duration_seconds=TEST_DURATION_SECONDS,
    output_directory=OUTPUT_DIRECTORY,
    show_preview=True
):
    """
    Record CCTV footage and automatically convert it to H.264.
    The final H.264 video is returned for database storage.
    """

    if duration_seconds <= 0:
        raise ValueError("Recording duration must be positive.")

    output_directory = Path(output_directory)
    output_directory.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    filename = f"{camera_id}_{timestamp}.mp4"
    output_path = output_directory / filename

    print("\n======================================")
    print("       SCPS CCTV VIDEO RECORDER")
    print("======================================")

    print(f"Camera ID: {camera_id}")
    print(f"Output: {output_path}")
    print(f"Maximum duration: {duration_seconds} seconds")

    camera = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)

    if not camera.isOpened():
        raise RuntimeError(
            f"Cannot open camera index {camera_index}."
        )

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
    camera.set(cv2.CAP_PROP_FPS, RECORDING_FPS)

    writer = None
    frame_count = 0
    start_time = None

    recording_start_time = None
    recording_end_time = None

    recording_status = "FAILED"

    try:
        print("\nCamera connected successfully.")
        print("Starting recording...")

        while True:
            ret, frame = camera.read()

            if not ret or frame is None:
                print("Warning: Unable to read camera frame.")
                break

            if writer is None:
                height, width = frame.shape[:2]

                fourcc = cv2.VideoWriter_fourcc(*"mp4v")

                writer = cv2.VideoWriter(
                    str(output_path),
                    fourcc,
                    RECORDING_FPS,
                    (width, height)
                )

                if not writer.isOpened():
                    raise RuntimeError(
                        "Failed to initialise MP4 video writer."
                    )

                start_time = time.monotonic()
                recording_start_time = datetime.now()

            writer.write(frame)
            frame_count += 1

            elapsed = time.monotonic() - start_time

            if show_preview:
                display_frame = frame.copy()

                cv2.putText(
                    display_frame,
                    "SCPS CCTV - RECORDING",
                    (15, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2
                )

                cv2.putText(
                    display_frame,
                    f"Duration: {elapsed:.1f}s",
                    (15, 60),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                cv2.imshow(
                    "SCPS CCTV Recorder",
                    display_frame
                )

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    print("\nRecording stopped by user.")
                    break

            if elapsed >= duration_seconds:
                print("\nMaximum recording duration reached.")
                break

        if frame_count > 0:
            recording_status = "COMPLETED"

        recording_end_time = datetime.now()

    finally:
        camera.release()

        if writer is not None:
            writer.release()

        if show_preview:
            cv2.destroyAllWindows()

    if recording_status != "COMPLETED":
        if output_path.exists():
            output_path.unlink()

        print("\nRecording failed or contained no frames.")
        return None

    actual_duration = time.monotonic() - start_time

    # ======================================
    # AUTOMATIC H.264 CONVERSION
    # ======================================

    print("\nConverting recording to H.264...")

    try:
        h264_video_path = Path(
            convert_to_h264(output_path)
        )

        # Verify the converted video exists.
        if not h264_video_path.exists():
            raise RuntimeError("H.264 video does not exist.")

        # Use the H.264 file as the final recording.
        final_file_size = h264_video_path.stat().st_size

    except Exception:
        print("H.264 conversion failed.")
        raise

    recording_info = {
        "camera_id": camera_id,
        "file_path": str(h264_video_path),
        "original_file_path": str(output_path),
        "start_time": recording_start_time,
        "end_time": recording_end_time,
        "duration_seconds": round(actual_duration, 2),
        "frame_count": frame_count,
        "file_size_bytes": final_file_size,
        "recording_status": "COMPLETED",
        "video_codec": "H.264"
    }

    print("\n======================================")
    print("       RECORDING COMPLETED")
    print("======================================")

    print(f"Camera ID: {camera_id}")
    print(f"Original: {output_path}")
    print(f"H.264 Video: {h264_video_path}")
    print(f"Frames: {frame_count}")
    print(f"Duration: {actual_duration:.2f} seconds")
    print(f"Final file size: {final_file_size:,} bytes")
    print("Codec: H.264")
    print("Status: COMPLETED")

    return recording_info

def convert_to_h264(input_path):
    input_path = Path(input_path)

    output_path = input_path.with_name(
        input_path.stem + "_H264.mp4"
    )

    command = [
        FFMPEG_EXE,
        "-y",
        "-i", str(input_path),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-an",
        str(output_path)
    ]

    try:
        subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True
        )

        if not output_path.exists() or output_path.stat().st_size == 0:
            raise RuntimeError("H.264 output file was not created.")

        print("H.264 conversion successful:", output_path)

        return str(output_path)

    except subprocess.CalledProcessError as error:
        print("H.264 conversion failed:")
        print(error.stderr)
        raise

# ==========================================
# RUN MODULE DIRECTLY
# ==========================================

if __name__ == "__main__":

    result = record_video()

    if result:
        print("\nRecording information:")
        print(result)

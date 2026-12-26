
import json
import subprocess

from datetime import datetime, timedelta
from pathlib import Path

from database import connect_db

from cctv.video_chunker import (
    get_video_info,
    iter_video_chunks,
    CHUNK_SIZE_BYTES
)

# Import the recorder so the test can record and upload
# the newly generated H.264 video automatically.
from cctv.video_recorder import record_video


# ==========================================
# SCPS CCTV CONFIGURATION
# ==========================================

FFPROBE_EXE = (
    r"C:\Users\fairu\SCPS PROJECT"
    r"\ffmpeg-2026-12-24-git-2e805fa820-essentials_build"
    r"\bin\ffprobe.exe"
)


# ==========================================
# H.264 VIDEO VALIDATION
# ==========================================

def verify_h264_video(video_path):
    """
    Verify that the supplied MP4 contains an H.264
    video stream using yuv420p pixel format.
    """

    video_path = Path(video_path)

    if not video_path.exists():
        raise FileNotFoundError(
            f"Video file not found: {video_path}"
        )

    command = [
        FFPROBE_EXE,
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,pix_fmt",
        "-of", "json",
        str(video_path)
    ]

    try:
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True
        )

        video_info = json.loads(result.stdout)

        streams = video_info.get("streams", [])

        if not streams:
            raise ValueError("No video stream found.")

        codec = streams[0].get("codec_name")
        pixel_format = streams[0].get("pix_fmt")

        if codec != "h264":
            raise ValueError(
                f"Unsupported codec: {codec}. "
                "Only H.264 videos are accepted."
            )

        if pixel_format != "yuv420p":
            raise ValueError(
                f"Unsupported pixel format: {pixel_format}. "
                "Expected yuv420p."
            )

        print("\nH.264 VIDEO VERIFIED")
        print(f"Codec: {codec}")
        print(f"Pixel format: {pixel_format}")

        return True

    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            f"FFprobe verification failed: {error.stderr}"
        )


# ==========================================
# SCPS CCTV DATABASE STORAGE
# ==========================================

def save_recording(recording_info):
    """
    Store H.264 CCTV recording metadata and binary
    video chunks in TiDB Cloud.

    Returns:
        recording_id on success
        None on failure
    """

    db = None
    cursor = None
    recording_id = None

    uploaded_chunks = 0
    uploaded_bytes = 0

    try:

        # ==================================
        # 1. VALIDATE RECORDING INFORMATION
        # ==================================

        required_fields = [
            "camera_id",
            "file_path",
            "duration_seconds",
            "recording_status"
        ]

        for field in required_fields:
            if field not in recording_info:
                raise ValueError(
                    f"Missing recording field: {field}"
                )

        if recording_info["recording_status"] != "COMPLETED":
            raise ValueError(
                "Only completed recordings can be stored."
            )

        camera_id = recording_info["camera_id"]

        file_path = Path(recording_info["file_path"])

        duration_seconds = float(
            recording_info["duration_seconds"]
        )

        if duration_seconds <= 0:
            raise ValueError("Invalid recording duration.")

        if not file_path.exists():
            raise FileNotFoundError(
                f"Recording file not found: {file_path}"
            )

        # ==================================
        # 2. VERIFY H.264 FORMAT
        # ==================================

        print("\nVerifying video format...")

        verify_h264_video(file_path)

        # ==================================
        # 3. VERIFY VIDEO FILE AND CHUNKS
        # ==================================

        video_info = get_video_info(str(file_path))

        total_size_bytes = video_info["total_size_bytes"]

        expected_chunks = video_info["total_chunks"]

        if video_info["chunk_size_bytes"] != CHUNK_SIZE_BYTES:
            raise ValueError(
                "Unexpected chunk configuration."
            )

        end_time = recording_info.get("end_time")

        if not isinstance(end_time, datetime):
            end_time = datetime.now()

        start_time = recording_info.get("start_time")

        if not isinstance(start_time, datetime):
            start_time = (
                end_time - timedelta(seconds=duration_seconds)
            )

        recorded_interval = (
            end_time - start_time
        ).total_seconds()

        if abs(recorded_interval - duration_seconds) > 2:
            start_time = (
                end_time - timedelta(seconds=duration_seconds)
            )

        print("\n======================================")
        print("       SCPS CCTV DATABASE STORAGE")
        print("======================================")

        print(f"Camera ID: {camera_id}")
        print(f"Video file: {file_path}")
        print(f"Video codec: H.264")
        print(f"Video size: {total_size_bytes:,} bytes")
        print(f"Expected chunks: {expected_chunks}")

        # ==================================
        # 4. CONNECT TO TIDB
        # ==================================

        db = connect_db()

        if db is None:
            raise ConnectionError(
                "Unable to connect to TiDB Cloud."
            )

        cursor = db.cursor()

        # ==================================
        # 5. CREATE RECORDING METADATA
        # ==================================

        cursor.execute(
            """
            INSERT INTO cctv_recordings (
                camera_id,
                start_time,
                end_time,
                duration_seconds,
                total_chunks,
                total_size_bytes,
                recording_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                camera_id,
                start_time,
                end_time,
                duration_seconds,
                0,
                0,
                "UPLOADING"
            )
        )

        recording_id = cursor.lastrowid

        db.commit()

        print(
            f"\nRecording metadata created. "
            f"Recording ID: {recording_id}"
        )

        # ==================================
        # 6. INSERT VIDEO BINARY CHUNKS
        # ==================================

        for chunk in iter_video_chunks(str(file_path)):

            cursor.execute(
                """
                INSERT INTO cctv_video_chunks (
                    recording_id,
                    chunk_index,
                    chunk_data,
                    chunk_size
                )
                VALUES (%s, %s, %s, %s)
                """,
                (
                    recording_id,
                    chunk["chunk_index"],
                    chunk["chunk_data"],
                    chunk["chunk_size"]
                )
            )

            db.commit()

            uploaded_chunks += 1
            uploaded_bytes += chunk["chunk_size"]

            print(
                f"Stored chunk "
                f"{chunk['chunk_index'] + 1}/{expected_chunks} "
                f"| {chunk['chunk_size']:,} bytes"
            )

        # ==================================
        # 7. VERIFY STORED VIDEO CHUNKS
        # ==================================

        cursor.execute(
            """
            SELECT
                COUNT(*) AS total_chunks,
                COALESCE(SUM(chunk_size), 0) AS total_bytes
            FROM cctv_video_chunks
            WHERE recording_id = %s
            """,
            (recording_id,)
        )

        result = cursor.fetchone()

        stored_chunks = int(result[0])
        stored_bytes = int(result[1])

        if stored_chunks != expected_chunks:
            raise RuntimeError(
                "Stored chunk count does not match."
            )

        if stored_bytes != total_size_bytes:
            raise RuntimeError(
                "Stored video size does not match original."
            )

        # ==================================
        # 8. MARK RECORDING AS COMPLETED
        # ==================================

        cursor.execute(
            """
            UPDATE cctv_recordings
            SET
                total_chunks = %s,
                total_size_bytes = %s,
                recording_status = 'COMPLETED'
            WHERE recording_id = %s
            """,
            (
                stored_chunks,
                stored_bytes,
                recording_id
            )
        )

        db.commit()

        print("\n======================================")
        print("       VIDEO STORAGE SUCCESSFUL")
        print("======================================")

        print(f"Recording ID: {recording_id}")
        print(f"Chunks stored: {stored_chunks}")
        print(f"Total bytes: {stored_bytes:,}")
        print("Video codec: H.264")
        print("Recording status: COMPLETED")

        return recording_id

    except Exception as error:

        if db is not None:
            try:
                db.rollback()
            except Exception:
                pass

        print("\n======================================")
        print("       VIDEO STORAGE FAILED")
        print("======================================")

        print(f"Error: {error}")

        if db is not None and recording_id is not None:

            try:

                if cursor is not None:
                    cursor.execute(
                        """
                        UPDATE cctv_recordings
                        SET
                            total_chunks = %s,
                            total_size_bytes = %s,
                            recording_status = 'FAILED'
                        WHERE recording_id = %s
                        """,
                        (
                            uploaded_chunks,
                            uploaded_bytes,
                            recording_id
                        )
                    )

                    db.commit()

                    print("Recording marked as FAILED.")

            except Exception as status_error:

                print(
                    "Could not update failure status:",
                    status_error
                )

        return None

    finally:

        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()


# ==========================================
# AUTOMATIC RECORDING AND DATABASE STORAGE
# ==========================================

if __name__ == "__main__":

    print("\nStarting SCPS CCTV recording workflow...")

    # 1. Record webcam and automatically convert to H.264.
    recording_info = record_video()

    if recording_info is None:

        print("\nRecording failed. Database upload skipped.")

    else:

        # 2. Upload the H.264 file returned by video_recorder.
        print("\nUploading H.264 recording to TiDB...")

        recording_id = save_recording(recording_info)

        if recording_id is not None:

            print("\n======================================")
            print("       SCPS CCTV WORKFLOW PASSED")
            print("======================================")

            print(f"Stored recording ID: {recording_id}")
            print(
                f"Stored video: {recording_info['file_path']}"
            )

        else:

            print("\nDATABASE STORAGE TEST FAILED")

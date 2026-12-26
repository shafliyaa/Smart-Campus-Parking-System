
from pathlib import Path
from database import connect_db
import subprocess

FFPROBE_EXE = (
    r"C:\Users\fairu\SCPS PROJECT"
    r"\ffmpeg-2026-12-24-git-2e805fa820-essentials_build"
    r"\bin\ffprobe.exe"
)

# ==========================================
# SCPS CCTV VIDEO PLAYBACK
# ==========================================

OUTPUT_DIRECTORY = Path("recordings/reconstructed")


def retrieve_recording(recording_id):

    db = None
    cursor = None

    try:

        db = connect_db()
        cursor = db.cursor(dictionary=True)

        # Retrieve recording metadata
        cursor.execute("""
            SELECT
                recording_id,
                camera_id,
                start_time,
                end_time,
                duration_seconds,
                total_chunks,
                total_size_bytes,
                recording_status
            FROM cctv_recordings
            WHERE recording_id = %s
        """, (recording_id,))

        recording = cursor.fetchone()

        if not recording:
            raise ValueError(
                f"Recording ID {recording_id} not found."
            )

        if recording["recording_status"] != "COMPLETED":
            raise ValueError(
                "Recording is not marked as COMPLETED."
            )

        # Retrieve video chunks in correct order
        cursor.execute("""
            SELECT
                chunk_index,
                chunk_data,
                chunk_size
            FROM cctv_video_chunks
            WHERE recording_id = %s
            ORDER BY chunk_index ASC
        """, (recording_id,))

        chunks = cursor.fetchall()

        if len(chunks) != recording["total_chunks"]:
            raise ValueError(
                "Stored chunk count does not match metadata."
            )

        # Verify sequential chunk indexes
        for expected_index, chunk in enumerate(chunks):

            if chunk["chunk_index"] != expected_index:
                raise ValueError(
                    f"Missing or incorrect chunk index: "
                    f"{expected_index}"
                )

            if len(chunk["chunk_data"]) != chunk["chunk_size"]:
                raise ValueError(
                    f"Chunk {expected_index} size mismatch."
                )

        return recording, chunks

    finally:

        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()

def verify_h264_video(video_path):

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

        import json
        video_info = json.loads(result.stdout)

        streams = video_info.get("streams", [])

        if not streams:
            raise ValueError("No video stream found.")

        codec = streams[0].get("codec_name")
        pixel_format = streams[0].get("pix_fmt")

        if codec != "h264":
            raise ValueError(
                f"Invalid video codec: {codec}. "
                "Only H.264 recordings are accepted."
            )

        if pixel_format != "yuv420p":
            raise ValueError(
                f"Unsupported pixel format: {pixel_format}."
            )

        print("\nH.264 verification successful.")
        print(f"Codec: {codec}")
        print(f"Pixel format: {pixel_format}")

        return True

    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            f"FFprobe verification failed: {error.stderr}"
        )

def reconstruct_video(recording_id):

    print("\n======================================")
    print("       SCPS CCTV VIDEO PLAYBACK")
    print("======================================")

    print(f"Retrieving recording ID: {recording_id}")

    recording, chunks = retrieve_recording(recording_id)

    OUTPUT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    camera_id = recording["camera_id"]

    output_path = OUTPUT_DIRECTORY / (
        f"{camera_id}_RECORDING_{recording_id}.mp4"
    )

    total_bytes = 0

    with open(output_path, "wb") as video_file:

        for chunk in chunks:

            video_data = chunk["chunk_data"]

            video_file.write(video_data)

            total_bytes += len(video_data)

            print(
                f"Retrieved chunk "
                f"{chunk['chunk_index'] + 1}/{len(chunks)} "
                f"| {len(video_data):,} bytes"
            )

    expected_size = recording["total_size_bytes"]

    if total_bytes != expected_size:

        output_path.unlink(missing_ok=True)

        raise ValueError(
            f"Video size mismatch. "
            f"Expected {expected_size}, got {total_bytes}."
        )

    # Verify reconstructed video codec
    try:
        verify_h264_video(output_path)

    except Exception:
        output_path.unlink(missing_ok=True)
        raise

    print("\n======================================")
    print("       RECONSTRUCTION SUCCESSFUL")
    print("======================================")

    print(f"Recording ID: {recording_id}")
    print(f"Camera ID: {camera_id}")
    print(f"Chunks retrieved: {len(chunks)}")
    print(f"Total bytes: {total_bytes:,}")
    print(f"Output: {output_path}")

    return str(output_path)


# ==========================================
# RUN PLAYBACK TEST
# ==========================================

if __name__ == "__main__":

    reconstructed_file = reconstruct_video(30001)

    print("\nDATABASE VIDEO RETRIEVAL TEST PASSED")
    print(f"Reconstructed file: {reconstructed_file}")

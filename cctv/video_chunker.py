
from pathlib import Path


# ==========================================
# SCPS CCTV VIDEO CHUNKER
# ==========================================

CHUNK_SIZE_BYTES = 1 * 1024 * 1024  # 1 MiB


def get_video_info(file_path):

    video_path = Path(file_path)

    if not video_path.exists():
        raise FileNotFoundError(
            f"Video file not found: {video_path}"
        )

    if not video_path.is_file():
        raise ValueError("The provided path is not a file.")

    file_size = video_path.stat().st_size

    if file_size == 0:
        raise ValueError("Video file is empty.")

    total_chunks = (
        file_size + CHUNK_SIZE_BYTES - 1
    ) // CHUNK_SIZE_BYTES

    return {
        "file_path": str(video_path),
        "file_name": video_path.name,
        "total_size_bytes": file_size,
        "chunk_size_bytes": CHUNK_SIZE_BYTES,
        "total_chunks": total_chunks
    }


def iter_video_chunks(
    file_path,
    chunk_size=CHUNK_SIZE_BYTES
):
    """
    Read video data incrementally.

    Each yielded chunk contains:
    - chunk_index
    - chunk_data
    - chunk_size
    """

    video_path = Path(file_path)

    if not video_path.exists():
        raise FileNotFoundError(
            f"Video file not found: {video_path}"
        )

    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive.")

    chunk_index = 0

    with open(video_path, "rb") as video_file:

        while True:

            chunk_data = video_file.read(chunk_size)

            if not chunk_data:
                break

            yield {
                "chunk_index": chunk_index,
                "chunk_data": chunk_data,
                "chunk_size": len(chunk_data)
            }

            chunk_index += 1


# ==========================================
# TEST VIDEO CHUNKING
# ==========================================

if __name__ == "__main__":

    test_video = (
        "recordings/pending_upload/"
        "SCPS_WEBCAM_01_20261226_130906.mp4"
    )

    print("\n======================================")
    print("       SCPS CCTV VIDEO CHUNKER")
    print("======================================")

    info = get_video_info(test_video)

    print(f"File: {info['file_name']}")
    print(f"Original size: {info['total_size_bytes']:,} bytes")
    print(f"Chunk size: {info['chunk_size_bytes']:,} bytes")
    print(f"Expected chunks: {info['total_chunks']}")

    total_bytes = 0
    total_chunks = 0

    for chunk in iter_video_chunks(test_video):

        total_chunks += 1
        total_bytes += chunk["chunk_size"]

        print(
            f"Chunk {chunk['chunk_index']}: "
            f"{chunk['chunk_size']:,} bytes"
        )

    print("\n======================================")
    print("       CHUNKING TEST COMPLETED")
    print("======================================")

    print(f"Total chunks: {total_chunks}")
    print(f"Total bytes: {total_bytes:,}")

    print(
        "Size verification:",
        "PASSED" if total_bytes == info["total_size_bytes"]
        else "FAILED"
    )

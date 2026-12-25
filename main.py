"""Write the approved Wisp Open golf card image to /output/entry.png.

The card itself was made with Muse Image; this program only validates
the shipped JPEG bytes and copies them atomically, mode 0644.
"""
import os
import struct
import tempfile
from pathlib import Path

MAX_BYTES = 1_048_576
HERE = Path(__file__).resolve().parent
SOURCE = HERE / "entry.jpg"


def jpeg_size(data: bytes) -> tuple[int, int]:
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG")
    i = 2
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            raise ValueError("bad JPEG marker")
        marker = data[i + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        length = struct.unpack(">H", data[i + 2 : i + 4])[0]
        if length < 2 or i + 2 + length > len(data):
            raise ValueError("truncated JPEG segment")
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[i + 5 : i + 9])
            return width, height
        if marker == 0xDA:
            break
        i += 2 + length
    raise ValueError("no JPEG frame header")


def main() -> None:
    data = SOURCE.read_bytes()
    if not data or len(data) > MAX_BYTES:
        raise ValueError("entry.jpg size out of range")
    if jpeg_size(data) != (1024, 1024):
        raise ValueError("entry.jpg must be 1024x1024")
    # The grader owns /output: never chmod or recreate that folder,
    # only the file this program writes inside it.
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=out_dir, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fchmod(fh.fileno(), 0o644)
            os.fsync(fh.fileno())
        os.replace(tmp, out_dir / "entry.png")
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


if __name__ == "__main__":
    main()

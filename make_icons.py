import struct
import zlib
from pathlib import Path

ICON_DIR = Path(__file__).resolve().parent / "static" / "icons"

PURPLE = bytes((79, 70, 229))
WHITE = bytes((255, 255, 255))

# White chart bars: (left, right, top, bottom) as fractions of the icon size
BARS = [
    (0.27, 0.39, 0.52, 0.70),
    (0.44, 0.56, 0.42, 0.70),
    (0.61, 0.73, 0.30, 0.70),
]


def png_chunk(name, data):
    """Build one section of a PNG file."""
    checksum = zlib.crc32(name + data)
    return struct.pack(">I", len(data)) + name + data + struct.pack(">I", checksum)


def make_icon(size):
    """Draw a purple square with three white bars and save it as a PNG."""
    rows = bytearray()

    for y in range(size):
        rows.append(0)   # Each row of a PNG starts with a filter byte
        for x in range(size):
            in_bar = any(
                left * size <= x < right * size and top * size <= y < bottom * size
                for left, right, top, bottom in BARS
            )
            rows += WHITE if in_bar else PURPLE

    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", header)
        + png_chunk(b"IDAT", zlib.compress(bytes(rows)))
        + png_chunk(b"IEND", b"")
    )

    path = ICON_DIR / f"icon-{size}.png"
    path.write_bytes(png)
    print("Created:", path)


ICON_DIR.mkdir(parents=True, exist_ok=True)
make_icon(192)
make_icon(512)
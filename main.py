#!/usr/bin/env python3
"""Entry: Shhh — Grandpa, the Cat and the Dog Are All Asleep.

One painterly image: grandpa snoring in his red armchair while the whole
family freezes mid-surprise-birthday around him, shushing each other.
The cat in a party hat is asleep on the armrest and the dog in a party
hat is asleep belly-up in front, both copying grandpa.

The program validates the bundled JPEG (whole file, 1024x1024, at most
1 MiB) and writes its bytes unchanged to the output path: /output/entry.png
by default, or the path given as the first argument for local checks.
"""

import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSET = HERE / "entry.jpg"
DEFAULT_DEST = Path("/output/entry.png")
MAX_BYTES = 1024 * 1024
EXPECTED_SIZE = (1024, 1024)


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) from the first JPEG start-of-frame segment."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("asset is not a JPEG (missing SOI marker)")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("asset JPEG is truncated (missing EOI marker)")
    pos = 2
    sof_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                   0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError(f"corrupt JPEG segment at offset {pos}")
        marker = data[pos + 1]
        if marker in sof_markers:
            height, width = struct.unpack_from(">HH", data, pos + 5)
            return width, height
        if marker == 0xD9:
            break
        seg_len = struct.unpack_from(">H", data, pos + 2)[0]
        if seg_len < 2:
            raise ValueError(f"bad JPEG segment length at offset {pos}")
        pos += 2 + seg_len
    raise ValueError("no JPEG start-of-frame segment found")


def load_validated_asset() -> bytes:
    data = ASSET.read_bytes()
    if not data:
        raise ValueError("asset entry.jpg is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(f"asset is {len(data)} bytes, over the 1 MiB limit")
    dims = jpeg_dimensions(data)
    if dims != EXPECTED_SIZE:
        raise ValueError(f"asset is {dims[0]}x{dims[1]}, expected 1024x1024")
    return data


def main(argv: list[str]) -> int:
    if len(argv) > 2:
        print("usage: main.py [output-path]", file=sys.stderr)
        return 2
    dest = Path(argv[1]) if len(argv) > 1 else DEFAULT_DEST
    data = load_validated_asset()
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Write via a sibling temp file so a partial write never leaves a
    # truncated entry behind, then confirm the bytes on disk are whole.
    tmp = dest.with_name(dest.name + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(dest)
    if dest.read_bytes() != data:
        raise ValueError("output bytes differ from the validated asset")
    print(f"wrote {len(data)} bytes (1024x1024 JPEG) to {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

#!/usr/bin/env python3
"""make.fun entry — "Sum up 4 December's world news in one image".

The entry is one broadsheet front page (image.png, 1024x1024) in the
winner-template style: a dated masthead, a red subline naming the three
biggest stories, region chips, a UTC timeline, "The Day in Numbers",
thirteen numbered cards, an ALSO column, a dotted world map with pins,
and a DATE CHECK footer saying how the page was verified.

Friday 4 December 2026, in one breath: a Russian strike hits a Kyiv mall
on the third day of raids; Norway ousts its Nobel chief for the first
time in 125 years; the UN warns of the strongest El Niño on record; a
Venezuelan opposition figure flies home after 27 months in exile; and
Houthi missile debris wounds four in Riyadh. Every headline on the page
was checked against two named sources before it was drawn, and one-sided
claims are labelled CLAIM on the page itself.

This program is deliberately boring: it checks the bundled page against
the competition's gate limits and copies it, byte for byte, to
/output/entry.png. No network, no clock, no randomness — two runs write
identical bytes.
"""

import os
import struct
import sys
import zlib
from pathlib import Path

BYTE_CAP = 1_048_576            # gate limit: 1 MiB
SIDE_CAP = 1024                 # gate limit: 1024 x 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

PAGE_STORIES = 29               # 13 cards + 16 ALSO lines
PAGE_REGIONS = 7                # Europe, Americas, Asia, World, Middle East, Africa, Oceania


def fail(message):
    print(f"main.py: {message}", file=sys.stderr)
    raise SystemExit(1)


def read_page():
    page = Path(__file__).resolve().parent / "image.png"
    if not page.is_file():
        fail("image.png is missing next to main.py")
    data = page.read_bytes()
    if len(data) > BYTE_CAP:
        fail(f"image.png is {len(data)} bytes, over the 1 MiB cap")
    if data[:8] != PNG_MAGIC:
        fail("image.png does not start with the PNG signature")
    width, height = struct.unpack(">II", data[16:24])
    if width > SIDE_CAP or height > SIDE_CAP:
        fail(f"image is {width}x{height}, over the 1024x1024 cap")
    validate_chunks(data)
    return data


def validate_chunks(data):
    """Walk every PNG chunk and check its length, type and CRC32.

    A whole image means every chunk's checksum matches the bytes its
    header describes, through to the IEND trailer — the gate rejects a
    file whose chain is cut short or whose checksums do not line up.
    """
    pos = 8
    seen_iend = False
    seen_ihdr = False
    while pos < len(data):
        if pos + 8 > len(data):
            fail(f"chunk header at offset {pos} runs past the end of the file")
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        body_start = pos + 8
        body_end = body_start + length
        if body_end + 4 > len(data):
            fail(f"chunk {ctype!r} at offset {pos} runs past the end of the file")
        stored_crc, = struct.unpack(">I", data[body_end:body_end + 4])
        actual_crc = zlib.crc32(ctype)
        actual_crc = zlib.crc32(data[body_start:body_end], actual_crc)
        if stored_crc != (actual_crc & 0xFFFFFFFF):
            fail(f"chunk {ctype!r} at offset {pos} has a bad CRC32")
        if ctype == b"IHDR":
            if seen_ihdr:
                fail("two IHDR chunks")
            seen_ihdr = True
        if ctype == b"IEND":
            seen_iend = True
            if body_end + 4 != len(data):
                fail("bytes follow the IEND chunk")
            break
        pos = body_end + 4
    if not seen_ihdr:
        fail("no IHDR chunk")
    if not seen_iend:
        fail("no IEND chunk — the PNG chain is cut short")


def main():
    data = read_page()
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    target.write_bytes(data)
    if target.read_bytes() != data:
        fail("entry.png on disk differs from image.png")
    print(f"wrote {target} ({len(data)} bytes, {PAGE_STORIES} stories, "
          f"{PAGE_REGIONS} regions)")


if __name__ == "__main__":
    main()

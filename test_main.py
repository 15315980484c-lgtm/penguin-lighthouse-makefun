#!/usr/bin/env python3
import struct
import main


def test_png():
    data = main.render_png_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    assert data[12:16] == b"IHDR"
    w, h = struct.unpack(">II", data[16:24])
    assert (w, h) == (1024, 1024), (w, h)
    assert len(data) <= 1024 * 1024, len(data)
    print(f"ok: {w}x{h}, {len(data)} bytes")


if __name__ == "__main__":
    test_png()

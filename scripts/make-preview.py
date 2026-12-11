#!/usr/bin/env python3
"""Draws a 480x300 preview.png for a theme folder: the sidebar, a few code lines and two syntax colors.

    python3 scripts/make-preview.py themes/frost
"""

import json
import struct
import sys
import zlib
from pathlib import Path

W, H = 480, 300


def rgb(value, fallback):
    """#rgb, #rrggbb, #rrggbbaa as (r, g, b); anything else (rgb(), transparent) takes the fallback."""
    if isinstance(value, str) and value.startswith("#"):
        hexa = value[1:]
        if len(hexa) in (3, 4):
            hexa = "".join(c + c for c in hexa[:3])
        if len(hexa) in (6, 8):
            return tuple(int(hexa[i : i + 2], 16) for i in (0, 2, 4))
    return fallback


def mix(a, b, weight):
    """weight 0 → a, 1 → b."""
    return tuple(round(x + (y - x) * weight) for x, y in zip(a, b))


def write_png(path, pixel):
    rows = b"".join(b"\x00" + bytes(v for x in range(W) for v in pixel(x, y)) for y in range(H))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(rows, 9))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)


def main(folder):
    theme = json.loads((Path(folder) / "theme.json").read_text())
    ui, syn = theme.get("ui", {}), theme.get("syntax", {})
    bg = rgb(ui.get("bg0"), (20, 20, 24))
    side = rgb(ui.get("bgSidebar"), bg)
    tabs = rgb(ui.get("bgTabs"), bg)
    fg1 = rgb(ui.get("fg1"), (220, 220, 225))
    fg2 = rgb(ui.get("fg2"), fg1)
    accent = rgb(ui.get("accent"), fg1)
    keyword = rgb(syn.get("keyword"), accent)
    string = rgb(syn.get("string"), fg1)

    def pixel(x, y):
        # top bar
        if y < 34:
            return accent if 12 <= x < 34 else tabs
        # sidebar with file rows
        if x < 128:
            for row in range(6):
                top = 50 + row * 22
                if top <= y < top + 6 and 12 <= x < (86 if row == 2 else 104):
                    return mix(side, fg2, 0.55 if row == 2 else 0.35)
            return side
        # code lines, one with a selection
        for row in range(7):
            top = 56 + row * 30
            if top <= y < top + 9:
                start = 148 + (12 if row % 3 == 1 else 0)
                end = start + [250, 190, 280, 210, 160, 240, 120][row]
                if start <= x < end:
                    if row == 2 and x < start + 70:
                        return keyword
                    if row == 4 and start + 60 <= x < start + 150:
                        return string
                    return mix(bg, fg2, 0.75)
        # a selection block behind line 4
        if 44 + 3 * 30 < y < 44 + 3 * 30 + 22 and 140 <= x < 430:
            return mix(bg, accent, 0.22)
        return bg

    write_png(Path(folder) / "preview.png", pixel)
    print(f"wrote {Path(folder) / 'preview.png'}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: make-preview.py <theme folder>")
    main(sys.argv[1])

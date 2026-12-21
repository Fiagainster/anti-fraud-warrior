#!/usr/bin/env python3
"""Remove the accidental 90px white bars baked into four old FZWV frames.

Rows 24–25 of A/B/C and row 119 of G/H contain a full-width opaque white
run (x=3..92), unrelated to the robot. In-game they flashed across the boss
every animation loop. Only those runs are cleared; the sprite itself and its
anchor are kept.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from fix_offsets import desired_offset, read_grab, rewrite  # noqa: E402

OUT = ROOT / "game" / "sprites"
BANDS = {"A": (24, 25), "B": (24, 25), "C": (24, 25), "G": (119,), "H": (119,)}


def main() -> None:
    for letter, rows in BANDS.items():
        p = OUT / f"FZWV{letter}0.png"
        im = Image.open(p).convert("RGBA")
        px = im.load()
        before = read_grab(p.read_bytes())
        cleared = 0
        for y in rows:
            for x in range(3, 93):
                r, g, b, a = px[x, y]
                if a > 200 and r > 230 and g > 230 and b > 230:
                    px[x, y] = (0, 0, 0, 0)
                    cleared += 1
        assert cleared == 90 * len(rows), (letter, cleared)
        im.save(p)
        want = desired_offset("FZWV", *im.size)
        rewrite(p, want[0], want[1], backup=False)
        assert read_grab(p.read_bytes()) == want
        print(letter, "cleared", cleared, "pixels; anchor", want, "(was", before, ")")


if __name__ == "__main__":
    main()

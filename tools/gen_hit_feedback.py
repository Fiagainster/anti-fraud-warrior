#!/usr/bin/env python3
"""Original non-gory hurt feedback for the data-space enemies.

Four tiny synthesized glitch-fragment frames (FZHT A-D) replace the engine's
blood droplet sprite.  They are square bits of broken cyan display pixels
with a pale core and an occasional amber bad sector -- visibly digital, not
red droplets.  Deterministic, transparent RGBA; writes camera-centred grAb
chunks through fix_offsets.rewrite.

Run:  python tools/gen_hit_feedback.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

import fix_offsets

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "game" / "sprites"

CYAN = (96, 230, 255, 255)
PALE = (218, 253, 255, 255)
TEAL = (42, 164, 204, 255)
AMBER = (255, 194, 88, 255)


def cell(*runs: tuple[int, int, int, tuple[int, int, int, int]]) -> Image.Image:
    """Draw horizontal pixel runs (x, y, width, colour) in a 16x16 cell."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for x, y, w, c in runs:
        for dx in range(w):
            im.putpixel((x + dx, y), c)
    return im


def frames() -> list[tuple[str, Image.Image]]:
    # A: a short square glitch flash with a bright core (first 2-3 tics).
    a = cell(
        (6, 3, 4, CYAN), (4, 4, 8, TEAL), (3, 5, 10, CYAN),
        (2, 6, 12, CYAN), (2, 7, 12, PALE), (3, 8, 10, CYAN),
        (4, 9, 8, TEAL), (6, 10, 4, CYAN), (5, 13, 2, AMBER),
    )
    # B: horizontal broken scanline tiles, obvious "signal glitch".
    b = cell(
        (1, 4, 5, TEAL), (2, 5, 3, CYAN), (11, 3, 4, CYAN),
        (5, 7, 2, PALE), (7, 7, 4, CYAN), (12, 7, 2, AMBER),
        (3, 9, 2, CYAN), (9, 10, 4, TEAL), (14, 11, 1, CYAN),
        (2, 12, 1, AMBER),
    )
    # C: fragments separate and dim.
    c = cell(
        (1, 3, 2, CYAN), (12, 4, 2, TEAL), (5, 6, 2, CYAN),
        (9, 8, 1, PALE), (3, 10, 2, TEAL), (12, 11, 1, CYAN),
        (6, 13, 1, AMBER),
    )
    # D: final two pixels, then stops.
    d = cell((2, 4, 1, CYAN), (11, 5, 1, TEAL), (6, 10, 1, PALE))
    return [("FZHTA0", a), ("FZHTB0", b), ("FZHTC0", c), ("FZHTD0", d)]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, im in frames():
        dst = OUT / (name + ".png")
        im.save(dst)
        fix_offsets.rewrite(dst, *fix_offsets.desired_offset("FZHT", im.width, im.height),
                             backup=False)
        print(dst.name, im.size, "anchor", fix_offsets.desired_offset("FZHT", im.width, im.height))


if __name__ == "__main__":
    main()

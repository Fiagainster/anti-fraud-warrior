#!/usr/bin/env python3
"""FZ04 core-tower texture pass.

The finale used to borrow the chapter-3 police-station textures, which made
it read as "chapter 3 again". This script recolors the existing FZ3 plates
into a cold blue/cyan core palette and writes FZ4* names. No API needed.

    python tools/gen_fz04_textures.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
JOBS = [
    ("game/textures/FZ3STONE.png", "game/textures/FZ4CORE.png",
     [(8, 12, 28), (26, 64, 110), (66, 176, 210), (180, 250, 255)]),
    ("game/textures/FZ3LOCK.png", "game/textures/FZ4PANEL.png",
     [(10, 16, 32), (24, 52, 86), (48, 120, 160), (120, 230, 240)]),
    ("game/flats/FZ3FLOOR.png", "game/flats/FZ4FLOOR.png",
     [(6, 10, 20), (18, 44, 68), (44, 120, 150), (90, 220, 230)]),
    ("game/flats/FZ3CEIL.png", "game/flats/FZ4CEIL.png",
     [(8, 12, 24), (24, 54, 84), (54, 140, 176), (150, 245, 255)]),
]


def main() -> int:
    for src, dst, pal in JOBS:
        im = Image.open(ROOT / src).convert("RGB")
        a = np.array(im).astype(np.float32)
        lum = a.mean(axis=2)
        lo, hi = np.percentile(lum, 5), np.percentile(lum, 95)
        t = np.clip((lum - lo) / max(1.0, hi - lo), 0, 1)
        out = np.zeros_like(a)
        for i in range(3):
            out[:, :, i] = np.interp(t, [0, 0.35, 0.7, 1.0],
                                     [pal[0][i], pal[1][i], pal[2][i], pal[3][i]])
        Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(ROOT / dst)
        print(dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Generate the chapter intermission backgrounds (FZBKGRD1-3).

SCRIPTED FALLBACK ONLY. The shipped FZBKGRD1-3 plates come from
tools/gen_recap_bg.py (Ark Seedream case-file desk, chapter-tinted).
Running this file overwrites them with a plain dark grid - useful only on
a machine without the API/key.

The backdrops sit behind the recap screen (FZRecapScreen in
game/zscript/fz_recap.zs), which draws them stretched to the full window
and dims them before writing anything on top. So they carry NO text:
all Chinese is drawn in-engine by script (Fusion Pixel), never baked in.

    python tools/gen_intermission.py

Output: game/graphics/FZBKGRD{1,2,3}.png, 1280x720.
"""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "game/graphics"

W, H = 1280, 720

BASE = (6, 10, 17)
GRID = (14, 24, 36)
GRID_MAJOR = (22, 36, 52)
PANEL = (8, 14, 22)

# per-chapter accent, mirrored by FZRecapScreen.AccentFont()
ACCENTS = {
    1: (80, 168, 224),   # chapter 1: cyan blue
    2: (224, 168, 80),   # chapter 2: amber
    3: (196, 120, 208),  # chapter 3: magenta
}


def mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))  # type: ignore[return-value]


def page(accent: tuple[int, int, int]) -> Image.Image:
    img = Image.new("RGB", (W, H), BASE)
    d = ImageDraw.Draw(img)

    # data-space grid, 40px cells, every fifth line brighter
    for x in range(0, W, 40):
        d.line([(x, 0), (x, H)], fill=GRID_MAJOR if x % 200 == 0 else GRID)
    for y in range(0, H, 40):
        d.line([(0, y), (W, y)], fill=GRID_MAJOR if y % 200 == 0 else GRID)

    # the dossier panel the stats are written into
    d.rectangle([72, 48, W - 73, H - 49], fill=PANEL)
    d.rectangle([72, 48, W - 73, H - 49], outline=mix(accent, BASE, 0.45), width=2)
    d.rectangle([80, 56, W - 81, H - 57], outline=mix(accent, BASE, 0.8), width=1)

    # accent spine on the left, like the edge of a case file
    d.rectangle([72, 48, 79, H - 49], fill=mix(accent, BASE, 0.2))
    for y in range(56, H - 56, 24):
        d.rectangle([74, y, 77, y + 11], fill=accent)

    # corner ticks
    t = 26
    lt = mix(accent, BASE, 0.1)
    for (x0, y0, sx, sy) in ((72, 48, 1, 1), (W - 73, 48, -1, 1),
                             (72, H - 49, 1, -1), (W - 73, H - 49, -1, -1)):
        d.line([(x0, y0), (x0 + sx * t, y0)], fill=lt, width=3)
        d.line([(x0, y0), (x0, y0 + sy * t)], fill=lt, width=3)

    # header rule: the title row sits above it in game
    d.line([(96, 118), (W - 97, 118)], fill=mix(accent, BASE, 0.3), width=2)

    return img


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for ch, accent in ACCENTS.items():
        path = OUT / f"FZBKGRD{ch}.png"
        page(accent).save(path, optimize=True)
        print(f"{path.name}: {path.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()

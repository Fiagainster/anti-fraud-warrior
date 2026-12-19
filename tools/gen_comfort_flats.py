#!/usr/bin/env python3
"""Low-contrast replacement flats for repeated floors/ceilings.

Audit found the old chapter-1/2 floor flats (bright cyan lattice / bright
horizontal cyan slats) were tiled over hundreds of sectors, causing strong
pattern glare and motion discomfort. These 128x128 flats keep the identity
(steel grate, night-market canopy, tank-tile start, data core, per-floor
ceilings) but reduce line/cell contrast and brightness. Run after the AI
texture generators, before tools/gen_maps.py / make_dist.py.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance

ROOT = Path(__file__).resolve().parents[1]
FLATS = ROOT / "game" / "flats"
FLATS.mkdir(parents=True, exist_ok=True)
TEX = ROOT / "game" / "textures"
BASE = ROOT / "art" / "textures" / "fz02" / "base"


def save(im, name):
    im.resize((128, 128), Image.Resampling.NEAREST).save(FLATS / (name + ".png"))


def f1_grate():
    im = Image.new("RGB", (64, 64), "#131d24")
    d = ImageDraw.Draw(im)
    for i in range(0, 64, 16):
        d.line((i, 0, i, 63), fill="#1c2b34", width=1)
        d.line((0, i, 63, i), fill="#1c2b34", width=1)
    # subtle diamond bracing, deliberately close in value to the base
    for k in range(-64, 128, 32):
        d.line((k, 0, k + 64, 64), fill="#19262e", width=1)
        d.line((k, 64, k + 64, 0), fill="#19262e", width=1)
    for x, y in ((8, 8), (24, 24), (40, 40), (56, 56), (40, 8), (8, 40)):
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill="#254049")
    for x, y in ((24, 40), (56, 24), (8, 56)):
        d.point((x, y), fill="#5a8d93")
    return im


def f1_conv():
    im = Image.new("RGB", (64, 64), "#141d24")
    d = ImageDraw.Draw(im)
    for y in range(0, 64, 8):
        d.rectangle((0, y, 63, y + 3), fill="#1c2931")
        d.line((0, y + 5, 63, y + 5), fill="#0f171d")
    # muted amber conveyor edge marks (no neon hazard flash)
    for x in range(-8, 72, 16):
        d.polygon([(x, 4), (x + 8, 4), (x + 4, 11)], fill="#765b36")
        d.polygon([(x, 60), (x + 8, 60), (x + 4, 53)], fill="#765b36")
    for x in range(4, 64, 16):
        d.rectangle((x, 28, x + 6, 30), fill="#263841")
    return im


def f2_grate():
    im = Image.new("RGB", (64, 64), "#111c24")
    d = ImageDraw.Draw(im)
    for y in range(0, 64, 8):
        d.rectangle((0, y, 63, y + 3), fill="#162630")
        d.line((0, y + 6, 63, y + 6), fill="#1d343e")
    for x in (8, 24, 40, 56):
        d.line((x, 0, x, 63), fill="#192b34", width=1)
    for x in (16, 48):
        d.line((x, 12, x, 52), fill="#23444d", width=1)
    return im


def f2_canopy():
    im = Image.new("RGB", (64, 64), "#0f1821")
    d = ImageDraw.Draw(im)
    for x in range(0, 64, 32):
        d.rectangle((x, 0, x + 29, 63), fill="#14222c")
        d.line((x + 30, 0, x + 30, 63), fill="#1e303a")
    for y in (16, 48):
        d.line((0, y, 63, y), fill="#1a2a34")
    # sparse warm/cool string-light dots, low brightness
    for x, y, c in ((8, 12, "#7f6e4b"), (24, 28, "#315c63"), (40, 44, "#7f6e4b"),
                     (56, 12, "#315c63"), (12, 52, "#566d6f"), (48, 22, "#7f6e4b")):
        d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=c)
    return im


def f3_start():
    im = Image.new("RGB", (64, 64), "#273139")
    d = ImageDraw.Draw(im)
    for y in range(0, 64, 16):
        for x in range(0, 64, 16):
            col = "#2b363e" if ((x // 16 + y // 16) % 2 == 0) else "#263038"
            d.rectangle((x + 1, y + 1, x + 14, y + 14), fill=col)
            d.line((x + 2, y + 2, x + 13, y + 2), fill="#34434b")
            d.point((x + 12, y + 12), fill="#45565d")
    return im


def f4_core_floor():
    im = Image.new("RGB", (64, 64), "#0e181f")
    d = ImageDraw.Draw(im)
    for i in range(0, 64, 16):
        d.line((i, 0, i, 63), fill="#182a33")
        d.line((0, i, 63, i), fill="#182a33")
    # dim data traces crossing the plates
    for pts in ([(4, 12), (20, 12), (20, 28), (40, 28), (40, 44), (58, 44)],
                [(12, 52), (28, 52), (28, 36), (48, 36), (48, 20), (58, 20)]):
        d.line(pts, fill="#1c3b45", width=1)
    for x, y in ((20, 28), (40, 44), (28, 36), (48, 20)):
        d.rectangle((x - 1, y - 1, x + 1, y + 1), fill="#3b7078")
    return im


def f4_ceil():
    im = Image.new("RGB", (64, 64), "#161e24")
    d = ImageDraw.Draw(im)
    for i in range(0, 64, 16):
        d.line((i, 0, i, 63), fill="#11171c")
        d.line((0, i, 63, i), fill="#11171c")
    d.rectangle((8, 27, 55, 32), fill="#263940")
    d.rectangle((14, 29, 49, 30), fill="#56727a")
    for x in (6, 58):
        d.point((x, 29), fill="#2c454d")
    return im


def f4_l2c():
    im = Image.new("RGB", (64, 64), "#211d18")
    d = ImageDraw.Draw(im)
    for i in range(0, 64, 16):
        d.line((i, 0, i, 63), fill="#191511")
        d.line((0, i, 63, i), fill="#191511")
    d.rectangle((6, 28, 57, 33), fill="#3a3122")
    d.rectangle((12, 30, 51, 31), fill="#8a7548")
    for x in (8, 56):
        d.rectangle((x - 1, 26, x + 1, 35), fill="#54462f")
    return im


def f4_l3c():
    im = Image.new("RGB", (64, 64), "#1d1518")
    d = ImageDraw.Draw(im)
    for i in range(0, 64, 16):
        d.line((i, 0, i, 63), fill="#151014")
        d.line((0, i, 63, i), fill="#151014")
    d.rectangle((6, 28, 57, 33), fill="#382026")
    d.rectangle((12, 30, 51, 31), fill="#6b3a40")
    for x in (8, 56):
        d.rectangle((x - 1, 26, x + 1, 35), fill="#4f2e34")
    return im


def main():
    for fn, name in ((f1_grate, "FZ1GRATE"), (f1_conv, "FZ1CONV"),
                     (f2_grate, "FZ2GRATE"), (f2_canopy, "FZ2CANO"),
                     (f3_start, "FZ3OFF"), (f4_core_floor, "FZ4FLOOR"),
                     (f4_ceil, "FZ4CEIL"), (f4_l2c, "FZ4L2C"), (f4_l3c, "FZ4L3C")):
        save(fn(), name)
    # Tone the three most flashing chapter-2 AI walls from a pristine base so
    # rerunning this script stays idempotent (it never re-tones its output).
    if BASE.exists():
        for name, sat, bright, contrast in (("FZ2NEON", 0.68, 0.80, 0.90),
                                            ("FZ2TARP", 0.78, 0.86, 0.94),
                                            ("FZ2BRCK", 0.82, 0.86, 0.94)):
            src = BASE / (name + ".png")
            if not src.exists():
                continue
            im = Image.open(src).convert("RGB")
            im = ImageEnhance.Color(im).enhance(sat)
            im = ImageEnhance.Brightness(im).enhance(bright)
            im = ImageEnhance.Contrast(im).enhance(contrast)
            im.save(TEX / (name + ".png"))
    print("wrote 9 calm flats: FZ1GRATE FZ1CONV FZ2GRATE FZ2CANO FZ3OFF FZ4FLOOR FZ4CEIL FZ4L2C FZ4L3C")
    print("toned FZ2NEON/FZ2TARP/FZ2BRCK from art/textures/fz02/base")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Chapter 3 "fake police station" procedural textures + prop sprites.

Textures (128x128):
  FZ3STAGE  fake video-command blue/gold backdrop (no real police emblem)
  FZ3RAW    unpainted backstage timber / trusses / cable
  FZ3LAMP   ring-light / lighting-truss panel (backup wall texture)
  FZ3PAPER  abstract blank warrant frames (archive wall)
Sprites:
  FZCM A0    camera on a tripod
  FZUR A0    rack with two plain blue prop uniforms (no badge)
  FZCB A0    packed cash courier box
No real badges, IDs, agency names or QR codes are drawn.
"""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "game" / "textures"
SPR = ROOT / "game" / "sprites"
TEX.mkdir(parents=True, exist_ok=True)
SPR.mkdir(parents=True, exist_ok=True)

DARK = "#101b23"
BLUE = "#163b52"
BLUE2 = "#245b73"
GOLD = "#dca64e"
GOLD_D = "#755329"
RED = "#c74a55"
RED_D = "#61252d"
CYAN = "#59c8c9"
CYAN_D = "#24585c"
GREEN = "#73d9a2"
CREAM = "#d9d0b7"
WOOD = "#6e4b34"
WOOD_D = "#3f2c21"
STEEL = "#3e5561"
STEEL2 = "#71858d"
WHITE = "#eef2e7"


def make_stage():
    im = Image.new("RGB", (64, 64), "#0e2330")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline=BLUE2, width=2)
    d.rectangle((3, 3, 60, 8), fill=GOLD_D)
    # two columns of abstract notice-shaped screens, faux official gold bars
    for gx in (6, 34):
        d.rectangle((gx, 13, gx + 23, 53), fill="#15394e", outline=GOLD)
        d.rectangle((gx + 2, 15, gx + 21, 19), fill=GOLD_D)
        d.rectangle((gx + 10, 22, gx + 13, 25), fill=GOLD)  # abstract star dot, not a badge
        d.rectangle((gx + 3, 28, gx + 20, 31), fill=BLUE2)
        for yy in (35, 38, 41, 44, 47):
            d.rectangle((gx + 3, yy, gx + 20 - (yy - 35) // 3, yy), fill="#5c7f8d")
        d.rectangle((gx + 15, 49, gx + 21, 52), fill=RED)
    # warm stage-light strips
    for x in (31, 32):
        d.rectangle((x, 9, x, 54), fill=GOLD_D)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_raw():
    im = Image.new("RGB", (64, 64), "#171b1e")
    d = ImageDraw.Draw(im)
    # unpainted plywood / plank panel
    for x in range(0, 64, 12):
        d.rectangle((x, 0, x + 10, 63), fill="#3f2f26" if (x // 12) % 2 else "#4b372b")
        d.line((x + 11, 0, x + 11, 63), fill="#201813")
        d.point((x + 5, 8), fill="#b59a70")
        d.point((x + 5, 50), fill="#b59a70")
    # diagonal timber brace
    d.line((4, 54, 60, 18), fill=WOOD_D, width=5)
    d.line((4, 53, 60, 17), fill=WOOD, width=2)
    # loose hanging cables
    for i, col in enumerate(("#15191c", CYAN_D, RED_D, "#15191c")):
        y0 = 8 + i * 7
        d.line([(0, y0), (12, y0 + 8), (25, y0 + 2), (38, y0 + 11), (50, y0 + 4), (63, y0 + 12)],
               fill=col, width=2)
    # truss bolt lines
    d.line((0, 29, 63, 29), fill="#171b1e", width=3)
    d.line((0, 55, 63, 55), fill="#171b1e", width=3)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_lamp():
    im = Image.new("RGB", (64, 64), "#151d24")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline=STEEL, width=2)
    # a truss with a row of warm ring lights
    d.rectangle((0, 15, 63, 18), fill=STEEL)
    d.rectangle((0, 45, 63, 48), fill=STEEL)
    for cx in (12, 32, 52):
        d.ellipse((cx - 10, 12, cx + 10, 32), outline=GOLD, width=3)
        d.ellipse((cx - 6, 16, cx + 6, 28), fill="#e6c57d")
        d.ellipse((cx - 3, 19, cx + 3, 25), fill=WHITE)
    # vertical truss bars + cables
    for x in (6, 58):
        d.line((x, 0, x, 63), fill=STEEL)
    for y in range(2, 64, 8):
        d.line((2, y, 62, y + 4), fill="#263840")
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_paper():
    im = Image.new("RGB", (64, 64), "#17222a")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline=WOOD_D, width=3)
    # four blank warrant frames with abstract head silhouettes and red bars
    for gy in (4, 34):
        for gx in (5, 34):
            d.rectangle((gx, gy, gx + 25, gy + 26), fill="#b8b29f", outline="#6d6453")
            d.rectangle((gx + 2, gy + 2, gx + 23, gy + 5), fill=RED_D)
            # abstract portrait silhouette
            d.ellipse((gx + 9, gy + 8, gx + 16, gy + 15), fill="#596169")
            d.rectangle((gx + 7, gy + 15, gx + 18, gy + 18), fill="#596169")
            for yy in (gy + 20, gy + 23):
                d.rectangle((gx + 4, yy, gx + 20, yy), fill="#746b59")
            # blank red stamp / folded corner, never a real seal
            d.rectangle((gx + 18, gy + 22, gx + 22, gy + 25), outline="#9c4a50", width=1)
    # red hanging strings
    d.line((16, 0, 16, 60), fill=RED_D, width=1)
    d.line((48, 0, 48, 60), fill=RED_D, width=1)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_camera():
    im = Image.new("RGBA", (36, 48), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # tripod legs and central column
    d.line((18, 23, 6, 46), fill=STEEL2, width=2)
    d.line((18, 23, 30, 46), fill=STEEL2, width=2)
    d.line((18, 23, 18, 46), fill=STEEL, width=2)
    d.line((9, 38, 27, 38), fill=STEEL, width=1)
    # camera body and lens
    d.rounded_rectangle((8, 8, 28, 23), radius=2, fill=STEEL, outline=(120, 145, 155, 255))
    d.rectangle((13, 5, 24, 9), fill=(30, 45, 55, 255))
    d.ellipse((19, 11, 31, 22), fill=(10, 22, 29, 255), outline=CYAN, width=2)
    d.ellipse((23, 14, 28, 19), fill=CYAN_D)
    # recording light
    d.rectangle((10, 11, 12, 13), fill=RED)
    d.line((28, 5, 32, 2), fill=GOLD, width=1)
    return im


def make_uniform_rack():
    im = Image.new("RGBA", (40, 56), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # rack frame
    d.rectangle((4, 10, 36, 12), fill=STEEL, outline=(120, 145, 155, 255))
    d.line((6, 12, 6, 53), fill=STEEL2, width=2)
    d.line((34, 12, 34, 53), fill=STEEL2, width=2)
    d.line((6, 53, 11, 53), fill=STEEL, width=2)
    d.line((29, 53, 34, 53), fill=STEEL, width=2)
    # two plain blue prop uniforms (no badges, no numbers)
    for x0, col in ((8, "#254a6c"), (21, "#305476")):
        d.polygon([(x0, 14), (x0 + 8, 14), (x0 + 11, 20), (x0 + 8, 23),
                   (x0 + 8, 42), (x0, 42), (x0, 23), (x0 - 3, 20)], fill=col,
                  outline=(126, 168, 198, 255))
        d.line((x0 + 4, 14, x0 + 4, 32), fill="#152d44", width=1)
        d.polygon([(x0 + 2, 42), (x0 + 6, 42), (x0 + 6, 48), (x0 + 2, 48)], fill="#172c3e")
    # coat hangers
    for x in (12, 25):
        d.line((x, 10, x, 14), fill=(200, 180, 130, 255), width=1)
    return im


def make_cash_box():
    im = Image.new("RGBA", (36, 28), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((3, 8, 32, 25), fill=WOOD, outline=(198, 158, 100, 255), width=1)
    d.polygon([(3, 8), (18, 2), (32, 8)], fill="#7c573b", outline=(198, 158, 100, 255))
    d.rectangle((16, 2, 20, 25), fill="#c9a25e")
    d.rectangle((7, 13, 14, 18), fill=CREAM)
    d.line((9, 15, 12, 15), fill=RED_D, width=1)
    # red "evidence" tag shape, no text
    d.polygon([(24, 11), (32, 11), (32, 20), (28, 17), (24, 20)], fill=RED)
    return im


def main():
    make_stage().save(TEX / "FZ3STAGE.png")
    make_raw().save(TEX / "FZ3RAW.png")
    make_lamp().save(TEX / "FZ3LAMP.png")
    make_paper().save(TEX / "FZ3PAPER.png")
    make_camera().save(SPR / "FZCMA0.png")
    make_uniform_rack().save(SPR / "FZURA0.png")
    make_cash_box().save(SPR / "FZCBA0.png")
    print("wrote FZ3STAGE/FZ3RAW/FZ3LAMP/FZ3PAPER + FZCM/FZUR/FZCB props")


if __name__ == "__main__":
    main()

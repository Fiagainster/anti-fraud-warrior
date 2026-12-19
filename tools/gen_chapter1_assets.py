#!/usr/bin/env python3
"""Procedural pixel-art textures for the Chapter 1 vertical slice.

No external assets are downloaded.  The five environment textures are built
locally at 128x128 with chunky pixels and written into game/textures or
game/flats; they match the existing FZ1 palette.  Re-run after changing a
pattern, then run tools/build.py + tools/fz_ctl.py static.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "game" / "textures"
FLAT = ROOT / "game" / "flats"
SPR = ROOT / "game" / "sprites"
TEX.mkdir(parents=True, exist_ok=True)
FLAT.mkdir(parents=True, exist_ok=True)
SPR.mkdir(parents=True, exist_ok=True)

DARK = "#14272e"
STEEL = "#31474e"
STEEL2 = "#486069"
CYAN = "#59c9c4"
CYAN_D = "#1f595c"
HAZ = "#d9aa3d"
HAZ_D = "#735520"
CREAM = "#d6cfb7"
PAPER = "#b8ae92"
RED = "#9d3d38"
RED_D = "#572424"
BLACK = "#0b161b"
WHITE = "#e8e2cb"


def px(im, xy, fill):
    """Paint one chunky logical pixel as a 2x2 block after working at 64."""
    x, y = xy
    im.putpixel((x, y), fill)


def make_conveyor():
    im = Image.new("RGB", (64, 64), DARK)
    d = ImageDraw.Draw(im)
    # rubber belt with staggered slat ribs every 8 px (tileable both axes)
    for y in range(0, 64, 8):
        d.rectangle((0, y, 63, y + 2), fill=STEEL)
        for x in range(0, 64, 16):
            ox = 4 if (y // 8) % 2 else 0
            d.rectangle(((x + ox) % 64, y + 3, (x + ox + 8) % 64, y + 4), fill=STEEL2)
    # hazard rails top/bottom; yellow blocks interrupted by dark joints
    for y0 in (0, 56):
        d.rectangle((0, y0, 63, y0 + 7), fill=HAZ_D)
        for x in range(0, 64, 16):
            d.polygon([(x + 2, y0 + 6), (x + 8, y0 + 1), (x + 14, y0 + 6)], fill=HAZ)
        d.rectangle((0, y0, 63, y0), fill=BLACK)
    # tiny belt-centre bolts
    for y in (24, 40):
        for x in range(4, 64, 16):
            d.rectangle((x, y, x + 1, y + 1), fill=CYAN_D)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_board():
    im = Image.new("RGB", (64, 64), "#182a30")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline=STEEL, width=2)
    # pinned slips: no readable text, just rows of grey "writing"
    slips = [(5, 6, 26, 26, CREAM), (31, 4, 57, 23, PAPER),
             (6, 31, 29, 57, PAPER), (35, 28, 58, 52, CREAM),
             (33, 55, 56, 61, RED)]
    for i, (x0, y0, x1, y1, bg) in enumerate(slips):
        d.rectangle((x0, y0, x1, y1), fill=bg, outline="#6e6651")
        if bg == RED:
            d.rectangle((x0 + 2, y0 + 2, x1 - 2, y0 + 3), fill=HAZ)
        else:
            d.rectangle((x0 + 3, y0 + 3, x0 + 6, y0 + 4), fill=RED)
            for yy in range(y0 + 7, y1 - 2, 4):
                d.rectangle((x0 + 3, yy, x1 - 3, yy), fill="#6d6757")
    # pins
    for x, y in ((15, 5), (44, 3), (17, 30), (46, 27)):
        d.rectangle((x, y, x + 1, y + 1), fill=CYAN)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_win():
    im = Image.new("RGB", (64, 64), "#1c292c")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline=STEEL, width=1)
    # a wall of tiny over-bright payout screens; all abstract, no numbers
    for gy in range(0, 64, 16):
        for gx in range(0, 64, 16):
            ox, oy = gx + 2, gy + 2
            d.rectangle((ox, oy, ox + 11, oy + 11), fill=CREAM, outline="#7d735a")
            d.rectangle((ox + 1, oy + 1, ox + 10, oy + 3), fill=RED)
            for yy in (oy + 5, oy + 7, oy + 9):
                d.rectangle((ox + 2, yy, ox + 9, yy), fill="#d4a64b" if yy != oy + 9 else "#7a6c4e")
            d.point((ox + 11, oy + 1), fill=WHITE)
            d.point((ox + 0, oy + 12), fill=BLACK)
    # warm lamps between screens
    for x, y in ((15, 14), (31, 14), (47, 14), (63, 14)):
        d.rectangle((x, y, x + 1, y + 1), fill=HAZ)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_freeze():
    im = Image.new("RGB", (64, 64), "#121d23")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline=STEEL2, width=2)
    d.rectangle((4, 4, 59, 59), fill="#1c2c33", outline="#34545a")
    # frozen / failed withdrawal screen: red warning bands, glitched rows
    for y, col in ((9, RED), (13, RED_D), (29, RED_D), (47, RED_D)):
        d.rectangle((7, y, 56, y + 2), fill=col)
    d.rectangle((13, 18, 50, 25), fill="#502525", outline=RED)
    d.rectangle((20, 20, 43, 22), fill=HAZ)
    for y, x0, x1, col in ((34, 8, 28, STEEL), (36, 19, 55, STEEL2),
                            (39, 8, 37, STEEL), (42, 26, 55, STEEL2),
                            (52, 10, 28, "#28454b"), (55, 16, 48, "#28454b")):
        d.rectangle((x0, y, x1, y), fill=col)
    # vertical scanline shimmer
    for x in range(5, 60, 4):
        d.point((x, 6), fill="#4d7074")
        d.point((x, 57), fill=BLACK)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_brand():
    im = Image.new("RGB", (64, 64), "#2a1b20")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline=HAZ_D, width=3)
    d.rectangle((6, 6, 57, 57), outline=RED, width=1)
    # stylised lightning bolt inside a speech/ledger frame
    bolt = [(36, 9), (21, 34), (31, 34), (25, 55), (44, 28), (34, 28), (42, 9)]
    d.polygon(bolt, fill=HAZ)
    d.line([(36, 11), (23, 33)], fill=WHITE, width=1)
    # corner pips
    for x, y in ((9, 9), (54, 9), (9, 54), (54, 54)):
        d.rectangle((x, y, x + 2, y + 2), fill=RED)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_train_sign():
    # 128x64 sign; the readable Chinese is rasterised from a system font and
    # then downscaled with nearest-neighbour so it stays pixel-styled.
    font_candidates = [Path("C:/Windows/Fonts/msyhbd.ttc"),
                       Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")]
    font_path = next((p for p in font_candidates if p.exists()), None)
    im = Image.new("RGB", (64, 32), "#102830")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 31), outline=CYAN_D, width=2)
    d.rectangle((2, 2, 61, 29), outline="#2e6b73")
    if font_path is not None:
        # draw at 4x then downsample for crisp tiny Chinese
        big = Image.new("RGB", (256, 128), "#102830")
        bd = ImageDraw.Draw(big)
        bd.rectangle((0, 0, 255, 127), outline=CYAN_D, width=6)
        bd.rectangle((10, 10, 245, 117), outline="#2e6b73", width=3)
        # two-line label fits 64x32 at 16px after downsample
        f2 = ImageFont.truetype(str(font_path), 42)
        bd.text((128, 54), "员工培训室", font=f2, fill="#bfeee7", anchor="mm")
        bd.text((128, 102), "STAFF TRAINING", font=ImageFont.load_default(), fill=HAZ, anchor="mm")
        im = big.resize((64, 32), Image.Resampling.NEAREST)
    else:
        d.rectangle((10, 10, 54, 22), fill=CYAN_D)
    return im.resize((128, 64), Image.Resampling.NEAREST)


def make_phone_sprite():
    """Small pickup sprite: student phone with a lit chat screen + red alert."""
    im = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((5, 1, 18, 22), radius=2, fill=(20, 35, 42, 255),
                        outline=(91, 196, 193, 255), width=1)
    d.rectangle((7, 4, 16, 15), fill=(36, 71, 78, 255))
    d.rectangle((8, 6, 14, 7), fill=(214, 207, 183, 255))
    d.rectangle((8, 9, 15, 10), fill=(89, 201, 196, 255))
    d.rectangle((8, 12, 13, 13), fill=(214, 207, 183, 255))
    d.rectangle((10, 18, 13, 19), fill=(89, 201, 196, 255))
    d.rectangle((15, 2, 19, 5), fill=(157, 61, 56, 255))
    d.point((17, 3), fill=(232, 226, 203, 255))
    return im


def main():
    (FLAT / "FZ1CONV.png").write_bytes(b"")
    make_conveyor().save(FLAT / "FZ1CONV.png")
    make_board().save(TEX / "FZ1BOARD.png")
    make_win().save(TEX / "FZ1WIN.png")
    make_freeze().save(TEX / "FZ1FRZ.png")
    make_brand().save(TEX / "FZ1BRAND.png")
    make_train_sign().save(TEX / "FZ1TRAINSIGN.png")
    make_phone_sprite().save(SPR / "FZPHA0.png")
    print("wrote FZ1CONV flat + FZ1BOARD/FZ1WIN/FZ1FRZ/FZ1BRAND/FZ1TRAINSIGN textures + FZPH phone sprite")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Chapter 4 finale procedural assets (lift/root/core), no real logo/textures.

Textures: FZ4ROOT (three threads braided into one trunk), FZ4LIFTCTRL
(elevator control wall), FZ4LIFT (steel car floor flat).
Sprites:  FZBT A/B/C (floor buttons 1F/2F/3F).
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "game" / "textures"
SPR = ROOT / "game" / "sprites"
TEX.mkdir(parents=True, exist_ok=True)
SPR.mkdir(parents=True, exist_ok=True)

BLUE = "#4a9ad6"
GOLD = "#dca64e"
RED = "#d45c67"
CYAN = "#67d7d4"
STEEL = "#3a4d5b"
STEEL2 = "#758893"
DARK = "#0c171e"
CREAM = "#e8e2ca"


def make_root():
    im = Image.new("RGB", (64, 64), "#0a151b")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline="#2b414c", width=2)
    # three braided strands from three corners meeting at a trunk in the centre
    for col, pts in (
        (BLUE, [(2, 6), (14, 14), (24, 28), (31, 38), (32, 62)]),
        (GOLD, [(2, 30), (12, 34), (22, 37), (31, 43), (32, 62)]),
        (RED, [(2, 56), (12, 50), (22, 46), (31, 47), (32, 62)]),
    ):
        d.line(pts, fill=col, width=4)
        d.line(pts, fill="#f1e6bd", width=1)
    # dark roots on the right side of the trunk
    for j, col in enumerate(("#223e49", "#31434a", "#50636b")):
        d.arc((31 + j * 3, 16 + j * 4, 61, 63), 270, 90, fill=col, width=3)
    # tiny nodes at the braid
    for x, y, col in ((24, 28, BLUE), (22, 37, GOLD), (22, 46, RED)):
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=CREAM)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_liftctrl():
    im = Image.new("RGB", (64, 64), "#111e27")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline=STEEL2, width=2)
    d.rectangle((4, 4, 59, 59), outline=STEEL, width=2)
    # horizontal rails and three floor indicators
    for i, (yy, col) in enumerate(((13, "#9b87c6"), (29, GOLD), (45, CYAN))):
        d.rectangle((8, yy - 5, 55, yy + 5), fill="#1d303b", outline=STEEL2)
        d.polygon([(14, yy + 3), (19, yy - 2), (24, yy + 3)], fill=col)
        d.ellipse((42, yy - 3, 48, yy + 3), fill=col)
        d.line((26, yy, 38, yy), fill=STEEL2, width=2)
    d.line((32, 0, 32, 63), fill="#0a151b", width=1)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_lift_flat():
    im = Image.new("RGB", (64, 64), "#1b2a33")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline=GOLD, width=3)
    # diamond plate / grille lines
    for x in range(-32, 80, 12):
        d.line((x, 0, x + 64, 64), fill="#263e4b", width=1)
        d.line((x, 64, x + 64, 0), fill="#263e4b", width=1)
    # hazard chevrons at the edges
    for x in range(4, 64, 12):
        d.polygon([(x, 3), (x + 5, 3), (x + 8, 7), (x + 3, 7)], fill=GOLD)
        d.polygon([(x, 60), (x + 5, 60), (x + 8, 56), (x + 3, 56)], fill=GOLD)
    # central up arrow (lift direction)
    d.polygon([(32, 18), (46, 34), (37, 34), (37, 47), (27, 47), (27, 34), (18, 34)], fill=CYAN)
    d.rectangle((27, 34, 37, 47), fill=CYAN)
    return im.resize((64, 64), Image.Resampling.NEAREST)


def make_floor(kind):
    """Distinct floor flats: L1 blue wiring, L2 gold ledger, L3 red roots."""
    im = Image.new("RGB", (64, 64))
    d = ImageDraw.Draw(im)
    if kind == 1:
        d.rectangle((0, 0, 63, 63), fill="#0d2738")
        for i in range(0, 64, 16):
            d.line((i, 0, i, 63), fill="#2a5a76")
            d.line((0, i, 63, i), fill="#2a5a76")
        for y in (8, 40):
            d.rectangle((4, y, 59, y + 3), fill="#57b8df")
        for x, y in ((8, 24), (24, 24), (40, 24), (56, 24)):
            d.rectangle((x, y, x + 5, y + 5), fill="#67d7d4")
            d.point((x + 2, y + 2), fill="#ecf7f7")
    elif kind == 2:
        # muted ledger gold: readable floor code without glare on every tile
        d.rectangle((0, 0, 63, 63), fill="#2e2921")
        for i in range(0, 64, 16):
            d.line((i, 0, i, 63), fill="#695938")
            d.line((0, i, 63, i), fill="#695938")
        for y in (6, 24, 42):
            for x in (5, 21, 37, 53):
                d.rectangle((x, y, x + 11, y + 11), fill="#9a8452", outline="#b5a376")
                d.line((x + 2, y + 3, x + 9, y + 3), fill="#463a28")
                d.line((x + 2, y + 6, x + 9, y + 6), fill="#463a28")
    else:
        d.rectangle((0, 0, 63, 63), fill="#2b1419")
        for i in range(0, 64, 16):
            d.line((i, 0, i, 63), fill="#5b252d")
            d.line((0, i, 63, i), fill="#5b252d")
        for x, col in ((8, BLUE), (24, GOLD), (40, RED)):
            d.line((x, 0, x + 12, 32, x, 63), fill=col, width=2)
        d.ellipse((28, 28, 36, 36), fill="#f0d38d")
    return im


def make_special_button(symbol, accent, up_arrow=True):
    im = Image.new("RGBA", (48, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, 45, 61), radius=5, fill="#142732", outline=STEEL2, width=2)
    d.rectangle((5, 5, 42, 15), fill="#0b151c")
    if up_arrow:
        d.polygon([(24, 6), (31, 14), (17, 14)], fill=accent)
    else:
        d.polygon([(24, 15), (31, 7), (17, 7)], fill=accent)
    d.rounded_rectangle((6, 18, 41, 55), radius=4, fill="#223946", outline=accent, width=2)
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 29)
    d.text((24, 36), symbol, font=font, fill=CREAM, anchor="mm")
    d.rectangle((8, 56, 39, 59), fill="#0b151c")
    for i in range(3):
        d.rectangle((10 + i * 9, 57, 15 + i * 9, 58), fill=accent if i < (3 if up_arrow else 1) else "#2d454f")
    return im.resize((24, 32), Image.Resampling.NEAREST)


def make_ledger_wall():
    im = Image.new("RGB", (64, 64), "#1c1a17")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline="#88734f", width=2)
    for gy in range(4, 60, 20):
        for gx in range(4, 60, 20):
            d.rectangle((gx, gy, gx + 16, gy + 15), fill="#2e2922", outline="#6f6045")
            d.rectangle((gx + 2, gy + 2, gx + 14, gy + 4), fill="#9c8657")
            for yy in (gy + 7, gy + 10):
                d.line((gx + 2, yy, gx + 13, yy), fill="#a49574")
            d.point((gx + 14, gy + 13), fill=RED)
    d.line((32, 0, 32, 63), fill="#15110d", width=1)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_floor_wall(kind):
    """Low-contrast solid wall set keyed to each lift floor.

    1 = L1 blue wiring steel, 2 = L2 warm ledger/bronze, 3 = L3 burgundy root.
    These replace the old bright-cyan FZ4CORE/FZ4PANEL wallpapers in rooms
    where the floor/ceiling is already dark and colour-coded.
    """
    im = Image.new("RGB", (64, 64))
    d = ImageDraw.Draw(im)
    if kind == 1:
        base, seam, hi, accent = "#14222c", "#0c151c", "#20323d", "#31515b"
    elif kind == 2:
        base, seam, hi, accent = "#211d17", "#14110d", "#30291d", "#6b5939"
    else:
        base, seam, hi, accent = "#20171a", "#140e11", "#2e2024", "#5a343b"
    d.rectangle((0, 0, 63, 63), fill=base)
    # four inset metal/wood panels, quiet seams; no bright full-height bars
    for gy in (2, 34):
        for gx in (2, 34):
            d.rectangle((gx, gy, gx + 27, gy + 27), fill=base, outline=hi)
            d.line((gx + 2, gy + 2, gx + 25, gy + 2), fill=accent)
            # rivets
            for rx, ry in ((gx + 3, gy + 5), (gx + 24, gy + 5),
                           (gx + 3, gy + 24), (gx + 24, gy + 24)):
                d.point((rx, ry), fill=hi)
    # one thin horizontal colour-coded conduit per panel row
    for yy in (16, 48):
        d.rectangle((4, yy, 59, yy + 1), fill=accent)
    for yy in (30, 62):
        d.line((0, yy, 63, yy), fill=seam)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_button(num, accent):
    # 2x master 48x64 -> 24x32 sprite
    im = Image.new("RGBA", (48, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, 45, 61), radius=5, fill="#142732", outline=STEEL2, width=2)
    d.rectangle((5, 5, 42, 15), fill="#0b151c")
    d.polygon([(24, 6), (31, 14), (17, 14)], fill=accent)
    d.rounded_rectangle((6, 18, 41, 55), radius=4, fill="#223946", outline=accent, width=2)
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 32)
    d.text((24, 36), str(num), font=font, fill=CREAM, anchor="mm")
    # tiny floor-light dots
    d.rectangle((8, 56, 39, 59), fill="#0b151c")
    for i in range(num):
        d.rectangle((10 + i * 9, 57, 15 + i * 9, 58), fill=accent)
    return im.resize((24, 32), Image.Resampling.NEAREST)


def main():
    make_root().save(TEX / "FZ4ROOT.png")
    make_liftctrl().save(TEX / "FZ4LIFTCTRL.png")
    make_lift_flat().save(TEX / "FZ4LIFT.png")
    make_floor(1).save(TEX / "FZ4L1F.png")
    make_floor(2).save(TEX / "FZ4L2F.png")
    make_floor(3).save(TEX / "FZ4L3F.png")
    make_ledger_wall().save(TEX / "FZ4LEDG.png")
    make_floor_wall(1).save(TEX / "FZ4W1.png")
    make_floor_wall(2).save(TEX / "FZ4W2.png")
    make_floor_wall(3).save(TEX / "FZ4W3.png")
    make_button(1, CYAN).save(SPR / "FZBTA0.png")
    make_button(2, BLUE).save(SPR / "FZBTB0.png")
    make_button(3, GOLD).save(SPR / "FZBTC0.png")
    make_special_button("C", RED, True).save(SPR / "FZBTD0.png")
    make_special_button("D", CYAN, False).save(SPR / "FZBTE0.png")
    print("wrote FZ4ROOT/FZ4LIFTCTRL/FZ4LIFT/FZ4L1F/FZ4L2F/FZ4L3F/FZ4LEDG + FZBT A-E lift buttons")


if __name__ == "__main__":
    main()

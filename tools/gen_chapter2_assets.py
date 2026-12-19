#!/usr/bin/env python3
"""Chapter 2 "装备黑市" procedural wall textures (128x128, pixel art).

No external downloads. Re-run after editing a pattern; then rebuild.
  FZ2PRICE   auction ledger / price-board wall (boss room)
  FZ2ESCW  official escrow shield / broken-chain motif (north stall back wall)
  FZ2PHISH   abstract phishing login screen wall (north-east stall)
  FZ2LIVE    over-lit livestream/stall awnings (east stall)
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "game" / "textures"
SPR = ROOT / "game" / "sprites"
TEX.mkdir(parents=True, exist_ok=True)
SPR.mkdir(parents=True, exist_ok=True)

DARK = "#141f27"
PANEL = "#1c303a"
STEEL = "#314a55"
STEEL2 = "#506a75"
GOLD = "#dfa64b"
GOLD_D = "#775322"
CYAN = "#59c8c9"
CYAN_D = "#20585d"
GREEN = "#73d9a2"
RED = "#c94b54"
RED_D = "#65272c"
CREAM = "#d9d0b7"
PURPLE = "#6c4b85"
WHITE = "#edf1e7"


def make_price():
    im = Image.new("RGB", (64, 64), DARK)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline=STEEL, width=2)
    d.rectangle((3, 3, 60, 9), fill=GOLD_D)
    d.rectangle((6, 5, 25, 6), fill=GOLD)
    # four ledger cards with fake price bars and red "sold" stamps
    for gy in (14, 39):
        for gx in (5, 34):
            d.rectangle((gx, gy, gx + 25, gy + 19), fill=CREAM, outline="#706955")
            d.rectangle((gx + 2, gy + 3, gx + 18, gy + 4), fill=RED_D)
            for yy in (gy + 7, gy + 10, gy + 13, gy + 16):
                d.rectangle((gx + 2, yy, gx + 21 - (yy - gy) // 3, yy), fill="#7d735f")
            # diagonal sale slash
            d.line((gx + 14, gy + 8, gx + 23, gy + 17), fill=RED, width=2)
    # hanging price tags along the top
    for x in (8, 22, 36, 50):
        d.polygon([(x, 1), (x + 5, 1), (x + 3, 5)], fill=GOLD)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_escrow():
    im = Image.new("RGB", (64, 64), DARK)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), fill=PANEL, outline=CYAN_D, width=2)
    # vertical steel ribs behind the shield
    for x in range(4, 64, 8):
        d.line((x, 3, x, 60), fill="#182a35")
    # shield outline, check mark, broken-chain icon on the right
    shield = [(32, 5), (53, 12), (50, 36), (32, 57), (14, 36), (11, 12)]
    d.polygon(shield, fill="#163d49", outline=CYAN)
    d.line(shield + [shield[0]], fill=CYAN, width=2)
    d.line((20, 31, 29, 40, 45, 22), fill=GREEN, width=4)
    # red broken-chain ends inside the shield's chest
    d.arc((24, 44, 36, 53), 200, 340, fill=RED, width=2)
    d.arc((41, 44, 53, 53), 200, 340, fill=RED, width=2)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_phish():
    im = Image.new("RGB", (64, 64), "#1a1828")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 63, 63), outline=PURPLE, width=2)
    # a repeated fake login panel: address bar, password dots, red alert
    for gy in (4, 35):
        d.rectangle((4, gy, 59, gy + 26), fill="#242238", outline="#6a5680")
        d.rectangle((8, gy + 4, 54, gy + 9), fill="#10151d")
        d.rectangle((10, gy + 6, 40 + gy // 8, gy + 7), fill=CYAN)
        d.rectangle((8, gy + 12, 54, gy + 19), fill="#10151d")
        for x in range(12, 46, 6):
            d.ellipse((x, gy + 14, x + 3, gy + 17), fill=CREAM)
        d.polygon([(47, gy + 12), (54, gy + 19), (47, gy + 21)], fill=GOLD)
        d.polygon([(46, gy + 12), (51, gy + 19), (46, gy + 19)], fill=RED)
        # hook (phishing) arrow over the panel
        d.arc((3, gy - 1, 16, gy + 12), 180, 360, fill=RED, width=2)
        d.line((11, gy + 6, 11, gy + 10), fill=RED, width=2)
    # scanline dots
    for y in (33, 65):
        for x in range(4, 63, 6):
            d.point((x, y - 2), fill=PURPLE)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_live():
    im = Image.new("RGB", (64, 64), "#201c24")
    d = ImageDraw.Draw(im)
    # awning stripes across the top and bottom
    for y0 in (0, 55):
        for x in range(-8, 72, 16):
            d.polygon([(x, y0), (x + 8, y0), (x + 14, y0 + 8), (x + 6, y0 + 8)], fill=GOLD_D)
            d.polygon([(x + 8, y0), (x + 16, y0), (x + 22, y0 + 8), (x + 14, y0 + 8)], fill=STEEL)
    # ring light + phone on a tripod: staged "livestream" still life
    d.ellipse((21, 13, 43, 35), outline=GOLD, width=3)
    d.ellipse((26, 18, 38, 30), fill="#151e24")
    d.rectangle((28, 36, 36, 50), fill=STEEL, outline=CYAN_D)
    d.rectangle((29, 38, 35, 46), fill="#3d7f8c")
    d.line((32, 35, 32, 50), fill=STEEL2, width=2)
    d.polygon([(24, 51), (40, 51), (43, 55), (21, 55)], fill=STEEL)
    # red ON AIR lamp without text
    d.rectangle((4, 24, 7, 43), fill=RED)
    d.point((5, 26), fill=WHITE)
    # little sparkle/dots
    for x, y in ((9, 16), (50, 18), (55, 31), (10, 48), (50, 47)):
        d.rectangle((x, y, x + 1, y + 1), fill=CYAN)
    return im.resize((128, 128), Image.Resampling.NEAREST)


def make_anchor_sprites():
    """Four non-blocking auction floor-lamp / number paddle markers (1..4).

    They stand at the boss teleport anchors and must not collide with the
    player or the teleported boss; the actors are +NOBLOCKMAP.  Drawn at
    2x (96x112) then reduced to a 48x56 pixel sprite.
    """
    font_path = Path("C:/Windows/Fonts/arialbd.ttf")
    accents = ["#e0a850", "#59c8c9", "#73d9a2", "#c478d0"]
    bases = ["FZTA", "FZTB", "FZTC", "FZTD"]
    for num, (base, accent) in enumerate(zip(bases, accents), 1):
        im = Image.new("RGBA", (96, 112), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        # soft glow behind the lamp head
        for r, a in ((42, 42), (34, 64), (27, 95)):
            d.ellipse((48 - r, 32 - r, 48 + r, 32 + r), fill=(24, 32, 38, a))
        # floor base ring / auction floor pad
        d.ellipse((12, 90, 84, 110), outline=(224, 166, 75, 255), width=4)
        d.ellipse((20, 94, 76, 106), fill=(112, 44, 42, 230), outline=(255, 236, 190, 230), width=2)
        # pole + brace
        d.rectangle((44, 58, 52, 98), fill=(34, 52, 60, 255), outline=(89, 126, 138, 255), width=2)
        d.polygon([(32, 94), (64, 94), (72, 100), (24, 100)], fill=(32, 46, 54, 255), outline=(80, 110, 120, 255))
        # lamp head / number paddle
        d.ellipse((17, 5, 79, 65), fill=(16, 28, 35, 255), outline=(224, 166, 75, 255), width=4)
        d.ellipse((23, 11, 73, 59), fill=(22, 46, 54, 255), outline=accent, width=5)
        # little auction paddle handle on the left edge
        d.polygon([(17, 34), (28, 27), (33, 39), (22, 46)], fill=(201, 75, 84, 255),
                  outline=(255, 225, 190, 255))
        # number 1..4, big and white so it is readable without colour
        font = ImageFont.truetype(str(font_path), 36) if font_path.exists() else ImageFont.load_default()
        d.text((48, 36), str(num), font=font, fill=(248, 248, 232, 255), anchor="mm",
               stroke_width=2, stroke_fill=(10, 18, 24, 255))
        # tiny light dots around the rim (bright)
        for x, y in ((48, 10), (27, 26), (69, 26), (30, 50), (66, 50)):
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 239, 190, 255))
        im = im.resize((48, 56), Image.Resampling.NEAREST)
        im.save(SPR / f"{base}A0.png")


def main():
    make_price().save(TEX / "FZ2PRICE.png")
    make_escrow().save(TEX / "FZ2ESCW.png")
    make_phish().save(TEX / "FZ2PHISH.png")
    make_live().save(TEX / "FZ2LIVE.png")
    make_anchor_sprites()
    print("wrote FZ2PRICE/FZ2ESCW/FZ2PHISH/FZ2LIVE textures + FZTA..FZTD anchor sprites")


if __name__ == "__main__":
    main()

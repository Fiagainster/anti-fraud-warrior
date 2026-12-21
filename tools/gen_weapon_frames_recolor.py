#!/usr/bin/env python3
"""Re-skin the first-person pistol over the IWAD frame composition.

Why over the original frames: the first-person perspective is the one thing
AI keeps getting wrong (it draws a side view that reads as "gun pointing
left" at the bottom of the screen). The IWAD PISG frames are the safe
skeleton; this script keeps their alpha silhouette / canvas / recoil timing
and replaces the rendered colours with the game's own pixel palette:

    hand  -> dark tactical glove + teal wrist band
    gun   -> gunmetal + orange hazard stripes + cyan data strip + red muzzle

It is a re-skin, not a new drawing: shapes stay IWAD-derived (BSD-3-Clause,
credited in assets_src/CREDITS.md), colours/details are ours.

    python tools/gen_weapon_frames.py            # pistol
    python tools/gen_weapon_frames.py --preview  # also write _staging/weapon_preview.png
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from fix_offsets import desired_offset, rewrite  # noqa: E402
SRC = ROOT / "source/freedoom/sprites"
OUT = ROOT / "game/sprites"
PREVIEW = ROOT / "_staging/weapon_preview.png"

# pistol frames used by FZPistol (A/B/C/B); D/E are extra recoil/return poses
PISTOL = {
    "a": ("pisga0", (82, 92)),
    "b": ("pisgb0", (82, 96)),
    "c": ("pisgc0", (84, 100)),
    "d": ("pisgd0", (84, 106)),
    "e": ("pisge0", (86, 120)),
}
SHOTGUN = {
    "a": ("shtga0", (67, 62)),
    "b": ("shtgb0", (88, 128)),
    "c": ("shtgc0", (93, 143)),
    "d": ("shtgd0", (108, 129)),
}
CHAINGUN = {
    "a": ("chgga0", (106, 51)),
    "b": ("chggb0", (106, 47)),
}
PLASMA = {
    "a": ("plsga0", (122, 64)),
    "b": ("plsgb0", (117, 70)),
}
TABLES = {"pistol": PISTOL, "shotgun": SHOTGUN,
          "chaingun": CHAINGUN, "plasma": PLASMA}
SEAL = (224, 224, 210)
STAMP = (190, 42, 38)

GLOVE = [(20, 22, 27), (38, 36, 38), (62, 54, 50), (92, 80, 68)]
BAND = [(20, 88, 84), (36, 136, 124)]
GUN = [(24, 30, 40), (50, 60, 74), (88, 102, 121), (144, 161, 180)]
ORANGE = [(126, 82, 38), (180, 124, 56), (218, 170, 92)]
CYAN = [(25, 84, 92), (44, 150, 142)]
RED = [(164, 38, 34), (228, 66, 52), (250, 146, 112)]
GREEN = [(38, 104, 52), (78, 158, 84), (138, 212, 132)]


def pick(pal, lum: float) -> tuple[int, int, int]:
    i = 0 if lum < 55 else 1 if lum < 100 else 2 if lum < 155 else 3
    i = min(i, len(pal) - 1)
    return pal[i]


def is_hand(r: int, g: int, b: int) -> bool:
    # IWAD hand is warm brown; gun is neutral grey; muzzle lights are red.
    return r > g > b and (r - b) > 18 and g > 35 and not (r > 150 and g < 80)


def recolor(path: Path, frame: str, kind: str = "pistol") -> Image.Image:
    src = Image.open(path).convert("RGBA")
    px = src.load()
    w, h = src.size
    # Spatial split, not colour matching: the IWAD hand is a large warm mass
    # at the bottom, the gun a neutral mass above it. Colour-based separation
    # merged the two in shadows and read as one blob. Cut at 58% of the
    # opaque bbox; everything below is glove, everything above is gun.
    bbox = src.getbbox()
    y0, y1 = (bbox[1], bbox[3]) if bbox else (0, h)
    cut = y0 + int((y1 - y0) * 0.58)
    band0 = cut + int((y1 - cut) * 0.25)
    band1 = cut + int((y1 - cut) * 0.45)
    gun_pts = [(x, y) for y in range(y0, cut) for x in range(w) if px[x, y][3]]
    gy0 = y0
    gy1 = cut
    gx0 = min((p[0] for p in gun_pts), default=0)
    gx1 = max((p[0] for p in gun_pts), default=w - 1)
    gh = max(1, gy1 - gy0)

    # All four weapons share the same dark gunmetal palette. The weapon's
    # identity comes from its silhouette and a small recessed accent, not
    # from replacing every opaque pixel with a neon hue. In particular,
    # plasma keeps the same steel body as the other guns and only its
    # induction coils are green; this stops the gun melting into the floor.
    gun_pal = GUN
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            lum = (r + g + b) / 3.0
            if y >= cut:
                if band0 <= y <= band1:
                    c = BAND[1] if lum > 110 else BAND[0]
                else:
                    c = pick(GLOVE, lum)
            else:
                c = pick(gun_pal, lum)
                ny = (y - gy0) / float(gh)
                nx = (x - gx0) / float(max(1, gx1 - gx0))
                # Recessed hazard plate: a short strip on the housing, not
                # a full-width glowing band that erases the gun's volume.
                if kind != "plasma" and 0.16 <= ny <= 0.20 and 0.24 <= nx <= 0.70:
                    c = ORANGE[1] if lum > 88 else ORANGE[0]
                # Small status display on the right side of the gun.
                if kind != "plasma" and 0.60 <= nx <= 0.68 and 0.34 <= ny <= 0.54:
                    c = CYAN[1] if (y // 3 + x // 5) % 4 == 0 else CYAN[0]
                # shotgun: white tamper seal with red stamps
                if kind == "shotgun" and 0.30 <= ny <= 0.38 and 0.18 <= nx <= 0.82:
                    c = STAMP if (x // 4) % 5 == 0 else SEAL
                # plasma: three glowing induction coils along the housing
                if kind == "plasma" and 0.20 <= ny <= 0.27 and 0.30 <= nx <= 0.72:
                    c = GREEN[1] if (x // 5) % 3 else GREEN[0]
                if kind == "plasma" and 0.44 <= ny <= 0.50 and 0.33 <= nx <= 0.68:
                    c = GREEN[2] if lum > 122 else GREEN[0]
                # chaingun: extra orange band around the rotating cluster
                if kind == "chaingun" and 0.30 <= ny <= 0.34 and 0.26 <= nx <= 0.72:
                    c = ORANGE[0]
                # red muzzle / sight at the top centre
                if ny <= 0.07 and 0.38 <= nx <= 0.62:
                    c = RED[1] if lum > 70 else RED[0]
            px[x, y] = (c[0], c[1], c[2], a)

    # Restrained material rim: 1px dark steel / warm leather edge only. The
    # old cool-white full-body outline read as a neon filter and erased the
    # shading between adjacent parts.
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            edge = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if xx < 0 or yy < 0 or xx >= w or yy >= h or px[xx, yy][3] == 0:
                    edge = True
                    break
            if not edge:
                continue
            if y >= cut:
                px[x, y] = (72, 58, 48, a)  # warm leather rim
            else:
                px[x, y] = (78, 94, 112, a)  # subdued steel rim

    # A small bright muzzle flash on the firing frame (B), does not alter the
    # silhouette: a few pixels just above the muzzle.
    if frame == "b" or (kind == "shotgun" and frame in ("b", "c")):
        flash = ((0, 0, (205, 238, 160)), (1, 0, GREEN[2]), (-1, 0, GREEN[2]),
                 (0, -1, GREEN[1]), (0, 1, GREEN[1])) if kind == "plasma" else \
                ((0, 0, RED[2]), (1, 0, RED[1]), (-1, 0, RED[1]),
                 (0, -1, RED[1]), (0, 1, ORANGE[2]))
        mx = gx0 + int((gx1 - gx0) * 0.50)
        my = max(0, gy0)
        for dx, dy, c in flash:
            xx, yy = mx + dx, my + dy
            if 0 <= xx < w and 0 <= yy < h:
                px[xx, yy] = (*c, 255)
    return src


def place(im: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Put the cropped IWAD frame back on its original canvas, bottom-centred,
    so the gun keeps the original on-screen size instead of shrinking."""
    cw, ch = size
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    canvas.alpha_composite(im, ((cw - im.width) // 2, ch - im.height))
    return canvas


def preview(images: list[tuple[str, Image.Image]]) -> None:
    W, H = 320 * len(images), 200
    canvas = Image.new("RGB", (W, H), (18, 20, 24))
    d = ImageDraw.Draw(canvas)
    for i, (name, im) in enumerate(images):
        ox = i * 320
        d.line([(ox, 148), (ox + 319, 148)], fill=(220, 160, 80), width=1)
        # bottom of the weapon sits on row 148
        x = ox + (320 - im.width) // 2
        y = 148 - im.height
        canvas.paste(im, (x, y), im)
        d.text((ox + 4, 4), name, fill=(220, 220, 220))
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(PREVIEW)
    print("preview ->", PREVIEW)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--weapon", choices=sorted(TABLES), default="pistol")
    ap.add_argument("--shotgun", action="store_true", help="legacy alias")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    imgs = []
    weapon = "shotgun" if args.shotgun else args.weapon
    table = TABLES[weapon]
    kind = weapon
    for frame, (name, size) in table.items():
        src = SRC / (name + ".png")
        if not src.exists():
            raise SystemExit("missing " + str(src))
        im = place(recolor(src, frame, kind), size)
        dst = OUT / (name.upper() + ".png")
        im.save(dst)
        # PIL has no idea about Doom's anchor, so saving drops the PNG's grAb
        # chunk. Without it UZDoom falls back to (0,0) and draws the weapon
        # flush against the top-left corner instead of in front of the player.
        # The pistol frames had it (an older fix_offsets pass), the shotgun
        # frames regenerated by this script did not - that is exactly the
        # "shotgun floated to the top-left, pistol was fine" bug.
        hotx, hoty = desired_offset(name[:4].upper(), im.width, im.height)
        rewrite(dst, hotx, hoty, backup=False)
        imgs.append((dst.name, im))
        print(dst.name, im.size, "anchor", hotx, hoty)
    if args.preview:
        preview(imgs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

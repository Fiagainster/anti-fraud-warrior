#!/usr/bin/env python3
"""Original pixel FX for the Weaver's sealed web shield.

These are intentionally tiny 1:1 pixel drawings (not AI upscales): a rotating
set of broken rings and radial threads drawn in the same place on the same
144x144 canvas. The actor is spawned at the Weaver's feet with bottom anchor,
so the web wraps around the existing 96x120 sprite without replacing it.

    python tools/gen_weaver_shield_fx.py

Writes game/sprites/FZSHA0.png ... FZSHM0.png, and copies the six shatter
frames to game/graphics/FZBRK0..5.png for the screen-centred HUD burst
(the player is at a tower when the shield breaks, often not facing the boss).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from fix_offsets import rewrite  # noqa: E402

OUT = ROOT / "game" / "sprites"
UI_OUT = ROOT / "game" / "graphics"
W = H = 144
CX, CY = 72, 68

CORE = (25, 118, 146, 210)
MAIN = (48, 178, 198, 230)
HIGH = (150, 238, 235, 255)
PALE = (220, 255, 250, 255)
AMBER = (196, 120, 42, 225)
AMBER_HI = (255, 196, 88, 255)
AMBER_LOW = (120, 72, 30, 190)


def canvas():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def ellipse(d, k, col, width=1, cy=CY):
    rx, ry = 64 * k, 59 * k
    d.ellipse((CX - rx, cy - ry, CX + rx, cy + ry), outline=col, width=width)


def thread(d, ang, r0, r1, col, width=1, cy=CY):
    a = math.radians(ang)
    p0 = (CX + math.cos(a) * 64 * r0, cy + math.sin(a) * 59 * r0)
    p1 = (CX + math.cos(a) * 64 * r1, cy + math.sin(a) * 59 * r1)
    d.line((p0[0], p0[1], p1[0], p1[1]), fill=col, width=width)


def node(d, ang, k, col, cy=CY):
    a = math.radians(ang)
    x = CX + math.cos(a) * 64 * k
    y = cy + math.sin(a) * 59 * k
    d.rectangle((round(x) - 1, round(y) - 1, round(x) + 1, round(y) + 1), fill=col)


def web(scale, col, hi, cy=CY, torn=False, nodes=True):
    """One hand-placed web frame; asymmetrical gaps keep it from looking CAD."""
    im = canvas()
    d = ImageDraw.Draw(im)
    for i, k in enumerate((0.34, 0.64, 0.96)):
        if k > scale + 0.001:
            continue
        # Draw the ring as short arcs so a few threads are visibly broken.
        a0 = -90 + (i * 11)
        for j in range(9):
            start = a0 + j * 40
            end = start + 34
            if torn and (j + i) % 3 == 0:
                continue
            box = (CX - 64 * k, cy - 59 * k, CX + 64 * k, cy + 59 * k)
            d.arc(box, start, end, fill=hi if (j + i) % 4 == 0 else col, width=1)
    # 12 radial threads, with alternating tones; outside them the silhouette
    # stays open so the Weaver's mask and red eye remain readable.
    for j in range(12):
        ang = -90 + j * 30 + 4
        inner = 0.15 if j % 3 else 0.32
        mid = 0.58
        top = scale
        if top > 0.4:
            thread(d, ang, inner, mid, CORE)
        if top > 0.7:
            thread(d, ang, mid, top, MAIN if j % 2 else col)
        if nodes and top >= 0.9 and j % 2 == 1:
            node(d, ang, 0.64, hi, cy)
    # A loose centre knot, not a filled disc.
    d.ellipse((CX - 8, cy - 7, CX + 8, cy + 7), outline=col, width=1)
    d.line((CX - 4, cy, CX + 4, cy), fill=col)
    d.line((CX, cy - 4, CX, cy + 4), fill=col)
    return im


SHARDS = (
    (-166, 0.88, 0.47, 1), (-144, 0.82, 0.65, 1), (-118, 0.93, 0.38, 1),
    (-96, 0.80, 0.55, 1), (-72, 0.96, 0.50, 1), (-46, 0.84, 0.40, 1),
    (-21, 0.90, 0.56, 1), (8, 0.80, 0.48, 1), (31, 0.94, 0.38, 1),
    (57, 0.86, 0.52, 1), (83, 0.82, 0.64, 1), (111, 0.92, 0.45, 1),
    (137, 0.85, 0.55, 1), (161, 0.91, 0.37, 1), (185, 0.83, 0.58, 1),
)


def polar(ang, rr, cy=CY):
    a = math.radians(ang)
    return (CX + math.cos(a) * 64 * rr, cy + math.sin(a) * 59 * rr)


def panel(d, ang, r0, r1, half, fill, edge, cy=CY):
    """A whole curved sector of web, not an outline."""
    outer = [polar(ang + (-half + 2 * half * i / 5), r1, cy) for i in range(6)]
    inner = [polar(ang + (half - 2 * half * i / 5), r0, cy) for i in range(6)]
    d.polygon(outer + inner, fill=fill)
    d.line(outer, fill=edge, width=1)
    d.line(inner, fill=edge, width=1)
    d.line((outer[0], inner[0]), fill=edge, width=1)
    d.line((outer[-1], inner[-1]), fill=edge, width=1)


def burst(stage):
    """0 = crack/flash; 1..3 = big web sectors fly out; 4..5 = small sparks."""
    im = canvas()
    d = ImageDraw.Draw(im)
    if stage == 0:
        # Still recognisable as the woven shield, but cut by a bright white
        # star and broken arcs: this is already a break, not a full ring.
        for j in range(8):
            start = -90 + j * 45
            box = (CX - 62, CY - 57, CX + 62, CY + 57)
            d.arc(box, start + 6, start + 32, fill=PALE, width=2)
        for j in range(8):
            ang = -90 + j * 45 + 8
            if j % 2 == 0:
                thread(d, ang, 0.18, 0.96, PALE, 2)
            else:
                thread(d, ang, 0.36, 0.91, HIGH, 1)
        for ang, rr in ((-90, .51), (-36, .40), (18, .49), (72, .38),
                        (126, .47), (180, .36), (232, .46)):
            p = polar(ang, rr)
            d.line((CX, CY, p[0], p[1]), fill=PALE, width=2)
        return im
    if stage <= 3:
        # 8 solid sector pieces separate from the boss, drift outward and get
        # sparser. At stage 1 the dark hole in the middle is unmistakable.
        cols = ((86, 222, 236, 185), (56, 151, 178, 155), (124, 100, 55, 130))
        edges = (PALE, HIGH, AMBER_HI)
        radii = ((0.50, 0.94, 9.0), (0.66, 1.09, 8.0), (0.82, 1.13, 6.5))
        shifts = (0, 7, 14)
        skip = ((), (1, 5), (0, 2, 4, 6, 7))
        r0, r1, half = radii[stage - 1]
        for j in range(8):
            if j in skip[stage - 1]:
                continue
            panel(d, -82 + j * 45 + shifts[stage - 1] + (3 if j % 3 else -2),
                  r0, r1, half + (1.5 if j % 2 else 0),
                  cols[stage - 1], edges[stage - 1])
        if stage == 1:
            for j in (0, 2, 3, 6):
                p = polar(-82 + j * 45 + 3, 0.74)
                d.rectangle((p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1), fill=PALE)
        return im
    # last two frames: tiny amber threads and sparks, already far from boss.
    bits = ((108, 0.88, 0.08), (222, 0.84, 0.07), (332, 0.92, 0.09),
            (42, 0.80, 0.06), (185, 0.98, 0.07), (280, 0.78, 0.06))
    take = 6 if stage == 4 else 3
    cols = (AMBER_HI, AMBER, AMBER_LOW)
    for i, (ang, rr, length) in enumerate(bits[:take]):
        thread(d, ang + (stage - 4) * 5, rr, rr + length, cols[i % 3],
               2 if stage == 4 else 1)
        if stage == 4:
            p = polar(ang + (stage - 4) * 5, rr + length)
            d.rectangle((p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1), fill=cols[i % 3])
    return im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    frames = {
        "A": web(0.42, CORE, MAIN, nodes=False),
        "B": web(0.72, MAIN, HIGH, nodes=False),
        "C": web(0.96, MAIN, HIGH, nodes=True),
        "D": web(0.96, MAIN, PALE, nodes=True),
        "E": web(0.94, CORE, HIGH, nodes=True),
        "F": web(0.90, AMBER, AMBER_HI, nodes=True, torn=True),
        "G": web(0.68, AMBER_LOW, AMBER_HI, nodes=False, torn=True),
        "H": burst(0),
        "I": burst(1),
        "J": burst(2),
        "K": burst(3),
        "L": burst(4),
        "M": burst(5),
    }
    for letter, im in frames.items():
        dst = OUT / f"FZSH{letter}0.png"
        im.save(dst)
        # bottom-centre anchor: same feet origin as the host sprite. build.py's
        # default for an unknown FZ prefix is (w//2, h), which matches this.
        rewrite(dst, W // 2, H, backup=False)
        print(dst.name, im.size)
    UI_OUT.mkdir(parents=True, exist_ok=True)
    for i, letter in enumerate("HIJKLM"):
        frames[letter].save(UI_OUT / f"FZBRK{i}.png")
    print("wrote %d shield FX frames" % len(frames))


if __name__ == "__main__":
    main()

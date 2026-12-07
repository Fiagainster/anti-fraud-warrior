#!/usr/bin/env python3
"""Recolor the remaining IWAD projectile/effect sprites into the game's
data-space language. Shapes stay original (the safest animation timing);
colours and a few signal pixels are ours.

    BAL1  DoomImpBall      -> 红包弹：深红 + 金封口
    BAL2  CacodemonBall    -> 验证码弹：紫 + 青点
    BAL7  BaronBall        -> 话术冲击：金红 + 亮芯
    PUFF  BulletPuff       -> 数据碎屑：青灰
    BLUD  blood            -> 数据残渣：青蓝

    python tools/gen_projectiles.py
    python tools/gen_projectiles.py --preview
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SPR = ROOT / "game/sprites"
SRC = ROOT / "source/freedoom/sprites"
PREVIEW = ROOT / "_staging/projectile_preview.png"

PALETTES = {
    "BAL1": [(96, 12, 22), (176, 28, 38), (246, 78, 62), (255, 210, 96)],
    "BAL2": [(34, 18, 74), (86, 52, 168), (156, 120, 244), (104, 240, 220)],
    "BAL7": [(78, 18, 18), (188, 52, 38), (252, 140, 58), (255, 232, 164)],
    "PUFF": [(34, 50, 66), (74, 124, 148), (130, 204, 214), (236, 252, 250)],
    "BLUD": [(16, 34, 52), (34, 106, 126), (74, 212, 190)],
}


def frames(name: str) -> list[Path]:
    if name == "BLUD":
        return sorted(SRC.glob("blud*.png"))
    if name == "PUFF":
        return sorted(SPR.glob("PUFF*.png"))
    return sorted(SPR.glob(name + "*.png"))


def recolor(path: Path, name: str) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    px = im.load()
    pal = PALETTES[name]
    w, h = im.size
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            lum = (r + g + b) / 3.0
            if name == "BAL1":
                c = pal[0] if lum < 55 else pal[1] if lum < 110 else pal[2]
                # gold seal near the centre
                dx, dy = (x - cx) / max(1.0, w / 2), (y - cy) / max(1.0, h / 2)
                if dx * dx + dy * dy < 0.10:
                    c = pal[3]
            elif name == "BAL2":
                c = pal[0] if lum < 55 else pal[1] if lum < 110 else pal[2]
                if lum > 140 and (x + y) % 5 == 0:
                    c = pal[3]  # verification-code dots
            elif name == "BAL7":
                c = pal[0] if lum < 55 else pal[1] if lum < 105 else pal[2]
                if lum > 180:
                    c = pal[3]
            elif name == "PUFF":
                c = pal[0] if lum < 55 else pal[1] if lum < 120 else pal[2]
                if lum > 190:
                    c = pal[3]
            else:  # BLUD
                c = pal[0] if lum < 55 else pal[1] if lum < 110 else pal[2]
            px[x, y] = (c[0], c[1], c[2], a)
    return im


def preview(images: list[tuple[str, Image.Image]]) -> None:
    cell = 80
    cols = 10
    rows = (len(images) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * cell, rows * (cell + 14)), (18, 20, 24))
    d = ImageDraw.Draw(canvas)
    for i, (name, im) in enumerate(images):
        ox = (i % cols) * cell
        oy = (i // cols) * (cell + 14)
        d.text((ox + 3, oy + 1), name, fill=(200, 200, 200))
        canvas.paste(im, (ox + (cell - im.width) // 2, oy + 14 + (cell - im.height) // 2), im)
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(PREVIEW)
    print("preview ->", PREVIEW)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    args = ap.parse_args()
    imgs = []
    for name in ("BAL1", "BAL2", "BAL7", "PUFF", "BLUD"):
        for src in frames(name):
            # BLUD comes from source/ with lowercase names; output to game/sprites
            out = SPR / (src.stem.upper() + ".png")
            im = recolor(src, name)
            im.save(out)
            imgs.append((out.name, im))
            print(out.name, im.size)
    if args.preview:
        preview(imgs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

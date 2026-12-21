#!/usr/bin/env python3
"""Build the original anti-fraud first-person tool sprites.

2026-12-21: the old Freedoom-silhouette recolour (kept as
gen_weapon_frames_recolor.py for history) is replaced by four original
first-person designs:

  FZPistol   证据链   —— evidence-chain field scanner (chain-link LCD,
                         evidence label with red seal, optical probe)
  FZShotgun  反诈喇叭 —— battered cream bullhorn with red rim and
                         exclamation badge, orange push-to-talk button
  FZChaingun 连环举报 —— rotary cluster of four small red-orange siren
                         horns and a curling strip of report receipts
  FZPlasma   净网脉冲 —— fork-shaped net-purifier emitter, glass tube
                         with lightning coil, shield/tick dial

The raw images were generated once with Volcengine Ark/Seedream
(art/weapons/raw/*_af1.jpg; prompts stored next to them). This script only
does reproducible production: flood-fill the white paper background, crop,
shrink to the real 320x200 sprite footprint, quantise to 36 colours, add a
dark 1px rim, then build the recoil/feedback frames from the SAME master.
No network or API key is needed to regenerate the game sprites.

Frame canvases are intentionally uniform per tool. Recoil is an upward shift
inside the canvas, so the bottom-anchored sprite rises toward the crosshair.
The feedback dots / sound-wave arcs / spark marks are drawn here, not by AI.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from fix_offsets import desired_offset, rewrite  # noqa: E402

RAW = ROOT / "art" / "weapons" / "raw"
OUT = ROOT / "game" / "sprites"
PREVIEW = ROOT / "_staging" / "weapon_preview.png"
# Freedoom's old muzzle flashes. Even with the custom Flash state, the
# engine's refire path can keep the parent weapon's default flash state;
# blank overrides in our later-loaded pk3 make that fallback invisible.
LEGACY_FLASH_OVERRIDES = ("PISFA0.png", "SHTFA0.png", "SHTFB0.png")

# base (w,h) is the visible master. Each frame is a pose `(rise, tilt_deg, dx)`:
#   * the glove/forearm bottom stays pinned to the bottom row — recoil is done
#     by stretching upward from that anchor and rotating around the wrist;
#   * no frame is a raw bitmap translation, so the hand can never lift off;
#   * different tools have different motion: pistol kick+settle, megaphone
#     kick-swerve-recover, report siren 6-phase rotation, purifier charge pulse.
# 2026-12-22 用户实机反馈：道具本体太小、握持的手反而抢眼，且原来还有
# 拳头攻击方式作对照。四件母版统一放大约1.36倍，后坐位移同比放大；
# 武器底边锚点由虚拟行148下移到170，多出的下沿沉到HUD后。放大后的
# 可见顶端仍在y≈80–97附近，不会顶到准星，但本体更饱满、手被挡掉。
SPEC = {
    "pistol": {
        "prefix": "PISG", "base": (87, 92),
        "frames": {
            "a": (0, 0, 0),       # ready
            "b": (11, -0.8, 0),   # scan pulse: short straight-back kick
            "c": (4, 0.45, 0),    # spring settles through neutral
            "d": (19, -0.25, 0),  # peak rise (follow-through), still forward
            "e": (1, 0.3, 0),     # damped return, no sideways drift
        },
        "labels": "证据链取证终端",
    },
    "shotgun": {
        "prefix": "SHTG", "base": (74, 87),
        "frames": {
            "a": (0, 0, 0),       # ready
            "b": (12, -1.0, 0),   # broadcast pulse: brief upward recoil
            "c": (5, 0.6, 0),     # damped return through neutral
            "d": (3, 0.25, 0),    # tiny overshoot before settling
        },
        "labels": "反诈喇叭",
    },
    "chaingun": {
        # 2026-12-22 第二轮：1.36倍+底边144实机太挡视线；收至约1.25倍，
        # 底边改为160（见 fix_offsets.WEAPON_BOTTOM_ROWS）放低但不消失。
        "prefix": "CHGG", "base": (102, 70),
        "frames": {
            "a": (0, 0, 0), "b": (3, -0.5, 0), "c": (5, 0.45, 0),
            "d": (4, 0.8, 0), "e": (1, 0.3, 0), "f": (0, -0.35, 0),
        },
        "labels": "连环举报阵列",
    },
    "plasma": {
        "prefix": "PLSG", "base": (68, 87),
        "frames": {
            "a": (0, 0, 0),       # idle / charge
            "b": (7, -0.8, 0),    # capacitor dump: short upward kick
            "c": (11, 0.25, 0),   # rises while coils glow, stays on-axis
            "d": (3, 0.5, 0),     # releases back down through neutral
            "e": (0, -0.25, 0),   # settling hum
        },
        "labels": "净网脉冲净化器",
    },
}

INK = (12, 16, 20)
WHITE = (250, 249, 235)
CYAN = (152, 247, 231)
AMBER = (255, 193, 89)
GREEN = (189, 244, 123)
RED = (255, 122, 77)


def load_master(name: str, base: tuple[int, int]) -> tuple[Image.Image, tuple[float, float]]:
    """Return the RGBA master at final pixels, plus its raw crop origin/scale."""
    raw = Image.open(RAW / f"{name}_af1.jpg").convert("RGB")
    w, h = raw.size
    work = raw.copy()
    # Flood fill only the background connected to the paper edge, so white
    # LCD highlights / specular pixels INSIDE the device stay opaque.
    for xy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 5)):
        if min(work.getpixel(xy)) > 210:
            ImageDraw.floodfill(work, xy, (255, 0, 255), thresh=30)
    a = np.array(work)
    bg = (a[:, :, 0] > 250) & (a[:, :, 1] < 6) & (a[:, :, 2] > 250)
    fg = ~bg
    ys, xs = np.where(fg)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    crop = raw.crop((x0, y0, x1, y1))
    mask = Image.fromarray((fg[y0:y1, x0:x1] * 255).astype("uint8"))
    # Trim the one-pixel pale JPEG halo (the white paper bleeds into edges).
    mask = mask.filter(ImageFilter.MinFilter(3))
    rgb = Image.composite(crop, Image.new("RGB", crop.size, (18, 22, 27)), mask)
    cw, ch = crop.size
    tw, th = base
    s = min(tw / cw, th / ch)
    nw, nh = round(cw * s), round(ch * s)
    rgb = rgb.resize((nw, nh), Image.Resampling.LANCZOS)
    mask = mask.resize((nw, nh), Image.Resampling.LANCZOS)
    # 36-colour adaptive palette keeps orange seals / green tube distinct
    # while removing most JPEG micro-noise.
    q = rgb.quantize(colors=36, method=Image.Quantize.MEDIANCUT,
                     dither=Image.Dither.NONE).convert("RGB")
    arr = np.array(q)
    alpha = np.where(np.array(mask) >= 96, 255, 0).astype("uint8")
    # 1px dark rim outside the silhouette (crisp against bright floors).
    dil = Image.fromarray(alpha).filter(ImageFilter.MaxFilter(3))
    rim = (np.array(dil) > 0) & (alpha == 0)
    arr[rim] = INK
    alpha[rim] = 255
    art = Image.fromarray(np.dstack([arr, alpha]), "RGBA")
    ox, oy = (tw - nw) // 2, 0
    master = Image.new("RGBA", base, (0, 0, 0, 0))
    master.alpha_composite(art, (ox, oy))
    # Map raw-image coordinates into this final master (for effect anchors).
    return master, (x0, y0, s, ox, oy, cw, ch)


def star(d: ImageDraw.ImageDraw, x: int, y: int, col, big: bool = False) -> None:
    """Small hand-placed 1px glint/impact mark (not an antialiased dot)."""
    d.point((x, y), fill=WHITE)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        d.point((x + dx, y + dy), fill=col)
    if big:
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            d.point((x + dx, y + dy), fill=col)


def boost_hues(im: Image.Image, kind: str, amount: float) -> Image.Image:
    """Brighten already-present warm/green pixels; no global coloured rim."""
    arr = np.array(im).astype(np.float32)
    rgb = arr[:, :, :3]
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    if kind == "orange":
        m = (r > g * 1.25) & (g > b * 1.35) & (r > 85) & (arr[:, :, 3] > 0)
    elif kind == "green":
        m = (g > r * 1.05) & (g > b * 1.06) & (g > 75) & (arr[:, :, 3] > 0)
    else:
        m = (g > r * 1.10) & (b > r * 1.10) & (g > 70) & (arr[:, :, 3] > 0)
    rgb[m] = np.clip(rgb[m] * (1.0 + amount), 0, 255)
    arr[:, :, :3] = rgb
    return Image.fromarray(arr.astype("uint8"), "RGBA")


def decorate(master: Image.Image, name: str, frame: str, meta: tuple) -> Image.Image:
    """Per-frame feedback drawn from the master. Returns a base-sized RGBA."""
    im = master.copy()
    d = ImageDraw.Draw(im)
    x0, y0, s, ox, oy, cw, ch = meta

    def mp(rx: float, ry: float) -> tuple[int, int]:
        # raw coordinate -> shrunk art -> base canvas. (rx,ry relative to crop)
        return (ox + round(rx * s), oy + round(ry * s))

    firing = frame == "b"
    if name == "pistol":
        if firing:
            im = boost_hues(im, "cyan", 0.40)
            # optical scanner probe glint: centred on the round lens
            cx, cy = mp(440, 250)
            star(ImageDraw.Draw(im), cx, cy, CYAN, big=True)
            dd = ImageDraw.Draw(im)
            dd.arc((cx - 9, cy - 7, cx + 9, cy + 7), 205, 335, fill=CYAN, width=1)
            dd.arc((cx - 9, cy - 7, cx + 9, cy + 7), 25, 155, fill=(67, 156, 155), width=1)
        elif frame == "c":
            im = boost_hues(im, "cyan", 0.16)
            cx, cy = mp(440, 250)
            star(ImageDraw.Draw(im), cx, cy, (90, 200, 190))
    elif name == "shotgun":
        # The horn mouth is at the upper right of the raw crop. Broadcast
        # rings are drawn toward upper-right; more rings right after the fire
        # state (B), fewer on the settle frames (C/D).
        cx, cy = mp(510, 150)
        rings = {"b": 3, "c": 2, "d": 1}.get(frame, 0)
        if rings:
            dd = ImageDraw.Draw(im)
            for j in range(rings):
                r = 7 + j * 5
                col = (AMBER if j == 0 else (244, 226, 177) if j == 1 else (176, 117, 70))
                if frame in ("c", "d") and j > rings - 1:
                    continue
                # four arc pieces, reading as ")))" sound waves, no font
                dd.arc((cx - r, cy - r, cx + r, cy + r), -58, 30, fill=col, width=1)
                if j == 0:
                    dd.arc((cx - r, cy - r, cx + r, cy + r), 32, 58, fill=col, width=1)
            star(dd, *mp(490, 170), AMBER, big=firing)
    elif name == "chaingun":
        # One shot now shows five distinct rotary poses (A–E; F is the zero-
        # tick refire marker). On each pose a different horn speaks first, so
        # the cluster reads as circulating reports, not a single up/down bob.
        glow = {"b": 0.46, "c": 0.30, "d": 0.18, "e": 0.08}.get(frame, 0.025)
        im = boost_hues(im, "orange", glow)
        horn = {"b": 0, "c": 1, "d": 2, "e": 3}.get(frame, -1)
        if horn >= 0:
            dd = ImageDraw.Draw(im)
            centres = ((88, 96), (253, 119), (253, 276), (88, 247))
            rx, ry = centres[horn]
            x, y = mp(rx, ry)
            star(dd, x, y, AMBER, big=frame == "b")
            if frame == "b":
                for rxx, ryy in centres:
                    star(dd, *mp(rxx, ryy), AMBER)
                x, y = mp(500, 260)
                star(dd, x, y, CYAN)
    elif name == "plasma":
        # A→E charge/release: B is the white-green discharge, C holds the
        # overtravel glow, D fades, E is the suffused steady hum.
        glow = {"b": 0.48, "c": 0.30, "d": 0.14, "e": 0.05}.get(frame, 0.025)
        im = boost_hues(im, "green", glow)
        if frame in ("b", "c", "d"):
            dd = ImageDraw.Draw(im)
            # little electric motes around the glass gap, kept inside the fork
            motes = ((290, 230), (330, 170), (300, 360), (360, 310),
                     (280, 410), (350, 420))
            if frame == "c":
                motes = motes[::2]
            elif frame == "d":
                motes = motes[1::3]
            for rx, ry in motes:
                x, y = mp(rx, ry)
                star(dd, x, y, GREEN if (rx + ry) % 3 else CYAN)
            if frame != "d":
                x, y = mp(325, 285)
                dd.ellipse((x - 3, y - 7, x + 3, y + 7), outline=GREEN, width=1)
    return im


def pose_frame(base: Image.Image, rise: int, tilt: float, dx: int,
               canvas_w: int, canvas_h: int) -> Image.Image:
    """Make a recoil pose while pinning the glove to the bottom row.

    The first in-game build translated the whole bitmap upward; the bottom
    of the forearm then lifted off the HUD edge ("手都掉出去了"). Here the
    master is stretched upward from the wrist anchor, optionally tilted a
    few degrees around that same wrist pivot, and only shifted sideways by
    dx. The bottom centre stays at the canvas bottom for every frame.
    """
    w, h = base.size
    posed = base
    if rise:
        # Stretch vertically but keep the glove's bottom edge and the hand
        # contact fixed. NEAREST keeps exactly the quantised palette.
        posed = posed.resize((w, h + rise), Image.Resampling.NEAREST)
    layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    x = (canvas_w - w) // 2 + dx
    y = canvas_h - posed.height
    layer.alpha_composite(posed, (x, y))
    if abs(tilt) > 0.01:
        pivot = (canvas_w / 2.0, canvas_h - 1.0)
        layer = layer.rotate(tilt, resample=Image.Resampling.NEAREST,
                             center=pivot)
    # Hard invariant: every pose must still touch the wrist anchor row.
    bbox = layer.getbbox()
    if bbox is None or bbox[3] != canvas_h:
        raise AssertionError("pose detached from bottom anchor")
    return layer


def preview(all_frames: list[tuple[str, Image.Image]]) -> None:
    # 2026-12-22 放大后最高帧118px，预览格同步加高，避免裁掉枪顶/标题。
    max_w = max(im.width for _, im in all_frames)
    max_h = max(im.height for _, im in all_frames)
    cell_w, cell_h = max_w + 24, max_h + 48
    cols = 7
    rows = (len(all_frames) + cols - 1) // cols
    out = Image.new("RGB", (cols * cell_w, rows * cell_h), (18, 21, 26))
    d = ImageDraw.Draw(out)
    for i, (name, im) in enumerate(all_frames):
        ox, oy = (i % cols) * cell_w, (i // cols) * cell_h
        # virtual 320x200 crop around the bottom centre; camera background
        # matches the game's dark interior so the silhouette can be judged.
        d.rectangle((ox, oy + 20, ox + cell_w - 1, oy + cell_h - 1), fill=(25, 29, 35))
        x = ox + (cell_w - im.width) // 2
        y = oy + cell_h - 10 - im.height
        out.paste(im, (x, y), im)
        d.text((ox + 4, oy + 2), name[:20], fill=(220, 220, 205))
    out.save(PREVIEW)
    print("preview ->", PREVIEW, out.size)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--weapon", choices=sorted(SPEC), default=None)
    ap.add_argument("--preview", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for legacy in LEGACY_FLASH_OVERRIDES:
        dst = OUT / legacy
        blank = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
        blank.save(dst)
        rewrite(dst, *desired_offset(legacy[:4], 1, 1), backup=False)
    frames_to_show: list[tuple[str, Image.Image]] = []
    for name in ([args.weapon] if args.weapon else list(SPEC)):
        sp = SPEC[name]
        master, meta = load_master(name, sp["base"])
        up = max(p[0] for p in sp["frames"].values())
        # Side margin lets the whole tool tilt around the wrist without
        # clipping; the top margin gives the raised pose room for its arc.
        canvas_w = sp["base"][0] + 16
        canvas_h = sp["base"][1] + up + 7
        built = {}
        for frame, (rise, tilt, dx) in sp["frames"].items():
            art = decorate(master, name, frame, meta)
            built[frame] = pose_frame(art, rise, tilt, dx, canvas_w, canvas_h)
        for frame, im in built.items():
            dst = OUT / f'{sp["prefix"]}{frame.upper()}0.png'
            im.save(dst)
            hx, hy = desired_offset(sp["prefix"], im.width, im.height)
            rewrite(dst, hx, hy, backup=False)
            frames_to_show.append((f"{sp['prefix']}-{frame.upper()} {sp['labels']}", im))
            print(dst.name, im.size, "anchor", hx, hy)
    if args.preview:
        preview(frames_to_show)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

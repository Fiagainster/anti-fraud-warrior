#!/usr/bin/env python3
"""Generate the room props with Volcengine Ark (Seedream), then pixel-fit them.

  python tools/gen_props_ai.py                # all props, skip ones already done
  python tools/gen_props_ai.py --only FZQR    # one prop (iteration)
  python tools/gen_props_ai.py --force        # regenerate everything

Pipeline per prop (the same idea as the external pixelpipe, kept in-repo so the
repo stays self-sufficient):
  1. Ark text→image: one object, centred, flat light background, pixel-art sprite;
  2. key the background out (corner-flood with tolerance), autocrop;
  3. contain-fit into the prop's canvas, downscale in two steps
     (NEAREST → 8x, then LANCZOS) so the AI pixel blocks stay chunky;
  4. median-cut to 24 colours, alpha kept;
  5. write the master to art/sprites/<NAME>/A.png (hand-drawn art may overwrite
     it later — tools/gen_props.py never replaces an existing master) and the
     engine copy to game/sprites/<NAME>A0.png with the grAb anchor.

If Ark fails (no key / arrears / timeout) the prop is left alone and the
procedural placeholder from tools/gen_props.py stays in place.
"""
from __future__ import annotations

import base64
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fix_offsets  # noqa: E402  (anchor rules, single source)

ROOT = Path(__file__).resolve().parents[1]
ENV = Path(r"D:\Project\音乐美术生成\.env")
RAW = ROOT / "art" / "textures" / "ads" / "raw_props"
ART = ROOT / "art" / "sprites"
GAME = ROOT / "game" / "sprites"

ARK_BASE = "https://ark.cn-beijing.volces.com/api/v3"
ARK_MODEL = "doubao-seedream-5-0-pro-260628"

STYLE = ("single object, centered, isolated on a flat plain light-grey "
         "background, pixel art game sprite, chunky pixels, thick dark outline, "
         "16 colours, front view, no perspective, no shadow, no text, "
         "no watermark, no border")

# name: (canvas w, canvas h, prompt)
PROPS = {
    "FZQR": (28, 40, "a cheap promotional poster on a thin metal stand, white "
                     "paper with a red header band and a big black QR code square "
                     "in the middle, two small text bars underneath, " + STYLE),
    "FZAD": (32, 40, "a small red job advert banner on folding legs, white "
                     "header strip and three thick yellow text bars, a tiny "
                     "white square in the bottom corner, " + STYLE),
    "FZPO": (26, 18, "a black handheld card payment terminal with a small cyan "
                     "screen and a keypad, next to a fanned stack of payment "
                     "cards with dark magnetic stripes, " + STYLE),
    "FZLS": (28, 48, "a ring light on a tripod with a phone clamped in front of "
                     "it, white glowing ring, black stand, " + STYLE),
    "FZSF": (20, 26, "a paper seal strip pasted across a dark door panel, long "
                     "vertical white paper with two red blocks and a round red "
                     "stamp seal in the middle, " + STYLE),
    "FZSB": (28, 18, "an open script booklet lying flat, two cream pages with "
                     "rows of grey text lines, one line underlined in red, a red "
                     "pen mark, " + STYLE),
    "FZRT": (16, 12, "a red lucky-money envelope lying on the ground, bright red "
                     "with a gold band across the middle, slightly shiny, " + STYLE),
}


def _env() -> dict[str, str]:
    out: dict[str, str] = {}
    if ENV.exists():
        for line in ENV.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    for k, v in os.environ.items():
        out.setdefault(k, v)
    return out


def ark_image(prompt: str, out: Path, size: str = "1024x1024") -> None:
    key = _env().get("ARK_API_KEY")
    if not key:
        raise RuntimeError("ARK_API_KEY missing")
    body = {"model": ARK_MODEL, "prompt": prompt, "size": size,
            "response_format": "url", "watermark": False}
    import urllib.request
    req = urllib.request.Request(
        ARK_BASE + "/images/generations",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + key},
        method="POST")
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.loads(r.read().decode("utf-8"))
    items = data.get("data") or []
    if not items:
        raise RuntimeError("empty response: " + json.dumps(data)[:200])
    handle = items[0].get("url") or items[0].get("b64_json") or ""
    if not handle:
        raise RuntimeError("no image handle")
    if handle.startswith("http"):
        with urllib.request.urlopen(handle, timeout=300) as r:
            blob = r.read()
    else:
        blob = base64.b64decode(handle)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(blob)


def key_background(rgb: np.ndarray, tol: int = 26) -> np.ndarray:
    """Flood the flat background from the four corners; everything connected
    and within tolerance of the corner colour becomes transparent."""
    h, w, _ = rgb.shape
    bg = rgb[0, 0].astype(np.int16)
    near = (np.abs(rgb.astype(np.int16) - bg).max(axis=2) <= tol)
    mask = np.zeros((h, w), bool)
    stack = [(0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)]
    for y in range(0, h, 4):
        stack += [(y, 0), (y, w - 1)]
    for x in range(0, w, 4):
        stack += [(0, x), (h - 1, x)]
    while stack:
        y, x = stack.pop()
        if y < 0 or x < 0 or y >= h or x >= w or mask[y, x] or not near[y, x]:
            continue
        mask[y, x] = True
        stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    rgba = np.dstack([rgb, np.where(mask, 0, 255).astype(np.uint8)])
    return rgba


def fit(rgba: np.ndarray, tw: int, th: int) -> Image.Image:
    """Autocrop, contain-fit into (tw,th), two-step downscale, 24 colours."""
    a = rgba[:, :, 3]
    ys, xs = np.nonzero(a)
    if len(xs) == 0:
        raise RuntimeError("background key removed everything")
    crop = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    im = Image.fromarray(crop, "RGBA")
    scale = min(tw / im.width, th / im.height)
    nw = max(1, int(im.width * scale))
    nh = max(1, int(im.height * scale))
    # NEAREST up to 8x the target keeps AI pixel blocks chunky, then smooth down
    big = im.resize((nw * 8, nh * 8), Image.Resampling.NEAREST)
    small = big.resize((nw, nh), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    out.paste(small, ((tw - nw) // 2, th - nh), small)
    # RGBA only supports Fast Octree (alpha is kept); MEDIANCUT rejects RGBA.
    q = out.convert("RGBA").quantize(colors=24, method=Image.Quantize.FASTOCTREE)
    return q.convert("RGBA")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    force = "--force" in argv
    only = None
    if "--only" in argv:
        only = argv[argv.index("--only") + 1].upper()
    RAW.mkdir(parents=True, exist_ok=True)
    ok, failed = [], []
    for name, (tw, th, prompt) in PROPS.items():
        if only and name != only:
            continue
        master = ART / name / "A.png"
        if master.exists() and not force:
            print("%-6s master exists, skip" % name)
            continue
        raw = RAW / (name + ".png")
        try:
            ark_image(prompt, raw)
            im = fit(key_background(np.array(Image.open(raw).convert("RGB"))), tw, th)
            master.parent.mkdir(parents=True, exist_ok=True)
            im.save(master)
            dst = GAME / (name + "A0.png")
            im.save(dst)
            hx, hy = fix_offsets.desired_offset(name, tw, th)
            fix_offsets.rewrite(dst, hx, hy, backup=False)
            ok.append(name)
            print("%-6s AI -> %dx%d grAb=(%d,%d)" % (name, tw, th, hx, hy))
        except Exception as e:  # noqa: BLE001
            failed.append(name)
            print("%-6s FAILED (%s: %s) — keeping procedural placeholder"
                  % (name, type(e).__name__, str(e)[:140]))
    print("\nok: %s | failed: %s" % (",".join(ok) or "-", ",".join(failed) or "-"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

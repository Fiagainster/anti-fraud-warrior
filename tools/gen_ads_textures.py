#!/usr/bin/env python3
"""Generate the four "scam-site wall" textures.

  python tools/gen_ads_textures.py             # AI (Volcengine Ark/Seedream)，失败回落到程序化
  python tools/gen_ads_textures.py --procedural  # 只跑程序化像素画
  python tools/gen_ads_textures.py --force       # 已有成品也重出

为什么加这套墙：四章的墙体原本是工业科幻，房间摆件再说反诈，第一眼还是机房。
这里只加**广告墙 / 告示墙**，用在每章的起始舱（进门第一眼、没有战斗压力）——
墙自己会说话：贴满扫码海报、价目纸、告示、话术打印件。

AI 走火山引擎 Ark（模型 doubao-seedream-5-0-pro-260628），密钥从
`D:/Project/音乐美术生成/.env` 的 ARK_API_KEY 读（也可用同名环境变量）。
出图后用和 tools/gen_fz0X_textures.py 一样的接缝羽化 + 48 色量化压到 128x128。
任何一步失败（没密钥、欠费、超时、图太小）都会**自动回落**到程序化像素画，
所以这个脚本永远能出可用的占位图；美术想手画，直接用同名 PNG 覆盖即可。
"""
from __future__ import annotations

import base64
import json
import os
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ENV = Path(r"D:\Project\音乐美术生成\.env")
RAW = ROOT / "art" / "textures" / "ads" / "raw"
TEX = ROOT / "game" / "textures"

ARK_BASE = "https://ark.cn-beijing.volces.com/api/v3"
ARK_MODEL = "doubao-seedream-5-0-pro-260628"

SIZE = 128
INK = (18, 20, 26, 255)
PAPER = (216, 210, 192, 255)
PAPER_D = (160, 152, 132, 255)
PAPER_L = (238, 234, 222, 255)
RED = (150, 44, 44, 255)
RED_L = (188, 70, 62, 255)
GOLD = (235, 196, 72, 255)
GLASS = (14, 16, 22, 255)

BASES = {
    "FZ1ADS": (58, 64, 74),
    "FZ2ADS": (66, 54, 44),
    "FZ3ADS": (74, 82, 96),
    "FZ4ADS": (40, 44, 58),
}

STYLE = ("seamless tileable pixel art texture, flat orthographic, no perspective, "
         "no readable text, no logo, no watermark, muted palette, 1990s FPS game "
         "wall texture, 128x128 tile")

PROMPTS = {
    "FZ1ADS": ("wall of a cheap call-centre office plastered with taped-up paper "
               "notices, printed adverts, QR-code printouts and torn sheets, "
               "grey-blue metal panels, fluorescent light, " + STYLE),
    "FZ2ADS": ("night-market stall wall of dark tarpaulin over plywood, taped "
               "handwritten price sheets and torn paper tags, dirty browns, "
               "warm dim light, " + STYLE),
    "FZ3ADS": ("institutional notice board wall, many pinned official-looking "
               "forms and papers with red stamp seals, cold grey-blue tiles, "
               "fluorescent light, " + STYLE),
    "FZ4ADS": ("server room wall panels with printed script pages taped on them, "
               "cable conduits, cold cyan accent light, dark navy, " + STYLE),
}

FLAT_STYLE = ("seamless tileable pixel art floor texture, top-down flat "
              "orthographic, no perspective, no readable text, no logo, "
              "no watermark, muted palette, 1990s FPS game flat, 128x128 tile")

# 起始舱的地面：墙面在说"小广告"，地面得说"这是个办公室"，否则还是机房。
FLAT_PROMPTS = {
    "FZ1OFF": ("cheap office floor of grey speckled lino tiles with scuff marks "
               "and a few scattered paper scraps, " + FLAT_STYLE),
    "FZ2OFF": ("night-market ground of cracked wet concrete with oil stains and "
               "a drain grate, " + FLAT_STYLE),
    "FZ3OFF": ("institutional corridor floor of cold pale tiles with a thin dark "
               "border strip, slight dirt, " + FLAT_STYLE),
    "FZ4OFF": ("server room raised floor of dark metal plates with cable slots "
               "and cyan light seams, " + FLAT_STYLE),
}



# 章节开场插画（1280x720，铺满 intro 页背景）。只有文字讲不完的时候才用图。
INTRO_STYLE = ("cinematic pixel art key art, wide shot, dark noir tones, "
               "no readable text, no logo, no watermark, 16:9")
INTRO_PROMPTS = {
    "FZIN21": ("night market alley at night, dark tarpaulin and plywood stalls, "
               "one phone screen glowing on a counter, wet ground, " + INTRO_STYLE),
    "FZIN31": ("dark institutional corridor of a fake police station, notice "
               "boards with pinned papers, cold fluorescent light, a red door at "
               "the end, " + INTRO_STYLE),
    "FZIN41": ("interior of a dark server core tower, cables hanging like a web, "
               "cold cyan light, a chair made of server racks, " + INTRO_STYLE),
}

# ------------------------------------------------------------------ AI ----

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
    """One image from Volcengine Ark. Raises on any failure (caller falls back)."""
    key = _env().get("ARK_API_KEY")
    if not key:
        raise RuntimeError("ARK_API_KEY missing (env or %s)" % ENV)
    body = {"model": ARK_MODEL, "prompt": prompt, "size": size,
            "response_format": "url", "watermark": False}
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
        raise RuntimeError("empty response: " + json.dumps(data)[:300])
    handle = items[0].get("url") or items[0].get("b64_json") or ""
    if not handle:
        raise RuntimeError("no url/b64 in response")
    if handle.startswith("http"):
        with urllib.request.urlopen(handle, timeout=300) as r:
            blob = r.read()
    else:
        blob = base64.b64decode(handle)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(blob)


def to_tile(im: Image.Image) -> Image.Image:
    """Any size → 128x128 seamless + 48 colours (same as gen_fz0X_textures)."""
    im = im.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    a = np.array(im).astype(np.float32)
    e = 12
    for i in range(e):
        w = (i + 1) / (e + 1)
        a[:, i] = a[:, i] * w + a[:, SIZE - 1 - i] * (1 - w)
        a[:, SIZE - 1 - i] = a[:, SIZE - 1 - i] * w + a[:, i] * (1 - w)
        a[i, :] = a[i, :] * w + a[SIZE - 1 - i, :] * (1 - w)
        a[SIZE - 1 - i, :] = a[SIZE - 1 - i, :] * w + a[i, :] * (1 - w)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).quantize(
        colors=48, method=Image.MEDIANCUT).convert("RGB")


# ----------------------------------------------------------- procedural ---

class Tile:
    def __init__(self, base):
        self.im = Image.new("RGBA", (SIZE, SIZE), (*base, 255))
        self.px = self.im.load()

    def rect(self, x0, y0, x1, y1, c):
        for y in range(max(0, y0), min(SIZE - 1, y1) + 1):
            for x in range(max(0, x0), min(SIZE - 1, x1) + 1):
                self.px[x, y] = c

    def outline(self, x0, y0, x1, y1, c=INK):
        self.rect(x0, y0, x1, y0, c)
        self.rect(x0, y1, x1, y1, c)
        self.rect(x0, y0, x0, y1, c)
        self.rect(x1, y0, x1, y1, c)

    def noise(self, amount=7):
        rnd = 12345
        for y in range(SIZE):
            for x in range(SIZE):
                rnd = (rnd * 1103515245 + 12345) & 0x7FFFFFFF
                d = (rnd >> 16) % (2 * amount + 1) - amount
                r, g, b, a = self.px[x, y]
                self.px[x, y] = (max(0, min(255, r + d)),
                                 max(0, min(255, g + d)),
                                 max(0, min(255, b + d)), a)

    def paper(self, x0, y0, x1, y1, body=PAPER, line=PAPER_D):
        self.rect(x0, y0, x1, y1, body)
        self.outline(x0, y0, x1, y1)
        for y in range(y0 + 3, y1 - 2, 4):
            self.rect(x0 + 3, y, x1 - 4, y, line)

    def qr(self, x0, y0, s=16):
        self.rect(x0, y0, x0 + s, y0 + s, GLASS)
        self.outline(x0, y0, x0 + s, y0 + s)
        for (cx, cy) in ((x0 + 2, y0 + 2), (x0 + s - 5, y0 + 2), (x0 + 2, y0 + s - 5)):
            self.rect(cx, cy, cx + 2, cy + 2, INK)
            self.rect(cx + 1, cy + 1, cx + 1, cy + 1, PAPER)
        for k in range(4):
            self.rect(x0 + 8 + k * 2, y0 + 8 + k, x0 + 8 + k * 2, y0 + 8 + k, PAPER)

    def result(self):
        return self.im.convert("RGB")


def p_fz1():
    t = Tile(BASES["FZ1ADS"]); t.noise()
    t.paper(8, 10, 52, 46); t.paper(62, 8, 118, 34, PAPER_L)
    t.qr(92, 40, 22)
    t.rect(12, 54, 78, 60, GOLD); t.outline(12, 54, 78, 60)
    t.paper(10, 68, 46, 104); t.paper(54, 70, 96, 96)
    t.rect(58, 100, 112, 118, PAPER_D); t.outline(58, 100, 112, 118)
    t.rect(20, 108, 44, 110, RED)
    return t.result()


def p_fz2():
    t = Tile(BASES["FZ2ADS"]); t.noise(9)
    for y in range(0, SIZE, 22):
        t.rect(0, y, SIZE - 1, y + 1, (48, 40, 32, 255))
    t.paper(12, 14, 58, 52); t.paper(70, 10, 116, 40, PAPER_D)
    t.rect(16, 58, 74, 64, PAPER_L); t.outline(16, 58, 74, 64)
    t.rect(22, 61, 40, 61, INK); t.rect(46, 61, 66, 61, RED)
    t.paper(14, 74, 44, 110); t.qr(84, 60, 20)
    t.rect(60, 100, 118, 116, (30, 26, 22, 255)); t.outline(60, 100, 118, 116)
    return t.result()


def p_fz3():
    t = Tile(BASES["FZ3ADS"]); t.noise()
    t.rect(6, 8, 122, 120, (52, 58, 70, 255)); t.outline(6, 8, 122, 120)
    t.paper(12, 14, 60, 46); t.paper(66, 14, 116, 40, PAPER_L)
    t.paper(12, 52, 52, 78, PAPER_L)
    t.rect(58, 48, 116, 84, PAPER); t.outline(58, 48, 116, 84)
    t.rect(64, 54, 110, 56, RED)
    for y in range(60, 80, 5):
        t.rect(64, y, 108, y, PAPER_D)
    t.rect(88, 86, 104, 100, RED)
    for x, y in ((88, 86), (104, 86), (88, 100), (104, 100)):
        t.px[x, y] = (*BASES["FZ3ADS"], 255)
    t.rect(92, 91, 100, 94, RED_L)
    t.paper(12, 88, 50, 114)
    return t.result()


def p_fz4():
    t = Tile(BASES["FZ4ADS"]); t.noise()
    for y in range(0, SIZE, 32):
        t.rect(0, y, SIZE - 1, y, (30, 34, 46, 255))
    for x in range(0, SIZE, 64):
        t.rect(x, 0, x, SIZE - 1, (30, 34, 46, 255))
    t.rect(0, 61, SIZE - 1, 62, (26, 30, 42, 255))
    t.paper(14, 12, 58, 44); t.paper(70, 18, 112, 40, PAPER_L)
    t.paper(20, 70, 54, 104)
    t.rect(64, 74, 114, 106, PAPER); t.outline(64, 74, 114, 106)
    for y in range(80, 102, 5):
        t.rect(70, y, 106, y, PAPER_D)
    t.rect(96, 84, 104, 86, RED_L)
    t.rect(2, 118, 124, 120, (18, 22, 30, 255))
    t.rect(2, 116, 124, 117, (46, 96, 110, 255))
    return t.result()


PROCEDURAL = {"FZ1ADS": p_fz1, "FZ2ADS": p_fz2,
              "FZ3ADS": p_fz3, "FZ4ADS": p_fz4}

FLAT = ROOT / "game" / "flats"


def _flat_fallback(base, tile=32):
    """Plain speckled floor with a faint grid: good enough if AI is down."""
    im = Image.new("RGB", (SIZE, SIZE), base)
    px = im.load()
    rnd = 777
    for y in range(SIZE):
        for x in range(SIZE):
            rnd = (rnd * 1103515245 + 12345) & 0x7FFFFFFF
            d = (rnd >> 16) % 15 - 7
            px[x, y] = tuple(max(0, min(255, c + d)) for c in base)
    dark = tuple(max(0, c - 16) for c in base)
    for i in range(0, SIZE, tile):
        for k in range(SIZE):
            px[i, k] = dark
            px[k, i] = dark
    return im


FLAT_FALLBACK = {
    "FZ1OFF": lambda: _flat_fallback((96, 100, 104)),
    "FZ2OFF": lambda: _flat_fallback((78, 68, 56)),
    "FZ3OFF": lambda: _flat_fallback((104, 110, 118)),
    "FZ4OFF": lambda: _flat_fallback((42, 46, 58), tile=64),
}


# ----------------------------------------------------------------- main ---

def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    force = "--force" in argv
    ai = "--procedural" not in argv
    TEX.mkdir(parents=True, exist_ok=True)
    FLAT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    ai_used, proc_used, skipped = [], [], 0

    for name, prompt in PROMPTS.items():
        dest = TEX / (name + ".png")
        if dest.exists() and not force:
            skipped += 1
            print("%-7s exists, skip" % name)
            continue
        if ai:
            raw = RAW / (name + ".png")
            try:
                ark_image(prompt, raw)
                to_tile(Image.open(raw)).save(dest)
                ai_used.append(name)
                print("%-7s AI  -> %s" % (name, dest.relative_to(ROOT)))
                continue
            except Exception as e:  # noqa: BLE001
                print("%-7s AI failed (%s: %s) -> procedural"
                      % (name, type(e).__name__, str(e)[:120]))
        PROCEDURAL[name]().save(dest)
        proc_used.append(name)
        print("%-7s PROC -> %s" % (name, dest.relative_to(ROOT)))

    GFX = ROOT / "game" / "graphics"
    for name, prompt in INTRO_PROMPTS.items():
        dest = GFX / (name + ".png")
        if dest.exists() and not force:
            print("%-7s exists, skip (intro)" % name)
            continue
        if ai:
            raw = RAW / (name + ".png")
            try:
                ark_image(prompt, raw, size="1280x720")
                im = Image.open(raw).convert("RGB")
                # 统一成 1280x720（引擎按 ScaleToFill 铺满，这里只保证比例）
                w, h = im.size
                tw, th = 1280, 720
                s_ = max(tw / w, th / h)
                im = im.resize((int(w * s_), int(h * s_)), Image.LANCZOS)
                left = (im.width - tw) // 2
                top = (im.height - th) // 2
                im.crop((left, top, left + tw, top + th)).save(dest)
                ai_used.append(name)
                print("%-7s AI  -> %s" % (name, dest.relative_to(ROOT)))
                continue
            except Exception as e:  # noqa: BLE001
                print("%-7s AI failed (%s: %s)" % (name, type(e).__name__, str(e)[:100]))
        print("%-7s skipped (no fallback for intro art)" % name)

    for name, prompt in FLAT_PROMPTS.items():
        dest = FLAT / (name + ".png")
        if dest.exists() and not force:
            print("%-7s exists, skip (flat)" % name)
            continue
        if ai:
            raw = RAW / (name + ".png")
            try:
                ark_image(prompt, raw)
                to_tile(Image.open(raw)).save(dest)
                ai_used.append(name)
                print("%-7s AI  -> %s" % (name, dest.relative_to(ROOT)))
                continue
            except Exception as e:  # noqa: BLE001
                print("%-7s AI failed (%s: %s) -> procedural fallback"
                      % (name, type(e).__name__, str(e)[:120]))
        to_tile(FLAT_FALLBACK[name]()).save(dest)
        proc_used.append(name)
        print("%-7s PROC -> %s" % (name, dest.relative_to(ROOT)))

    print("\nAI: %s | procedural: %s | skipped: %d"
          % (",".join(ai_used) or "-", ",".join(proc_used) or "-", skipped))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Generate the chapter recap backdrop (FZBKGRD1-4).

One Ark Seedream image: a police case-file desk with evidence photos,
red string and a data terminal. All statistics text is drawn in-engine by
fz_recap.zs, so the plate carries no text. The 2026-12-21 revision lifts the
midtones/gamma (the old first pass was crushed so dark that the 72% scrim
made it look like an empty black screen) and keeps only a light chapter tint.
Four variants use cyan / amber / magenta / red accents.

    python tools/gen_recap_bg.py            # generate + postprocess
    python tools/gen_recap_bg.py --build    # postprocess only

Raw art: art/recap/raw/FZBKGRD.png. Output: game/graphics/FZBKGRD{1,2,3,4}.png.
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "art/recap/raw"
GFX = ROOT / "game/graphics"
ENV = Path(r"D:/Project/音乐美术生成/.env")
MODEL = "doubao-seedream-5-0-pro-260628"
BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
SIZE = "2048x1152"
OUT_SIZE = (1280, 720)
BASE = (6, 10, 17)
ACCENTS = {
    1: (80, 168, 224),    # chapter 1: cyan blue
    2: (224, 168, 80),    # chapter 2: amber
    3: (196, 120, 208),   # chapter 3: magenta
    4: (224, 72, 72),     # chapter 4/finale: red
}

PROMPT = (
    "像素风厚涂插画，32 位色。深蓝黑调的刑警案件卷宗桌面，俯视微倾斜："
    "摊开的深色档案夹占据画面中央，里面夹着几张打印的转账流水和聊天记录，"
    "纸张上只有抽象的灰色条块，没有任何可读的文字、字母或数字；"
    "红色线绳与图钉把照片连成一条证据链；右侧一台亮着冷蓝光的笔记本电脑"
    "或数据终端，左侧一盏暖橙台灯照亮桌面一角；画面中央留出大面积较暗的"
    "空白给统计文字，四周有轻微暗角；电影感光影，冷蓝主调、暖橙点缀；"
    "画面中不要出现任何可读文字、字母、数字、商标、logo、水印。"
)


def load_key() -> str:
    for line in ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("ARK_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("ARK_API_KEY not found in " + str(ENV))


def generate() -> Path:
    import requests
    from openai import OpenAI

    RAW.mkdir(parents=True, exist_ok=True)
    client = OpenAI(base_url=BASE_URL, api_key=load_key())
    print(f"[FZBKGRD] {SIZE} ...", flush=True)
    t0 = time.time()
    res = client.images.generate(
        model=MODEL, prompt=PROMPT, size=SIZE,
        response_format="url", extra_body={"watermark": False},
    )
    data = requests.get(res.data[0].url, timeout=180).content
    out = RAW / "FZBKGRD.png"
    out.write_bytes(data)
    print(f"[FZBKGRD] {time.time() - t0:.1f}s -> {out} "
          f"({len(data) / 1024:.0f} KB)")
    return out


def postprocess() -> None:
    src = RAW / "FZBKGRD.png"
    if not src.exists():
        raise SystemExit(f"missing raw art: {src} (run without --build first)")
    img = Image.open(src).convert("RGB").resize(OUT_SIZE, Image.Resampling.LANCZOS)
    # Lift the original dark plate. The in-engine card now uses a much lighter
    # scrim, so the desk/lamp/laptop/evidence photos must actually be visible
    # rather than disappearing into near-black. Gamma 0.58 keeps the blue
    # shadows but opens the warm lamp and paper details; a light saturation
    # lift follows. Do not blend back toward the old dark base.
    lut = [min(255, int(255.0 * ((i / 255.0) ** 0.58) + 0.5)) for i in range(256)]
    img = img.point(lut * 3)
    img = ImageEnhance.Color(img).enhance(1.12)
    GFX.mkdir(parents=True, exist_ok=True)
    for ch, accent in ACCENTS.items():
        tint = Image.new("RGB", OUT_SIZE, accent)
        out = Image.blend(img, tint, 0.055)
        path = GFX / f"FZBKGRD{ch}.png"
        out.save(path, optimize=True)
        print(f"{path.name}: {path.stat().st_size / 1024:.1f} KB")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true", help="skip the API")
    args = ap.parse_args()
    if not args.build:
        generate()
    postprocess()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

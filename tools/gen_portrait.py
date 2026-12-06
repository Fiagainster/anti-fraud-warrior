#!/usr/bin/env python3
"""Generate 周队's radio portrait with Ark Seedream.

One bust portrait: 52-year-old Chinese detective, short hair, dark tactical
jacket, headset mic, deep blue-black background, cold key light + warm rim.
No text. Downscaled to 96x96 with a 64-colour palette for the HUD.

    python tools/gen_portrait.py            # generate + postprocess
    python tools/gen_portrait.py --build    # postprocess only
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "art/portrait/raw"
OUT = ROOT / "game/graphics/FZPORT.png"
ENV = Path(r"D:/Project/音乐美术生成/.env")
MODEL = "doubao-seedream-5-0-pro-260628"
BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
SIZE = "1024x1024"
OUT_SIZE = (48, 48)

PROMPT = (
    "像素画，16-bit 游戏头像，48x48 像素风格，扁平色块、清晰像素颗粒、"
    "有限的 16 色调色板（深蓝黑、肤色、青色、少量暖橙）；正面半身："
    "一位 52 岁的中国男性刑警，短发、鬓角微白，穿深蓝黑战术夹克，"
    "领口有反光条，左耳戴着带悬臂麦克风的通讯耳机；表情沉稳、目光锐利；"
    "深蓝黑背景；画面中不要出现任何文字、字母、数字、商标、水印。"
)


def load_key() -> str:
    for line in ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("ARK_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("ARK_API_KEY not found in " + str(ENV))


def generate() -> None:
    import requests
    from openai import OpenAI

    RAW.mkdir(parents=True, exist_ok=True)
    client = OpenAI(base_url=BASE_URL, api_key=load_key())
    print(f"[FZPORTRAIT] {SIZE} ...", flush=True)
    t0 = time.time()
    res = client.images.generate(
        model=MODEL, prompt=PROMPT, size=SIZE,
        response_format="url", extra_body={"watermark": False},
    )
    data = requests.get(res.data[0].url, timeout=180).content
    out = RAW / "FZPORTRAIT.png"
    out.write_bytes(data)
    print(f"[FZPORTRAIT] {time.time() - t0:.1f}s -> {out} ({len(data)/1024:.0f} KB)")


def postprocess() -> None:
    src = RAW / "FZPORTRAIT.png"
    if not src.exists():
        raise SystemExit(f"missing raw art: {src} (run without --build first)")
    img = Image.open(src).convert("RGB")
    w, h = img.size
    side = min(w, h)
    img = img.crop(((w - side) // 2, (h - side) // 2,
                    (w + side) // 2, (h + side) // 2))
    img = img.resize(OUT_SIZE, Image.Resampling.LANCZOS)
    img = img.quantize(colors=28, method=Image.Quantize.MEDIANCUT,
                       dither=Image.Dither.NONE)
    img.save(OUT)
    print(f"{OUT.name}: {OUT.stat().st_size/1024:.1f} KB")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    args = ap.parse_args()
    if not args.build:
        generate()
    postprocess()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Generate the four chapter skies (256x128, horizontally seamless).

    SKY1  第一章：数据空间，聊天窗口/红包雨的深蓝天空
    SKY2  第二章：霓虹夜市，洋红/琥珀雨夜
    SKY3  第三章：假公检法大楼，藏蓝/暗红黄昏
    SKY4  第四章：资金核心，金黑数据塔

AI image (Ark Seedream 5.0 Pro) then resize/quantize and crossfade the
left/right edge so the 256px sky wraps. No text in the art.

    python tools/gen_sky.py            # all four
    python tools/gen_sky.py --build    # postprocess only
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "art/sky/raw"
OUT = ROOT / "game/textures"
ENV = Path(r"D:/Project/音乐美术生成/.env")
MODEL = "doubao-seedream-5-0-pro-260628"
BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
SIZE = "2048x1024"
OUT_SIZE = (256, 128)
EDGE = 24

TAIL = (
    "。像素画，16-bit 游戏天空，2:1 横向全景，水平方向可无缝循环；"
    "画面中不要出现任何文字、字母、数字、商标、logo、水印；"
    "上方留暗部、地平线附近有主体。"
)

PROMPTS = {
    "SKY1": (
        "深蓝黑的数据空间天空，远处是巨大的服务器机柜剪影与悬浮聊天窗口，"
        "半透明红包和二维码像雨一样落下，青色和品红微光" + TAIL
    ),
    "SKY2": (
        "雨夜的游戏交易黑市天幕，远处是密集霓虹招牌和摊位灯串，"
        "洋红、琥珀与青色反光，湿漉漉的屋顶剪影" + TAIL
    ),
    "SKY3": (
        "假冒公检法大楼的黄昏天空，藏蓝云层下是一排政府大楼剪影，"
        "楼顶有假警徽霓虹和探照灯，暗红与冷蓝交界" + TAIL
    ),
    "SKY4": (
        "诈骗集团资金核心的数据天空，黑色数据塔与金色资金流缠绕，"
        "远处一块巨大的屏幕脸在云层里若隐若现，金黑主调" + TAIL
    ),
}


def load_key() -> str:
    for line in ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("ARK_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("ARK_API_KEY not found in " + str(ENV))


def generate(name: str, prompt: str) -> None:
    import requests
    from openai import OpenAI

    RAW.mkdir(parents=True, exist_ok=True)
    client = OpenAI(base_url=BASE_URL, api_key=load_key())
    print(f"[{name}] {SIZE} ...", flush=True)
    t0 = time.time()
    res = client.images.generate(
        model=MODEL, prompt=prompt, size=SIZE,
        response_format="url", extra_body={"watermark": False},
    )
    data = requests.get(res.data[0].url, timeout=180).content
    out = RAW / f"{name}.png"
    out.write_bytes(data)
    print(f"[{name}] {time.time() - t0:.1f}s -> {out} ({len(data)/1024:.0f} KB)")


def seamless(img: Image.Image) -> Image.Image:
    """Crossfade the left/right EDGE pixels so the 256px texture wraps."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    w = a.shape[1]
    left = a[:, :EDGE].copy()
    right = a[:, w - EDGE :].copy()
    avg = (left + right) * 0.5
    # Blend the two edges toward their average: the seam becomes continuous.
    ramp = np.linspace(1.0, 0.0, EDGE)[None, :, None]
    a[:, :EDGE] = left * ramp + avg * (1.0 - ramp)
    a[:, w - EDGE :] = right * ramp[:, ::-1] + avg[:, ::-1] * (1.0 - ramp[:, ::-1])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def postprocess(name: str) -> None:
    src = RAW / f"{name}.png"
    if not src.exists():
        raise SystemExit(f"missing raw art: {src} (run without --build first)")
    img = Image.open(src).convert("RGB").resize(OUT_SIZE, Image.Resampling.LANCZOS)
    img = seamless(img)
    img = img.quantize(colors=64, method=Image.Quantize.MEDIANCUT,
                       dither=Image.Dither.NONE)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"
    img.save(path)
    print(f"{path.name}: {path.stat().st_size/1024:.1f} KB")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("names", nargs="*")
    args = ap.parse_args()
    names = args.names or list(PROMPTS)
    for n in names:
        if not args.build:
            generate(n, PROMPTS[n])
        postprocess(n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""开场说明的 4 张插画（FZINTRO1..4）。

AI 出图（火山 Ark Seedream，key 在 D:/Project/音乐美术生成/.env 的 ARK_API_KEY，
和 cover/gen.py 同一把），这里只做下载 + 缩到 320x180 + 降色数，做成像素图。
画面上一律不带文字：中文全部由游戏内脚本叠（Fusion Pixel 字体）。

    python tools/gen_intro.py            # 全部重出
    python tools/gen_intro.py --build    # 只重做后处理，不调 API

原始图落 art/intro/raw/，成品落 game/graphics/。新素材记得登记
assets_src/CREDITS.md。
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "art/intro/raw"
GFX = ROOT / "game/graphics"
ENV = Path(r"D:/Project/音乐美术生成/.env")
MODEL = "doubao-seedream-5-0-pro-260628"
BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
SIZE = "2048x1152"         # 16:9，长宽都是 32 的倍数
OUT_SIZE = (320, 180)
COLORS = 48

TAIL = (
    "。像素风厚涂插画，32 位色，像素颗粒清晰可见；电影感广角构图，细节丰富、层次分明；"
    "画面上下留出暗部便于叠加文字；画面中不要出现任何文字、字母、数字、商标、logo、水印。"
)

# 每页一句。第 3、4 页的画面下半部会被字幕条盖住，所以主体放在上半部分。
PAGES = {
    "FZINTRO1": (
        "雨夜的中国城市，近景是一间昏暗的出租屋：一个年轻学生坐在床边，"
        "手机屏幕的冷光照亮他焦虑的脸；他身后漂浮着几块半透明的聊天窗口，"
        "窗口里是红包、转账、二维码的抽象图形，几只黑色的手从窗口里伸出；"
        "整体深蓝黑色调，品红与暖橙点缀" + TAIL
    ),
    "FZINTRO2": (
        "深蓝黑色的数据空间，画面中央是一个穿深色战术制服的年轻队员背影，"
        "肩部有反光条和臂章，站姿警觉；他面前是一条由发光网格和悬浮聊天窗口构成的隧道入口，"
        "隧道深处透出品红与青色的光；地面是发光网格；主体在画面上半部分；"
        "冷蓝主调，青绿点缀" + TAIL
    ),
    "FZINTRO3": (
        "深蓝黑色的数据走廊，近景是一只戴战术手套的手伸向一台闪烁的数据终端，"
        "终端上方悬浮着三块发光的半透明选择面板，面板里只有抽象图形；"
        "走廊阴影里潜伏着几只扭曲的黑色妖魔剪影，眼睛发红光；"
        "主体在画面上半部分；冷蓝主调，青色与红色点缀" + TAIL
    ),
    "FZINTRO4": (
        "数据空间的巨大房间中央，一道高大的黑色妖魔剪影正在碎裂成像素块飞散，"
        "它身后一扇红色锁门正缓缓打开，门后透出明亮的暖光；"
        "地面上三枚发光的绿色证据碎片排成一列指向门口；"
        "主体在画面上半部分；冷蓝主调，暖光与青绿点缀" + TAIL
    ),
}


def load_key() -> str:
    for line in ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("ARK_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("ARK_API_KEY not found in " + str(ENV))


def generate(name: str, prompt: str) -> Path:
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
    print(f"[{name}] {time.time() - t0:.1f}s -> {out} ({len(data) / 1024:.0f} KB)")
    return out


def postprocess(name: str) -> None:
    src = RAW / f"{name}.png"
    if not src.exists():
        raise SystemExit(f"missing raw art: {src} (run without --build first)")
    img = Image.open(src).convert("RGB")
    img = img.resize(OUT_SIZE, Image.Resampling.LANCZOS)
    img = img.quantize(colors=COLORS, method=Image.Quantize.MEDIANCUT,
                       dither=Image.Dither.NONE)
    out = GFX / f"{name}.png"
    img.save(out, optimize=True)
    print(f"{out.name}: {out.stat().st_size / 1024:.1f} KB")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true", help="skip the API, only postprocess")
    ap.add_argument("names", nargs="*", help="subset of FZINTRO1..4")
    args = ap.parse_args()
    names = args.names or list(PAGES)
    GFX.mkdir(parents=True, exist_ok=True)
    for n in names:
        if not args.build:
            generate(n, PAGES[n])
        postprocess(n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

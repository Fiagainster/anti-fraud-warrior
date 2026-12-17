#!/usr/bin/env python3
"""为结局"怪物巡礼"生成每只怪的专属背景（名字 + 现实映射 + 一句背景故事）。

  python tools/gen_cast_bg.py            # 缺哪张补哪张
  python tools/gen_cast_bg.py --force    # 全部重出

为什么不用 AI 出字：这些背景的核心是**中文说明**，AI 出图会把字画成鬼画符。
这里用项目自带的 Fusion Pixel 字体画字（12px → 2x/3x 最近邻，保持像素感）。

版面（2026-12-17 改）：上一版是"左侧信息栏 + 竖向分隔线"，而 cast 把怪物画在
屏幕正中——整体看着像被一条线劈开。现在改成**居中构图**：
  顶部：名字（金色大字）— 短横线 — 现实映射 — 背景故事
  中间：留给 cast 画怪物本体（engine 固定居中）
  底部：按键提示 + 96110
不再有左栏和竖线。
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / "game" / "graphics"
TTF = (ROOT / "vendor" / "fusion-pixel-2026.11.10"
       / "fusion-pixel-12px-proportional-zh_hans.ttf")

W, H = 1920, 1080
GOLD = (235, 200, 96)
WHITE = (232, 236, 244)
GRAY = (158, 168, 184)
DIM = (110, 122, 140)
TEAL = (80, 200, 176)

CAST = [
    ("FZBGFR", "刷手", "现实映射：刷单返利，发案率最高的一类。",
     "一天发两百条“已到账”，只为让你相信下一单要垫的钱。"),
    ("FZBGRN", "跑分马仔", "现实映射：跑分洗钱，可能构成帮信罪。",
     "把银行卡借人过账，流水走完，人也进了案卷。"),
    ("FZBGSC", "黄牛", "现实映射：低价票、内部号、代抢。",
     "先收定金，再收“手续费”，最后拉黑。"),
    ("FZBGBK", "黑市掮客", "现实映射：私下交易的中间人。",
     "抽完这一单的成，他就再也联系不上了。"),
    ("FZBGLN", "引流客", "现实映射：为诈骗引流，按帮信罪追责。",
     "你在群里看到的每个“内部渠道”，都是他贴出去的。"),
    ("FZBGCD", "卡农", "现实映射：收卡、买卖银行卡。",
     "一张卡两百块，过完账就成了一条洗钱链。"),
    ("FZBGLG", "账房", "现实映射：水房洗钱，资金链核心。",
     "钱在几十个账户之间转三圈，出来就成了“干净”的。"),
    ("FZBGUZ", "解封匠", "现实映射：解封、养号，给诈骗续命。",
     "号被封了就找你，他们靠这个把骗局续下去。"),
    ("FZBGCP", "假警察", "现实映射：冒充公检法，最容易被恐吓的一类。",
     "安全账户不存在，通缉令可以伪造；真警察不会电话办案。"),
    ("FZBGCH", "影子会长", "现实映射：诈骗集团的金主代理。",
     "不见面、不留名，只在分红的时候出现。"),
    ("FZBGWV", "织网人", "现实映射：盘总、金主。",
     "不打电话、不见面，靠一张网收走所有钱。"),
]

font = ImageFont.truetype(str(TTF), 12)


def text_block(lines, color, scale, width_px):
    w = min(width_px, max(int(font.getlength(t)) for t in lines) + 4)
    h = 16 * len(lines) + 4
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, t in enumerate(lines):
        d.text((2, 2 + i * 16), t, font=font, fill=color + (255,))
    return im.resize((w * scale, h * scale), Image.Resampling.NEAREST)


def wrap(s: str, per_line: int) -> list[str]:
    return [s[i:i + per_line] for i in range(0, len(s), per_line)] or [""]


def backdrop() -> Image.Image:
    """暗色竖向渐变 + 每 4 行一道扫描线 + 右侧渐暗。"""
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    base = np.zeros((H, W, 3), np.float32)
    base[..., 0] = 9 + 10 * y
    base[..., 1] = 12 + 14 * y
    base[..., 2] = 16 + 18 * y
    base[::4, :, :] *= 0.88                      # 扫描线
    vig = 1.0 - 0.55 * np.clip((x - 0.55) / 0.45, 0, 1)   # 右侧渐暗
    base = base * vig[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))


def paste_centered(im: Image.Image, block: Image.Image, y: int) -> None:
    im.paste(block, ((W - block.width) // 2, y), block)


def build(name: str, mapping: str, story: str) -> Image.Image:
    im = backdrop()
    d = ImageDraw.Draw(im, "RGBA")

    # 页眉：左上角，小字
    head = text_block(["反诈战士 · 净网行动 ／ 案件回放"], DIM, 2, 900)
    im.paste(head, (60, 44), head)

    # 名字：居中，金色大字
    nm = text_block([name], GOLD, 4, 1200)
    paste_centered(im, nm, 108)
    y = 108 + nm.height + 18
    d.rectangle([W // 2 - 160, y, W // 2 + 160, y + 3], fill=TEAL + (150,))
    y += 28

    # 现实映射：居中，白字
    mp = text_block(wrap(mapping, 30), WHITE, 2, W - 160)
    paste_centered(im, mp, y)
    y += mp.height + 20

    # 背景故事：居中，灰字
    st = text_block(wrap("背景：" + story, 30), GRAY, 2, W - 160)
    paste_centered(im, st, y)

    # 页脚：按键提示 + 96110
    foot = text_block(["按 使用键 / 回车：让当前这个倒下　　ESC：打开菜单"],
                      DIM, 2, 1200)
    paste_centered(im, foot, H - 84)
    hot = text_block(["96110"], GOLD, 2, 300)
    im.paste(hot, (W - hot.width - 80, H - 86), hot)
    return im


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    force = "--force" in argv
    made = 0
    for lump, name, mapping, story in CAST:
        dest = GFX / (lump + ".png")
        if dest.exists() and not force:
            print("%-8s exists, skip" % lump)
            continue
        build(name, mapping, story).save(dest)
        print("%-8s -> %s" % (lump, dest.relative_to(ROOT)))
        made += 1
    print("%d background(s) written" % made)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

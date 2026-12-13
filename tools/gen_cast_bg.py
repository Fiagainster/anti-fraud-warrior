#!/usr/bin/env python3
"""为结局"怪物巡礼"生成每只怪的专属背景（名字 + 现实映射 + 一句背景故事）。

  python tools/gen_cast_bg.py            # 缺哪张补哪张
  python tools/gen_cast_bg.py --force    # 全部重出

为什么不用 AI 出字：这些背景的核心是**中文说明**，AI 出图会把字画成鬼画符。
这里用项目自带的 Fusion Pixel 字体画字（12px → 2x/3x 最近邻，保持像素感）。

底图也不再复用 FZCASTBG：那张图里烤着"按使用键让当前这个倒下"这类说明，
叠上自己的信息栏会串在一起。这里用程序化的暗色渐变 + 扫描线 + 暗角，
信息全部由本脚本自己画，位置可控。

cast 会把怪物画在屏幕正中偏下，所以文字一律靠左，右侧留空。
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
PANEL = 700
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
    """暗色竖向渐变 + 每 4 行一道扫描线 + 右侧暗角。"""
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


def build(name: str, mapping: str, story: str) -> Image.Image:
    im = backdrop()
    d = ImageDraw.Draw(im, "RGBA")
    d.rectangle([0, 0, PANEL, H], fill=(6, 9, 13, 226))
    d.rectangle([PANEL - 3, 0, PANEL, H], fill=TEAL + (140,))

    # 页眉 / 页脚（原来烤在 FZCASTBG 里的那几行，现在自己画）
    head = text_block(["反诈战士 · 净网行动 ／ 案件回放"], DIM, 2, 900)
    im.paste(head, (60, 48), head)
    foot = text_block(["按 使用键 / 回车：让当前这个倒下　　ESC：打开菜单"], DIM, 2, 1200)
    im.paste(foot, (W // 2 - foot.width // 2, H - 92), foot)
    hot = text_block(["96110"], GOLD, 2, 300)
    im.paste(hot, (W - hot.width - 80, H - 96), hot)

    y = 230
    nm = text_block([name], GOLD, 4, PANEL - 100)
    im.paste(nm, (60, y), nm)
    y += nm.height + 28
    d.rectangle([60, y, PANEL - 70, y + 3], fill=TEAL + (120,))
    y += 38

    mp = text_block(wrap(mapping, 20), WHITE, 2, PANEL - 130)
    im.paste(mp, (60, y), mp)
    y += mp.height + 34

    st = text_block(wrap("背景：" + story, 20), GRAY, 2, PANEL - 130)
    im.paste(st, (60, y), st)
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

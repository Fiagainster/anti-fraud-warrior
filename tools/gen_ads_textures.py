#!/usr/bin/env python3
"""Draw the four "scam-site wall" textures (deterministic pixel art).

  python tools/gen_ads_textures.py            # 缺哪张补哪张
  python tools/gen_ads_textures.py --force    # 全部重画

为什么不重画墙：四章的墙体是"工业科幻"，房间摆件再说反诈，第一眼还是机房。
这套只加**广告墙 / 告示墙**，用在每章的起始舱和 Boss 房——玩家进门与最后一战
的地方，墙自己会说话：贴满扫码海报、价目纸、告示、话术打印件。

为什么不用 AI 出图：`tools/gen_fz0X_textures.py` 走 DashScope，那条链路现在
返回 `Arrearage`（账户欠费），出不了图。这里的程序化版本是可复现的兜底，
和 `gen_props.py` 同一套配色/描边规矩；等账户恢复后想换手绘或 AI 图，直接
用同名 PNG 覆盖 game/textures/FZ?ADS.png 即可（生成器不读回成品）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "game" / "textures"

SIZE = 128

INK = (18, 20, 26, 255)
PAPER = (216, 210, 192, 255)
PAPER_D = (160, 152, 132, 255)
PAPER_L = (238, 234, 222, 255)
RED = (150, 44, 44, 255)
RED_L = (188, 70, 62, 255)
GOLD = (235, 196, 72, 255)
CYAN = (95, 208, 216, 255)
GLASS = (14, 16, 22, 255)

# 每章一套底色：和现有材质同色系，但在墙上"贴东西"以后辨识度更高。
BASES = {
    "FZ1ADS": (58, 64, 74),      # 刷单工位：灰蓝金属
    "FZ2ADS": (66, 54, 44),      # 黑市摊：脏褐
    "FZ3ADS": (74, 82, 96),      # 假警局：冷灰蓝
    "FZ4ADS": (40, 44, 58),      # 金主机房：暗navy
}


class Tile:
    def __init__(self, base: tuple[int, int, int]) -> None:
        self.im = Image.new("RGBA", (SIZE, SIZE), (*base, 255))
        self.px = self.im.load()

    def rect(self, x0, y0, x1, y1, c) -> None:
        for y in range(max(0, y0), min(SIZE - 1, y1) + 1):
            for x in range(max(0, x0), min(SIZE - 1, x1) + 1):
                self.px[x, y] = c

    def outline(self, x0, y0, x1, y1, c=INK) -> None:
        self.rect(x0, y0, x1, y0, c)
        self.rect(x0, y1, x1, y1, c)
        self.rect(x0, y0, x0, y1, c)
        self.rect(x1, y0, x1, y1, c)

    def noise(self, amount: int = 7) -> None:
        """Deterministic speckle so big walls do not look like flat paint."""
        rnd = 12345
        for y in range(SIZE):
            for x in range(SIZE):
                rnd = (rnd * 1103515245 + 12345) & 0x7FFFFFFF
                d = (rnd >> 16) % (2 * amount + 1) - amount
                r, g, b, a = self.px[x, y]
                self.px[x, y] = (max(0, min(255, r + d)),
                                 max(0, min(255, g + d)),
                                 max(0, min(255, b + d)), a)

    def paper(self, x0, y0, x1, y1, body=PAPER, line=PAPER_D) -> None:
        """A taped-up sheet with two "text" bars. Kept inside the tile so the
        texture still tiles: nothing may touch the outer 3 px."""
        self.rect(x0, y0, x1, y1, body)
        self.outline(x0, y0, x1, y1)
        for y in range(y0 + 3, y1 - 2, 4):
            self.rect(x0 + 3, y, x1 - 4, y, line)

    def qr(self, x0, y0, s=16) -> None:
        self.rect(x0, y0, x0 + s, y0 + s, GLASS)
        self.outline(x0, y0, x0 + s, y0 + s)
        for (cx, cy) in ((x0 + 2, y0 + 2), (x0 + s - 5, y0 + 2), (x0 + 2, y0 + s - 5)):
            self.rect(cx, cy, cx + 2, cy + 2, INK)
            self.rect(cx + 1, cy + 1, cx + 1, cy + 1, PAPER)
        for k in range(4):
            self.rect(x0 + 8 + k * 2, y0 + 8 + k, x0 + 8 + k * 2, y0 + 8 + k, PAPER)

    def result(self) -> Image.Image:
        return self.im.convert("RGB")


def fz1() -> Image.Image:
    """刷单窝点：白纸广告 + 二维码打印件 + 一张黄价目条。"""
    t = Tile(BASES["FZ1ADS"])
    t.noise()
    t.paper(8, 10, 52, 46)
    t.paper(62, 8, 118, 34, PAPER_L)
    t.qr(92, 40, 22)
    t.rect(12, 54, 78, 60, GOLD)          # "日入三百" 黄条
    t.outline(12, 54, 78, 60)
    t.paper(10, 68, 46, 104)
    t.paper(54, 70, 96, 96)
    t.rect(58, 100, 112, 118, PAPER_D)    # 撕剩下的角
    t.outline(58, 100, 112, 118)
    t.rect(20, 108, 44, 110, RED)         # 红笔划掉的一行
    return t.result()


def fz2() -> Image.Image:
    """黑市摊：手写价目纸 + 撕角贴纸 + 一条塑料布条纹。"""
    t = Tile(BASES["FZ2ADS"])
    t.noise(9)
    for y in range(0, SIZE, 22):
        t.rect(0, y, SIZE - 1, y + 1, (48, 40, 32, 255))
    t.paper(12, 14, 58, 52)
    t.paper(70, 10, 116, 40, PAPER_D)
    t.rect(16, 58, 74, 64, PAPER_L)       # 手写价目条
    t.outline(16, 58, 74, 64)
    t.rect(22, 61, 40, 61, INK)
    t.rect(46, 61, 66, 61, RED)
    t.paper(14, 74, 44, 110)
    t.qr(84, 60, 20)
    t.rect(60, 100, 118, 116, (30, 26, 22, 255))   # 阴影里的一叠纸
    t.outline(60, 100, 118, 116)
    return t.result()


def fz3() -> Image.Image:
    """假警局：公告栏 + 红章公文（没有真实警徽）。"""
    t = Tile(BASES["FZ3ADS"])
    t.noise()
    t.rect(6, 8, 122, 120, (52, 58, 70, 255))      # 公告栏底板
    t.outline(6, 8, 122, 120)
    t.paper(12, 14, 60, 46)
    t.paper(66, 14, 116, 40, PAPER_L)
    t.paper(12, 52, 52, 78, PAPER_L)
    t.rect(58, 48, 116, 84, PAPER)                 # 一张"协查通告"
    t.outline(58, 48, 116, 84)
    t.rect(64, 54, 110, 56, RED)                   # 红头
    for y in range(60, 80, 5):
        t.rect(64, y, 108, y, PAPER_D)
    t.rect(88, 86, 104, 100, RED)                  # 红章
    for x, y in ((88, 86), (104, 86), (88, 100), (104, 100)):
        t.px[x, y] = (*BASES["FZ3ADS"], 255)
    t.rect(92, 91, 100, 94, RED_L)
    t.paper(12, 88, 50, 114)
    return t.result()


def fz4() -> Image.Image:
    """金主机房：面板 + 贴上去的话术打印件 + 冷光线。"""
    t = Tile(BASES["FZ4ADS"])
    t.noise()
    for y in range(0, SIZE, 32):                   # 面板缝
        t.rect(0, y, SIZE - 1, y, (30, 34, 46, 255))
    for x in range(0, SIZE, 64):
        t.rect(x, 0, x, SIZE - 1, (30, 34, 46, 255))
    t.rect(0, 61, SIZE - 1, 62, (26, 30, 42, 255))
    t.paper(14, 12, 58, 44)                        # 打印话术
    t.paper(70, 18, 112, 40, PAPER_L)
    t.paper(20, 70, 54, 104)
    t.rect(64, 74, 114, 106, PAPER)                # 一张贴歪的 A4
    t.outline(64, 74, 114, 106)
    for y in range(80, 102, 5):
        t.rect(70, y, 106, y, PAPER_D)
    t.rect(96, 84, 104, 86, RED_L)
    t.rect(2, 118, 124, 120, (18, 22, 30, 255))    # 冷光条
    t.rect(2, 116, 124, 117, (46, 96, 110, 255))
    return t.result()


DRAW = {"FZ1ADS": fz1, "FZ2ADS": fz2, "FZ3ADS": fz3, "FZ4ADS": fz4}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    force = "--force" in argv
    TEX.mkdir(parents=True, exist_ok=True)
    made = 0
    for name, fn in DRAW.items():
        dest = TEX / (name + ".png")
        if dest.exists() and not force:
            print("%-7s exists, skip" % name)
            continue
        fn().save(dest)
        print("%-7s -> %s" % (name, dest.relative_to(ROOT)))
        made += 1
    print("%d texture(s) written" % made)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

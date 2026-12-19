#!/usr/bin/env python3
"""Draw the vertical blockout diagram for Chapter 1.

Output: docs/images/chapter1-isometric.png

This is a design/communication asset, not a map compiler.  All heights are in
Doom map units and relative to the sorting-hall floor (0).  The drawing uses a
simple oblique/isometric projection so the walkable layers, stairs and the
upper-card return route are readable at a glance.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images" / "chapter1-isometric.png"

W, H, SS = 2000, 1240, 2

# palette
BG0 = "#06131A"
BG1 = "#0B2029"
PANEL = "#0B222A"
PANEL2 = "#0D2831"
EDGE = "#214550"
TEXT = "#E8F2ED"
MUTED = "#91ADB0"
DIM = "#58797E"
CYAN = "#52DED4"
BLUE = "#66BFFF"
YELLOW = "#F2C14E"
AMBER = "#D9A33D"
ORANGE = "#FF8963"
RED = "#FF6E69"
GREEN = "#88D58A"

REG_CANDIDATES = [
    Path("C:/Windows/Fonts/msyh.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
    ROOT / "vendor/fusion-pixel-2026.11.10/fusion-pixel-12px-proportional-zh_hans.ttf",
]
BOLD_CANDIDATES = [
    Path("C:/Windows/Fonts/msyhbd.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
    ROOT / "vendor/fusion-pixel-2026.11.10/fusion-pixel-12px-proportional-zh_hans.ttf",
]
REG = next(p for p in REG_CANDIDATES if p.exists())
BOLD = next(p for p in BOLD_CANDIDATES if p.exists())


def rgb(c: str, a: int | None = None):
    c = c.lstrip("#")
    out = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return out + (a,) if a is not None else out


class Pen:
    def __init__(self) -> None:
        self.img = Image.new("RGBA", (W * SS, H * SS), rgb(BG0, 255))
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.fonts = {}

    def f(self, size: float, bold: bool = False):
        key = (round(size * SS), bold)
        if key not in self.fonts:
            self.fonts[key] = ImageFont.truetype(str(BOLD if bold else REG), key[0])
        return self.fonts[key]

    def xy(self, x, y):
        return (round(x * SS), round(y * SS))

    def pts(self, pts):
        return [self.xy(x, y) for x, y in pts]

    def poly(self, pts, fill=None, outline=None, width=1):
        pp = self.pts(pts)
        if fill is not None:
            self.d.polygon(pp, fill=rgb(fill) if isinstance(fill, str) else fill)
        if outline is not None:
            w = max(1, round(width * SS))
            self.d.line(pp + [pp[0]], fill=rgb(outline) if isinstance(outline, str) else outline,
                        width=w, joint="curve")

    def line(self, pts, fill, width=2, joint="curve"):
        pp = self.pts(pts)
        self.d.line(pp, fill=rgb(fill) if isinstance(fill, str) else fill,
                    width=max(1, round(width * SS)), joint=joint)

    def rect(self, box, fill=None, outline=None, width=1, radius=0):
        b = [round(v * SS) for v in box]
        f = rgb(fill) if isinstance(fill, str) else fill
        o = rgb(outline) if isinstance(outline, str) else outline
        w = max(1, round(width * SS))
        if radius:
            self.d.rounded_rectangle(b, radius=round(radius * SS), fill=f, outline=o, width=w)
        else:
            self.d.rectangle(b, fill=f, outline=o, width=w)

    def ellipse(self, cx, cy, rx, ry, fill=None, outline=None, width=1):
        b = [round((cx - rx) * SS), round((cy - ry) * SS),
             round((cx + rx) * SS), round((cy + ry) * SS)]
        self.d.ellipse(b, fill=rgb(fill) if isinstance(fill, str) else fill,
                       outline=rgb(outline) if isinstance(outline, str) else outline,
                       width=max(1, round(width * SS)))

    def text(self, x, y, text, size=22, fill=TEXT, bold=False, anchor="la"):
        self.d.text(self.xy(x, y), text, font=self.f(size, bold),
                    fill=rgb(fill) if isinstance(fill, str) else fill, anchor=anchor)

    def tw(self, text, size=22, bold=False):
        return self.d.textlength(text, font=self.f(size, bold)) / SS

    def tag(self, x, y, text, size=20, fill=PANEL2, fg=TEXT, outline=EDGE, bold=False,
            anchor="la", padx=14, pady=7, radius=9, width=1.5):
        """Rounded text pill. anchor is la / ma / mm / ra."""
        tw = self.tw(text, size, bold)
        hh = size * 1.42
        ww = tw + 2 * padx
        htot = hh + 2 * pady
        if anchor == "la":
            x0, y0 = x, y
        elif anchor == "ma":
            x0, y0 = x - ww / 2, y
        elif anchor == "mm":
            x0, y0 = x - ww / 2, y - htot / 2
        elif anchor == "ra":
            x0, y0 = x - ww, y
        else:
            x0, y0 = x, y
        self.rect((x0, y0, x0 + ww, y0 + htot), fill=fill, outline=outline, width=width, radius=radius)
        self.text(x0 + ww / 2, y0 + htot / 2, text, size, fg, bold, anchor="mm")
        return (x0, y0, x0 + ww, y0 + htot)

    def shadow(self, pts, dy=16, blur=14, alpha=110):
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer, "RGBA")
        pp = [(round(x * SS), round((y + dy) * SS)) for x, y in pts]
        d.polygon(pp, fill=(0, 0, 0, alpha))
        layer = layer.filter(ImageFilter.GaussianBlur(blur * SS))
        self.img.alpha_composite(layer)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def save(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        out = self.img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
        out.save(path)


def background(p: Pen):
    # vertical gradient + faint blueprint grid
    for y in range(H * SS):
        t = y / (H * SS - 1)
        c = tuple(round(rgb(BG0)[i] * (1 - t) + rgb(BG1)[i] * t) for i in range(3))
        p.d.line([(0, y), (W * SS, y)], fill=c + (255,))
    for x in range(0, W + 1, 48):
        p.d.line([p.xy(x, 0), p.xy(x, H)], fill=rgb("#1B3C46", 70), width=1)
    for y in range(0, H + 1, 48):
        p.d.line([p.xy(0, y), p.xy(W, y)], fill=rgb("#1B3C46", 70), width=1)
    # vignette-ish side band
    p.rect((0, 0, 7, H), fill=CYAN)


def header(p: Pen):
    p.tag(48, 30, "CHAPTER 01  /  VERTICAL SLICE  v1.1", 17, fill="#0C3038", fg=CYAN,
          outline="#1B6269", bold=True, padx=12, pady=5, radius=7)
    p.text(48, 63, "第一章「刷单深渊」立体地图设计图", 50, TEXT, True)
    p.text(50, 126, "分拣大厅：下沉槽 −32 / 主层 0 / 质检台 +48 / 钢格回廊 +96（单位：Doom units，每级台阶 16）",
           22, MUTED)
    # top-right stamp
    p.tag(W - 48, 62, "不是平铺一层 · 高差参与战斗", 22, fill="#163238", fg=YELLOW,
          outline="#6A602E", bold=True, padx=18, pady=9, radius=11, anchor="ra")


def ribbon(p: Pen):
    y = 172
    items = [
        ("案发舱", "#183740", TEXT),
        ("分拣大厅 −32 / 0 / +48 / +96", "#0F4149", CYAN),
        ("A 接单 +16", "#183740", TEXT),
        ("B 晒单 +32 / +96", "#332B3E", ORANGE),
        ("C 财务 +16", "#183740", TEXT),
        ("分红台 +32", "#3E292A", YELLOW),
        ("出口", "#183740", TEXT),
    ]
    x = 48.0
    for i, (txt, bg, fg) in enumerate(items):
        w = p.tw(txt, 21, True) + 30
        p.rect((x, y, x + w, y + 42), fill=bg, outline="#2A535B", radius=9, width=1.4)
        p.text(x + w / 2, y + 21, txt, 21, fg, True, anchor="mm")
        x += w
        if i < len(items) - 1:
            p.line([(x + 8, y + 21), (x + 32, y + 21)], fill=DIM, width=2)
            p.poly([(x + 31, y + 14), (x + 39, y + 21), (x + 31, y + 28)], fill=DIM)
            x += 48


# ---------------------------------------------------------------- hero ----
# Exploded oblique view. The 896x512 hall footprint is drawn once per layer;
# the layers are separated vertically so nothing hides the layer below.
CX, FX, FY = 664, 0.60, 0.145
OY2, OY1, OY0 = 286, 576, 868


def iso2(u, v, oy, lift=0.0):
    return (CX + (u - v) * FX, oy + (u + v) * FY - lift)


def poly2(p: Pen, oy, pts, fill=None, outline=None, width=1.6, lift=0.0):
    p.poly([iso2(u, v, oy, lift) for u, v in pts], fill, outline, width)


def rect2(p: Pen, oy, u0, v0, u1, v1, fill=None, outline=None, width=1.6, lift=0.0):
    poly2(p, oy, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], fill, outline, width, lift)


def line2(p: Pen, oy, pts, color, width=2.0, lift=0.0):
    p.line([iso2(u, v, oy, lift) for u, v in pts], color, width)


def plate(p: Pen, oy, fill, outline, lit=True):
    foot = [iso2(0, 0, oy), iso2(896, 0, oy), iso2(896, 512, oy), iso2(0, 512, oy)]
    p.shadow(foot, dy=13, blur=10, alpha=92)
    # thin side/front edge: makes the layer read as a physical deck
    p.poly([(x, y + 11) for x, y in foot], fill="#07151B", outline=None)
    p.poly(foot, fill=fill, outline=outline, width=2.2)
    if lit:
        for u in range(64, 896, 64):
            line2(p, oy, [(u, 8), (u, 504)], "#2A505A", 0.9)
        for v in range(64, 512, 64):
            line2(p, oy, [(8, v), (888, v)], "#2A505A", 0.9)
        for u, v, du, dv in ((0, 0, 24, 0), (896, 0, -24, 0), (896, 512, -24, 0), (0, 512, 24, 0)):
            line2(p, oy, [(u, v), (u + du, v + dv)], "#54828A", 2.0)


def lifted(p: Pen, oy, pts, lift, fill, outline=None, width=1.8, shadow=True):
    if shadow:
        p.poly([(x + 2, y + 5) for x, y in [iso2(u, v, oy, lift) for u, v in pts]],
               fill="#061319", outline=None)
    poly2(p, oy, pts, fill, outline, width, lift)


def token2(p: Pen, oy, u, v, ch, color, r=16, textcol="#FFFFFF", lift=4):
    x, y = iso2(u, v, oy, lift)
    p.ellipse(x + 1, y + 4, r + 2, r * 0.48, fill=rgb("#000000", 95))
    p.ellipse(x, y, r + 3, r + 3, fill=rgb("#07151C", 240), outline=color, width=2.0)
    p.ellipse(x, y, r - 4, r - 4, fill=color)
    p.text(x, y - 1, ch, 18, textcol, True, anchor="mm")


def layer_label(p: Pen, x, y, tag, title, detail, col, bg="#0D222A", w=250):
    p.rect((x, y, x + w, y + 70), fill=bg, outline="#28515C", width=1.4, radius=13)
    p.rect((x, y, x + 7, y + 70), fill=col, radius=3)
    p.text(x + 16, y + 11, tag, 21, col, True)
    p.text(x + 116, y + 12, title, 20, TEXT, True)
    p.text(x + 16, y + 42, detail, 17, MUTED)


def hero(p: Pen):
    # frame
    p.rect((42, 228, 1402, 1124), outline="#123842", width=1.4, radius=24)
    p.text(64, 246, "爆炸轴测：把同一座分拣大厅拆成 L0 / L1 / L2 三层看；实际地图里由台阶、坡道与天桥连起来。",
           18, MUTED)

    # ---------------------------------------------------------------- L0 --
    plate(p, OY0, "#1A3C46", "#3F7580")
    # dashed context for the raised structures shown on their own layers
    for pts in ([(24, 352), (200, 352), (200, 496), (24, 496)],
                [(320, 448), (848, 448), (848, 512), (320, 512)],
                [(784, 208), (848, 208), (848, 448), (784, 448)]):
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            line2(p, OY0, [a, b], "#456C73", 1.4)
    # sunken conveyor pit: drawn as a recessed inlay on L0; true z is in the section
    pit_shadow = [(208, 220), (656, 220), (656, 324), (208, 324)]
    p.poly([(x + 2, y + 8) for x, y in [iso2(u, v, OY0) for u, v in pit_shadow]],
           fill="#041116", outline=None)
    rect2(p, OY0, 208, 220, 656, 324, "#091B21", "#C69B44", 2.4, lift=1)
    poly2(p, OY0, [(208, 220), (656, 220), (656, 232), (208, 232)], "#07181D", None, 1.0)
    poly2(p, OY0, [(208, 220), (220, 220), (220, 324), (208, 324)], "#07181D", None, 1.0)
    rect2(p, OY0, 240, 220, 624, 324, "#352817", "#8E6A2D", 1.6)
    for u0, u1 in ((208, 240), (624, 656)):
        rect2(p, OY0, u0, 220, u1, 324, "#7B5D2A", "#E0B34D", 1.6)
        for v in range(236, 316, 26):
            line2(p, OY0, [(u0 + 6, v), (u1 - 6, v)], "#3B2C16", 2.0)
    rect2(p, OY0, 240, 250, 624, 294, "#1C1916", "#5D4B27", 1.3)
    for i, u in enumerate(range(246, 622, 30)):
        rect2(p, OY0, u, 258, min(u + 18, 622), 286, "#C69B3D" if i % 2 == 0 else "#2C2720", None, 1.0)
    p.tag(*iso2(432, 300, OY0, 4), "B1  −32  流水线槽 · 东西坡道", 18, fill="#2B2115", fg=YELLOW,
          outline="#6F5826", bold=True, anchor="mm", padx=12, pady=5)

    # low covers on L0
    for u0, v0, u1, v1 in ((120, 58, 184, 110), (694, 72, 756, 126),
                           (500, 360, 568, 408), (696, 348, 760, 400)):
        lifted(p, OY0, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], 7, "#2A4D54", "#4A747A", 1.5)

    # main-floor tokens
    token2(p, OY0, 310, 128, "刷", "#B94E47", 16, lift=8)
    token2(p, OY0, 590, 112, "刷", "#B94E47", 16, lift=8)
    token2(p, OY0, 710, 94, "饵", "#9D3F36", 16, lift=8)
    p.line([iso2(310, 128, OY0, 24), (945, 1010)], fill="#8C4B48", width=1.6)
    p.tag(945, 998, "刷手 ×2 · 地面", 17, fill="#371F21", fg="#FFC3BD", outline="#7D3D3F", bold=True)
    p.line([iso2(710, 94, OY0, 24), (1124, 940)], fill="#8C4B48", width=1.6)
    p.tag(1124, 930, "红包诱饵（可选）", 17, fill="#371F21", fg="#FFC3BD", outline="#7D3D3F", bold=True)

    # start arrow + A / secret pointers (in-plane)
    a0, a1 = iso2(-48, 128, OY0), iso2(4, 128, OY0)
    p.line([a0, a1], CYAN, 3.2)
    p.poly([(a1[0] + 3, a1[1]), (a1[0] - 11, a1[1] - 10), (a1[0] - 11, a1[1] + 10)], CYAN)
    p.tag(374, 832, "案发舱入口 →", 19, fill="#10343D", fg=CYAN, outline="#2A6871", bold=True)
    p.line([(520, 868), a0], "#2C8188", 1.5)
    ax, ay = iso2(256, 512, OY0)
    p.poly([(ax - 7, ay - 10), (ax + 7, ay - 10), (ax, ay + 1)], CYAN)
    p.tag(ax - 206, ay + 24, "北口 → A 接单工位（题11）", 18, fill="#12313B", fg="#A8E1E2",
          outline="#2A606A", bold=True)
    sx, sy = iso2(256, 0, OY0)
    p.ellipse(sx, sy, 8, 8, fill=BLUE, outline="#C2ECFF", width=2)
    p.tag(sx + 14, sy - 34, "南侧蓝门 → 秘密培训室", 18, fill="#102F44", fg="#A7E4FF",
          outline="#3B84A8", bold=True)

    # ---------------------------------------------------------------- L1 --
    plate(p, OY1, "#102C35", "#24525E", lit=False)
    for u in range(64, 896, 64):
        line2(p, OY1, [(u, 8), (u, 504)], "#1A3D47", 0.8)
    for v in range(64, 512, 64):
        line2(p, OY1, [(8, v), (888, v)], "#1A3D47", 0.8)
    stair_cols = ("#4F4A36", "#5B5038", "#67553A")
    for i, (v0, v1) in enumerate(((256, 288), (288, 320), (320, 352))):
        lifted(p, OY1, [(80, v0), (176, v0), (176, v1), (80, v1)], 3 + i * 2,
               stair_cols[i], "#CBA54E", 1.4, shadow=False)
    lifted(p, OY1, [(24, 352), (200, 352), (200, 496), (24, 496)], 13,
           "#3D5048", "#E5BF57", 2.6)
    lifted(p, OY1, [(44, 404), (108, 404), (108, 460), (44, 460)], 20,
           "#52615A", "#A69662", 1.4, shadow=False)
    token2(p, OY1, 126, 430, "枪", AMBER, 18, "#261B09", lift=28)
    p.tag(318, 606, "3×16 台阶", 18, fill="#2D2C21", fg=YELLOW, outline="#746938", bold=True)
    p.line([(424, 624), iso2(142, 320, OY1, 8)], fill="#8B7C45", width=1.6)
    p.line([iso2(126, 444, OY1, 54), (1030, 634)], fill="#8B7C45", width=1.6)
    p.tag(1026, 630, "霰弹枪 · 高点奖励", 19, fill="#332E1E", fg=YELLOW, outline="#756938", bold=True)
    p.tag(784, 690, "平台 128 宽 → 居高压制地面", 17, fill="#112D30", fg="#A8D9D5", outline="#2C6068")
    p.line([(874, 690), iso2(180, 462, OY1, 20)], fill="#3E7076", width=1.5)

    # ---------------------------------------------------------------- L2 --
    plate(p, OY2, "#102A33", "#2A535E", lit=False)
    for u in range(64, 896, 64):
        line2(p, OY2, [(u, 8), (u, 504)], "#1A3D47", 0.8)
    for v in range(64, 512, 64):
        line2(p, OY2, [(8, v), (888, v)], "#1A3D47", 0.8)
    for i in range(6):
        v0 = 64 + 24 * i
        lifted(p, OY2, [(784, v0), (848, v0), (848, v0 + 24), (784, v0 + 24)], 3 + i * 2,
               "#5F3B43" if i % 2 else "#51343E", "#D17E61", 1.3, shadow=False)
        v1 = 352 + 16 * i
        lifted(p, OY2, [(368, v1), (464, v1), (464, v1 + 16), (368, v1 + 16)], 3 + i * 2,
               "#5F3B43" if i % 2 else "#51343E", "#D17E61", 1.3, shadow=False)
    gallery = [(320, 448), (784, 448), (784, 208), (848, 208), (848, 512), (320, 512)]
    lifted(p, OY2, gallery, 15, "#4A3340", ORANGE, 2.6)
    line2(p, OY2, [(320, 448), (784, 448), (784, 208)], "#FFC0A0", 2.2, lift=18)
    for u in range(360, 780, 56):
        line2(p, OY2, [(u, 460), (u, 500)], "#78515D", 1.1, lift=16)
    for v in range(232, 440, 52):
        line2(p, OY2, [(800, v), (838, v)], "#78515D", 1.1, lift=16)
    token2(p, OY2, 606, 480, "引", "#E65F5B", 18, lift=34)
    p.line([iso2(606, 480, OY2, 58), (1008, 366)], fill="#9B5A51", width=1.6)
    p.tag(1000, 352, "引流客 · 高处", 19, fill="#3E2226", fg="#FFB9B0", outline="#8B4548", bold=True)
    p.tag(1040, 562, "东梯 6×16", 17, fill="#30242C", fg=ORANGE, outline="#744B50")
    p.line([(1052, 574), iso2(828, 156, OY2, 6)], fill="#8A5851", width=1.5)
    p.tag(448, 462, "北梯 6×16", 17, fill="#30242C", fg=ORANGE, outline="#744B50")
    p.line([(488, 478), iso2(404, 404, OY2, 6)], fill="#8A5851", width=1.5)
    door_a, door_b = iso2(784, 512, OY2, 12), iso2(848, 512, OY2, 12)
    p.line([door_a, door_b], "#8BE2FF", 7.0)
    p.line([door_a, door_b], "#F0FBFF", 2.4)
    p.ellipse(door_a[0] - 3, door_a[1] - 6, 8, 8, fill=BLUE)
    p.ellipse(door_b[0] + 3, door_b[1] + 2, 8, 8, fill=BLUE)
    p.tag(door_b[0] + 26, 474, "蓝卡回访门 +96", 19, fill="#102F44", fg="#A7E4FF",
          outline="#3B84A8", bold=True)
    p.tag(door_b[0] + 26, 514, "→ B 后场天桥（同层）", 17, fill="#102F44", fg="#A7E4FF",
          outline="#3B84A8")

    # ---------------------------------------------------------- height ruler --
    rx = 326

    def zy(z):
        return 880 - z * 5.7

    p.line([(rx, zy(110)), (rx, zy(-42))], "#35616B", 2.4)
    for z in (96, 48, 0, -32):
        yy = zy(z)
        p.line([(rx - 8, yy), (rx + 8, yy)], "#7CA6AB", 2)
    p.line([(rx, zy(96)), (548, zy(96))], "#7F5A50", 1.6)
    p.line([(rx, zy(48)), (1010, zy(48))], "#6F633F", 1.4)
    p.line([(rx, zy(0)), (770, zy(0))], "#457A82", 1.4)
    p.line([(rx, zy(-32)), (500, zy(-32))], "#79612F", 1.4)
    layer_label(p, 56, 284, "L2  +96", "钢格回廊", "高处引流客 / 蓝卡回访门", ORANGE, "#1A1D29")
    layer_label(p, 56, 557, "L1  +48", "质检台", "3×16 台阶 / 霰弹枪", YELLOW, "#111F23")
    layer_label(p, 56, 858, "L0  0", "主厅", "刷手 ×2 / 掩体 / 2 个入口", CYAN, "#0E222B")
    p.tag(56, 1038, "B1  −32   下沉分拣槽", 22, fill="#2B2115", fg=AMBER, outline="#6F5826",
          bold=True, padx=15, pady=9)
    p.text(rx + 14, zy(72) - 12, "升降层高", 16, DIM, False, anchor="mm")
    p.poly([(rx, zy(104)), (rx - 6, zy(104) + 12), (rx + 6, zy(104) + 12)], DIM)
    p.poly([(rx, zy(-39)), (rx - 6, zy(-39) - 12), (rx + 6, zy(-39) - 12)], DIM)

    p.text(64, 1100, "拆开画只为看清层次：实际走法是从 L0 上楼到 L1 拿枪，再从 L0 东/北梯上 L2；打完 B 由 +96 后场天桥回 L2。",
           17, MUTED)


def sidebar(p: Pen):
    x0, y0, x1, y1 = 1442, 200, 1952, 1180
    p.rect((x0, y0, x1, y1), fill=PANEL, outline=EDGE, width=1.8, radius=26)
    # accent strip
    p.rect((x0 + 24, y0 + 24, x0 + 30, y0 + 72), fill=CYAN, radius=3)

    p.text(x0 + 46, y0 + 24, "高度层", 31, TEXT, True)
    p.text(x0 + 46, y0 + 62, "Doom units · 每级台阶 16", 18, MUTED)

    rows = [
        ("−32", "B1 分拣槽", "传送带 + 东西坡道", AMBER, "#31261B", "#D3AB59"),
        ("0", "L0 主厅", "主战层 · 掩体与走位", "#5AA8B0", "#18333B", "#437985"),
        ("+48", "L1 质检台", "抢霰弹枪 · 对下火力", YELLOW, "#302D20", "#897940"),
        ("+96", "L2 钢格回廊", "引流客 · 回访蓝门", ORANGE, "#33252F", "#8D5B5B"),
    ]
    yy = y0 + 90
    for val, name, detail, col, chipbg, chipedge in rows:
        p.rect((x0 + 24, yy, x0 + 116, yy + 44), fill=chipbg, outline=chipedge, radius=10, width=1.5)
        p.text(x0 + 70, yy + 22, val, 24, col, True, anchor="mm")
        p.text(x0 + 132, yy + 3, name, 23, TEXT, True)
        p.text(x0 + 132, yy + 30, detail, 18, MUTED)
        yy += 58

    p.line([(x0 + 24, yy + 1), (x1 - 24, yy + 1)], fill="#1D414C", width=1.5)
    p.text(x0 + 24, yy + 12, "B 晒单工位  舞台 +32 / 后场天桥 +96", 20, "#FFD0B5", True)
    p.text(x0 + 24, yy + 40, "A、C：+16 操作台（可跨上）；Boss：+32 分红台", 18, MUTED)

    # ---------------- height profile ----------------
    p.line([(x0 + 24, 580), (x1 - 24, 580)], fill="#1D414C", width=1.5)
    p.text(x0 + 24, 596, "高度剖面 · 示意", 28, TEXT, True)
    p.text(x0 + 24, 634, "看相对高度，不按真实剖切长度", 18, MUTED)
    gx0, gx1 = x0 + 72, x1 - 24
    base = 880
    scale = 1.36
    def gy(z): return base - z * scale

    # guides
    for z, lab, col in ((96, "+96", ORANGE), (48, "+48", YELLOW), (0, "0", "#7EAAAF"),
                         (-32, "−32", AMBER)):
        y = gy(z)
        for dx in range(int(gx0), int(gx1), 12):
            p.line([(dx, y), (dx + 6, y)], fill=rgb("#3C5A62", 150), width=1)
        p.text(x0 + 24, y, lab, 19, col, True, anchor="mm")

    # ground segments
    def seg(xa, xb, z):
        p.line([(xa, gy(z)), (xb, gy(z))], "#4C8188", 6, joint="curve")

    seg(gx0, gx0 + 44, 0)
    # pit
    p.poly([(gx0 + 44, gy(0)), (gx0 + 64, gy(-32)), (gx0 + 110, gy(-32)),
            (gx0 + 130, gy(0))], "#6B5328", AMBER, 2)
    for xx in range(gx0 + 68, gx0 + 108, 12):
        p.line([(xx, gy(-29)), (xx + 5, gy(-29))], "#E8BB56", 2)
    seg(gx0 + 130, gx0 + 166, 0)
    # L1 steps + slab
    x = gx0 + 166
    steps = 3
    rise = 48 / steps
    tread = 9
    for i in range(steps):
        zt = rise * (i + 1)
        p.line([(x, gy(0 if i == 0 else rise * i)), (x, gy(zt)), (x + tread, gy(zt))],
               YELLOW, 3, joint="curve")
        x += tread
    p.line([(x, gy(48)), (x + 78, gy(48))], "#D0A845", 9)
    p.line([(x + 4, gy(48) + 7), (x + 74, gy(48) + 7)], "#6B5B30", 2)
    # ground after L1
    l1_end = x + 68
    seg(l1_end, l1_end + 27, 0)
    # L2 steps (stylised) + slab + columns
    x2 = l1_end + 27
    for i in range(6):
        zt = 16 * (i + 1)
        p.line([(x2, gy(16 * i)), (x2, gy(zt)), (x2 + 7, gy(zt))],
               ORANGE, 2.6, joint="curve")
        x2 += 7
    topy = gy(96)
    p.line([(x2, topy), (gx1, topy)], "#B85F52", 9)
    p.line([(x2 + 5, topy + 7), (gx1 - 5, topy + 7)], "#5E3741", 2)
    for xx in (x2 + 15, x2 + 42, gx1 - 10):
        p.line([(xx, topy + 6), (xx, gy(0))], "#704853", 3)
    # B bridge marker
    p.line([(x2 + 46, topy - 22), (gx1 - 8, topy - 22)], "#56C6FF", 2)
    p.line([(x2 + 46, topy - 22), (x2 + 46, topy - 6)], "#56C6FF", 2)
    p.ellipse(x2 + 46, topy - 22, 4, 4, fill=BLUE)
    p.text(gx1 - 6, topy - 36, "蓝门回访 +96", 16, "#A7E5FF", True, anchor="ra")
    # labels under graph
    p.text(gx0 + 88, base + 26, "分拣槽", 17, MUTED, False, anchor="mb")
    p.text(gx0 + 251, base + 26, "质检台", 17, MUTED, False, anchor="mb")
    p.tag(gx1 - 4, base + 12, "钢格回廊", 16, fill="#2A222D", fg=ORANGE, outline="#6D4A50",
          bold=True, anchor="ra", padx=10, pady=4)

    # ---------------- how to fight ----------------
    p.line([(x0 + 24, 938), (x1 - 24, 938)], fill="#1D414C", width=1.5)
    p.text(x0 + 24, 952, "高差怎么打", 28, TEXT, True)
    bullets = [
        ("① 先上 +48", "拿霰弹枪，居高压住地面刷手；", "也可以下坑贴脸，但先看坡道在哪。", YELLOW),
        ("② 再看 +96", "拆掉廊上的引流客，少让它召无人机；", "留在地面也能借掩体打，不是唯一解。", ORANGE),
        ("③ 回访走 +96", "打完 B 从后场天桥过蓝门回大厅，", "沿上层换边——上下两层都成回路。", CYAN),
    ]
    by = 998
    for n, a, b, col in bullets:
        p.text(x0 + 24, by, n, 21, col, True)
        p.text(x0 + 172, by, a, 17, TEXT)
        p.text(x0 + 172, by + 25, b, 16, MUTED)
        by += 58

    p.text(W - 48, 1206, "示意图 · 非最终坐标 · 第一章设计稿 v1.1", 18, DIM, False, anchor="ra")


def main():
    p = Pen()
    background(p)
    header(p)
    ribbon(p)
    hero(p)
    sidebar(p)
    p.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()

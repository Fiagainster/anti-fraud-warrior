#!/usr/bin/env python3
"""Draw the three custom pickup sprites (placeholder art) and land them.

  python tools/gen_props.py            # 重画母版 + 落位到 game/sprites
  python tools/gen_props.py check      # 只看现状，不写文件

三个物件是流程上必经的（抉择终端 / 证据箱 / 主谋证据），原来借的是
Freedoom 的护甲、背包、蓝钥匙——语义完全错位。这里先画占位图把"借图"
这件事断掉，美术之后按 `art/sprites/<精灵名>/A.png` 覆盖同名母版即可，
尺寸和配色按 docs/角色美术设计.md §4.4 / §5 来。

母版写 art/sprites/（入库），引擎副本写 game/sprites/（入库），
锚点复用 tools/fix_offsets.py 的规则——不要在别处硬编码偏移。
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

# `python -I tools/gen_props.py` does not put the script dir on sys.path,
# so import the sibling anchor tool explicitly.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fix_offsets  # noqa: E402  (anchor rules, single source)

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "art" / "sprites"
GAME = ROOT / "game" / "sprites"

# 配色：一律压暗、低饱和。高饱和只留给玩家武器上的橙条。
INK = (18, 20, 26, 255)        # 1px 描边
STEEL_D = (40, 47, 60, 255)    # 外壳暗面
STEEL = (66, 78, 96, 255)      # 外壳中间调
STEEL_L = (98, 112, 132, 255)  # 外壳亮面
GLASS = (14, 16, 22, 255)      # 屏幕底
CYAN = (95, 208, 216, 255)     # 数据行 / 自发光
CYAN_D = (44, 104, 112, 255)   # 数据行暗部
PAPER = (216, 210, 192, 255)   # 纸、标签
PAPER_D = (160, 152, 132, 255)
RED = (140, 43, 43, 255)       # 封条、公章（压暗的红）
RED_L = (178, 66, 58, 255)


class Canvas:
    """Tiny drawing surface: inclusive integer boxes, 1px outlines, no AA."""

    def __init__(self, w: int, h: int):
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.px = self.im.load()
        self.w, self.h = w, h

    def rect(self, x0, y0, x1, y1, c):
        for y in range(max(0, y0), min(self.h - 1, y1) + 1):
            for x in range(max(0, x0), min(self.w - 1, x1) + 1):
                self.px[x, y] = c

    def outline(self, x0, y0, x1, y1, c=INK):
        self.rect(x0, y0, x1, y0, c)
        self.rect(x0, y1, x1, y1, c)
        self.rect(x0, y0, x0, y1, c)
        self.rect(x1, y0, x1, y1, c)

    def result(self) -> Image.Image:
        return self.im


# ------------------------------------------------------------- terminal --

def terminal():
    """48x56 立式机柜：下面底座、中间屏幕、顶上红灯表示"有抉择待答"。

    读法靠轮廓：竖长方形 + 一条亮青屏幕。远看是"一台机器"，不是"一坨东西"。
    """
    c = Canvas(48, 56)

    # 底座：比机身宽，让人一眼看出它立在地上
    c.rect(5, 50, 42, 54, STEEL_D)
    c.outline(5, 50, 42, 54)

    # 机身：左边一列亮面，右边压暗，给个体积
    c.rect(7, 3, 40, 49, STEEL)
    c.rect(7, 3, 12, 49, STEEL_L)
    c.rect(34, 3, 40, 49, STEEL_D)
    c.outline(7, 3, 40, 49)

    # 屏幕凹槽
    c.rect(14, 9, 34, 36, GLASS)
    c.outline(14, 9, 34, 36, STEEL_D)

    # 屏幕上的"数据行"：长度不一，像在滚日志
    rows = [(13, 30), (15, 29), (18, 33), (13, 26), (16, 31), (14, 28)]
    for i, (xa, xb) in enumerate(rows):
        y = 12 + i * 4
        c.rect(xa, y, xb, y, CYAN if i % 3 == 0 else CYAN_D)
    # 屏幕底部一条亮青高光，暗示自发光
    c.rect(14, 35, 34, 35, CYAN_D)

    # 指示灯：暗红底 + 亮红点，表示"等你作答"
    c.rect(36, 5, 39, 8, RED)
    c.rect(37, 6, 38, 7, RED_L)

    # 顶部天线
    c.rect(23, 0, 24, 2, STEEL_L)
    c.rect(23, 0, 24, 0, CYAN)

    # 键盘条
    c.rect(14, 40, 34, 46, STEEL_D)
    for x in range(15, 34, 3):
        c.rect(x, 42, x + 1, 44, STEEL)

    return c.result()


# --------------------------------------------------------------- crate --

def evidence():
    """32x24 证物箱：米白箱体 + 红十字封条 + 顶部标签。

    轮廓矮而宽，和终端（竖长）形成对比；红色是唯一的暖色，远看就是个
    "被查封的东西"。
    """
    c = Canvas(32, 24)

    # 箱体
    c.rect(3, 6, 28, 21, PAPER)
    c.rect(3, 17, 28, 21, PAPER_D)   # 下半截压暗，像有厚度
    c.outline(3, 6, 28, 21)

    # 封条：横带压满，竖带偏右。居中的十字会读成"礼物盒丝带"，偏一点才像
    # 一条贴歪的封条胶带。
    c.rect(20, 6, 22, 21, RED)
    c.rect(3, 12, 28, 13, RED)
    c.rect(20, 12, 22, 13, RED_L)    # 交叠处亮一点，别糊成一片

    # 顶上的标签：一张塞在箱子上的纸，压住封条上端
    c.rect(7, 2, 19, 6, PAPER)
    c.outline(7, 2, 19, 6, PAPER_D)
    c.rect(9, 4, 17, 4, PAPER_D)     # 标签上的一行"字"

    # 箱底一道阴影，让它"坐"在地上
    c.rect(4, 22, 27, 22, STEEL_D)
    return c.result()


# ---------------------------------------------------------------- proof --

def master_proof():
    """26x26 主谋证据：一叠账本 + 一枚红章。

    红章是"铁证"的视觉锤——第三章底色是藏蓝，这枚红点是全画面最跳的东西，
    捡它的理由不用文字解释。
    """
    c = Canvas(26, 26)

    # 纸摞：三张错开的边，暗示"一叠"
    for i, (x0, x1, y0) in enumerate(((4, 21, 12), (5, 22, 10), (3, 20, 8))):
        c.rect(x0, y0, x1, 23, PAPER if i % 2 == 0 else PAPER_D)
        c.outline(x0, y0, x1, 23)
    # 账本上的横线（"数字"）
    for y in range(13, 22, 3):
        c.rect(7, y, 18, y, PAPER_D)

    # 红章：切掉四个角，圆形感靠这一手，不然就是个红方块
    c.rect(12, 2, 23, 11, RED)
    for x, y in ((12, 2), (23, 2), (12, 11), (23, 11)):
        c.px[x, y] = (0, 0, 0, 0)
    c.rect(13, 2, 22, 2, RED)
    c.rect(13, 11, 22, 11, RED)
    c.rect(12, 3, 12, 10, RED)
    c.rect(23, 3, 23, 10, RED)
    c.rect(14, 4, 21, 9, RED_L)
    # 章里的图案抽象成一个小十字，别画字（这个尺寸画字必糊）
    c.rect(17, 5, 18, 8, RED)
    c.rect(15, 6, 20, 7, RED)

    # 底部一道书挡阴影
    c.rect(3, 24, 22, 24, STEEL_D)
    return c.result()


# --------------------------------------------------------------- APP ----

def app():
    """16x22 手机：深色机身 + 青屏 + 绿色对勾，远看是“装了个应用”。

    尺寸小是故意的：它是隐藏区奖励，不是地上会挡视线的箱子。"""
    c = Canvas(16, 22)
    c.rect(3, 2, 12, 20, STEEL_D)
    c.outline(2, 1, 13, 21)
    c.rect(4, 4, 11, 9, GLASS)
    c.rect(5, 5, 10, 8, CYAN_D)
    # shield/check abstraction: one bright vertical + one diagonal
    c.rect(7, 5, 8, 8, CYAN)
    c.rect(6, 7, 9, 8, CYAN)
    c.rect(5, 17, 10, 18, CYAN_D)
    c.px[5, 18] = (40, 205, 120, 255)
    return c.result()


# ------------------------------------------------------- map props ------

def server():
    """24x40 server rack: dark steel, cyan status LEDs, orange warning band."""
    c = Canvas(24, 40)
    c.rect(2, 4, 21, 38, STEEL_D)
    c.outline(1, 3, 22, 39)
    c.rect(3, 6, 20, 10, GLASS)
    for y in range(8, 10, 2):
        for x in range(5, 19, 4):
            c.px[x, y] = CYAN
    c.rect(3, 13, 20, 18, STEEL)
    c.rect(3, 20, 20, 21, (235, 165, 64, 255))
    for y in range(23, 36, 5):
        c.rect(4, y, 19, y + 1, GLASS)
        for x in range(6, 18, 4):
            c.px[x, y] = CYAN_D if (x + y) % 3 else CYAN
    c.rect(4, 36, 19, 36, STEEL_L)
    return c.result()


def neon():
    """32x40 neon shop sign on a pole: chat-bubble outline, teal/magenta."""
    c = Canvas(32, 40)
    c.rect(14, 22, 17, 39, STEEL_D)
    c.outline(13, 21, 18, 39)
    # sign body
    c.rect(2, 2, 29, 23, (18, 16, 28, 255))
    c.outline(1, 1, 30, 24)
    c.rect(4, 4, 27, 21, (28, 20, 44, 255))
    # neon chat bubble
    c.rect(6, 6, 25, 18, (10, 40, 48, 255))
    c.outline(5, 5, 26, 19, (40, 205, 184, 255))
    c.rect(10, 9, 21, 15, (40, 205, 184, 255))
    c.rect(10, 9, 21, 10, (160, 240, 210, 255))
    c.rect(9, 20, 13, 22, (40, 205, 184, 255))
    # magenta price tag
    c.rect(21, 11, 25, 14, (235, 90, 160, 255))
    c.px[23, 12] = (255, 190, 230, 255)
    return c.result()


def desk():
    """44x28 reception / evidence desk with a small monitor and folders."""
    c = Canvas(44, 28)
    c.rect(2, 12, 41, 26, STEEL)
    c.outline(1, 11, 42, 27)
    c.rect(2, 12, 41, 14, STEEL_L)
    c.rect(3, 16, 40, 25, STEEL_D)
    c.rect(5, 18, 12, 24, STEEL)
    c.rect(14, 18, 21, 24, STEEL)
    c.rect(23, 18, 30, 24, STEEL)
    # monitor
    c.rect(29, 4, 40, 11, GLASS)
    c.outline(28, 3, 41, 12)
    c.rect(30, 5, 39, 10, CYAN_D)
    c.rect(31, 6, 38, 7, CYAN)
    # paper folder
    c.rect(4, 9, 18, 12, PAPER)
    c.outline(3, 8, 19, 13, PAPER_D)
    c.rect(6, 10, 16, 10, RED)
    return c.result()


def crate():
    """28x22 dark evidence crate with a cyan tamper seal."""
    c = Canvas(28, 22)
    c.rect(2, 5, 25, 20, STEEL_D)
    c.outline(1, 4, 26, 21)
    c.rect(3, 6, 24, 8, STEEL)
    c.rect(4, 10, 23, 19, STEEL_D)
    c.rect(5, 12, 22, 13, STEEL)
    c.rect(12, 10, 15, 20, CYAN_D)
    c.rect(12, 12, 15, 13, CYAN)
    c.rect(6, 15, 10, 19, GLASS)
    c.rect(18, 15, 22, 19, GLASS)
    return c.result()


# ------------------------------------------------- 房间叙事道具 (R6) ------
#
# 四章的主题不能只靠墙体材质。反诈的辨识度要"推门就能看见"：一排工位上的
# 手机架与补光灯、墙上的扫码海报、"境外客服月入三万"的招聘广告、摊主手边的
# POS 机与一叠卡、门上的封条、桌上翻开的话术本。
#
# 这些都不改几何、不改玩法，只替换原来那几个通用摆件（机柜/霓虹/木箱）的
# 位置，所以不存在"卡在墙里"的新风险——先拿同坐标换皮，再按需要加密度。

def qr_poster():
    """28x40 扫码进群海报：白底、红头、中间一块二维码。

    读法：竖长条 + 明显的大方块码。远看就知道"这里让人扫码"。
    """
    c = Canvas(28, 40)
    # 立杆+底座
    c.rect(5, 34, 7, 38, STEEL_D)
    c.rect(20, 34, 22, 38, STEEL_D)
    c.rect(3, 37, 24, 39, STEEL_D)
    # 海报面
    c.rect(2, 2, 25, 34, PAPER)
    c.outline(1, 1, 26, 35)
    # 红头（"扫码进群领红包"）
    c.rect(3, 3, 24, 9, RED)
    c.rect(5, 5, 12, 6, RED_L)
    c.rect(15, 5, 22, 6, RED_L)
    # 二维码：三个定位角 + 中间散点
    c.rect(7, 13, 20, 26, GLASS)
    for x0, y0 in ((8, 14), (16, 14), (8, 22)):
        c.rect(x0, y0, x0 + 3, y0 + 3, INK)
        c.rect(x0 + 1, y0 + 1, x0 + 2, y0 + 2, PAPER)
    for x, y in ((13, 14), (14, 16), (12, 18), (15, 19), (13, 21),
                 (17, 22), (11, 24), (18, 24), (15, 25), (9, 20)):
        c.px[x, y] = PAPER
    # 底部两行"说明字"
    c.rect(5, 29, 22, 29, PAPER_D)
    c.rect(5, 32, 16, 32, PAPER_D)
    return c.result()


def job_ad():
    """32x40 招聘广告：红底黄条，像贴在墙上的小广告。

    黄色横条抽象成"月入三万"那几行大字——这个尺寸不画字，靠配色和版式。
    """
    c = Canvas(32, 40)
    c.rect(3, 36, 8, 39, STEEL_D)     # 支脚
    c.rect(23, 36, 28, 39, STEEL_D)
    # 红底
    c.rect(2, 2, 29, 35, RED)
    c.outline(1, 1, 30, 36)
    c.rect(3, 3, 28, 34, (120, 36, 36, 255))
    # 顶部白条（标题）
    c.rect(4, 5, 27, 9, PAPER)
    c.rect(6, 7, 15, 7, STEEL_D)
    # 三行黄字（金额）
    for y in (13, 18, 23):
        c.rect(6, y, 25 - (y - 13), y + 2, (235, 196, 72, 255))
    # 右下角"扫码"块
    c.rect(19, 26, 27, 32, PAPER)
    c.rect(21, 28, 25, 31, GLASS)
    return c.result()


def pos_machine():
    """26x18 POS 机 + 一叠卡：摊主手边的收钱工具。

    关键读法：小机身 + 一叠斜插的卡。只有这两样一起出现才是"黑市收钱"。
    """
    c = Canvas(26, 18)
    # 机身
    c.rect(2, 4, 15, 16, STEEL)
    c.outline(1, 3, 16, 17)
    c.rect(3, 5, 14, 9, GLASS)
    c.rect(5, 6, 12, 7, CYAN)
    # 键盘点阵
    for y in (11, 13, 15):
        for x in (4, 7, 10, 13):
            c.px[x, y] = STEEL_L
    # 一叠卡（斜插）
    for i, (x0, y0) in enumerate(((16, 9), (18, 11), (20, 13))):
        c.rect(x0, y0, x0 + 5, y0 + 4, PAPER if i % 2 == 0 else PAPER_D)
        c.outline(x0, y0, x0 + 5, y0 + 4, INK)
    c.rect(17, 10, 21, 10, RED)       # 卡上的磁条
    c.rect(19, 12, 23, 12, RED)
    return c.result()


def ring_light():
    """28x48 补光灯 + 手机架：直播/拍"收益截图"的工位标配。

    环形灯要能一眼读成"环"：白圈 + 中间真的抠空（透出背后的墙），
    手机用夹臂挂在灯前偏下，别挡住整个洞。
    """
    c = Canvas(28, 48)
    # 三脚架
    c.rect(12, 28, 15, 41, STEEL_D)
    c.outline(11, 28, 16, 41)
    c.rect(4, 41, 23, 43, STEEL)
    c.outline(3, 41, 24, 43)
    # 环：外框白、内圈抠空
    c.rect(3, 3, 24, 26, STEEL_D)
    c.outline(2, 2, 25, 27)
    c.rect(4, 4, 23, 25, (232, 238, 246, 255))
    c.rect(8, 8, 19, 21, (0, 0, 0, 0))
    c.rect(8, 8, 19, 8, (150, 158, 172, 255))    # 洞顶一道内阴影
    # 夹臂 + 手机（挂在灯前偏下）
    c.rect(13, 24, 14, 29, STEEL_D)
    c.rect(10, 27, 17, 36, GLASS)
    c.outline(9, 26, 18, 37)
    c.rect(11, 28, 16, 30, CYAN_D)
    c.rect(11, 32, 14, 32, (235, 196, 72, 255))  # 屏幕上一条"收益"
    return c.result()


def seal_strip():
    """20x26 封条：门板上竖贴的白条 + 红章。

    这个尺寸画斜贴会糊成一坨，所以竖贴：门板 + 一条纸 + 中间红章，
    比"斜条"更容易读成"封条"。
    """
    c = Canvas(20, 26)
    # 门板
    c.rect(1, 2, 18, 24, STEEL_D)
    c.outline(0, 1, 19, 25)
    c.rect(2, 3, 17, 8, STEEL)
    c.rect(2, 18, 17, 23, STEEL)
    # 竖贴的纸封条
    c.rect(7, 1, 12, 25, PAPER)
    c.rect(7, 1, 7, 25, PAPER_D)
    c.rect(12, 1, 12, 25, PAPER_D)
    # 封条上的两道红字块
    c.rect(8, 3, 11, 4, RED)
    c.rect(8, 21, 11, 22, RED)
    # 中间红章（切角 = 圆）
    c.rect(6, 9, 13, 16, RED)
    for x, y in ((6, 9), (13, 9), (6, 16), (13, 16)):
        c.px[x, y] = (0, 0, 0, 0)
    c.rect(8, 11, 11, 12, RED_L)
    c.rect(9, 11, 10, 14, RED_L)
    return c.result()


def script_book():
    """28x18 话术本：摊开的两页 A4 + 红笔标记。

    摊开的书是这个行业最典型的道具：每一句"亲，在吗"都是照着念的。
    """
    c = Canvas(28, 18)
    # 桌面阴影
    c.rect(2, 15, 25, 16, STEEL_D)
    # 左页 / 右页
    c.rect(2, 3, 13, 14, PAPER)
    c.rect(14, 3, 25, 14, PAPER_D)
    c.outline(1, 2, 26, 15)
    c.rect(13, 3, 14, 14, INK)       # 书脊
    # 两页上的"字"
    for y in (5, 7, 9, 11, 13):
        c.rect(4, y, 11, y, (120, 116, 104, 255))
        c.rect(16, y, 23 - (y % 4), y, (120, 116, 104, 255))
    # 红笔：划掉一行 + 打勾
    c.rect(16, 9, 22, 9, RED_L)
    c.rect(20, 11, 20, 13, RED)
    c.px[21, 13] = RED
    c.px[22, 12] = RED
    return c.result()


def red_envelope():
    """16x12 地上的红包（诱饵）：红封 + 金条封口。

    故意画得"太干净、太亮"——它就该看起来值得捡。
    """
    c = Canvas(16, 12)
    c.rect(2, 1, 13, 10, RED)
    c.outline(1, 0, 14, 11)
    c.rect(2, 1, 13, 3, RED_L)
    # 金色封口
    c.rect(7, 1, 8, 6, (235, 196, 72, 255))
    c.rect(6, 4, 9, 5, (235, 196, 72, 255))
    # 一点高光，让人想伸手
    c.px[4, 2] = (255, 220, 220, 255)
    c.px[11, 6] = (255, 220, 220, 255)
    return c.result()


# ------------------------------------------------------- keycard tints --
#
# 图鉴的装备页要区分蓝卡 / 黄卡 / 红卡，而门锁用的是引擎标准
# BlueCard / YellowCard / RedCard。三种卡本来同版式，所以蓝/黄直接由红卡
# 母版 BKEYA0 换主色：黑描边和白顶条不动，只替换三段红。
KEY_RED = [(92, 44, 51), (120, 58, 65), (169, 81, 89)]
KEY_BLUE = [(40, 52, 104), (56, 76, 150), (86, 120, 222)]
KEY_YELLOW = [(92, 74, 28), (132, 106, 42), (204, 170, 76)]


def keycard_tint(palette):
    """BKEYA0（红卡母版）→ 蓝卡 / 黄卡精灵，尺寸和形状完全一致。"""
    im = Image.open(GAME / "BKEYA0.png").convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            # 只改红卡的三段主色；纯黑描边、白色顶条离这三段很远。
            near = min(range(3),
                       key=lambda i: (r - KEY_RED[i][0]) ** 2
                       + (g - KEY_RED[i][1]) ** 2 + (b - KEY_RED[i][2]) ** 2)
            d = ((r - KEY_RED[near][0]) ** 2 + (g - KEY_RED[near][1]) ** 2
                 + (b - KEY_RED[near][2]) ** 2)
            if d < 2600:
                px[x, y] = (*palette[near], a)
    return im


# ---------------------------------------------------------------- land --

# 精灵名 → (画布, 生成函数, 一句话说明)
PROPS = [
    ("FZGT", terminal, "抉择终端：立式机柜，屏幕亮青，顶上红灯=有题待答"),
    ("FZEV", evidence, "证据箱：米白箱体 + 红十字封条"),
    ("FZPF", master_proof, "主谋证据：一叠账本 + 一枚红章"),
    ("BLUK", lambda: keycard_tint(KEY_BLUE), "蓝卡：同版式换蓝色主色"),
    ("YELK", lambda: keycard_tint(KEY_YELLOW), "黄卡：同版式换黄色主色"),
    ("FZAP", app, "国家反诈中心 APP：隐藏区 +50 上限"),
    ("FZSV", server, "服务器机柜：工厂/档案室"),
    ("FZNS", neon, "夜市霓虹招牌"),
    ("FZDS", desk, "警局前台 / 证据桌"),
    ("FZCR", crate, "证据箱/货箱（装饰）"),
    # R6 房间叙事道具：四章各摆一套，让"这是诈骗现场"不用一个字
    ("FZQR", qr_poster, "扫码进群海报：竖长条 + 大方块码，远看就知道让人扫码"),
    ("FZAD", job_ad, "招聘广告：红底黄条，'境外客服月入三万'那种小广告"),
    ("FZPO", pos_machine, "POS 机 + 一叠卡：黑市摊主的收钱工具"),
    ("FZLS", ring_light, "补光灯 + 手机架：拍收益截图的直播工位"),
    ("FZSF", seal_strip, "封条：门板上的白条 + 红章（已封停）"),
    ("FZSB", script_book, "话术本：摊开的两页 A4 + 红笔标记"),
    ("FZRT", red_envelope, "地上的红包（诱饵）：捡了刷伏击，不掉血"),
]


def land(name: str, im: Image.Image, mode: str) -> None:
    """母版进 art/sprites/，引擎副本进 game/sprites/，并按规则写 grAb。

    mode 三档，关键点是 `apply` **绝不覆盖已有母版**：母版一旦被你手画过，
    它就是这个物件的唯一真源，生成器只负责把它同步进引擎并补锚点。
    """
    src = ART / name / "A.png"
    dst = GAME / (name + "A0.png")

    if mode == "check":
        have = "有母版" if src.exists() else "缺母版"
        print("  %-6s %-6s %dx%-3d -> %s" % (name, have, im.width, im.height,
                                             dst.relative_to(ROOT)))
        return

    if mode == "force" or not src.exists():
        src.parent.mkdir(parents=True, exist_ok=True)
        im.save(src)
        action = "重画占位" if mode == "force" else "新建占位"
    else:
        action = "沿用母版"

    im = Image.open(src)                      # 以母版为准，别用刚生成的
    im.save(dst)                              # 引擎副本到这里还是裸 PNG
    hotx, hoty = fix_offsets.desired_offset(name, im.width, im.height)
    fix_offsets.rewrite(dst, hotx, hoty, backup=False)   # 写 grAb
    print("  %-6s %-8s %dx%-3d  grAb=(%d,%d)"
          % (name, action, im.width, im.height, hotx, hoty))


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    mode = argv[0] if argv else "apply"
    if mode not in ("check", "apply", "force"):
        raise SystemExit("usage: gen_props.py [check|apply|force]\n"
                         "  check  只报告，不写文件\n"
                         "  apply  生成缺的占位，同步已有母版到引擎并补锚点\n"
                         "  force  连已有母版一起重画成占位（会覆盖手画的图）")
    print({"check": "核对", "apply": "同步", "force": "强制重画"}[mode]
          + " 自定义物件与钥匙卡")
    for name, fn, note in PROPS:
        print(" ", note)
        land(name, fn(), mode)
    if mode != "check":
        print("\n锚点已按 tools/fix_offsets.py 的规则写入；"
              "复跑 `fix_offsets.py check` 应报 0 need offset")
    return 0


if __name__ == "__main__":
    sys.exit(main())

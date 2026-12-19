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

from PIL import Image, ImageEnhance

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
        "第一章「刷单深渊」的巨型立体分拣大厅：前景是下沉的传送带槽和一条蓝色格栅流水线，"
        "中景是一名穿深色战术服的年轻反诈队员背影，肩上反光条，站在钢格平台上向下观察；"
        "左侧有升高的质检台和金属楼梯，远处是悬空钢格回廊、金属柱列与蓝色回访门；"
        "空间从低到高层层叠叠，强烈纵深和垂直层次；画面没有怪物；主体在画面上半部；"
        "冷蓝钢灰主调，传送带青色发光，少量暖橙指示灯" + TAIL
    ),
    "FZINTRO3": (
        "骗子培训室里的晒单摆拍舞台：三盏明亮的补光灯照着桌面，一部学生的智能手机和散热架立在光里，"
        "旁边是叠放的假红包、到账截图卡片、话术本和杂乱补光灯电线；"
        "桌后是一块贴满任务卡片和收益图表的深色任务板；前景地面落着两枚蓝绿色防骗盾碎片；"
        "冷青与暗红灯光交织，舞台像一场被揭穿的直播；主体在画面上半部分，不用人物特写" + TAIL
    ),
    "FZINTRO4": (
        "第一章分拣大厅的剖面式广角全景，像一张可以走进去的立体关卡图："
        "下方是下沉的传送带流水线槽，中间是质检高台和金属楼梯，上层是环形钢格回廊与连接晒单舞台的天桥；"
        "一条由三枚发光钥匙卡组成的路线从左边蓝门、穿过黄色门与财务冻结屏、向右边的红色审判门和分红台高台延伸；"
        "远处是巨大的股息台和四根柱子，台后是通往出口的暖光；"
        "不要出现文字与UI，强调清晰的上下两层和换线回访路径；冷蓝钢灰主调，青绿路线光与暖橙终点光" + TAIL
    ),
    # 第二章「装备黑市」：3 张独立开场图（当前代码页 0..2 共用 FZIN21；
    # 重绘完成后会在 fz_ui.zs 的 mChapter==2 分支改为按页取这三张）。
    "FZIN21": (
        "雨夜的城郊夜市入口：一个年轻学生低头看着发亮的手机，手机屏幕里是抽象的“三折皮肤”礼包图案和"
        "便宜得反常的价格标签形状，没有文字；他身旁是一排挂着彩色雨棚的夜市摊、塑料凳和潮湿的街面，"
        "远处有被霓虹照亮的金属楼梯通向高处；冷蓝雨夜，橙色摊位灯，紫红霓虹点缀；主体在画面上半部" + TAIL
    ),
    "FZIN22": (
        "异常立体的夜市大厅俯瞰广角：两层高的夜市里，上层钢格回廊和一条高栈桥横跨画面上方，"
        "几个蒙面或戴兜帽的暗色人影趴在高处栏杆边，对着下面的摊位和玩家打手势、招手；"
        "下层是两排带顶棚的黑市摊位、货架、交易台和无数发光的手机屏幕，"
        "但所有屏幕都只画抽象的红包、卡片、眼睛和断链图标，不出现文字；"
        "玩家从低处仰头能看见高层敌人和一段下行楼梯；冷青与暗紫主调，金黄色摊灯和红色警示点" + TAIL
    ),
    "FZIN23": (
        "装备黑市的地下拍卖厅：中央是一座被红色拍卖号和金色地灯围着的高台，台上摆着木槌、"
        "账本和成堆的手机卡，没有真实品牌或文字；一个高大的黑衣商人剪影站在台中央，"
        "他周围的地面四角各有一个发红光的圆形落点，每个落点旁立着一块拍卖号牌；"
        "台下是四根低矮的砖柱和阴暗的观众席，透视正面宏大；暗红、炭黑与冷青对比；主体在画面上半部" + TAIL
    ),
    # 第三章「警服幻影」：3 张独立开场图（重绘后会改 fz_ui.zs mChapter==3
    # 分支按页取 FZIN31/32/33）。
    "FZIN31": (
        "雨夜出租屋桌面近景：一部亮着的手机屏幕上弹出抽象的“安全账户/通缉令”通知界面，"
        "只有红色警示条、空白头像框和转账箭头形状，没有任何文字、徽章或真实机关标识；"
        "旁边椅子上搭着一件没有徽章的深蓝色道具警服和一张空白证件夹，露出木制衣架；"
        "冷蓝夜色中一点台灯暖光，紧张但不猎奇；主体在画面上半部" + TAIL
    ),
    "FZIN32": (
        "一座假警局接警大厅的剖面式广角，像掀开摄影棚侧幕：正面是整洁的瓷砖大厅、玻璃受理窗口、"
        "前台和长椅，色调冷蓝、秩序井然；右侧或画面一角清楚露出布景背面——未上漆的木架、"
        "交叉支撑、电缆、摄影补光灯和搭了一半的空白公告板；所有警服都只是无徽章的蓝色道具剪影，"
        "不出现真实警徽、机关名、文字和编号；玩家能一眼看出“前厅像警局，背后是戏台”；主体在上半部" + TAIL
    ),
    "FZIN33": (
        "假视频办案指挥棚：一面蓝底金线的巨大背景板前站着一个高大的黑衣主谋剪影，"
        "台面上摆着空白卷宗、木槌和红色圆章形状的道具；四角是摄影灯架和景片柱，"
        "画面右下角一角幕布被掀起，露出后面的木架、电缆和支撑杆；地面有冷青色反光和暖红警示灯；"
        "没有任何真实警徽、警官证、机关名称、文字或通缉令样例；主体在画面上半部，戏剧感强" + TAIL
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
    # The auction-hall generation came back very dark after 48-colour
    # quantisation; lift it before downsampling so the boss silhouette,
    # dais and four red anchor lamps read on a normal monitor.
    if name == "FZIN23":
        img = ImageEnhance.Brightness(img).enhance(1.85)
        img = ImageEnhance.Contrast(img).enhance(1.08)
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

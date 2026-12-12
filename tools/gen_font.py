#!/usr/bin/env python3
"""Generate GZDoom Unicode folder fonts from a TTF.

Output layout:
    game/fonts/fzfont/<HEX_CODEPOINT>.png          (white)
    game/fonts/fzfont_red/<HEX_CODEPOINT>.png      (pre-colored)
    game/fonts/fzfont_blue/...
    game/fonts/fzfont_gold/...
    game/fonts/fzfont_green/...
    game/fonts/fzfont_cyan/...
    game/fonts/fzfont_yellow/...
    game/fonts/fzfont_gray/...

Why pre-colored fonts? GZDoom's palette translations (Font.CR_RED etc.)
darken truecolor folder-font glyphs. Baking the color into the glyph is
deterministic and keeps the pixel-art look.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TTF = (ROOT / "vendor/fusion-pixel-2026.11.10"
               / "fusion-pixel-12px-proportional-zh_hans.ttf")
DEFAULT_SIZE = 12
FONT_ROOT = ROOT / "game" / "fonts"


def _text_sources() -> list[Path]:
    """Every file whose text can reach the screen.

    Missing any of these is exactly how a sentence ends up with holes: the
    atlas only covers what this list scanned. zscript used to be the only
    source, so MAPINFO episode names, MENUDEF entries and the LANGUAGE table
    were blank for whole words (and any string added after the last font
    build stayed blank until someone deleted game/fonts by hand).
    """
    game = ROOT / "game"
    return (sorted((game / "zscript").glob("*.zs"))
            + [game / "language" / "language.txt",
               game / "mapinfo" / "MAPINFO",
               game / "menudef" / "menudef.txt",
               game / "gameinfo" / "GAMEINFO"])


def collect_charset() -> str:
    """Base charset + every char found in on-screen text sources.

    `.zs` files only contribute their quoted strings (identifiers and
    comments are not drawn); the table files are scanned whole, comments
    included - a few wasted glyphs is cheaper than a missing one.
    """
    base = set(CHARSET)
    for src in _text_sources():
        if not src.exists():
            continue
        text = src.read_text(encoding="utf-8", errors="replace")
        chunks = re.findall(r'"([^"]*)"', text) if src.suffix == ".zs" else [text]
        for chunk in chunks:
            for ch in chunk:
                if not ch.isspace():
                    base.add(ch)
    return "".join(sorted(base))

COLORS: dict[str, tuple[int, int, int]] = {
    "fzfont": (255, 255, 255),
    "fzfont_red": (255, 72, 72),
    "fzfont_blue": (96, 168, 255),
    "fzfont_gold": (255, 200, 72),
    "fzfont_green": (96, 255, 144),
    "fzfont_cyan": (96, 224, 255),
    "fzfont_yellow": (255, 236, 96),
    "fzfont_gray": (176, 176, 176),
}

# Characters used by the demo UI and test strings. Extend this list freely.
CHARSET = (
    "0123456789"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
    ":/%.,!?-+()[]<>#*_=|"
    "，。！？：；、（）《》“”‘’·—…"
    "反诈战士警惕值防骗盾证据案件进度任务目标分数时间生命护甲弹药钥匙线索骗局识破失误安全危险提示电话网络转账刷单返利客服群主托儿警察银行冻结链喇叭国家中心"
    "开始继续退出设置帮助返回重试得分评级知识档案行动简报结算成功失败完成已达成未达成"
    "操作说明读取保存新游戏载入存档主菜单确认取消是否宣传互动游戏"
    "当前等级骗术虚假投资理财冒充公检法杀猪盘养老换脸不要垫付共享屏幕点击链接陌生来电个人信息汇款多核实"
    "第一二三四五关共层进入到离开启关闭门宝箱你好欢迎勇士特勤探员"
    "预防预警举报止损挽回金额案例复盘教训牢记"
)


def render_glyphs(ttf: Path, out_dir: Path, size: int, color: tuple[int, int, int],
                  charset: str, force: bool = False) -> tuple[int, int, int, int]:
    """Render the atlas, writing only what is missing unless `force`/stale.

    Incremental on purpose: a full rebuild rewrites ~900 glyphs x 8 colours
    on every build, which churns the repo. Glyphs already on disk are kept as
    long as `font.inf` (height + space width) still matches this TTF/size -
    that mismatch is the signal that *all* of them are stale.
    """
    font = ImageFont.truetype(str(ttf), size=size)
    ascent, descent = font.getmetrics()
    height = ascent + descent
    space_width = max(1, int(round(font.getlength(" "))))

    out_dir.mkdir(parents=True, exist_ok=True)
    info = out_dir / "font.inf"
    want_info = f"FontHeight {height}\nSpaceWidth {space_width}\n"
    stale = (force or not info.exists()
             or info.read_text(encoding="ascii", errors="replace") != want_info)
    if stale:
        for old in out_dir.glob("*.png"):
            old.unlink()

    seen: set[str] = set()
    generated = 0
    blank: list[str] = []
    for ch in charset:
        if ch.isspace() or ch in seen:
            continue
        seen.add(ch)
        code = ord(ch)
        dst = out_dir / f"{code:04X}.png"
        if not stale and dst.exists():
            continue
        advance = max(1, int(round(font.getlength(ch))))
        img = Image.new("RGBA", (advance, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.text((0, ascent), ch, font=font, fill=(*color, 255), anchor="ls")

        # Pixel fonts should be 1-bit; kill FreeType's grey edge pixels.
        inked = 0
        px = img.load()
        for y in range(height):
            for x in range(advance):
                r, g, b, a = px[x, y]
                on = a >= 128
                px[x, y] = (*color, 255) if on else (0, 0, 0, 0)
                inked += on

        img.save(dst)
        generated += 1
        # The TTF has no glyph for this char: the file would be empty and the
        # word would show a hole. Report it instead of shipping a blank.
        if inked == 0:
            blank.append(ch)

    if blank:
        print("WARN 字体里没有这些字（会显示成空白，建议改写用词）：%s"
              % "".join(blank))

    info.write_text(want_info, encoding="ascii")
    return generated, height, space_width, len(seen)


def render_preview(ttf: Path, size: int, path: Path) -> None:
    font = ImageFont.truetype(str(ttf), size=size)
    ascent, descent = font.getmetrics()
    line_h = ascent + descent
    lines = [
        "反诈战士 警惕值 100",
        "防骗盾 50  证据 30",
        "案件进度 1/5  识破骗局 3",
        "提示：不要垫付，不要共享屏幕",
        "96110 国家反诈中心",
    ]
    img = Image.new("RGBA", (260, line_h * len(lines) + 12), (16, 16, 16, 255))
    draw = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        draw.text((4, 4 + ascent + i * line_h), line, font=font, fill=(255, 255, 255, 255), anchor="ls")
    img = img.resize((img.width * 3, img.height * 3), Image.Resampling.NEAREST)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ttf", type=Path, default=DEFAULT_TTF)
    parser.add_argument("--size", type=int, default=DEFAULT_SIZE)
    parser.add_argument("--preview", type=Path, default=Path("build/font_preview.png"))
    parser.add_argument("--force", action="store_true",
                        help="rebuild every glyph (换字重/字号后必须加)")
    args = parser.parse_args()

    if not args.ttf.exists():
        raise SystemExit(f"TTF not found: {args.ttf}")

    charset = collect_charset()
    print(f"charset: {len(charset)} chars")
    total_new = 0
    for name, color in COLORS.items():
        count, height, space, size = render_glyphs(
            args.ttf, FONT_ROOT / name, args.size, color, charset, force=args.force)
        total_new += count
        print(f"{name}: +{count} glyph(s), {size} known, height={height}, space={space}")

    render_preview(args.ttf, args.size, args.preview)
    print(f"{total_new} glyph file(s) written; preview -> {args.preview}")



if __name__ == "__main__":
    main()

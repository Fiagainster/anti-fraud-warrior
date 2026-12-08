"""Generate the 10 ending case cards from FZCaseData.

The cards used to be hand-made PNGs whose text drifted from the in-game
case archive (e.g. "刷单本身违法" / "96110 是唯一反诈专线").  This script
parses game/zscript/fz_cases.zs and draws all 10 cards at 320x200, so the
ending and the archive share one source.

Usage:
    python tools/gen_case_cards.py          # write game/sprites/FZxxA0.png
    python tools/gen_case_cards.py --check  # fail if any card is stale
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CASES_ZS = ROOT / "game" / "zscript" / "fz_cases.zs"
OUT = ROOT / "game" / "sprites"
FONT_DIR = ROOT / "vendor" / "fusion-pixel-2026.11.10"
FONT_BODY = FONT_DIR / "fusion-pixel-12px-proportional-zh_hans.ttf"
FONT_SMALL = FONT_DIR / "fusion-pixel-10px-proportional-zh_hans.ttf"
FONT_TITLE = FONT_DIR / "fusion-pixel-12px-proportional-zh_hans.ttf"

W, H = 320, 200
BG = (5, 8, 10)
BORDER = (0, 200, 160)
GOLD = (224, 190, 96)
RED = (224, 80, 80)
GRAY = (150, 160, 170)
WHITE = (235, 238, 240)


def parse_table(name: str) -> dict[int, str]:
    text = CASES_ZS.read_text(encoding="utf-8")
    start = text.index(f"static String {name}(int i)")
    end = text.find("static String", start + 10)
    if end < 0:
        end = text.find("\n}", start)
    block = text[start:end]
    out: dict[int, str] = {}
    for m in re.finditer(r'case\s+(\d+):\s*return\s+"(.*?)";', block, re.S):
        out[int(m.group(1))] = m.group(2).replace('\\"', '"')
    return out


def wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont,
         width: int) -> list[str]:
    lines: list[str] = []
    cur = ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        trial = cur + ch
        if draw.textlength(trial, font=font) > width and cur:
            lines.append(cur)
            cur = ch
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def render(i: int, data: dict[str, dict[int, str]]) -> Image.Image:
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle((1, 1, W - 2, H - 2), outline=BORDER, width=2)

    title_font = ImageFont.truetype(str(FONT_TITLE), 14)
    body_font = ImageFont.truetype(str(FONT_BODY), 12)
    small_font = ImageFont.truetype(str(FONT_SMALL), 10)

    d.text((8, 5), f"案例档案  {i + 1:02d}/10", font=small_font, fill=GRAY)
    title = f"{data['Name'][i]}"
    if d.textlength(title, font=title_font) > W - 16:
        title_font = ImageFont.truetype(str(FONT_TITLE), 12)
    d.text((8, 20), title, font=title_font, fill=GOLD)
    d.text((8, 40), data["Kind"][i], font=small_font, fill=RED)
    d.text((8, 55), data["Loss"][i], font=small_font, fill=GRAY)
    d.text((8, 76), "警方提示", font=small_font, fill=GOLD)

    tip_lines = wrap(d, data["Tip"][i], body_font, W - 20)
    y = 92
    for line in tip_lines[:5]:
        d.text((8, y), line, font=body_font, fill=WHITE)
        y += 14

    src = data["Source"][i]
    d.text((8, H - 18), src, font=small_font, fill=GRAY)
    return im


def main(argv: list[str]) -> int:
    check = "--check" in argv
    data = {name: parse_table(name) for name in ("Name", "Kind", "Loss", "Tip", "Source")}
    missing = [i for i in range(10) if any(i not in data[k] for k in data)]
    if missing:
        raise SystemExit(f"FZCaseData missing rows: {missing}")

    bad: list[str] = []
    for i in range(10):
        im = render(i, data)
        path = OUT / f"FZ{i + 1:02d}A0.png"
        if check:
            if not path.exists() or Image.open(path).convert("RGB").tobytes() != im.tobytes():
                bad.append(path.name)
        else:
            im.save(path)
            print(path.relative_to(ROOT))
    if check:
        if bad:
            raise SystemExit("stale case cards: " + ", ".join(bad))
        print("case cards OK (10/10)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

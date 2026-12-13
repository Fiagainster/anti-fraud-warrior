#!/usr/bin/env python3
"""Regenerate docs/周队录音清单.md from game/zscript/fz_radio.zs.

  python tools/gen_voice_list.py

台词改了以后重跑这一条，清单就跟着更新；编号 = 文件名 `FZRADIO_<id>.wav`，
录音导入见 `python tools/import_voice.py --radio`。
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "game" / "zscript" / "fz_radio.zs"
OUT = ROOT / "docs" / "周队录音清单.md"


def group(i: int) -> str:
    if i < 1100:
        return "通用引导（进图/操作/96110）"
    if i < 1200:
        return "各章中段提醒（催单、共享屏幕、链接…）"
    if i < 1300:
        return "答对反馈"
    if i < 1400:
        return "答错反馈"
    if i < 1500:
        return "证据链 / 出口 / Boss"
    return "状态提醒（警惕值、敌人打法）"


def rows() -> list[tuple[int, str]]:
    src = SRC.read_text(encoding="utf-8")
    body = src[src.index("static String Text(int id)"):]
    return [(int(i), t) for i, t in
            re.findall(r'case\s+(\d+)\s*:\s*return\s*"([^"]*)"\s*;', body)]


def main() -> int:
    data = sorted(rows())
    if not data:
        raise SystemExit("no FZRadioData lines parsed")
    L: list[str] = []
    add = L.append
    add("# 周队无线电录音清单（%d 条）" % len(data))
    add("")
    add("> 由 `game/zscript/fz_radio.zs` 的 `FZRadioData.Text` 自动生成"
        "（`python tools/gen_voice_list.py`）；改台词后重跑即可。")
    add(">")
    add("> **编号就是文件名**：录成 `FZRADIO_<id>.wav`（如 `FZRADIO_1101.wav`）。")
    add("> 导入命令：`python tools\\import_voice.py --radio --src <素材目录>`，")
    add("> 它只处理能匹配到的 id，并会打印**还缺哪几条**。")
    add("> 录音规格：44.1 kHz / 单声道 / 16 或 24 bit；房间尽量干，别加混响；")
    add("> 语速按日常说话来，不要播音腔；每条头尾各留 0.3 秒。")
    add("")
    cur = None
    for i, t in data:
        g = group(i)
        if g != cur:
            add("")
            add("## " + g)
            add("")
            add("| id | 文件 | 台词 | 约时长 |")
            add("|---|---|---|---|")
            cur = g
        add("| %d | `FZRADIO_%d.wav` | %s | %.1fs |"
            % (i, i, t.replace("|", "\\|"), max(1.0, len(t) / 5.2)))
    add("")
    add("## 一次录完怎么切（推荐）")
    add("")
    add("按上面的顺序念一遍，**每句之间停 2.5–3 秒**；句子里别停超过 1.5 秒（会被当成")
    add("句子边界）。中途要喝水、要重来，就停录、另起一个文件——切完按顺序接上。")
    add("电平：峰值留一点余量（≤ -6 dBFS），别开降噪/混响，房间干一点。")
    add("")
    add("```powershell")
    add("python tools\\split_radio_take.py 配音大赏\\radio\\周队.wav            # 只看切出几段")
    add("python tools\\split_radio_take.py 配音大赏\\radio\\周队.wav --write    # 段数正好 98 才写")
    add("python tools\\import_voice.py --radio --src 配音大赏\\radio           # 后期 + 落库 + 报缺")
    add("python tools\\gen_radio_voice.py                                     # 只补没录的")
    add("# 把 game\\cvarinfo\\CVARINFO 里 fz_radio_voice 的默认值改成 1")
    add("python tools\\make_dist.py                                          # 重出交付包")
    add("```")
    add("")
    add("**切分必须验数**：98 条是按顺序对号入座的，多一条少一条后面全部错位，而两条")
    add("真人声之间很难靠听发现。工具默认**只报告、不写文件**，`--write` 且段数正好 98")
    add("才落盘。段数不对时：合并太多 → `--min-gap 2.4`；切太碎 → `--min-gap 1.7`；")
    add("开头多录了一句 → `--skip 1`。")
    add("")
    add("## 录音顺序建议")
    add("")
    add("先录 1001 / 1002 / 1101 / 1201 / 1301（进图 + 第一道题的四种反馈），接进游戏")
    add("确认音色和电平，再按上面的分组往下铺。12xx / 13xx 这 24 条是答对/答错反馈，")
    add("玩家会反复听到，**这两组优先**。")
    add("")
    add("## 录完之后")
    add("")
    add("```powershell")
    add("python tools\\import_voice.py --radio --src 配音大赏\\radio   # 规整 + 落库 + 报缺")
    add("python tools\\gen_radio_voice.py                     # 只补没录的，不覆盖真人录音")
    add("# 然后把 game/cvarinfo/CVARINFO 里 fz_radio_voice 的默认值改成 1")
    add("python tools\\make_dist.py                            # 重出交付包")
    add("```")
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote %s (%d lines)" % (OUT.relative_to(ROOT), len(data)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

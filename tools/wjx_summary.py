#!/usr/bin/env python3
"""Summarize the 问卷星 试玩反馈 survey (vid 404868860).

  python tools/wjx_summary.py            # 用已有缓存 _staging/wjx_resp.json
  python tools/wjx_summary.py --fetch    # 先用 wjx CLI 拉一遍（需要本机 wjx init）

缓存文件由 `wjx response query --vid <vid> --page_size 200` 产生；
本脚本只做汇总，不写文档、不联网（除非 --fetch）。知识题答案见 CORRECT。
"""
from __future__ import annotations

import json
import re
import statistics as st
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
VID = 404868860
CACHE = ROOT / "_staging" / "wjx_resp.json"

CORRECT = {
    11: "挂断，打 110 或 96110 核实",
    12: "先垫钱、小额返利，再让你大额垫付然后不返",
    13: "验证码和银行卡密码",
    14: "走平台交易，坚决不私下转账",
    15: "让你把钱转到“安全账户”",
}
KEYS = {
    "先垫钱/刷单": ["垫", "刷单", "返利", "先转", "大额"],
    "共享屏幕/验证码": ["共享", "屏幕", "验证码"],
    "安全账户/公检法": ["安全账户", "安全帐号", "公检法", "冒充警察", "假警察", "通缉令"],
    "96110/110": ["96110", "110"],
}


def fetch(vid: int) -> None:
    """分页拉全部答卷（--page_size 上限 50），合并后写缓存。

    Windows 上 wjx 是 npm 的 .cmd 垫片，subprocess 直接起会 FileNotFoundError，
    所以用 shell=True；输出是 UTF-8 字节，直接落盘。
    """
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    merged: dict = {}
    total = None
    page = 1
    while True:
        cmd = ("wjx response query --vid %d --page_index %d --page_size 50"
               % (vid, page))
        r = subprocess.run(cmd, shell=True, capture_output=True)
        if r.returncode != 0:
            raise SystemExit("wjx response query failed: "
                             + r.stderr.decode("utf-8", "replace")[:300])
        obj = json.loads(r.stdout.decode("utf-8-sig"))
        if not obj.get("ok"):
            raise SystemExit("wjx response query refused: %s"
                             % json.dumps(obj.get("error"), ensure_ascii=False))
        d = obj["data"]
        merged.update(d["answers"])
        total = int(d.get("total_count", len(merged)))
        if len(merged) >= total or not d["answers"]:
            break
        page += 1
    obj["data"]["answers"] = merged
    obj["data"]["total_count"] = total
    CACHE.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    print("fetched %d responses -> %s" % (len(merged), CACHE))


def items(a: dict) -> dict:
    out: dict[int, list] = {}
    for v in a["answer_items"].values():
        out.setdefault(v["q_index"], []).append(v)
    return out


def multi(a: dict, qi: int) -> list[str]:
    out = []
    for v in items(a)[qi]:
        for part in re.split(r"[；;┋|,，]", v["answer_text"]):
            if part.strip():
                out.append(part.strip())
    return out


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--fetch" in argv:
        fetch(VID)
    if not CACHE.exists():
        raise SystemExit("no cache; run with --fetch first")
    data = json.loads(CACHE.read_text(encoding="utf-8-sig"))
    rows = sorted(data["data"]["answers"].values(), key=lambda a: int(a["index"]))

    print("N =", len(rows))
    secs = [int(a["answer_seconds"]) for a in rows]
    print("作答耗时(秒):", secs, "| 中位", st.median(secs))
    print("\n===== 基本信息 =====")
    def col(qi):
        vals = []
        for a in rows:
            vals += [v["answer_text"] for v in items(a)[qi]]
        return vals

    print("Q1 年龄:", col(1))
    print("Q2 射击经验:", col(2))
    print("Q3 玩前知道96110:", col(3))
    print("Q4 玩到哪:", col(4))
    print("Q5 来源:", [multi(a, 5) for a in rows])

    print("\n===== Q6 矩阵 (1-5) =====")
    rows6 = {}
    for v in items(rows[0])[6]:
        rows6[v["q_row"]] = v["title"].split(") ", 1)[-1]
    for r, label in rows6.items():
        vs = [int(v["item_value"]) for a in rows for v in items(a)[6]
              if v["q_row"] == r]
        agree = sum(1 for x in vs if x >= 4)
        print("  %-16s 均值 %.2f  (同意+非常同意 %d/%d)"
              % (label, sum(vs) / len(vs), agree, len(vs)))

    print("\n===== Q7 最喜欢 =====")
    cnt: dict[str, int] = {}
    for a in rows:
        for t in multi(a, 7):
            cnt[t] = cnt.get(t, 0) + 1
    for k, n in sorted(cnt.items(), key=lambda kv: -kv[1]):
        print("  %-30s %d" % (k, n))

    print("\n===== Q8 反诈关联感 =====")
    enc = {"没有，一直能感觉到": 2, "偶尔有一点点": 1}
    vals8 = [enc.get(items(a)[8][0]["answer_text"], 0) for a in rows]
    print("  ", [items(a)[8][0]["answer_text"] for a in rows])
    print("  编码均值 %.2f / 2" % (sum(vals8) / len(vals8)))

    print("\n===== Q9 难度 =====")
    print(col(9))

    print("\n===== 知识题 (Q11-Q15) =====")
    per = []
    for a in rows:
        its = items(a)
        per.append("".join("对" if its[qi][0]["answer_text"] == ok else "错"
                           for qi, ok in CORRECT.items()))
    print("  每人 Q11..Q15:", per)
    scores = [m.count("对") for m in per]
    print("  得分:", scores, "均值 %.2f" % (sum(scores) / len(scores)))
    for qi, ok in CORRECT.items():
        wrong: dict[str, int] = {}
        for a in rows:
            t = items(a)[qi][0]["answer_text"]
            if t != ok:
                wrong[t] = wrong.get(t, 0) + 1
        ok_n = sum(1 for m in per if m[qi - 11] == "对")
        print("  Q%d 正确率 %d/%d | 错选: %s" % (qi, ok_n, len(rows), wrong))

    print("\n  Q16 态度:")
    attr: dict[str, int] = {}
    for a in rows:
        t = items(a)[16][0]["answer_text"]
        attr[t] = attr.get(t, 0) + 1
    print("   ", attr)

    print("\n===== Q17 记忆要点 =====")
    hits_total = 0
    for a in rows:
        t = items(a)[17][0]["answer_text"]
        hit = [k for k, kws in KEYS.items() if any(w in t for w in kws)]
        hits_total += len(hit)
        print("  [%d] %s\n      -> %s" % (int(a["index"]), t, hit))
    print("  命中均值 %.2f / 4" % (hits_total / len(rows)))

    print("\n===== Q18 NPS =====")
    vals = [int(items(a)[18][0]["item_value"]) for a in rows]
    nps = (sum(1 for v in vals if v >= 9) - sum(1 for v in vals if v <= 6)) * 100 // len(vals)
    print("  原始:", vals, "| NPS =", nps)

    print("\n===== Q19 推荐给谁 =====")
    tgt: dict[str, int] = {}
    for a in rows:
        for t in multi(a, 19):
            tgt[t] = tgt.get(t, 0) + 1
    print("  ", tgt)

    print("\n===== 开放题 =====")
    for qi in (10, 20, 21):
        print("Q%d:" % qi)
        for a in rows:
            its = items(a)
            if qi in its:
                print("  [%d] %s" % (int(a["index"]), its[qi][0]["answer_text"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""用转写结果和 98 条台词做字符级全局对齐，按对齐点重切。

需要 faster-whisper（不在项目依赖里）：
  D:/System/asr/venv/Scripts/python.exe tools\asr_align_take.py
模型缓存在 D:/System/asr/models（small，464MB）。
只在对录音重新切分/复核时才用，日常构建不依赖它。
"""

from __future__ import annotations

import difflib
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\Project\反诈战士")
sys.path.insert(0, str(ROOT / "tools"))
import split_radio_take as S  # decode/read_mono/write_seg

ASR = ROOT / "_staging" / "asr" / "take_asr.json"
OUTDIR = ROOT / "配音大赏" / "radio_aligned"
TAKE = ROOT / "配音大赏" / "周队配音.wav"

CJK = re.compile(r"[\u3400-\u9fff0-9A-Za-z]")


def script_lines() -> list[tuple[int, str]]:
    src = (ROOT / "game/zscript/fz_radio.zs").read_text(encoding="utf-8")
    body = src[src.index("static String Text(int id)"):]
    rows = [(int(i), t) for i, t in
            re.findall(r'case\s+(\d+)\s*:\s*return\s*"([^"]*)"\s*;', body)]
    return sorted(rows)   # 与录音清单一致：按 id 升序，不用文件顺序


def norm(s: str) -> str:
    return "".join(CJK.findall(s))


def main() -> int:
    rows = script_lines()
    data = json.loads(ASR.read_text(encoding="utf-8"))
    words = data["words"]

    # ASR char stream: each char -> its word's start/end
    asr_chars, asr_t0, asr_t1 = [], [], []
    for w in words:
        txt = norm(w["word"])
        for ch in txt:
            asr_chars.append(ch)
            asr_t0.append(w["start"])
            asr_t1.append(w["end"])

    # script char stream: each char -> line id
    scr_chars, scr_line = [], []
    for rid, text in rows:
        for ch in norm(text):
            scr_chars.append(ch)
            scr_line.append(rid)

    print("asr chars %d, script chars %d" % (len(asr_chars), len(scr_chars)), flush=True)
    sm = difflib.SequenceMatcher(None, asr_chars, scr_chars, autojunk=False)
    # map script char index -> asr char index (nearest, via opcodes)
    scr2asr: dict[int, int] = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" or tag == "replace":
            n = min(i2 - i1, j2 - j1)
            for k in range(n):
                scr2asr[j1 + k] = i1 + k
            if tag == "replace" and j2 - j1 > n:      # script longer: anchor tail
                for k in range(j2 - j1 - n):
                    scr2asr[j1 + n + k] = min(i2, len(asr_chars) - 1)
        elif tag == "insert":      # script chars with no ASR counterpart
            for k in range(j2 - j1):
                scr2asr[j1 + k] = min(i1, len(asr_chars) - 1)

    # per line: first/last aligned char -> timestamps
    spans: dict[int, tuple[float, float, int]] = {}
    for rid, _ in rows:
        idxs = [i for i, l in enumerate(scr_line) if l == rid and i in scr2asr]
        if not idxs:
            continue
        a = scr2asr[idxs[0]]
        b = scr2asr[idxs[-1]]
        spans[rid] = (asr_t0[a], asr_t1[b], len(idxs))

    missing = [rid for rid, _ in rows if rid not in spans]
    print("aligned %d/%d lines; missing %s" % (len(spans), len(rows), missing), flush=True)

    # cut: [first char of line k - 0.15, first char of line k+1 - 0.15)
    ids = [rid for rid, _ in rows]
    starts = [spans[r][0] for r in ids if r in spans]
    cuts = []
    for k, rid in enumerate(ids):
        if rid not in spans:
            cuts.append(None)
            continue
        t0 = max(0.0, spans[rid][0] - 0.15)
        if k + 1 < len(ids) and ids[k + 1] in spans:
            t1 = max(t0 + 0.2, spans[ids[k + 1]][0] - 0.15)
        else:
            t1 = spans[rid][1] + 0.35
        cuts.append((t0, t1))

    # report
    out = []
    for (rid, text), cut in zip(rows, cuts):
        if cut is None:
            out.append((rid, None, None, text, ""))
            continue
        a, b = cut
        # ASR text inside the span (for eyeballing)
        txt = "".join(asr_chars[i] for i in range(len(asr_chars))
                      if asr_t0[i] >= a - 0.05 and asr_t1[i] <= b + 0.05)
        out.append((rid, a, b, text, txt))

    (ROOT / "_staging" / "asr" / "aligned.json").write_text(
        json.dumps([{"id": r, "start": a, "end": b, "script": s, "asr": t}
                    for r, a, b, s, t in out], ensure_ascii=False, indent=1),
        encoding="utf-8")

    print("\n%-6s %-8s %-8s %s" % ("id", "start", "dur", "asr 与台词对比"))
    for rid, a, b, text, asr in out[:8]:
        print("%-6d %7.2f %7.2f  %s" % (rid, a, b - a, asr[:24]))
    print("  …")

    # write clips + per-clip ASR mismatch score
    OUTDIR.mkdir(parents=True, exist_ok=True)
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        dec = Path(td) / "t.wav"
        S.decode(TAKE, dec)
        x = S.read_mono(dec)
        scores = []
        for rid, a, b, text, asr in out:
            if a is None:
                continue
            S.write_seg(x, a, b, OUTDIR / ("FZRADIO_%d.wav" % rid))
            m = difflib.SequenceMatcher(None, norm(text), norm(asr))
            scores.append((1 - m.ratio(), rid, text, asr))
    scores.sort(reverse=True)
    print("\n最不像的 10 条（建议人耳复核）：")
    for err, rid, text, asr in scores[:10]:
        print("  %d  err=%.2f\n    台词: %s\n    识别: %s" % (rid, err, text, asr))
    print("\n写出 %d 个文件到 %s" % (len(scores), OUTDIR))
    return 0


class _noop:
    def __enter__(self):
        return None

    def __exit__(self, *a):
        return False


if __name__ == "__main__":
    raise SystemExit(main())


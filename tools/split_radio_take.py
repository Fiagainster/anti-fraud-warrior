#!/usr/bin/env python3
"""Split ONE continuous 周队 take into the 98 `FZRADIO_<id>.wav` files.

  python tools/split_radio_take.py 配音大赏/radio/周队一次录完.wav            # 只看切分结果
  python tools/split_radio_take.py 配音大赏/radio/周队一次录完.wav --write    # 真的写文件
  python tools/split_radio_take.py ... --min-gap 2.2 --threshold -40          # 调参

录法约定（写进 docs/周队录音清单.md）：
  * 按清单顺序念，**每句之间停 2.5–3 秒**；
  * 句子里不要停超过 1.5 秒（停顿会被当成句子边界）；
  * 中途要喝水/重来，就停录、另起一个文件（支持分段录入）。

为什么必须"验证切对了"：98 条是按顺序对号入座的，多切一条或少切一条，后面
全部错位，而机器声/真人声混在一起时很难靠听发现。所以这里默认**只报告不写**，
数量与 98 对上、且 `--write` 才会落盘。

先把长音切成段，交给 `tools/import_voice.py --radio` 做后期（裁静音/压停顿/
高通/speechnorm -16 LUFS），再用 `tools/gen_radio_voice.py` 补没录的。
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RADIO_ZS = ROOT / "game" / "zscript" / "fz_radio.zs"
DEFAULT_OUT = ROOT / "配音大赏" / "radio"
SR = 44100


def ids_in_order() -> list[int]:
    """The ids **in checklist order** — i.e. ascending, NOT file order.

    这里踩过一次：fz_radio.zs 的 switch 不是升序（13xx / 11xx / 12xx 是后加的，
    摊在文件末尾），而录音清单是按 id 排序给人看的。按文件顺序对号入座，从
    1307 那一批开始整体错位，切出来的东西"完全乱掉"。所以两边统一用 sorted()，
    与 tools/gen_voice_list.py 生成的清单严格一致。
    """
    src = RADIO_ZS.read_text(encoding="utf-8")
    body = src[src.index("static String Text(int id)"):]
    ids = [int(m.group(1)) for m in
           re.finditer(r'case\s+(\d+)\s*:\s*return\s*"[^"]+"\s*;', body)]
    return sorted(ids)


def decode(path: Path, dst: Path) -> None:
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(path),
           "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(dst)]
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit("ffmpeg 解码失败：" + (r.stderr or "")[-400:])


def read_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        raw = w.readframes(w.getnframes())
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0


def frame_db(x: np.ndarray, win: int, hop: int) -> tuple[np.ndarray, float]:
    n = max(1, 1 + (len(x) - win) // hop)
    idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
    frames = x[idx]
    rms = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
    return 20 * np.log10(rms), hop / SR


def segments(x: np.ndarray, thresh: float, min_gap: float, min_seg: float,
             pad: float = 0.08) -> list[tuple[float, float]]:
    win, hop = int(0.02 * SR), int(0.02 * SR)
    db, hop_s = frame_db(x, win, hop)
    voiced = db > thresh
    segs: list[tuple[float, float]] = []
    i, n = 0, len(voiced)
    while i < n:
        if not voiced[i]:
            i += 1
            continue
        j = i
        silence = 0
        gap_frames = int(round(min_gap / hop_s))
        while j < n:
            if voiced[j]:
                silence = 0
            else:
                silence += 1
                if silence >= gap_frames:
                    break
            j += 1
        start, end = i * hop_s, min((j - silence) * hop_s, len(x) / SR)
        if end - start >= min_seg:
            segs.append((max(0.0, start - pad), min(len(x) / SR, end + pad)))
        i = j + 1
    return segs


def write_seg(x: np.ndarray, t0: float, t1: float, dst: Path) -> None:
    a, b = int(t0 * SR), int(t1 * SR)
    y = np.clip(x[a:b], -1.0, 1.0)
    pcm = (y * 32767).astype("<i2")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(dst), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("take", type=Path, help="一次录完的文件（wav/mp3/m4a/flac 都行）")
    ap.add_argument("--write", action="store_true", help="真的写出 FZRADIO_<id>.wav")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="输出目录")
    ap.add_argument("--threshold", type=float, default=-42.0, help="静音阈值 dBFS")
    ap.add_argument("--min-gap", type=float, default=2.0,
                    help="多长的静音算句子边界（秒；录的时候停 2.5–3 秒，这里取 2.0）")
    ap.add_argument("--min-seg", type=float, default=0.5, help="短于这个的段丢弃（秒）")
    ap.add_argument("--skip", type=int, default=0,
                    help="切多了时，跳过开头的 N 段再对号（临时救急用）")
    args = ap.parse_args(argv)

    if not args.take.exists():
        raise SystemExit("找不到录音文件：%s" % args.take)

    ids = ids_in_order()
    with tempfile.TemporaryDirectory() as td:
        dec = Path(td) / "take.wav"
        decode(args.take, dec)
        x = read_mono(dec)
        segs = segments(x, args.threshold, args.min_gap, args.min_seg)
        if args.skip:
            segs = segs[args.skip:]

        print("录音时长 %.1f 秒；按 %.1f 秒静音切出 **%d** 段；清单需要 **%d** 条。"
              % (len(x) / SR, args.min_gap, len(segs), len(ids)))
        print()
        print("%-5s %-8s %-8s %s" % ("#", "起点", "时长", "对应 id"))
        for k, (a, b) in enumerate(segs[:6]):
            print("%-5d %7.2fs %7.2fs %s" % (k + 1, a, b - a, ids[k] if k < len(ids) else "-"))
        if len(segs) > 8:
            print("  …")
            for k in range(len(segs) - 3, len(segs)):
                a, b = segs[k]
                print("%-5d %7.2fs %7.2fs %s"
                      % (k + 1, a, b - a, ids[k] if k < len(ids) else "-"))
        print()

        if len(segs) != len(ids):
            print("!! 段数对不上：多切/少切一条，后面全错位。")
            print("   常见原因：句子中间停了超过 %.1f 秒（被当成分句），"
                  "或两句之间停得太短（被合并）。" % args.min_gap)
            print("   调法：--min-gap 2.4（合并太多就调大）/ 2.0（切太碎就调小）；"
                  "开头多录了一句就用 --skip 1。")
            print("   没有写任何文件。")
            return 2

        if not args.write:
            print("数量对得上。确认无误后加 --write 才会真正写文件。")
            return 0

        for (a, b), rid in zip(segs, ids):
            write_seg(x, a, b, args.out / ("FZRADIO_%d.wav" % rid))
        print("已写出 %d 个文件到 %s" % (len(ids), args.out))
        print("下一步：python tools\\import_voice.py --radio --src %s" % args.out)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())

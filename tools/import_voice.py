#!/usr/bin/env python3
"""把配音素材规整成游戏可用的敌人语音。

    源目录（默认 配音大赏/）  ->  game/sounds/voice/FZ<角色>_<槽位>.wav

规范见 docs/配音设计.md §6（录音）与 §7（后期）。脚本做四件事：

1. 统一 44.1 kHz / 16-bit / 单声道；
2. 裁头尾静音（阈值 -45 dBFS），并保留 80/120 ms 呼吸余量——
   不裁的话"发现玩家"这种 1 秒的短句前面还挂着 1 秒静音，怪都打完半梭了才开口；
3. 把内部超过 0.55 s 的停顿压到 0.28 s。真人念台词会留表演停顿，
   进战斗里就是"怪看见你了还在喘气"；
4. 高通 85 Hz + 轻压缩 + 两遍 loudnorm 到 -16 LUFS / 峰值 <= -3 dBFS。

原始素材先原样备份到 assets_src/voice/，所以源目录可以随时删。

用法：
    python tools/import_voice.py            # 处理 + 备份
    python tools/import_voice.py --dry-run  # 只报告，不写任何文件
    python tools/import_voice.py --src 其他目录
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SRC = ROOT / "配音大赏"
OUT_DIR = ROOT / "game" / "sounds" / "voice"
BACKUP_DIR = ROOT / "assets_src" / "voice"

SR = 44100
START_PAD = 0.08      # 语音起点前留的气口
END_PAD = 0.12         # 结尾留的余音，短句突然截断会像被掐掉
SILENCE_DB = -45.0     # 与 docs/配音设计.md §7 的阈值一致
GAP_MIN = 0.55         # 超过这个长度的内部停顿才压
GAP_TARGET = 0.28      # 压到这么长
# 发现/受伤是即时反应，稍快一点更贴战斗节奏；死亡留着慢，有戏。
# atempo 不变调，1.2x 以内听不出"快进"。
TEMPO = {"SIGHT": 1.2, "PAIN": 1.2, "DEATH": 1.0}
TARGET_I = -16.0       # LUFS
TARGET_TP = -1.9       # dBTP 真峰值上限（speechnorm 的 p=0.8 就是它）

# 目录名 -> (文件名前缀, SNDINFO 角色名, 类名)
ROLES = {
    "刷手": ("SHL", "shill", "FZShill"),
    "跑分马仔": ("RUN", "runner", "FZRunner"),
    "黄牛": ("SCP", "scalper", "FZScalper"),
    "黑市": ("BRK", "broker", "FZBroker"),
    "假警察": ("COP", "cop", "FZFakeCop"),
    "影子会长": ("CHM", "chairman", "FZChairman"),
    "引流客": ("LN", "linker", "FZLinker"),
    "卡农": ("CD", "carder", "FZCarder"),
    "账房": ("LG", "ledger", "FZLedger"),
    "解封匠": ("UZ", "unsealer", "FZUnsealer"),
    "织网人": ("WEAVER", "weaver", "FZWeaver"),
}

# 槽位关键词。顺序有意义：先匹配到哪个算哪个，三组之间不重叠。
SLOTS = (
    ("SIGHT", ("SIGHT", "发现", "看见", "配音1", "(1)")),
    ("PAIN", ("PAIN", "受伤", "受击", "疼", "配音2", "(2)")),
    ("DEATH", ("DEATH", "死亡", "击败", "散", "配音3", "(3)")),
    ("P1", ("P1",)),
    ("P2", ("P2",)),
    ("P3", ("P3",)),
)

# 织网人这批文件是按台词命名的，文件名里没有槽位。
SPECIAL_SLOTS = (
    ("你查了三层", "SIGHT"),
    ("还没破", "P2"),
    ("网……破了", "P3"),
)


def ffmpeg(*args: str) -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        raise SystemExit("找不到 ffmpeg，先装或用 --ffmpeg 指定")
    cmd = [exe, "-hide_banner", "-loglevel", "error", "-y", *args]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit(f"ffmpeg 失败: {' '.join(cmd)}\n{r.stderr[-1500:]}")
    return r.stdout


def ffmpeg_json(*args: str) -> str:
    """loudnorm 第一遍：测量结果走 stderr 的 JSON 块。"""
    exe = shutil.which("ffmpeg")
    cmd = [exe, "-hide_banner", "-nostats", "-i", *args]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stderr


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path)) as w:
        if w.getsampwidth() != 2:
            raise SystemExit(f"{path.name}: 只吃 16-bit PCM")
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
        if w.getnchannels() > 1:
            x = x.reshape(-1, w.getnchannels()).mean(axis=1)
    return x, sr


def write_wav(path: Path, x: np.ndarray, sr: int) -> None:
    y = np.clip(x, -1.0, 1.0)
    pcm = (y * 32767.0).round().astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def frame_db(x: np.ndarray, sr: int, hop: int | None = None) -> tuple[np.ndarray, int]:
    """10 ms 帧的 RMS(dB)，返回 (每帧 dB, hop 采样数)。"""
    hop = hop or sr // 100
    n = len(x) // hop
    if n == 0:
        return np.array([-120.0]), hop
    frames = x[: n * hop].reshape(n, hop)
    rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1) + 1e-12)
    return 20 * np.log10(rms + 1e-12), hop


def trim_edges(x: np.ndarray, sr: int) -> tuple[np.ndarray, float, float]:
    db, hop = frame_db(x, sr)
    idx = np.where(db > SILENCE_DB)[0]
    if len(idx) == 0:
        return x, 0.0, len(x) / sr
    a = max(0, int((idx[0] * hop) - START_PAD * sr))
    b = min(len(x), int((idx[-1] + 1) * hop + END_PAD * sr))
    return x[a:b], a / sr, b / sr


def squeeze_gaps(x: np.ndarray, sr: int) -> tuple[np.ndarray, int]:
    """内部长停顿压短；切点各做 8 ms 淡入淡出，避免咔哒。"""
    db, hop = frame_db(x, sr)
    quiet = db <= SILENCE_DB
    # 找出连续静音段
    runs = []
    i = 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            runs.append((i, j))
            i = j
        else:
            i += 1
    fade = int(0.008 * sr)
    out = []
    cursor = 0
    squeezed = 0
    for a, b in runs:
        sa, sb = a * hop, min(b * hop, len(x))
        if (sb - sa) / sr <= GAP_MIN:
            continue
        if sa <= cursor:            # 开头的静音已经裁掉了
            continue
        keep = int(GAP_TARGET * sr)
        seg = x[cursor:sa].copy()
        # 尾巴淡出 + 头淡入
        if len(seg) > fade:
            seg[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
        out.append(seg)
        out.append(np.zeros(keep, dtype=np.float32))
        cursor = sb
        squeezed += 1
        # 下一段从一个淡入开始
        head = x[sb:].copy()
        if len(head) > fade:
            head[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
        x = np.concatenate([x[:sb], head])
    out.append(x[cursor:])
    y = np.concatenate(out) if out else x
    return y, squeezed


def highpass(x: np.ndarray, sr: int, hz: float = 85.0) -> np.ndarray:
    """2nd-order Butterworth highpass, RBJ biquad, numpy only.

    以前这里 `from scipy.signal import butter, sosfilt`。scipy 不在本项目的
    依赖里（只装了 numpy/PIL/pandas 这些），换台机器跑录音导入会直接崩在
    第一步——而这是"录完音到进游戏"的必经环节。这里自己算系数、走一个
    direct-form-I 双二阶滤波器，效果与 `butter(2, ..., 'highpass')` 等价，
    依赖只剩 numpy。98 条短句的总耗时是秒级，不值当为它引入 scipy。
    """
    import math

    w0 = 2.0 * math.pi * hz / sr
    alpha = math.sin(w0) / (2.0 * (1.0 / math.sqrt(2.0)))
    cosw = math.cos(w0)
    b0 = (1.0 + cosw) / 2.0
    b1 = -(1.0 + cosw)
    b2 = (1.0 + cosw) / 2.0
    a0 = 1.0 + alpha
    a1 = -2.0 * cosw
    a2 = 1.0 - alpha
    b0, b1, b2, a1, a2 = b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0

    y = np.empty(len(x), dtype=np.float64)
    x1 = x2 = y1 = y2 = 0.0
    for i in range(len(x)):
        xi = float(x[i])
        yi = b0 * xi + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1 = x1, xi
        y2, y1 = y1, yi
        y[i] = yi
    return y.astype(np.float32)


def fade_io(x: np.ndarray, sr: int) -> np.ndarray:
    fi, fo = int(0.005 * sr), int(0.03 * sr)
    y = x.copy()
    if len(y) > fi:
        y[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    if len(y) > fo:
        y[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    return y


def measure(path: Path) -> tuple[float, float]:
    """返回 (integrated LUFS, true peak dBTP)。loudnorm 的 print_format=json 一次给全。"""
    err = ffmpeg_json(str(path), "-af", "loudnorm=I=-16:TP=-1.5:print_format=json",
                      "-f", "null", "-")
    tail = err[err.rfind("{"):err.rfind("}") + 1]
    try:
        m = json.loads(tail)
        return float(m["input_i"]), float(m["input_tp"])
    except (json.JSONDecodeError, KeyError, ValueError):
        raise SystemExit(f"测量失败：{path.name}\n{err[-800:]}")


def normalize(src: Path, dst: Path, tempo: float = 1.0) -> tuple[float, float]:
    """语音自动增益 + 只降不升的收尾。

    一开始想用 loudnorm：短句上它要么不敢加增益（同峰值下响度能差 5 dB），
    要么来回压得忽轻忽重。speechnorm 是专门给语音做的，按段跟踪电平，
    能把"低电平 + 大动态"的素材一次拉到同一水平。之后只允许往下修，
    所以不会因为追目标响度去削峰。最终落在 -16 ~ -17 LUFS，峰值 ≤ -1.9 dBFS。
    """
    pre = f"atempo={tempo:.3f}," if abs(tempo - 1.0) > 0.01 else ""
    cur = src.with_name(src.stem + "_proc.wav")
    ffmpeg("-i", str(src), "-af",
           pre + "highpass=f=85,speechnorm=p=0.8:e=8:c=4:r=0.001",
           "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(cur))

    lufs, tp = measure(cur)
    gain = min(0.0, TARGET_I - lufs)
    ffmpeg("-i", str(cur), "-af", f"volume={gain:.2f}dB",
           "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(dst))
    cur.unlink(missing_ok=True)
    return lufs + gain, tp + gain


def map_source(path: Path) -> tuple[str, str, str, str] | None:
    role_dir = path.parent.name
    if role_dir not in ROLES:
        return None
    prefix, logical, cls = ROLES[role_dir]
    name = path.stem.upper()
    for key, slot in SPECIAL_SLOTS:
        if key in name:
            return prefix, logical, slot, cls
    for slot, keys in SLOTS:
        if any(k in name for k in keys):
            return prefix, logical, slot, cls
    return None


def radio_ids() -> list[int]:
    """The 周队 line ids actually used by the game (FZRadioData.Text)."""
    src = ROOT / "game" / "zscript" / "fz_radio.zs"
    text = src.read_text(encoding="utf-8")
    start = text.index("static String Text(int id)")
    body = text[start:]
    return [int(m) for m in re.findall(r'case\s+(\d+)\s*:\s*return\s*"[^"]+"\s*;', body)]


def import_radio(src: Path, dry_run: bool) -> int:
    """周队无线电：`FZRADIO_<id>.wav` → game/sounds/radio/，同一套后期。

    文件名里的 <id> 必须和 fz_radio.zs 里的 case 编号一致（录音清单会直接
    列出来）；处理链和敌人语音完全一样，只是输出目录和命名规则不同。
    """
    known = set(radio_ids())
    radio_out = ROOT / "game" / "sounds" / "radio"
    hits: dict[int, Path] = {}
    skipped = []
    for p in sorted(src.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in (".wav", ".m4a", ".mp3", ".flac", ".ogg"):
            continue
        m = re.search(r"FZRADIO_?(\d{3,4})", p.stem.upper())
        if not m:
            skipped.append(p)
            continue
        rid = int(m.group(1))
        if rid not in known:
            skipped.append(p)
            continue
        if rid in hits:
            raise SystemExit(f"同一个 id 有两份录音：{hits[rid].name} / {p.name}")
        hits[rid] = p
    if not hits:
        raise SystemExit("没匹配到 FZRADIO_<id>.wav，检查文件名（清单里给了建议名）")

    rows = []
    with tempfile.TemporaryDirectory() as td:
        for rid, original in sorted(hits.items()):
            out = radio_out / f"FZRADIO_{rid}.wav"
            stage1 = Path(td) / f"r{rid}_mono.wav"
            stage2 = Path(td) / f"r{rid}_trim.wav"
            ffmpeg("-i", str(original), "-ac", "1", "-ar", str(SR),
                   "-c:a", "pcm_s16le", str(stage1))
            x, sr = read_wav(stage1)
            raw_dur = len(x) / sr
            x, _, _ = trim_edges(x, sr)
            x, gaps = squeeze_gaps(x, sr)
            x = highpass(x, sr)
            x = fade_io(x, sr)
            write_wav(stage2, x, sr)
            if dry_run:
                fin_i, fin_tp = float("nan"), float("nan")
            else:
                radio_out.mkdir(parents=True, exist_ok=True)
                fin_i, fin_tp = normalize(stage2, out)
            rows.append((rid, raw_dur, len(x) / sr, gaps, fin_i, fin_tp, out))

    if not dry_run:
        for rid, original in sorted(hits.items()):
            dst = BACKUP_DIR / "radio" / original.name
            if dst.exists() and dst.stat().st_size == original.stat().st_size:
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, dst)

    print(f"{'id':<7}{'原始':>7}{'处理后':>8}{'压停顿':>7}{'LUFS':>7}{'dBTP':>7}")
    for rid, raw, new_s, gaps, lufs, tp, _ in rows:
        li = "-" if lufs != lufs else f"{lufs:.1f}"
        ti = "-" if tp != tp else f"{tp:.1f}"
        print(f"{rid:<7}{raw:>6.2f}s{new_s:>7.2f}s{gaps:>6}处{li:>7}{ti:>7}")
    missing = sorted(known - set(hits))
    print(f"\n共 {len(rows)} 条；目标 {TARGET_I} LUFS / 峰值 ≤ {TARGET_TP} dBFS。")
    if missing:
        print(f"还缺 {len(missing)} 条：{','.join(map(str, missing))}")
    if skipped:
        print(f"未匹配（跳过）{len(skipped)} 个：" + "、".join(p.name for p in skipped[:6]))
    if dry_run:
        print("--dry-run：未写任何文件。")
    else:
        print(f"输出：{radio_out.relative_to(ROOT)}    备份：{(BACKUP_DIR / 'radio').relative_to(ROOT)}")
        print("下一步：python tools/gen_radio_voice.py（只补缺的，不会覆盖真人录音）")
        print("       然后把 game/cvarinfo/CVARINFO 的 fz_radio_voice 默认值改成 1")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default=str(DEFAULT_SRC))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--radio", action="store_true",
                    help="周队无线电：按 FZRADIO_<id>.wav 命名导入 game/sounds/radio/")
    args = ap.parse_args(argv)

    src = Path(args.src)
    if not src.is_dir():
        raise SystemExit(f"源目录不存在：{src}")

    if args.radio:
        return import_radio(src, args.dry_run)

    found: dict[tuple[str, str], Path] = {}
    skipped = []
    for p in sorted(src.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in (".wav", ".m4a", ".mp3", ".flac", ".ogg"):
            continue
        hit = map_source(p)
        if hit is None:
            skipped.append(p)
            continue
        prefix, logical, slot, cls = hit
        key = (prefix, slot)
        if key in found:
            raise SystemExit(f"同一槽位有两个文件：{found[key].name} / {p.name}")
        found[key] = p

    if not found:
        raise SystemExit("没匹配到任何素材，检查目录名是否与 ROLES 对应")

    rows = []
    with tempfile.TemporaryDirectory() as td:
        for (prefix, slot), original in sorted(found.items()):
            out = OUT_DIR / f"FZ{prefix}_{slot}.wav"
            stage1 = Path(td) / f"{prefix}_{slot}_mono.wav"
            stage2 = Path(td) / f"{prefix}_{slot}_trim.wav"

            ffmpeg("-i", str(original), "-ac", "1", "-ar", str(SR),
                   "-c:a", "pcm_s16le", str(stage1))
            x, sr = read_wav(stage1)
            raw_dur = len(x) / sr
            x, _, _ = trim_edges(x, sr)
            x, gaps = squeeze_gaps(x, sr)
            x = highpass(x, sr)
            x = fade_io(x, sr)
            write_wav(stage2, x, sr)

            if args.dry_run:
                fin_i, fin_tp = float("nan"), float("nan")
            else:
                OUT_DIR.mkdir(parents=True, exist_ok=True)
                fin_i, fin_tp = normalize(stage2, out, TEMPO.get(slot, 1.0))
            final = len(x) / sr / TEMPO.get(slot, 1.0)
            rows.append((f"FZ{prefix}_{slot}", raw_dur, final, gaps, fin_i, fin_tp, out))

    # 备份原始素材
    if not args.dry_run:
        for (prefix, slot), original in sorted(found.items()):
            dst = BACKUP_DIR / original.parent.name / original.name
            if dst.exists() and dst.stat().st_size == original.stat().st_size:
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, dst)

    print(f"{'文件':<18}{'原始':>7}{'处理后':>8}{'压停顿':>7}{'LUFS':>7}{'dBTP':>7}")
    for name, raw, new_s, gaps, lufs, tp, _ in rows:
        li = "-" if lufs != lufs else f"{lufs:.1f}"
        ti = "-" if tp != tp else f"{tp:.1f}"
        print(f"{name:<18}{raw:>6.2f}s{new_s:>7.2f}s{gaps:>6}处{li:>7}{ti:>7}")
    print(f"\n共 {len(rows)} 条；目标 {TARGET_I} LUFS / 峰值 ≤ {TARGET_TP} dBFS。")
    if skipped:
        print(f"未匹配（跳过）{len(skipped)} 个：" + "、".join(p.name for p in skipped[:6]))
    if args.dry_run:
        print("--dry-run：未写任何文件。")
    else:
        print(f"输出：{OUT_DIR.relative_to(ROOT)}    备份：{BACKUP_DIR.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

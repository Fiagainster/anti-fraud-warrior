"""逐条转写切好的文件，和台词比对（切错的会暴露成大误差）。

需要 faster-whisper（不在项目依赖里）：
  D:/System/asr/venv/Scripts/python.exe tools\asr_check_clips.py
模型缓存在 D:/System/asr/models（small，464MB）。
只在对录音重新切分/复核时才用，日常构建不依赖它。
"""

import difflib
import json
import re
import subprocess
import tempfile
import time
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

ROOT = Path(r"D:\Project\反诈战士")
CLIPS = ROOT / "配音大赏" / "radio_aligned"
CJK = re.compile(r"[\u3400-\u9fff0-9A-Za-z]")
norm = lambda s: "".join(CJK.findall(s))

rows = json.loads((ROOT / "_staging/asr/aligned.json").read_text(encoding="utf-8"))
PROMPT = ("周队：反诈宣传游戏台词，内容关于刷单返利、共享屏幕、安全账户、"
          "96110、110、帮信罪、跑分、解冻金、通缉令、证据链。")


def load16k(path: Path) -> np.ndarray:
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "a.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path),
                        "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)],
                       check=True)
        with wave.open(str(wav), "rb") as w:
            raw = w.readframes(w.getnframes())
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0


t0 = time.time()
model = WhisperModel("small", device="cpu", compute_type="int8",
                     download_root=r"D:/System/asr/models")
print("model %.1fs" % (time.time() - t0), flush=True)

out = []
for i, d in enumerate(rows):
    rid = d["id"]
    clip = CLIPS / ("FZRADIO_%d.wav" % rid)
    if not clip.exists():
        out.append({"id": rid, "err": 1.0, "asr": "(missing clip)"})
        continue
    segs, _ = model.transcribe(load16k(clip), language="zh", task="transcribe",
                               beam_size=5, temperature=0.0,
                               initial_prompt=PROMPT, vad_filter=False,
                               condition_on_previous_text=False)
    asr = "".join(s.text for s in segs)
    m = difflib.SequenceMatcher(None, norm(d["script"]), norm(asr))
    err = 1 - m.ratio()
    out.append({"id": rid, "script": d["script"], "asr": asr,
                "err": round(err, 3), "dur": round(d["end"] - d["start"], 2)})
    if (i + 1) % 20 == 0:
        print("  %d/98  %.0fs" % (i + 1, time.time() - t0), flush=True)

(ROOT / "_staging/asr/clip_check.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

out.sort(key=lambda r: -r["err"])
bad = [r for r in out if r["err"] > 0.35]
print("\nmedian err %.3f | >0.35: %d" %
      (sorted(r["err"] for r in out)[len(out) // 2], len(bad)))
lines = []
for r in out[:15]:
    lines.append("err=%.2f id=%d\n  台词: %s\n  识别: %s"
                 % (r["err"], r["id"], r.get("script", ""), r.get("asr", "")))
(ROOT / "_staging/asr/clip_worst.txt").write_text("\n".join(lines), encoding="utf-8")
print("worst -> _staging/asr/clip_worst.txt")

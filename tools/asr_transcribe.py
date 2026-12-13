"""把一次录完的长音转成词级时间戳（faster-whisper，CPU int8）。

需要 faster-whisper（不在项目依赖里）：
  D:/System/asr/venv/Scripts/python.exe tools\asr_transcribe.py
模型缓存在 D:/System/asr/models（small，464MB）。
只在对录音重新切分/复核时才用，日常构建不依赖它。
"""

import json
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

AUDIO = Path(r"D:\Project\反诈战士\配音大赏\周队配音.wav")
OUT = Path(r"D:\Project\反诈战士\_staging\asr")
OUT.mkdir(parents=True, exist_ok=True)

PROMPT = ("周队：反诈宣传游戏台词，内容关于刷单返利、共享屏幕、安全账户、"
          "96110、110、帮信罪、跑分、解冻金、通缉令、证据链。")


def load_16k(path: Path) -> np.ndarray:
    """ffmpeg → 16 kHz mono float32. Avoids PyAV (the installed av build chokes
    on faster-whisper's metadata_errors kwarg)."""
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "a.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path),
                        "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
                        str(wav)], check=True)
        with wave.open(str(wav), "rb") as w:
            raw = w.readframes(w.getnframes())
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0


t0 = time.time()
model = WhisperModel("small", device="cpu", compute_type="int8",
                     download_root=r"D:/System/asr/models")
print("model loaded %.1fs" % (time.time() - t0), flush=True)
audio = load_16k(AUDIO)
print("audio %.1fs @16k" % (len(audio) / 16000), flush=True)

segs, info = model.transcribe(
    audio, language="zh", task="transcribe",
    word_timestamps=True, vad_filter=True,
    vad_parameters=dict(min_silence_duration_ms=300),
    initial_prompt=PROMPT, beam_size=5, temperature=0.0,
    condition_on_previous_text=False,
)
words = []
seg_rows = []
for s in segs:
    seg_rows.append({"start": s.start, "end": s.end, "text": s.text})
    for w in (s.words or []):
        words.append({"start": w.start, "end": w.end, "word": w.word})
    if len(seg_rows) % 20 == 0:
        print("  %.0fs transcribed, %d words" % (time.time() - t0, len(words)),
              flush=True)

(OUT / "take_asr.json").write_text(json.dumps(
    {"segments": seg_rows, "words": words}, ensure_ascii=False, indent=1),
    encoding="utf-8")
print("segments=%d words=%d  %.1fs" % (len(seg_rows), len(words), time.time() - t0))

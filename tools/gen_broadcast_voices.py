#!/usr/bin/env python3
"""Render the approved 17-line anti-fraud megaphone voice bank.

Raw material: art/audio/broadcast_raw/*.wav, offline Windows SAPI Chinese
voices (not network TTS).  This script only performs the deterministic PA
horn treatment: trim -> 44.1k -> cone band-pass/nasal resonances -> hot tanh
drive -> short slapback reflections + push-to-talk squelch.

Current outputs (all 17 were auditioned and approved by the user):
  01  Microsoft Kangkang   别转账！     0.837s
  02  Microsoft Huihui    警惕诈骗！   1.000s
  03  Microsoft Kangkang   这是诈骗！   1.037s
  04..17 are the short anti-fraud reminders listed in LINE_BANK below.
The first three use their natural tail; the later clips trim the echo tail
to fit_total=1.20s, so every file finishes before the next 1.257s shot.
Source phrases / voices / rates are recorded in art/audio/broadcast_voices.json.
"""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "art/audio/broadcast_raw"
OUT = ROOT / "game/sounds"
SR = 44100


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768.0
    if sr != SR:
        x = signal.resample_poly(x, SR, sr)
    return x


def save_wav(path: Path, x: np.ndarray, peak: float = 0.96) -> None:
    x = x / max(1e-9, float(np.max(np.abs(x)))) * peak
    pcm = np.clip(x * 32767.0, -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(path.name, f"{len(x)/SR:.3f}s", "peak", peak,
          "rms", f"{float(np.sqrt(np.mean(x*x))):.3f}")


def butter(x: np.ndarray, lo: float, hi: float, order: int = 3) -> np.ndarray:
    sos = signal.butter(order, [lo / (SR / 2), hi / (SR / 2)], btype="bandpass", output="sos")
    return signal.sosfilt(sos, x)


def megaphone(src: Path, dst: Path, *, drive: float, tail: float,
              fit_total: float | None = None) -> None:
    x = read_wav(src)
    env = np.convolve(np.abs(x), np.ones(int(0.012 * SR)) / int(0.012 * SR), "same")
    idx = np.where(env > max(env.max() * 0.025, 0.0015))[0]
    a = max(0, idx[0] - int(0.015 * SR))
    b = min(len(x), idx[-1] + int(0.035 * SR))
    x = x[a:b]
    if fit_total is not None:
        room = fit_total - len(x) / SR - 0.054
        tail = max(0.045, min(tail, room))
    x = x / max(1e-9, float(np.max(np.abs(x))))
    body = butter(x, 310.0, 3550.0, 3)
    nasal = signal.sosfilt(signal.butter(2, [780 / (SR / 2), 1250 / (SR / 2)],
                                         btype="bandpass", output="sos"), x)
    airy = signal.sosfilt(signal.butter(2, [2100 / (SR / 2), 3200 / (SR / 2)],
                                        btype="bandpass", output="sos"), x)
    y = body + 0.42 * nasal + 0.28 * airy
    y = y / max(1e-9, float(np.max(np.abs(y))))
    y = np.tanh(drive * y + 0.14 * y * y)
    out = np.zeros(len(y) + int(tail * SR))
    out[:len(y)] += y
    for delay_ms, gain in ((44.0, 0.22), (87.0, 0.12), (139.0, 0.065)):
        d = int(delay_ms * SR / 1000)
        avail = len(out) - d
        if avail > 0:
            use = min(len(y), avail)
            out[d:d + use] += gain * y[:use]
    n = int(0.030 * SR)
    tt = np.arange(n) / SR
    chirp = np.sin(2 * np.pi * (880 * tt + 500 * tt * tt)) * np.sin(np.pi * tt / 0.030) ** 2
    nz = signal.sosfilt(signal.butter(2, [1400 / (SR / 2), 3200 / (SR / 2)],
                                      btype="bandpass", output="sos"),
                        np.random.default_rng(8).normal(0, 1, n))
    lead = 0.11 * chirp + 0.035 * nz * np.sin(np.pi * tt / 0.030) ** 2
    out = np.concatenate([lead, np.zeros(int(0.012 * SR)), out])
    out -= out.mean()
    nedge = int(0.006 * SR)
    out[:nedge] *= np.linspace(0, 1, nedge)
    out[-nedge:] *= np.linspace(1, 0, nedge)
    save_wav(dst, out)


# raw filename, drive, tail, optional total budget. Male uses Kangkang,
# female uses Huihui Desktop (offline SAPI). 04-17 raw names are numeric.
LINE_BANK = [
    ("male_biezhuang.wav", 4.0, 0.24, None),
    ("female_jingti.wav", 3.0, 0.22, None),
    ("male_zhashipian.wav", 4.0, 0.22, None),
    ("04.wav", 4.0, 0.20, 1.20), ("05.wav", 3.0, 0.20, 1.20),
    ("06.wav", 4.0, 0.20, 1.20), ("07.wav", 3.0, 0.20, 1.20),
    ("08.wav", 4.0, 0.20, 1.20), ("09.wav", 3.0, 0.20, 1.20),
    ("10.wav", 4.0, 0.20, 1.20), ("11.wav", 3.0, 0.20, 1.20),
    ("12.wav", 4.0, 0.20, 1.20), ("13.wav", 3.0, 0.20, 1.20),
    ("14.wav", 4.0, 0.20, 1.20), ("15.wav", 3.0, 0.20, 1.20),
    ("16.wav", 4.0, 0.20, 1.20), ("17.wav", 3.0, 0.20, 1.20),
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (raw, drive, tail, fit) in enumerate(LINE_BANK, 1):
        megaphone(RAW / raw, OUT / f"fz_broadcast_{i:02d}.wav",
                  drive=drive, tail=tail, fit_total=fit)


if __name__ == "__main__":
    main()

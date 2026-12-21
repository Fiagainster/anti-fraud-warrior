#!/usr/bin/env python3
"""Original synthesized fire cues for the four anti-fraud devices.

These deliberately contain no gunshot/explosion transients:

  fz_device_scanner.wav    evidence terminal: two-phase optical scan chirp
  fz_device_broadcast.wav  anti-fraud megaphone: PA "ding-dong" alert
  fz_device_report.wav     report relay: short upward notification tick
  fz_device_purifier.wav   net purifier: soft airflow sweep + sparkle bell

Deterministic; 44.1 kHz / 16-bit mono, the same format as the other fz_* SFX.
Run:  python tools/gen_device_sfx.py
"""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "game" / "sounds"
SR = 44100


def t(seconds: float) -> np.ndarray:
    return np.arange(int(SR * seconds), dtype=np.float64) / SR


def lowpass(x: np.ndarray, alpha: float) -> np.ndarray:
    """Simple one-pole low pass; only used on tiny synthesized clips."""
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += alpha * (v - acc)
        y[i] = acc
    return y


def add(out: np.ndarray, start: float, sig: np.ndarray) -> None:
    at = int(round(start * SR))
    n = min(len(sig), len(out) - at)
    if n > 0:
        out[at:at + n] += sig[:n]


def save(name: str, data: np.ndarray, peak: float) -> None:
    # short raised-cosine edge fades guarantee click-free loop boundaries
    n = int(0.006 * SR)
    data = data.copy()
    data[:n] *= np.linspace(0.0, 1.0, n) ** 2
    data[-n:] *= np.linspace(1.0, 0.0, n) ** 2
    data = data / max(1e-9, float(np.max(np.abs(data)))) * peak
    pcm = np.clip(data * 32767.0, -32768, 32767).astype("<i2")
    path = OUT / name
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    rms = float(np.sqrt(np.mean(data * data)))
    print(f"{name}: {len(data) / SR:.3f}s peak {peak:.2f} rms {rms:.3f}")


def scanner() -> None:
    """Evidence scanner: dry optical "tzk" + two rising barcode-read tones."""
    rng = np.random.default_rng(1801)
    tau = t(0.205)
    y = np.zeros_like(tau)
    # tiny shutter/optical tick (filtered noise, not an impulse boom)
    tick = rng.normal(0.0, 1.0, int(0.022 * SR))
    tick = np.diff(tick, prepend=0.0) * (1.0 - np.arange(len(tick)) / len(tick)) ** 3
    add(y, 0.0, 0.18 * tick)
    # two clear, slightly rising read beeps: "bi-bing"
    for start, dur, f0, f1, amp in (
        (0.010, 0.074, 1480.0, 1780.0, 0.72),
        (0.101, 0.094, 1975.0, 2460.0, 0.86),
    ):
        tt = t(dur)
        freq = f0 + (f1 - f0) * (tt / dur)
        phase = 2.0 * np.pi * np.cumsum(freq) / SR
        env = (1.0 - np.exp(-tt / 0.0025)) * np.exp(-tt / 0.040)
        tone = (np.sin(phase) + 0.20 * np.sin(2.01 * phase + 0.3)
                + 0.055 * np.sin(3.02 * phase))
        add(y, start, amp * tone * env)
    # gentle telemetry tremolo underneath, keeps it clearly electronic
    y *= 1.0 + 0.055 * np.sin(2.0 * np.pi * 77.0 * tau)
    save("fz_device_scanner.wav", y, 0.78)


def broadcast() -> None:
    """Anti-fraud megaphone: PA chime + paper-cone breath, no blast."""
    rng = np.random.default_rng(2222)
    tau = t(0.56)
    y = np.zeros_like(tau)
    # push-to-talk squelch: filtered breath
    n = int(0.055 * SR)
    nz = lowpass(rng.normal(0.0, 1.0, n), 0.20)
    nz *= (1.0 - np.arange(n) / n) ** 1.5
    add(y, 0.0, 0.22 * nz)
    # descending two-note PA chime (G5 -> E5), with odd harmonics for a
    # small loudspeaker horn rather than a musical bell
    for start, dur, freq, amp in (
        (0.035, 0.180, 783.99, 0.62),
        (0.202, 0.300, 659.25, 0.88),
    ):
        tt = t(dur)
        # slight downward droop as a public-address chime settles
        freq_track = freq * (1.0 - 0.018 * (1.0 - np.exp(-tt / 0.045)))
        phase = 2.0 * np.pi * np.cumsum(freq_track) / SR
        wave_ = (np.sin(phase) + 0.34 * np.sin(2.0 * phase + 0.25)
                 + 0.19 * np.sin(3.0 * phase + 0.4)
                 + 0.07 * np.sin(5.0 * phase))
        env = (1.0 - np.exp(-tt / 0.013)) * np.exp(-tt / (0.105 if start < 0.1 else 0.17))
        # loudspeaker flutter/rattle
        env *= 1.0 + 0.085 * np.sin(2.0 * np.pi * 47.0 * tt + 0.4)
        add(y, start, amp * wave_ * env)
    # soft saturation -> megaphone presence without gunshot crack
    y = np.tanh(y * 1.35)
    save("fz_device_broadcast.wav", y, 0.86)


def report() -> None:
    """Report relay: compact rising 'bip' like a confirmed ticket."""
    rng = np.random.default_rng(3333)
    tau = t(0.108)
    y = np.zeros_like(tau)
    freq = 930.0 + 540.0 * (1.0 - np.exp(-tau / 0.032))
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    env = (1.0 - np.exp(-tau / 0.002)) * np.exp(-tau / 0.038)
    y += (np.sin(phase) + 0.26 * np.sin(2.0 * phase + 0.2)
          + 0.085 * np.sin(3.0 * phase)) * env
    # relay click, tiny and soft
    click = rng.normal(0.0, 1.0, int(0.008 * SR))
    click *= np.exp(-np.arange(len(click)) / (0.0015 * SR))
    add(y, 0.0, 0.075 * click)
    save("fz_device_report.wav", y, 0.76)


def purifier() -> None:
    """Net purifier: warm airflow sweep, soft thrum and crystalline sparks."""
    rng = np.random.default_rng(4444)
    tau = t(0.34)
    # rising/falling airflow hum ("vwip-ohm")
    sweep = 235.0 + 360.0 * np.exp(-((tau - 0.085) / 0.070) ** 2)
    phase = 2.0 * np.pi * np.cumsum(sweep) / SR
    env = (1.0 - np.exp(-tau / 0.018)) * np.exp(-tau / 0.165)
    carrier = (np.sin(phase) + 0.25 * np.sin(2.0 * phase + 0.3)
               + 0.10 * np.sin(1.5 * phase + 0.7))
    y = 0.64 * carrier * env
    # breathy filtered noise following the sweep
    nz = rng.normal(0.0, 1.0, len(tau))
    lo = np.convolve(nz, np.ones(18) / 18.0, mode="same")
    hi = nz - lo
    air_env = np.exp(-((tau - 0.070) / 0.062) ** 2)
    y += 0.42 * lo * air_env + 0.085 * hi * air_env
    # four little glass/voltage sparkles, rising then falling
    for start, freq, amp in (
        (0.050, 2093.0, 0.16), (0.088, 2637.0, 0.13),
        (0.132, 3136.0, 0.10), (0.180, 2349.0, 0.07),
    ):
        tt = t(0.10)
        ping = np.sin(2.0 * np.pi * freq * tt + 0.2)
        ping *= (1.0 - np.exp(-tt / 0.0015)) * np.exp(-tt / 0.025)
        add(y, start, amp * ping)
    y *= 1.0 + 0.07 * np.sin(2.0 * np.pi * 31.0 * tau)
    y = np.tanh(y * 1.15)
    save("fz_device_purifier.wav", y, 0.84)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    scanner()
    broadcast()
    report()
    purifier()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Chapter 4 lift/root SFX (44.1k mono 16-bit, procedural)."""
from pathlib import Path
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "game" / "sounds"
SR = 44100


def write(name, sig, peak=0.7):
    sig = np.asarray(sig, dtype=np.float64)
    m = float(np.max(np.abs(sig))) or 1.0
    sig = np.clip(sig / m * peak, -1.0, 1.0)
    with wave.open(str(OUT / name), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((sig * 32767).astype("<i2").tobytes())
    print(name, round(len(sig) / SR, 2), "s")


def lift_start():
    dur = 0.7; t = np.arange(int(SR * dur)) / SR
    rng = np.random.default_rng(4401)
    sig = 0.35 * np.sin(2 * np.pi * 55 * t) * (1 - np.exp(-t / 0.02)) * np.exp(-t / 0.35)
    sig += 0.20 * np.sin(2 * np.pi * 330 * t + 0.5 * np.sin(2 * np.pi * 7 * t)) * (1 - np.exp(-t / 0.08))
    sig += 0.18 * rng.normal(0, 1, len(t)) * np.exp(-t / 0.015)
    # relay clunk
    sig += 0.4 * np.sin(2 * np.pi * 90 * t) * np.exp(-t / 0.03)
    sig += 0.15 * np.sin(2 * np.pi * 1100 * t) * np.exp(-t / 0.04)
    k = int(0.03 * SR); sig[:k] *= np.linspace(0, 1, k); sig[-k:] *= np.linspace(1, 0, k)
    write("fz_lift_start.wav", sig, 0.7)


def lift_loop():
    dur = 2.0; t = np.arange(int(SR * dur)) / SR
    rng = np.random.default_rng(4402)
    sig = 0.32 * np.sin(2 * np.pi * 60 * t) + 0.16 * np.sin(2 * np.pi * 120 * t + 0.2)
    sig += 0.12 * np.sin(2 * np.pi * 180 * t) * (0.65 + 0.35 * np.sin(2 * np.pi * 2 * t))
    sig += 0.04 * rng.normal(0, 1, len(t))
    # soft periodic gear tick
    for k in range(4):
        i0 = int(k * 0.5 * SR); m = int(0.05 * SR); tt = np.arange(m) / SR
        sig[i0:i0 + m] += 0.12 * np.sin(2 * np.pi * 700 * tt) * np.exp(-tt / 0.015)
    e = int(0.04 * SR); sig[:e] *= np.linspace(0, 1, e); sig[-e:] *= np.linspace(1, 0, e)
    write("fz_lift_loop.wav", sig, 0.42)


def lift_stop():
    dur = 0.8; t = np.arange(int(SR * dur)) / SR
    sig = 0.55 * np.sin(2 * np.pi * 70 * t) * np.exp(-t / 0.07)
    sig += 0.20 * np.sin(2 * np.pi * 900 * t) * np.exp(-t / 0.02) * np.exp(-((t - 0.04) / 0.03) ** 2)
    # arrival ding (two partials)
    i0 = int(0.16 * SR); m = int(0.58 * SR); tt = np.arange(m) / SR
    ding = np.sin(2 * np.pi * 1046.5 * tt) + 0.5 * np.sin(2 * np.pi * 1568.0 * tt)
    sig[i0:i0 + m] += 0.35 * ding * np.exp(-tt / 0.22) * (1 - np.exp(-tt / 0.004))
    k = int(0.03 * SR); sig[-k:] *= np.linspace(1, 0, k)
    write("fz_lift_stop.wav", sig, 0.65)


def lift_deny():
    dur = 0.34; t = np.arange(int(SR * dur)) / SR
    sig = np.zeros(len(t))
    for start, f in ((0.02, 220.0), (0.17, 196.0)):
        i0 = int(start * SR); m = int(0.11 * SR); tt = np.arange(m) / SR
        sig[i0:i0 + m] += np.sin(2 * np.pi * f * tt) * (1 - np.exp(-tt / 0.006)) * np.exp(-tt / 0.06)
    write("fz_lift_deny.wav", sig, 0.45)


def root_hum():
    dur = 3.0; t = np.arange(int(SR * dur)) / SR
    rng = np.random.default_rng(4404)
    sig = 0.28 * np.sin(2 * np.pi * 50 * t) + 0.13 * np.sin(2 * np.pi * 75 * t + 0.3)
    sig += 0.08 * np.sin(2 * np.pi * 150 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * (1 / 3) * t))
    sig += 0.025 * rng.normal(0, 1, len(t))
    e = int(0.08 * SR); sig[:e] *= np.linspace(0, 1, e); sig[-e:] *= np.linspace(1, 0, e)
    write("fz_root_hum.wav", sig, 0.34)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lift_start(); lift_loop(); lift_stop(); lift_deny(); root_hum()


if __name__ == "__main__":
    main()

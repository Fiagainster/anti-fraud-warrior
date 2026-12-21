#!/usr/bin/env python3
"""Short, original mono cues for the Weaver's web shield.

  fz_shield_seal.wav    thin threads snap into a closed net
  fz_shield_break.wav   glass/thread snap with a low punch
  fz_shield_resist.wav  a dull absorbed hit (must NOT sound like a break)

Deterministic (fixed RNG), 44.1 kHz / 16-bit mono, same as the other fz_* SFX.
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


def swept(tau: np.ndarray, f0: float, f1: float, decay: float, phase: float = 0.0):
    """Exponential pitch sweep with an exponential amplitude decay."""
    freq = f1 + (f0 - f1) * np.exp(-tau * 7.0)
    phase_track = 2 * np.pi * np.cumsum(freq) / SR
    return np.sin(phase_track + phase) * np.exp(-tau / decay)


def tine(tau: np.ndarray, freq: float, decay: float, start: float):
    tt = tau - start
    out = np.zeros_like(tau)
    m = tt >= 0
    out[m] = np.sin(2 * np.pi * freq * tt[m]) * np.exp(-tt[m] / decay)
    return out


def lowpass(x: np.ndarray, alpha: float) -> np.ndarray:
    out = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += alpha * (v - acc)
        out[i] = acc
    return out


def fade(x: np.ndarray, seconds: float = 0.012) -> np.ndarray:
    n = int(seconds * SR)
    y = x.copy()
    y[:n] *= np.linspace(0, 1, n)
    y[-n:] *= np.linspace(1, 0, n)
    return y


def save(name: str, data: np.ndarray, peak: float = 0.86) -> None:
    data = fade(data)
    data = data / max(1e-9, float(np.max(np.abs(data)))) * peak
    pcm = np.clip(data * 32767, -32768, 32767).astype("<i2")
    path = OUT / name
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(name, "%.2fs" % (len(data) / SR), "peak", int(np.max(np.abs(pcm))))


def main() -> None:
    rng = np.random.default_rng(20261221)

    # --- seal: lock-in thud, tight rising threads, a tiny electrical snap ---
    tau = t(0.56)
    low = swept(tau, 128, 48, 0.15) * 0.8
    tick = (rng.standard_normal(len(tau)) * np.exp(-tau / 0.009)) * 0.20
    tick = tick - lowpass(tick, 0.32)
    thread_a = swept(tau, 620, 1320, 0.11) * 0.24
    thread_b = swept(tau, 930, 1880, 0.085) * 0.17
    thread_env = 1 - np.exp(-tau / 0.018)
    snap = (rng.standard_normal(len(tau)) * np.exp(-((tau - 0.16) / 0.028) ** 2)) * 0.18
    snap = snap - lowpass(snap, 0.42)
    seal = low + tick + (thread_a + thread_b) * thread_env + snap
    save("fz_shield_seal.wav", seal, 0.76)

    # --- break: hard crack + falling shards + short sub punch ---
    tau = t(0.82)
    thud = swept(tau, 135, 38, 0.17) * 0.8
    noise = rng.standard_normal(len(tau))
    crack = (noise * np.exp(-tau / 0.045)) * 0.9
    crack = crack - lowpass(crack, 0.62)  # bright edge
    glass = np.zeros_like(tau)
    for start, f, amp in ((0.0, 2800, .32), (.035, 2200, .25), (.075, 3500, .20),
                          (.12, 1890, .17), (.17, 3140, .13), (.23, 2460, .09)):
        glass += tine(tau, f, 0.10, start) * amp
    # irregular "web strands releasing" flutter
    flutter = np.sin(2 * np.pi * 46 * tau + 2 * np.sin(2 * np.pi * 11 * tau))
    flutter *= np.exp(-tau / 0.21) * (tau > 0.02) * 0.10
    save("fz_shield_break.wav", thud + crack + glass + flutter, 0.92)

    # --- resist: damped, inward, deliberately no glass/crack timbre ---
    tau = t(0.34)
    thump = swept(tau, 150, 74, 0.085) * 0.75
    hum = swept(tau, 235, 145, 0.07) * 0.24
    muted = lowpass(rng.standard_normal(len(tau)), 0.11) * np.exp(-tau / 0.035) * 0.18
    absorb = np.clip(thump + hum + muted, -1.2, 1.2)
    save("fz_shield_resist.wav", absorb, 0.72)

    # --- recovery chime: short, quiet, tells the player the opening closes ---
    tau = t(0.27)
    r = swept(tau, 1100, 760, 0.09) * 0.16 + swept(tau, 1520, 1120, 0.065) * 0.09
    save("fz_shield_recover.wav", r, 0.44)


if __name__ == "__main__":
    main()

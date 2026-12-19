#!/usr/bin/env python3
"""Chapter 3 fake-police-station ambience / set-break foley (44.1k mono 16-bit).

  fz_station_pa.wav    low lobby PA bed with a slow three-note chime
  fz_ring_light.wav    ring-light / set electric hum (loopable 2 s)
  fz_paper_drop.wav    warrant/paper sheets sliding and landing
  fz_stage_break.wav   backstage wood frame snap as the "paper tiger" breaks
"""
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


def station_pa():
    dur = 4.0
    t = np.arange(int(SR * dur)) / SR
    rng = np.random.default_rng(3301)
    # muffled lobby room tone: low hum + soft filtered hiss
    noise = rng.normal(0, 1, len(t))
    kern = np.hanning(45); kern /= kern.sum()
    noise = np.convolve(noise, kern, mode="same")
    sig = 0.20 * np.sin(2 * np.pi * 60 * t) + 0.12 * np.sin(2 * np.pi * 120 * t + 0.3)
    sig += 0.9 * noise * (0.45 + 0.10 * np.sin(2 * np.pi * 0.5 * t))
    # slow three-note PA chime, bell-like but unobtrusive
    for start, f, d in ((0.18, 523.25, 0.25), (0.42, 659.25, 0.27), (0.66, 783.99, 0.45)):
        i0 = int(start * SR); m = int(SR * 0.6); tt = np.arange(m) / SR
        tone = np.sin(2 * np.pi * f * tt) + 0.30 * np.sin(2 * np.pi * 2 * f * tt)
        sig[i0:i0 + m] += 0.30 * tone * np.exp(-tt / d) * (1 - np.exp(-tt / 0.004))
    edge = int(0.03 * SR)
    sig[:edge] *= np.linspace(0, 1, edge); sig[-edge:] *= np.linspace(1, 0, edge)
    write("fz_station_pa.wav", sig, 0.5)


def ring_light():
    dur = 2.0
    t = np.arange(int(SR * dur)) / SR
    rng = np.random.default_rng(3302)
    sig = 0.3 * np.sin(2 * np.pi * 100 * t) + 0.16 * np.sin(2 * np.pi * 200 * t + 0.2)
    sig += 0.08 * np.sin(2 * np.pi * 300 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 4 * t))
    # tiny fluorescent buzz, periodic over 2 s
    sig += 0.035 * np.sign(np.sin(2 * np.pi * 100 * t + 0.4)) * (0.5 + 0.5 * np.sin(2 * np.pi * 3 * t))
    sig += 0.018 * rng.normal(0, 1, len(sig))
    edge = int(0.035 * SR)
    sig[:edge] *= np.linspace(0, 1, edge); sig[-edge:] *= np.linspace(1, 0, edge)
    write("fz_ring_light.wav", sig, 0.38)


def paper_drop():
    dur = 0.72
    n = int(SR * dur); t = np.arange(n) / SR
    rng = np.random.default_rng(3303)
    sig = np.zeros(n)
    # two papery swishes + a soft flat thump at the end
    for start, length, amp in ((0.0, 0.22, 0.45), (0.12, 0.34, 0.7)):
        i0 = int(start * SR); m = int(length * SR); tt = np.arange(m) / SR
        raw = rng.normal(0, 1, m)
        # high-pass-ish by differencing, then decay envelope
        paper = np.diff(raw, prepend=raw[0]) * np.sin(np.pi * tt / max(tt[-1], 1e-3)) ** 0.7
        sig[i0:i0 + m] += amp * paper * np.exp(-tt / 0.10)
    # soft thump of the paper bundle landing
    i0 = int(0.42 * SR); m = int(0.25 * SR); tt = np.arange(m) / SR
    sig[i0:i0 + m] += 0.35 * np.sin(2 * np.pi * 110 * tt) * np.exp(-tt / 0.04)
    write("fz_paper_drop.wav", sig, 0.62)


def stage_break():
    dur = 0.95
    n = int(SR * dur); t = np.arange(n) / SR
    rng = np.random.default_rng(3305)
    sig = np.zeros(n)
    # wood snap: short broadband crack + lower resonant pop
    for start, d, amp in ((0.0, 0.022, 0.9), (0.09, 0.018, 0.6), (0.22, 0.03, 0.8),
                          (0.40, 0.02, 0.5)):
        i0 = int(start * SR); m = int(0.16 * SR); tt = np.arange(m) / SR
        sig[i0:i0 + m] += amp * rng.normal(0, 1, m) * np.exp(-tt / d)
        sig[i0:i0 + m] += 0.35 * amp * np.sin(2 * np.pi * 180 * tt) * np.exp(-tt / 0.035)
    # falling light / frame clatter (several high pings)
    for start, f, d, amp in ((0.30, 2800, 0.07, 0.22), (0.36, 1900, 0.09, 0.25),
                             (0.43, 4200, 0.05, 0.18), (0.52, 3100, 0.10, 0.16)):
        i0 = int(start * SR); m = int(0.3 * SR); tt = np.arange(m) / SR
        sig[i0:i0 + m] += amp * np.sin(2 * np.pi * f * tt) * np.exp(-tt / d)
    # low structural thud
    sig += 0.38 * np.sin(2 * np.pi * 72 * t) * np.exp(-t / 0.14)
    k = int(0.04 * SR); sig[-k:] *= np.linspace(1, 0, k)
    write("fz_stage_break.wav", sig, 0.8)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    station_pa(); ring_light(); paper_drop(); stage_break()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Chapter 2 ambient / auction foley (44.1 kHz mono 16-bit).

  game/sounds/fz_market_pa.wav     low night-market PA / crowd bed
  game/sounds/fz_holo_drone.wav    holo-drone hum around the +64 bridge
  game/sounds/fz_fake_drop.wav     fake "free skin" drop chime
  game/sounds/fz_auction_bell.wav   auction gavel + bell for the boss hall
"""
from pathlib import Path
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "game" / "sounds"
SR = 44100


def write(name, sig, peak=0.72):
    sig = np.asarray(sig, dtype=np.float64)
    m = float(np.max(np.abs(sig))) or 1.0
    sig = np.clip(sig / m * peak, -1.0, 1.0)
    with wave.open(str(OUT / name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((sig * 32767).astype("<i2").tobytes())
    print(name, round(len(sig) / SR, 2), "s")


def market_pa():
    dur = 4.0
    t = np.arange(int(SR * dur)) / SR
    rng = np.random.default_rng(2201)
    # distant crowd murmur: band-limited noise with slow amplitude swells
    n = rng.normal(0, 1, len(t))
    # cheap smoothing to keep it dull and non-harsh
    k = 40
    kern = np.hanning(k); kern /= kern.sum()
    n = np.convolve(n, kern, mode="same")
    murmur = n * (0.32 + 0.10 * np.sin(2 * np.pi * 0.5 * t)
                  + 0.06 * np.sin(2 * np.pi * 1.0 * t + 0.6))
    hum = 0.20 * np.sin(2 * np.pi * 55 * t) + 0.10 * np.sin(2 * np.pi * 110 * t)
    sig = murmur * 1.3 + hum
    # soft two-note PA chime at the start, like an announcement is starting
    for start, f, d in ((0.15, 660, 0.18), (0.36, 880, 0.28)):
        i0 = int(start * SR); m = int(SR * 0.45); tt = np.arange(m) / SR
        tone = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt))
        sig[i0:i0 + m] += 0.22 * tone * np.exp(-tt / d) * (1 - np.exp(-tt / 0.004))
    # taper loop edges
    edge = int(0.03 * SR)
    sig[:edge] *= np.linspace(0, 1, edge); sig[-edge:] *= np.linspace(1, 0, edge)
    write("fz_market_pa.wav", sig, 0.5)


def holo_drone():
    dur = 2.0
    t = np.arange(int(SR * dur)) / SR
    rng = np.random.default_rng(2202)
    # low electrical hum + soft shimmering upper partials (periodic over 2 s)
    sig = 0.35 * np.sin(2 * np.pi * 110 * t) + 0.20 * np.sin(2 * np.pi * 220 * t + 0.3)
    sig += 0.12 * np.sin(2 * np.pi * 330 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 5 * t))
    sig += 0.06 * np.sin(2 * np.pi * 1320 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * t + 1))
    sig += 0.03 * rng.normal(0, 1, len(sig))
    edge = int(0.04 * SR)
    sig[:edge] *= np.linspace(0, 1, edge); sig[-edge:] *= np.linspace(1, 0, edge)
    write("fz_holo_drone.wav", sig, 0.42)


def fake_drop():
    dur = 1.15
    n = int(SR * dur); t = np.arange(n) / SR
    sig = np.zeros(n)
    # three-note up arpeggio: deliberately more "free gift" than the bank-like
    # two-note chime in chapter 1
    for start, f, d in ((0.0, 987.77, 0.22), (0.13, 1318.51, 0.24), (0.26, 1975.53, 0.42)):
        i0 = int(start * SR); m = int(SR * 0.55); tt = np.arange(m) / SR
        tone = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)
                + 0.16 * np.sin(2 * np.pi * 3 * f * tt + 0.2))
        sig[i0:i0 + m] += 0.5 * tone * np.exp(-tt / d) * (1 - np.exp(-tt / 0.003))
    # sparkle clicks
    for st in (0.02, 0.15, 0.28):
        i0 = int(st * SR); tt = np.arange(int(0.03 * SR)) / SR
        sig[i0:i0 + len(tt)] += 0.22 * np.sin(2 * np.pi * 5200 * tt) * np.exp(-tt / 0.006)
    write("fz_fake_drop.wav", sig, 0.7)


def auction_bell():
    dur = 1.15
    n = int(SR * dur); t = np.arange(n) / SR
    rng = np.random.default_rng(2204)
    sig = np.zeros(n)
    # gavel: two low wooden knocks
    for st in (0.0, 0.17):
        i0 = int(st * SR); tt = np.arange(int(0.28 * SR)) / SR
        knock = (0.7 * np.sin(2 * np.pi * 145 * tt) * np.exp(-tt / 0.035)
                 + 0.35 * np.sin(2 * np.pi * 240 * tt) * np.exp(-tt / 0.02)
                 + 0.2 * rng.normal(0, 1, len(tt)) * np.exp(-tt / 0.01))
        sig[i0:i0 + len(tt)] += knock
    # brass bell tail with inharmonic partials
    for f, a, d in ((523.25, 0.45, 0.42), (523.25 * 2.76, 0.22, 0.25),
                    (523.25 * 5.4, 0.12, 0.14), (523.25 * 8.9, 0.06, 0.08)):
        m = int(SR * 0.9); tt = np.arange(m) / SR
        sig[0:m] += a * np.sin(2 * np.pi * f * tt) * np.exp(-tt / d) * (1 - np.exp(-tt / 0.004))
    # fade end cleanly
    k = int(0.04 * SR); sig[-k:] *= np.linspace(1, 0, k)
    write("fz_auction_bell.wav", sig, 0.75)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    market_pa(); holo_drone(); fake_drop(); auction_bell()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Synthesize Chapter 1 ambient / foley WAVs (44.1 kHz mono 16-bit).

Files:
  game/sounds/fz_conveyor.wav   2.0 s loopable conveyor machinery bed
  game/sounds/fz_chat_ping.wav  muted distant group-chat notification
  game/sounds/fz_fake_pay.wav   fake payout / refund "success" chime
  game/sounds/fz_lamp_break.wav training shoot-light bulb pop + shards

All local, no external samples.  Re-run after tuning timbre.
"""
from pathlib import Path
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "game" / "sounds"
SR = 44100


def write(name: str, sig: np.ndarray, peak: float = 0.72):
    sig = np.asarray(sig, dtype=np.float64)
    m = float(np.max(np.abs(sig))) or 1.0
    sig = np.clip(sig / m * peak, -1.0, 1.0)
    pcm = (sig * 32767.0).astype("<i2").tobytes()
    p = OUT / name
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm)
    print(p.name, len(sig) / SR, "s", p.stat().st_size, "bytes")


def env_exp(n, decay):
    t = np.arange(n) / SR
    return np.exp(-t / decay)


def tint(phase, freq, harm=(1.0, 0.35, 0.15)):
    out = np.zeros_like(phase)
    for k, a in enumerate(harm, 1):
        out += a * np.sin(phase * k * 2 * np.pi)
    return out / sum(harm)


def conveyor():
    dur = 2.0
    t = np.arange(int(SR * dur)) / SR
    # Low belt hum (integer cycles over 2 s, so loop edges stay in phase)
    hum = 0.30 * np.sin(2 * np.pi * 55 * t) + 0.18 * np.sin(2 * np.pi * 82.5 * t + 0.4)
    hum += 0.10 * np.sin(2 * np.pi * 165 * t) * (0.65 + 0.35 * np.sin(2 * np.pi * 4 * t))
    sig = hum.copy()
    rng = np.random.default_rng(1101)
    # Four muted roller clacks per 2 s loop, wrapped cleanly away from edges.
    for tm in (0.22, 0.72, 1.22, 1.72):
        n0 = int((tm - 0.035) * SR)
        n = int(0.16 * SR)
        tt = np.arange(n) / SR
        noise = rng.normal(0, 1, n)
        # simple one-pole low-pass for a dull metallic thump
        lp = np.empty(n)
        acc = 0.0
        for i, x in enumerate(noise):
            acc = 0.80 * acc + 0.20 * x
            lp[i] = acc
        click = 0.5 * lp * np.exp(-tt / 0.028)
        click += 0.28 * np.sin(2 * np.pi * 190 * tt) * np.exp(-tt / 0.04)
        click += 0.18 * np.sin(2 * np.pi * 760 * tt) * np.exp(-tt / 0.012)
        i0 = n0 % len(sig)
        idx = (i0 + np.arange(n)) % len(sig)
        sig[idx] += click * 0.9
    # tiny hiss bed, also periodic enough to loop
    sig += 0.025 * rng.normal(0, 1, len(sig))
    # avoid clicks exactly at loop edges
    edge = int(0.02 * SR)
    sig[:edge] *= np.linspace(0, 1, edge)
    sig[-edge:] *= np.linspace(1, 0, edge)
    write("fz_conveyor.wav", sig, 0.55)


def chat_ping():
    dur = 0.75
    n = int(SR * dur)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for start, f in ((0.0, 880.0), (0.16, 1174.7)):
        i0 = int(start * SR)
        tt = t[: n - i0]
        tone = np.sin(2 * np.pi * f * tt) + 0.32 * np.sin(2 * np.pi * 2 * f * tt + 0.2)
        tone += 0.18 * np.sin(2 * np.pi * 2793 * tt) * np.exp(-tt / 0.02)
        e = np.exp(-tt / 0.12) * (1.0 - np.exp(-tt / 0.004))
        sig[i0:] += 0.58 * tone * e
    # dull the top a bit so it reads as "a ping from another room"
    sig = np.convolve(sig, np.array([0.25, 0.5, 0.25]), mode="same")
    write("fz_chat_ping.wav", sig, 0.6)


def fake_pay():
    dur = 1.05
    n = int(SR * dur)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    # overly cheerful two-note "payment received" chime: the point is that it
    # sounds like bait, not like a real, trustworthy bank alert.
    notes = ((0.00, 1318.51, 0.54), (0.15, 1760.0, 0.62))
    for start, f, length in notes:
        i0 = int(start * SR)
        m = int(SR * length)
        tt = np.arange(m) / SR
        tone = (np.sin(2 * np.pi * f * tt)
                + 0.45 * np.sin(2 * np.pi * 2 * f * tt)
                + 0.22 * np.sin(2 * np.pi * 3 * f * tt + 0.1))
        e = np.exp(-tt / 0.18) * (1 - np.exp(-tt / 0.003))
        sig[i0:i0 + m] += 0.5 * tone * e
    # short metallic tick like a fake notification badge / coin
    for start in (0.02, 0.17):
        i0 = int(start * SR)
        tt = np.arange(int(0.035 * SR)) / SR
        sig[i0:i0 + len(tt)] += 0.3 * np.sin(2 * np.pi * 4200 * tt) * np.exp(-tt / 0.008)
    write("fz_fake_pay.wav", sig, 0.72)


def lamp_break():
    rng = np.random.default_rng(1807)
    dur = 0.6
    n = int(SR * dur)
    t = np.arange(n) / SR
    # pop / filament snap
    pop = rng.normal(0, 1, n) * np.exp(-t / 0.025)
    # shards: a handful of decaying high sine pings staggered after the pop
    sig = 0.6 * pop
    for start, f, d in ((0.03, 3100, 0.05), (0.06, 4200, 0.07), (0.10, 2600, 0.09),
                        (0.14, 5200, 0.045), (0.19, 3600, 0.11), (0.25, 4700, 0.06)):
        i0 = int(start * SR)
        tt = t[: n - i0]
        sig[i0:] += 0.22 * np.sin(2 * np.pi * f * tt) * np.exp(-tt / d)
    # dull thunk of the lamp housing on the stage
    sig += 0.5 * np.sin(2 * np.pi * 92 * t) * np.exp(-t / 0.055)
    # attenuate the first 1 ms to avoid a speaker spike
    k = int(0.001 * SR)
    sig[:k] *= np.linspace(0, 1, k)
    write("fz_lamp_break.wav", sig, 0.8)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    conveyor()
    chat_ping()
    fake_pay()
    lamp_break()


if __name__ == "__main__":
    main()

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
    """Evidence scanner: optical servo sweep then a rising three-note
    barcode confirmation (D6-G6-C7), with a short ringing tail.
    Reads as a handheld instrument, not a shot.
    """
    rng = np.random.default_rng(1801)
    tau = t(0.415)
    y = np.zeros_like(tau)
    # optical servo/scan sweep underneath the beeps: soft rising whirr
    sw = t(0.175)
    sfreq = 280.0 + 720.0 * (sw / 0.175) ** 1.6
    sphase = 2.0 * np.pi * np.cumsum(sfreq) / SR
    sw_env = np.sin(np.pi * sw / 0.175) ** 1.2
    servo = 0.19 * (np.sin(sphase) + 0.22 * np.sin(2.0 * sphase + 0.3)) * sw_env
    add(y, 0.0, servo)
    # airy scan brush, clearly a sensor, not a detonation transient
    n = int(0.12 * SR)
    brush = rng.normal(0.0, 1.0, n)
    brush = np.convolve(brush, np.ones(7) / 7.0, mode="same")
    brush *= np.sin(np.pi * np.arange(n) / n) ** 2
    add(y, 0.0, 0.055 * brush)
    # three rising barcode-read notes: "di - di - ding", not a gun crack
    for start, dur, freq, amp, decay in (
        (0.035, 0.120, 1174.66, 0.57, 0.052),
        (0.128, 0.120, 1567.98, 0.63, 0.052),
        (0.225, 0.185, 2093.00, 0.70, 0.085),
    ):
        tt = t(dur)
        # a 4% upward chirp gives each note a scanner-like glint
        phase = 2.0 * np.pi * np.cumsum(freq * (1.0 + 0.04 * tt / dur)) / SR
        env = (1.0 - np.exp(-tt / 0.003)) * np.exp(-tt / decay)
        tone = (np.sin(phase) + 0.17 * np.sin(2.0 * phase + 0.25)
                + 0.045 * np.sin(3.0 * phase))
        add(y, start, amp * tone * env)
        # glassy echo of the previous note -- part of a read cycle, not a shot
        if start > 0.05:
            add(y, start + 0.060, amp * 0.14 * tone[:max(1, len(tt) - int(0.060 * SR))])
    # gentle telemetry tremolo underneath, keeps it clearly electronic
    y *= 1.0 + 0.045 * np.sin(2.0 * np.pi * 63.0 * tau)
    save("fz_device_scanner.wav", y, 0.90)


def broadcast() -> None:
    """Anti-fraud megaphone: a hard-driven two-burst PA siren through a
    small horn.  Lower, louder and much more forward than the earlier
    gentle "ding-dong" chime; no gunshot/explosion crack.
    """
    rng = np.random.default_rng(2222)
    tau = t(0.62)
    y = np.zeros_like(tau)
    # push-to-talk squelch click, then the horn itself
    n = int(0.030 * SR)
    nz = lowpass(rng.normal(0.0, 1.0, n), 0.24)
    nz *= (1.0 - np.arange(n) / n) ** 2
    add(y, 0.0, 0.13 * nz)
    # two urgent "wee-oo" bursts: rise, drop, rise higher, settle on a
    # held warning tone. These are frequencies (not phase) so the horn
    # never clicks at a control point.
    kt = np.array([0.015, 0.055, 0.120, 0.170, 0.205, 0.250, 0.320, 0.385,
                   0.425, 0.470, 0.540, 0.600, 0.620])
    kf = np.array([560.0, 710.0, 925.0, 930.0, 585.0, 520.0, 790.0, 980.0,
                   985.0, 630.0, 560.0, 540.0, 520.0])
    freq = np.interp(tau, kt, kf)
    # small rough edge of a cheap PA cone (frequency modulation)
    freq *= 1.0 + 0.008 * np.sin(2.0 * np.pi * 31.0 * tau)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    # brassy odd/even horn harmonics, plus a slightly detuned twin cone
    horn = np.zeros_like(tau)
    for k in range(1, 11):
        horn += np.sin(k * phase + 0.13 * k) / (k ** 0.92)
    phase2 = 2.0 * np.pi * np.cumsum(freq * 1.007) / SR
    horn += 0.45 * (np.sin(phase2) + 0.42 * np.sin(2.0 * phase2 + 0.2)
                    + 0.20 * np.sin(3.0 * phase2))
    horn += 0.24 * np.sin(0.5 * phase + 0.2)  # low chest of the horn
    # firm attack, sustained body, short mechanical release
    env = np.clip(tau / 0.014, 0, 1) * np.clip((0.62 - tau) / 0.042, 0, 1)
    # body flutter is audible but restrained; no fuse/noise burst
    env *= 1.0 + 0.06 * np.sin(2.0 * np.pi * 41.0 * tau)
    horn *= env
    # drive it hot: tanh adds the gritty midrange of a real megaphone and
    # raises RMS far above the old soft chime
    # Keep it hot but not flattened into a square wave: the first version
    # was so driven that pitch and the two wee-oo contours disappeared.
    y += np.tanh((horn / 2.2) * 1.15)
    save("fz_device_broadcast.wav", y, 0.97)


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

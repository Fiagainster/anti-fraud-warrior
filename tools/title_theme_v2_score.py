#!/usr/bin/env python3
"""Score source for the v2 title theme "净网追缉" (Net Pursuit).

The old 27-second "悬置" cue was deliberately sparse (four bass notes, a few
chimes and a tape-hiss atmosphere). On the title screen it felt like a
monotonous buzz that stopped. This replacement is a 104 BPM D-minor hybrid
cue: 4-bar atmospheric intro (played once) then a 32-bar loop with a driving
pick-bass ostinato, kit groove, string/choir bed, pipa arpeggios, brass theme,
timpani accents and bell signals. The loop starts at bar 4, so it uses the
same non-zero-loop technique as the four chapter cues.

Writes the plain anyaudio score JSON used by the external music workspace:
    D:/Desktop/Project/音乐美术生成/music/build_music.py title
The generated OGG is copied back to game/music/title.ogg and tested for a
nonzero LOOP_START / valid LOOP_END and a clean seam.

Run: python tools/title_theme_v2_score.py [--out PATH]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "assets_src/audio/music/title.json"


class Song:
    def __init__(self, key: str, title: str, bpm: float, loop_bars: tuple[int, int],
                 total_bars: int, tail: float = 4.0):
        self.key = key
        self.title = title
        self.bpm = float(bpm)
        self.beat = 60.0 / self.bpm
        self.bar = 4.0 * self.beat
        self.loop_start_bar, self.loop_end_bar = loop_bars
        self.total_bars = total_bars
        self.tail = tail
        self.tracks = []

    def t(self, bar: float, beat: float = 0.0) -> float:
        return bar * self.bar + beat * self.beat

    def d(self, beats: float) -> float:
        return beats * self.beat

    def track(self, name: str, instrument: str, *, role: str, gain: float,
              pan: float = 0.0, reverb: float = 0.35, drums: bool = False,
              humanize: dict | None = None) -> dict:
        tr = {"name": name, "instrument": instrument, "gainDb": gain,
              "pan": pan, "reverb": reverb, "notes": [], "role": role}
        if drums:
            tr["drums"] = True
        if humanize:
            tr["humanize"] = humanize
        self.tracks.append(tr)
        return tr

    def n(self, tr: dict, bar: float, beat: float, dur_beats: float,
          pitch: str | list[str], vel: int = 88) -> None:
        tr["notes"].append([round(self.t(bar, beat), 4),
                            round(self.d(dur_beats), 4), pitch, int(vel)])

    def chord(self, tr: dict, bar: float, beat: float, dur_beats: float,
              pitches: list[str], vel: int = 88) -> None:
        self.n(tr, bar, beat, dur_beats, pitches, vel)

    def score(self) -> dict:
        return {"title": f"FZ {self.key} {self.title}", "tracks": self.tracks,
                "automation": []}

    def meta(self) -> dict:
        return {
            "key": self.key, "title": self.title, "bpm": self.bpm,
            "loopStartBar": self.loop_start_bar,
            "loopEndBar": self.loop_end_bar,
            "totalBars": self.total_bars,
            "loopStartSec": round(self.t(self.loop_start_bar), 4),
            "loopEndSec": round(self.t(self.loop_end_bar), 4),
            "tailSec": self.tail,
            "tracks": [{"name": t["name"], "instrument": t["instrument"],
                        "notes": len(t["notes"])} for t in self.tracks],
            "gains": {t["name"]: t["gainDb"] for t in self.tracks},
        }


# Chord spelling for the D-minor family used by the theme.
CHORD = {
    "Dm": {"bass": ["D2", "F2", "A2"],
           "strings": ["A3", "D4", "F4"], "choir": ["D3", "A3", "D4"],
           "pad": ["D3", "F3", "A3"]},
    "Bb": {"bass": ["Bb1", "D2", "F2"],
           "strings": ["Bb3", "D4", "F4"], "choir": ["Bb2", "F3", "Bb3"],
           "pad": ["Bb2", "D3", "F3"]},
    "F": {"bass": ["F2", "A2", "C3"],
          "strings": ["A3", "C4", "F4"], "choir": ["F3", "C4", "F4"],
          "pad": ["F3", "A3", "C4"]},
    "C": {"bass": ["C2", "E2", "G2"],
          "strings": ["G3", "C4", "E4"], "choir": ["C3", "G3", "C4"],
          "pad": ["C3", "E3", "G3"]},
    "Gm": {"bass": ["G1", "Bb1", "D2"],
           "strings": ["G3", "Bb3", "D4"], "choir": ["G2", "D3", "G3"],
           "pad": ["G2", "Bb2", "D3"]},
    "A": {"bass": ["A1", "C#2", "E2"],
          "strings": ["A3", "C#4", "E4"], "choir": ["A2", "E3", "A3"],
          "pad": ["A2", "C#3", "E3"]},
}

INTRO = ["Dm", "Dm", "Bb", "A"]
SECTION_A = ["Dm", "Dm", "Bb", "Bb", "F", "C", "Dm", "A"]
SECTION_B = ["Dm", "Dm", "Gm", "Gm", "Bb", "F", "C", "A"]
SECTION_C = ["Dm", "Bb", "F", "C", "Dm", "Bb", "Gm", "A"]
SECTION_D = ["Bb", "Bb", "C", "C", "Dm", "Dm", "A", "A"]
PROG = INTRO + SECTION_A + SECTION_B + SECTION_C + SECTION_D

# Low/high octave ostinato for the picked bass; all eighths except the last
# bar of each section gets a short pickup.
BASS_RIFF = {
    "Dm": ["D2", "D2", "D3", "D2", "F2", "D2", "A2", "D3"],
    "Bb": ["Bb1", "Bb1", "Bb2", "Bb1", "D2", "Bb1", "F2", "Bb2"],
    "F":  ["F2", "F2", "F3", "F2", "A2", "F2", "C3", "F3"],
    "C":  ["C2", "C2", "C3", "C2", "E2", "C2", "G2", "C3"],
    "Gm": ["G1", "G1", "G2", "G1", "Bb1", "G1", "D2", "G2"],
    "A":  ["A1", "A1", "A2", "A1", "C#2", "E2", "A1", "A2"],
}

# Chinese-plucked (pipa) arpeggio cells: a little brighter than the bass.
PIPA = {
    "Dm": ["D4", "F4", "A4", "D5", "A4", "F4", "D5", "A4"],
    "Bb": ["Bb3", "D4", "F4", "Bb4", "F4", "D4", "F4", "D4"],
    "F":  ["C4", "F4", "A4", "C5", "A4", "F4", "A4", "F4"],
    "C":  ["C4", "E4", "G4", "C5", "G4", "E4", "G4", "E4"],
    "Gm": ["G4", "Bb4", "D5", "G5", "D5", "Bb4", "D5", "Bb4"],
    "A":  ["A3", "C#4", "E4", "A4", "E4", "C#4", "E4", "C#4"],
}


def make_title() -> Song:
    s = Song("title", "净网追缉", 104, (4, 36), 36, tail=4.0)

    bass = s.track("追缉低音", "pick-bass", role="bass", gain=4.36,
                   reverb=0.24, humanize={"timingMs": 2, "velocity": 5})
    kit = s.track("追缉鼓组", "drums", role="drums", gain=0.0, reverb=0.28,
                  drums=True, humanize={"timingMs": 2, "velocity": 6})
    strings = s.track("弦乐推进", "tremolo-strings", role="strings", gain=3.75,
                      pan=-0.08, reverb=0.78)
    choir = s.track("人声铺底", "choir", role="choir", gain=-0.43,
                    pan=0.12, reverb=0.94)
    metal = s.track("金属垫", "metal-pad", role="pad", gain=4.8, reverb=0.76)
    brass = s.track("主题铜管", "brass-section", role="brass", gain=1.1,
                    pan=0.08, reverb=0.48)
    pipa = s.track("线索拨弦", "pipa", role="pluck", gain=-4.27,
                   pan=-0.32, reverb=0.46)
    bell = s.track("编钟信标", "bianzhong", role="bell", gain=3.1,
                   pan=0.35, reverb=0.96)
    timp = s.track("定音鼓", "timpani", role="low", gain=-0.11, reverb=0.56)

    # ---- 4-bar intro: pad/choir/pipa/bell, then a timpani lift -----------
    for bar, ch in enumerate(INTRO):
        s.chord(strings, bar, 0, 4, CHORD[ch]["strings"], 43 + bar * 3)
        s.chord(metal, bar, 0, 4, CHORD[ch]["pad"], 48 + bar * 3)
        s.chord(choir, bar, 0, 4, CHORD[ch]["choir"], 42 + bar * 4)
        # only the first half of each arpeggio in the intro: leaves space
        for j in range(0, 8, 2):
            s.n(pipa, bar, j * 0.5, 0.38, PIPA[ch][j], 49 + bar * 3 + (j // 2))
        s.n(bell, bar, 0, 1.8, ["D5", "A4", "F5", "A4"][bar], 60 + bar * 3)
    for at, vel in ((2.0, 62), (2.5, 70), (3.0, 78), (3.5, 86)):
        s.n(timp, 3, at, 0.42, "D2", vel)

    # ---- 32-bar loop: four 8-bar sections, each with its own lift --------
    for bar in range(4, 36):
        ch = PROG[bar]
        chord = CHORD[ch]
        section, pos = divmod(bar - 4, 8)
        energy = (58, 66, 78, 70)[section]      # A light, B fuller, C peak, D broad

        # low picked ostinato, with an octave on every downbeat
        for j, pitch in enumerate(BASS_RIFF[ch]):
            beat = j * 0.5
            vel = (108, 80, 96, 78, 104, 78, 92, 84)[j] + (0, 0, 4, 2)[section]
            s.n(bass, bar, beat, 0.41, pitch, min(113, vel))
            if j == 0:
                s.n(bass, bar, beat, 0.41, pitch.replace("2", "3").replace("1", "2"), 76)

        # harmonic bed: full-bar chords change every bar in the main sections
        s.chord(strings, bar, 0, 4, chord["strings"], energy + 2)
        s.chord(choir, bar, 0, 4, chord["choir"], energy - 3)
        s.chord(metal, bar, 0, 4, chord["pad"], energy - 8)

        # pipa: continuous arpeggio cell; C/D sections add upper-octave echo
        for j, pitch in enumerate(PIPA[ch]):
            beat = j * 0.5
            vel = (82, 68, 77, 68, 84, 68, 76, 72)[j] + (2, 4, 8, 5)[section]
            s.n(pipa, bar, beat, 0.39, pitch, min(106, vel))
            if section >= 2 and j in (0, 3, 6):
                s.n(pipa, bar, beat + 0.25, 0.22, pitch, max(45, vel - 22))

        # drum kit: restrained A, fuller B, driving C, half-time D w/ fills
        if section == 0:
            for at, vel in ((0, 102), (2.5, 90)):
                s.n(kit, bar, at, 0.24, "kick", vel)
            for at, vel in ((1, 86), (3, 90)):
                s.n(kit, bar, at, 0.22, "snare", vel)
            for step in range(0, 16, 2):
                s.n(kit, bar, step * 0.25, 0.10, "hat-closed", 70 if step % 4 else 83)
            s.n(kit, bar, 0, 0.2, "ride", 58)
        elif section == 1:
            for at, vel in ((0, 108), (1.5, 88), (2.5, 100), (3.25, 82)):
                s.n(kit, bar, at, 0.24, "kick", vel)
            for at, vel in ((1, 98), (3, 104)):
                s.n(kit, bar, at, 0.22, "snare", vel)
            for step in range(0, 16):
                v = 72 if step % 4 == 0 else (59 if step % 2 == 0 else 48)
                s.n(kit, bar, step * 0.25, 0.09, "hat-closed", v)
            s.n(kit, bar, 0, 0.28, "ride", 68)
        elif section == 2:
            for at, vel in ((0, 112), (0.75, 80), (1.5, 96), (2.0, 88), (2.75, 90), (3.5, 82)):
                s.n(kit, bar, at, 0.22, "kick", vel)
            for at, vel in ((1, 104), (3, 108)):
                s.n(kit, bar, at, 0.22, "snare", vel)
            s.n(kit, bar, 2.75, 0.12, "snare", 56)   # ghost note before backbeat
            for step in range(0, 16):
                v = 78 if step % 4 == 0 else (63 if step % 2 == 0 else 50)
                s.n(kit, bar, step * 0.25, 0.085, "hat-closed", v)
            s.n(kit, bar, 0, 0.28, "ride", 76)
            s.n(kit, bar, 2.0, 0.28, "ride", 58)
        else:
            for at, vel in ((0, 112), (1.5, 92), (2.0, 102)):
                s.n(kit, bar, at, 0.26, "kick", vel)
            for at, vel in ((2.0, 110),):
                s.n(kit, bar, at, 0.24, "snare", vel)
            s.n(kit, bar, 0, 0.44, "taiko", 92)
            s.n(kit, bar, 2.5, 0.36, "taiko", 78)
            for step in range(0, 16, 2):
                s.n(kit, bar, step * 0.25, 0.10, "hat-closed", 72 if step % 4 else 85)
        if bar in (4, 12, 20, 28):
            s.n(kit, bar, 0, 0.42, "crash", 86 if bar != 20 else 96)
        if bar in (11, 19, 27, 35):
            for k, at in enumerate((3.0, 3.25, 3.5, 3.75)):
                s.n(kit, bar, at, 0.13, "snare" if k < 2 else "tom-low", 78 + k * 8)

        # sparse bell signals: a two-note beacon over each section
        if bar in (4, 12, 20, 28):
            s.n(bell, bar, 0, 1.8, "D5", 76)
            s.n(bell, bar, 2, 1.2, "A4", 58)
        elif bar in (8, 16, 24, 32):
            s.n(bell, bar, 0, 1.5, "F5", 68)
            s.n(bell, bar, 2.5, 1.0, "C5", 54)

    # ---- brass theme: 8-bar "pursuit" phrases, then a heroic reprise -----
    # (bar offset 0 here is physically bar 4 in the song)
    melody_a = [
        (0, [(0, 1.5, "A4"), (1.5, 0.5, "D5"), (2, 1.5, "F5"), (3.5, 0.5, "E5")]),
        (1, [(0, 2, "D5"), (2, 1, "A4"), (3, 1, "C5")]),
        (2, [(0, 1.5, "Bb4"), (1.5, 0.5, "D5"), (2, 1.5, "F5"), (3.5, 0.5, "E5")]),
        (3, [(0, 2, "D5"), (2, 1, "F5"), (3, 1, "G5")]),
        (4, [(0, 1.5, "A5"), (1.5, 0.5, "G5"), (2, 1.5, "F5"), (3.5, 0.5, "C5")]),
        (5, [(0, 2, "E5"), (2, 1, "G5"), (3, 1, "E5")]),
        (6, [(0, 1.5, "D5"), (1.5, 0.5, "F5"), (2, 1, "A5"), (3, 0.5, "G5"), (3.5, 0.5, "F5")]),
        (7, [(0, 2, "E5"), (2, 1, "C#5"), (3, 0.5, "D5"), (3.5, 0.5, "E5")]),
    ]
    melody_b = [
        (0, [(0, 1, "A4"), (1, 1, "D5"), (2, 1.5, "F5"), (3.5, 0.5, "E5")]),
        (1, [(0, 1.5, "D5"), (1.5, 0.5, "C5"), (2, 1, "A4"), (3, 1, "D5")]),
        (2, [(0, 1.5, "G4"), (1.5, 0.5, "Bb4"), (2, 1.5, "D5"), (3.5, 0.5, "C5")]),
        (3, [(0, 1, "Bb4"), (1, 1, "G4"), (2, 1.5, "Bb4"), (3.5, 0.5, "D5")]),
        (4, [(0, 1.5, "F4"), (1.5, 0.5, "Bb4"), (2, 1.5, "D5"), (3.5, 0.5, "F5")]),
        (5, [(0, 2, "C5"), (2, 1, "A4"), (3, 1, "C5")]),
        (6, [(0, 1.5, "E5"), (1.5, 0.5, "D5"), (2, 1, "C5"), (3, 1, "G4")]),
        (7, [(0, 2, "A4"), (2, 1, "C#5"), (3, 0.5, "E5"), (3.5, 0.5, "G5")]),
    ]
    melody_c = [
        (0, [(0, 1, "D5"), (1, 0.5, "F5"), (1.5, 1.5, "A5"), (3, 0.5, "G5"), (3.5, 0.5, "F5")]),
        (1, [(0, 1.5, "D5"), (1.5, 0.5, "F5"), (2, 1.5, "Bb5"), (3.5, 0.5, "A5")]),
        (2, [(0, 1, "A5"), (1, 0.5, "G5"), (1.5, 1.5, "F5"), (3, 0.5, "C5"), (3.5, 0.5, "E5")]),
        (3, [(0, 2, "G5"), (2, 1, "E5"), (3, 0.5, "G5"), (3.5, 0.5, "C6")]),
        (4, [(0, 1.5, "A5"), (1.5, 0.5, "G5"), (2, 1, "F5"), (3, 1, "D5")]),
        (5, [(0, 1.5, "F5"), (1.5, 0.5, "D5"), (2, 1, "Bb4"), (3, 0.5, "D5"), (3.5, 0.5, "F5")]),
        (6, [(0, 1.5, "G4"), (1.5, 0.5, "Bb4"), (2, 1, "D5"), (3, 0.5, "G5"), (3.5, 0.5, "Bb5")]),
        (7, [(0, 2, "A5"), (2, 1, "G5"), (3, 0.5, "E5"), (3.5, 0.5, "C#5")]),
    ]
    melody_d = [
        (0, [(0, 1.5, "F5"), (1.5, 0.5, "D5"), (2, 2, "Bb4")]),
        (1, [(0, 1, "D5"), (1, 1, "F5"), (2, 2, "Bb5")]),
        (2, [(0, 1.5, "G5"), (1.5, 0.5, "E5"), (2, 2, "C5")]),
        (3, [(0, 1, "E5"), (1, 1, "G5"), (2, 2, "C6")]),
        (4, [(0, 2, "A5"), (2, 1, "F5"), (3, 1, "D5")]),
        (5, [(0, 1.5, "D5"), (1.5, 0.5, "E5"), (2, 2, "F5")]),
        (6, [(0, 1.5, "E5"), (1.5, 0.5, "C#5"), (2, 1.5, "A4"), (3.5, 0.5, "E5")]),
        (7, [(0, 1, "A4"), (1, 1, "C#5"), (2, 1, "E5"), (3, 1, "G5")]),
    ]
    for section, phrase in enumerate((melody_a, melody_b, melody_c, melody_d)):
        base = 4 + section * 8
        for rel_bar, notes in phrase:
            for beat, dur, pitch in notes:
                vel = 88 + (4, 6, 10, 9)[section] + (4 if beat == 0 else 0)
                s.n(brass, base + rel_bar, beat, dur * 0.96, pitch, min(111, vel))
    # timpani: roots on section starts, soft pickups into the next phrase
    for bar, pitch, vel in ((4, "D2", 94), (8, "F2", 88), (12, "D2", 94),
                            (16, "F2", 90), (20, "D2", 100), (24, "F2", 92),
                            (28, "Bb2", 96), (32, "D2", 98)):
        s.n(timp, bar, 0, 1.6, pitch, vel)
    for bar, pitch in ((11, "A2"), (19, "A2"), (27, "A2"), (35, "A2")):
        for at, vel in ((3.0, 66), (3.25, 74), (3.5, 82), (3.75, 90)):
            s.n(timp, bar, at, 0.42, pitch, vel)
    return s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--meta", default="")
    args = ap.parse_args()
    song = make_title()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(song.score(), ensure_ascii=False, indent=1), encoding="utf-8")
    meta = song.meta()
    if args.meta:
        Path(args.meta).write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", out)
    print("meta", json.dumps({k: meta[k] for k in
                              ("title", "bpm", "loopStartSec", "loopEndSec", "totalBars", "tailSec")},
                             ensure_ascii=False))
    print("notes", sum(len(t["notes"]) for t in song.tracks),
          "tracks", [(t["name"], t["instrument"], len(t["notes"])) for t in song.tracks])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

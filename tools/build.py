#!/usr/bin/env python3
"""Pack the playable game data into build/fanzha-demo.pk3.

Contents:
    MAPINFO
    zscript.txt
    zscript/*.zs
    fonts/fzfont*/...
    graphics/*.png        (HUD panel + Chinese main-menu patches)
    sprites/*.png         (sprite lumps, e.g. FZTRA0.png for "FZTR A")
    sounds/*              (sound lumps)

`game/menudef/menudef.txt` is packed as MENUDEF: it keeps the stock main menu
but sends "New Game" to our own skill list (the only way to get Chinese
difficulty names past Freedoom's DEHACKED — see docs/开发日志-2026-11-23.md §8.7).
"""

from __future__ import annotations

import os
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "game"
OUT = ROOT / "build" / "fanzha-demo.pk3"


def ensure_sprite_anchors() -> None:
    """Re-attach the PNG `grAb` anchor on every scene sprite before packing.

    PIL drops unknown PNG chunks, so every re-exported art batch arrives
    without `grAb`. Without it the engine anchors the sprite at (0,0) and
    draws the whole image *below the actor's feet* - a monster that shoots,
    keeps a health bar and cannot be seen. Rules: tools/fix_offsets.py.
    Repaired here (not just checked) so a build can never ship invisible
    enemies; `tools/test_game_logic.py` fails the static gate if it regresses.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import fix_offsets

    fixed = 0
    for p in sorted(fix_offsets.SPR.rglob("*.png")):
        name = fix_offsets.parse_name(p.stem)
        if name is None or name in fix_offsets.CAST_CARDS:
            continue
        with fix_offsets.Image.open(p) as im:
            w, h = im.size
        want = fix_offsets.desired_offset(name, w, h)
        if fix_offsets.read_grab(p.read_bytes()) != want:
            fix_offsets.rewrite(p, want[0], want[1], backup=False)
            fixed += 1
    if fixed:
        print("sprites: repaired %d missing/misplaced grAb anchor(s)" % fixed)


def ensure_fonts() -> None:
    """Top up the glyph atlas for every character that can reach the screen.

    This runs on *every* build, not just on a fresh clone. It used to bail out
    as soon as `fzfont/font.inf` existed, so any string added after the last
    manual font run drew holes - "一句话里好几个字空着" - and nobody could tell
    it apart from a font bug. `gen_font.py` is incremental: it only renders
    the missing code points, so a no-op build costs a few hundred ms.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gen_font

    if not gen_font.DEFAULT_TTF.exists():
        # CI has the IWAD (BSD, downloadable) but not the font ttf, so it packs
        # without atlases to still exercise map generation + packing. The HUD
        # will print nothing in that state - hence the loud warning and the
        # explicit opt-in. Never set this for a release build.
        if os.environ.get("FZ_ALLOW_NO_FONTS") == "1":
            print("WARN font ttf missing -> packing WITHOUT regenerating glyphs "
                  "(CI smoke build only; new text will not render). "
                  "Import it with: python tools/fetch_vendor.py import --font <ttf>")
            return
        raise SystemExit("font ttf missing; import vendor files first: "
                         "python tools/fetch_vendor.py import --font <ttf>")

    print("fonts: syncing glyph atlas via tools/gen_font.py")
    r = subprocess.run([sys.executable, "-I", str(ROOT / "tools/gen_font.py")],
                       cwd=str(ROOT))
    if r.returncode != 0:
        raise SystemExit("font generation failed")


def ensure_maps() -> None:
    """Maps are generated from tools/gen_maps.py (the source of truth);
    regenerate them when a fresh clone has none."""
    mapdir = GAME / "maps"
    if mapdir.exists() and any(mapdir.glob("*.wad")):
        return
    print("maps missing -> generating via tools/gen_maps.py")
    r = subprocess.run([sys.executable, "-I", str(ROOT / "tools/gen_maps.py")],
                       cwd=str(ROOT))
    if r.returncode != 0:
        raise SystemExit("map generation failed; import vendor files first: "
                         "python tools/fetch_vendor.py import ...")


def ensure_radio_durations() -> None:
    """Bake the radio WAV durations into ZScript before packing.

    The subtitle timer must outlive the audio, otherwise the next line starts and
    CHAN_VOICE cuts the previous one mid-sentence ("话说一半断了"). The table is
    derived from game/sounds/radio, so it has to be refreshed on every build.
    """
    print("radio: refreshing duration table via tools/gen_radio_dur.py")
    r = subprocess.run([sys.executable, "-I", str(ROOT / "tools/gen_radio_dur.py")],
                       cwd=str(ROOT))
    if r.returncode != 0:
        raise SystemExit("radio duration table failed")


def main() -> None:
    ensure_fonts()
    ensure_maps()
    ensure_sprite_anchors()
    ensure_radio_durations()
    required = [
        GAME / "mapinfo" / "MAPINFO",
        GAME / "zscript.txt",
        GAME / "zscript" / "fz_hud.zs",
        GAME / "graphics" / "FZPANEL.png",
        GAME / "graphics" / "M_DOOM.png",
    ]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        raise SystemExit("missing required files:\n" + "\n".join(missing))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(GAME / "mapinfo" / "MAPINFO", "MAPINFO")
        z.write(GAME / "zscript.txt", "zscript.txt")
        if (GAME / "sndinfo" / "SNDINFO").exists():
            z.write(GAME / "sndinfo" / "SNDINFO", "SNDINFO")
        if (GAME / "menudef" / "menudef.txt").exists():
            z.write(GAME / "menudef" / "menudef.txt", "MENUDEF")
        if (GAME / "language" / "language.txt").exists():
            z.write(GAME / "language" / "language.txt", "LANGUAGE")

        # GAMEINFO sets the window title and startup screen type; must sit at the
        # pk3 root and is the *last* GAMEINFO the engine sees (d_main:CheckGameInfo).
        if (GAME / "gameinfo" / "GAMEINFO").exists():
            z.write(GAME / "gameinfo" / "GAMEINFO", "GAMEINFO")
        # CVARINFO declares the archived server CVars used for achievements
        # and gallery unlocks (bitmasks, saved in fz-settings.cfg).
        if (GAME / "cvarinfo" / "CVARINFO").exists():
            z.write(GAME / "cvarinfo" / "CVARINFO", "CVARINFO")
        # textures/flats/patches are read by the engine as image namespaces,
        # music by MAPINFO's Music field. All four are optional: a checkout
        # with no custom art still builds.
        for sub in ("zscript", "fonts", "graphics", "sprites", "sounds",
                    "textures", "flats", "patches", "music"):
            d = GAME / sub
            if not d.is_dir():
                continue
            for p in sorted(d.rglob("*")):
                if p.is_file():
                    z.write(p, str(p.relative_to(GAME)).replace("\\", "/"))

    # Map WADs are shipped as loose files next to the pk3: the engine's
    # full-name lookup inside pk3 archives proved unreliable in 5.0.3.
    mapdir = GAME / "maps"
    if mapdir.exists():
        out_maps = ROOT / "build" / "maps"
        out_maps.mkdir(parents=True, exist_ok=True)
        for p in sorted(mapdir.glob("*.wad")):
            (out_maps / p.name).write_bytes(p.read_bytes())
            print("map file:", p.name)

    with zipfile.ZipFile(OUT) as z:
        entries = z.namelist()
    print(f"built {OUT} ({OUT.stat().st_size:,} bytes, {len(entries):,} entries)")
    print("root:", [n for n in entries if "/" not in n])


if __name__ == "__main__":
    main()


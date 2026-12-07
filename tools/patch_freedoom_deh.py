#!/usr/bin/env python3
"""Append the project's DEHACKED strings to Freedoom and update the WAD directory.

The external -deh path is unreliable in this build; replacing the IWAD's own
DEHACKED lump is what actually reaches the engine after LANGUAGE/DEH ordering.
"""
import struct
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "vendor/freedoom-0.13.0/freedoom1.wad"
DEH = ROOT / "game/dehacked/fanzha.deh"
OUT = ROOT / "build/freedoom1.wad"

def main() -> int:
    src = bytearray(SRC.read_bytes())
    sig, n, off = struct.unpack("<4sii", src[:12])
    target = None
    for i in range(n):
        pos, size, name = struct.unpack("<ii8s", src[off+i*16:off+(i+1)*16])
        if name.rstrip(b"\0").upper() == b"DEHACKED":
            target = i
            break
    if target is None:
        raise SystemExit("Freedoom has no DEHACKED lump")
    deh = DEH.read_bytes()
    newpos = len(src)
    src += deh
    struct.pack_into("<ii8s", src, off + target*16, newpos, len(deh), b"DEHACKED\0")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(src)
    print(f"patched freedoom: {len(deh)} bytes DEHACKED")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

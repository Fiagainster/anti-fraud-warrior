#!/usr/bin/env python3
r"""Build the small Windows launcher (dist\...\反诈战士启动器.exe).

Requires PyInstaller. The icon is generated from game/graphics/TITLEPIC.png.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "launcher"
ICON = OUT / "fz.ico"
NAME = "反诈战士启动器"


def make_icon() -> None:
    src = ROOT / "game" / "graphics" / "TITLEPIC.png"
    if not src.is_file():
        return
    OUT.mkdir(parents=True, exist_ok=True)
    img = Image.open(src).convert("RGBA")
    img.thumbnail((256, 256), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (256, 256), (16, 24, 32, 255))
    canvas.alpha_composite(img, ((256 - img.width) // 2, (256 - img.height) // 2))
    canvas.save(ICON, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])


def main() -> int:
    make_icon()
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onefile", "--windowed",
        "--name", NAME,
        "--distpath", str(OUT / "dist"),
        "--workpath", str(OUT / "work"),
        "--specpath", str(OUT),
        "--paths", str(ROOT / "tools"),
    ]
    if ICON.is_file():
        cmd += ["--icon", str(ICON)]
    cmd.append(str(ROOT / "tools" / "launcher.py"))
    subprocess.run(cmd, cwd=str(ROOT), check=True)
    built = OUT / "dist" / f"{NAME}.exe"
    if not built.is_file():
        raise SystemExit(f"launcher not produced: {built}")
    target = OUT / f"{NAME}.exe"
    shutil.copy2(built, target)
    print(f"launcher ready: {target} ({target.stat().st_size/1024/1024:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""反诈战士 Windows 直启器。

双击后直接启动 uzdoom.exe，不弹自己的窗口；右键这个 exe →「发送到桌面快捷方式」
就能得到桌面图标。文件缺失或引擎打不开时才弹一个系统错误框。
"""
from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) \
    else Path(__file__).resolve().parents[1]
EXE_NAME = "uzdoom.exe"
TITLE = "反诈战士"


def fail(message: str) -> None:
    if sys.platform.startswith("win"):
        ctypes.windll.user32.MessageBoxW(0, message, TITLE, 0x10)
    else:
        print(message, file=sys.stderr)


def required_files() -> list[str]:
    return [
        EXE_NAME,
        "freedoom1.wad",
        "fanzha-demo.pk3",
        "uzdoom.cfg",
        "maps/FZ01.wad",
        "maps/FZ02.wad",
        "maps/FZ03.wad",
        "maps/FZ04.wad",
    ]


def game_args() -> list[str]:
    return [
        str(BASE / EXE_NAME),
        "-config", str(BASE / "fz-settings.cfg"),
        "-logfile", str(BASE / "fz-play.log"),
        "-iwad", str(BASE / "freedoom1.wad"),
        "-file", str(BASE / "maps/FZ01.wad"),
        "-file", str(BASE / "maps/FZ02.wad"),
        "-file", str(BASE / "maps/FZ03.wad"),
        "-file", str(BASE / "maps/FZ04.wad"),
        "-file", str(BASE / "fanzha-demo.pk3"),
        "+set", "vid_fullscreen", "0",
        "+set", "vid_defwidth", "1280",
        "+set", "vid_defheight", "720",
        "+set", "language", "zh-Hans",
        "+set", "gl_texture_filter", "0",
        "+bind", "MWheelUp", "weapprev",
        "+bind", "MWheelDown", "weapnext",
        "+bind", "Q", "weapprev",
        "+bind", "Z", "weapnext",
        "+bind", "F1", "openmenu FZHelpMenu",
        "+bind", "H", "openmenu FZHelpMenu",
        "+bind", "F10", "menu_main",
        "+bind", "K", "openmenu FZQuitMenu",
    ]


def main() -> int:
    if "AppData\\Local\\Temp" in str(BASE):
        fail("你是在压缩包预览窗口里直接双击的。\n\n"
             "请先把整个 zip 解压到普通文件夹，再双击 反诈战士启动器.exe。")
        return 1

    missing = [f for f in required_files() if not (BASE / f).is_file()]
    if missing:
        fail("游戏文件不完整，请重新解压整个压缩包。\n\n缺少：\n" + "\n".join(missing))
        return 1

    settings = BASE / "fz-settings.cfg"
    try:
        if not settings.exists():
            shutil.copy2(BASE / "uzdoom.cfg", settings)
        subprocess.Popen(game_args(), cwd=str(BASE))
    except Exception as exc:  # noqa: BLE001
        fail(f"游戏启动失败：\n{exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

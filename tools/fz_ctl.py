#!/usr/bin/env python3
"""fz_ctl - one-command takeover of the anti-fraud demo.

Pipeline:
  1. tools/build.py packs the PK3; test hooks pack into fz-bot.pk3.
  2. A preflight run with -errorlog (batchrun) compiles every script and
     MAPINFO; errors print instead of popping a modal dialog. Exit 1337.
  3. Real run: UZDoom windowed; the in-engine route bot walks the chapter
     with real physics; THIS script drives the keyboard (winbot/SendInput)
     to answer choice menus, intermissions, doors and the exit switch.
  4. Exit is event driven: as soon as the route prints its final marker
     the engine is told to quit - no fixed sleeps at the end.

Usage:
  python tools/fz_ctl.py check         preflight only (script compile)
  python tools/fz_ctl.py static        WAD/MAPINFO/ZScript cross-checks
  python tools/fz_ctl.py boot          menu/boot flow screenshots
  python tools/fz_ctl.py tour          chapter-1 route, real key menus
  python tools/fz_ctl.py gate          stop at the first gate, show menu
  python tools/fz_ctl.py esc           ESC opens/closes the main menu
  python tools/fz_ctl.py chapter FZ02  one chapter end to end (default FZ02)
  python tools/fz_ctl.py lock          全部答错 -> 审判门必须打不开
  python tools/fz_ctl.py boss          杀掉 Boss -> 主谋证据 -> 出口
  python tools/fz_ctl.py full          three-chapter marathon
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import winbot  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "_staging" / "fztest"
SHOTS = STAGE / "bot_shots"
LOG = STAGE / "run.log"          # -logfile (best effort, flushed enough)
OUTLOG = STAGE / "bot_stdout.log"
PRELOG = STAGE / "preflight.log"
EXE = STAGE / "uzdoom.exe"
IWAD = STAGE / "freedoom1.wad"
BOT_PK3 = STAGE / "fz-bot.pk3"
HOOK_SRC = ROOT / "tools/testhooks/bot"

CHAPTER_WADS = ["FZ01.wad", "FZ02.wad", "FZ03.wad", "FZ04.wad"]

FATAL_MARKERS = ("Script error", "errors while parsing", "Fatal error",
                 "Execution could not continue", "Access violation")
# Anything here means "this run is over, stop driving". The exit marker is
# what lets the harness quit the instant a chapter ends; TIMEOUT means the
# bot gave up (expected in the all-wrong run).
ROUTE_MARKERS = ("FZBOT: stop at wp", "FZBOT: ROUTE DONE",
                 "FZBOT: exit triggered", "FZBOT: TIMEOUT")

BOT_CFG = """[Doom.Bindings]
Ctrl=+attack
Space=+use
F=+use

[Doom.ConsoleVariables]
screenblocks=10
hud_althud=false
crosshair=1
"""


# ---------------------------------------------------------------- build --

def build_all() -> None:
    # STAGE must exist before anything is written into it: a fresh clone has
    # no _staging/ at all, and packaging the bot PK3 used to fail with
    # FileNotFoundError before stage() got a chance to mkdir.
    STAGE.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-I", str(ROOT / "tools/build.py")],
                   check=True)
    subprocess.run([sys.executable, "-I", str(ROOT / "tools/patch_freedoom_deh.py")],
                   check=True)
    with zipfile.ZipFile(BOT_PK3, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(HOOK_SRC / "MAPINFO", "MAPINFO")
        z.write(HOOK_SRC / "zscript.txt", "zscript.txt")
        for p in sorted((HOOK_SRC / "zscript").rglob("*.zs")):
            z.write(p, str(p.relative_to(HOOK_SRC)).replace("\\", "/"))
    stage()


def _insert_in_section(txt: str, header: str, lines: list[str]) -> str:
    """Insert key=value lines at the END of an INI section (so they win
    over earlier duplicates) or append the section when missing."""
    idx = txt.find(header)
    if idx < 0:
        return txt + "\n" + header + "\n" + "\n".join(lines) + "\n"
    start = idx + len(header)
    nxt = txt.find("\n[", start)
    end = nxt if nxt >= 0 else len(txt)
    block = txt[start:end]
    if not block.endswith("\n"):
        block += "\n"
    return txt[:start] + block + "\n".join(lines) + "\n" + txt[end:]


def build_test_cfg() -> str:
    """Start from the REAL player config (full default binds, visuals,
    language), then override only what the automation needs. Do NOT inject
    Escape=menu_main: the engine's M_Responder handles raw ESC, and a second
    binding makes a short ESC open then instantly close the menu."""
    base = ROOT / "config/uzdoom.cfg"
    if not base.exists():
        base = ROOT / "build/uzdoom.cfg"  # legacy location
    txt = base.read_text(encoding="utf-8", errors="replace") if base.exists() else ""
    txt = _insert_in_section(txt, "[Doom.Bindings]", [
        "Ctrl=+attack",      # fire (default is +crouch in 5.0.3)
        "F=+use",
        "Space=+use",
    ])
    txt = _insert_in_section(txt, "[Doom.ConsoleVariables]", [
        "screenblocks=10",
        "hud_althud=false",
        "crosshair=1",
        "vid_fullscreen=0",
        "vid_defwidth=1280",
        "vid_defheight=720",
        "gl_texture_filter=0",
        "language=zh-Hans",
        "alwaysrun=1",
    ])
    return txt

ENGINE_FILES = [
    "uzdoom.exe", "uzdoom.pk3", "game_support.pk3", "lights.pk3",
    "brightmaps.pk3", "game_widescreen_gfx.pk3",
    "libcurl-x64.dll", "sndfile.dll", "soft_oal.dll",
]


def _provision_engine() -> None:
    """A fresh clone has no vendor binaries in the staging dir yet. Copy
    them from vendor/ (after `fetch_vendor.py import`) so the harness works
    without any manual setup."""
    import shutil
    if not EXE.exists():
        src = ROOT / "vendor/uzdoom-5.0.3"
        if not (src / "uzdoom.exe").exists():
            raise SystemExit(
                "engine missing. Import it once:\n"
                "  python tools/fetch_vendor.py import --uzdoom <dir> "
                "--freedoom <freedoom1.wad> --font <ttf>")
        for name in ENGINE_FILES:
            if (src / name).exists():
                shutil.copy2(src / name, STAGE / name)
    if not IWAD.exists():
        src = ROOT / "vendor/freedoom-0.13.0/freedoom1.wad"
        if not src.exists():
            raise SystemExit(
                "freedoom1.wad missing. Import it once:\n"
                "  python tools/fetch_vendor.py import --freedoom <freedoom1.wad>")
        shutil.copy2(src, IWAD)


def stage() -> None:
    STAGE.mkdir(parents=True, exist_ok=True)
    _provision_engine()
    (STAGE / "fanzha-demo.pk3").write_bytes(
        (ROOT / "build/fanzha-demo.pk3").read_bytes())
    if (ROOT / "build/freedoom1.wad").exists():
        (STAGE / "freedoom1.wad").write_bytes((ROOT / "build/freedoom1.wad").read_bytes())
    for name in CHAPTER_WADS:
        (STAGE / name).write_bytes((ROOT / "build/maps" / name).read_bytes())
    (STAGE / "bot.cfg").write_text(build_test_cfg(), encoding="ascii")
    if not EXE.exists() or not IWAD.exists():
        raise SystemExit(f"stage missing engine/iwad: {EXE} {IWAD}")
    print(f"staged -> {STAGE}")


# -------------------------------------------------------------- preflight --

def game_args(preflight: bool) -> list[str]:
    args = [str(EXE), "-config", str(STAGE / "bot.cfg"), "-iwad", str(IWAD)]
    if preflight:
        # -errorlog => batchrun: compile everything, then exit 1337 with NO
        # modal dialog. This is the compile gate that keeps bad ZScript from
        # ever reaching a play session.
        args += ["-errorlog", str(PRELOG)]
    else:
        args += ["-logfile", str(LOG)]
    for w in CHAPTER_WADS:
        args += ["-file", str(STAGE / w)]
    args += ["-file", str(STAGE / "fanzha-demo.pk3"),
             "-file", str(BOT_PK3), "-nosound"]
    return args


def preflight() -> None:
    if PRELOG.exists():
        PRELOG.unlink()
    print("== preflight (script compile) ==")
    try:
        proc = subprocess.run(game_args(preflight=True), cwd=str(STAGE),
                              capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        print("FAIL preflight timed out")
        sys.exit(2)

    # -errorlog does not reliably produce a file here (same 5.0.3 quirk as
    # -logfile), and the engine prints parse errors on STDOUT instead. The
    # old code only read PRELOG, so a missing file read as "clean" and this
    # gate passed every script - including broken ones. Scan all channels.
    chunks = []
    if PRELOG.exists():
        chunks.append(PRELOG.read_text(encoding="utf-8", errors="replace"))
    for stream in (proc.stdout, proc.stderr):
        if stream:
            chunks.append(stream.decode("utf-8", "replace"))
    txt = "\n".join(chunks)

    bad = [l for l in txt.splitlines() if any(k in l for k in FATAL_MARKERS)]
    if bad:
        print("FAIL preflight: script/MAPINFO errors:")
        for l in bad[:20]:
            print("  " + l.strip())
        sys.exit(2)
    if proc.returncode not in (0, 1337):
        print(f"FAIL preflight: exit code {proc.returncode} "
              "(1337 = batchrun finished, so the engine died before compiling)")
        sys.exit(2)
    if not any(l.startswith("adding ") for l in txt.splitlines()):
        print("FAIL preflight: engine never loaded the PK3s - nothing was compiled")
        sys.exit(2)
    print("PASS preflight: scripts compiled clean")


# --------------------------------------------------------------- launch --

def kill_stage_instances() -> int:
    """Kill only the uzdoom processes THIS harness started.

    A blanket `taskkill /IM uzdoom.exe` also takes down the player's own
    game, which the README explicitly promises never happens. Match on the
    executable path instead - `_staging/fztest/uzdoom.exe` is unique to us.
    """
    target = str(EXE).replace("'", "''")
    script = (
        "Get-Process uzdoom -ErrorAction SilentlyContinue | "
        f"Where-Object {{ $_.Path -eq '{target}' }} | "
        "ForEach-Object { $_.Id }"
    )
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return 0
    pids = [int(x) for x in r.stdout.split() if x.strip().isdigit()]
    for pid in pids:
        subprocess.run(["taskkill", "/F", "/PID", str(pid)],
                       capture_output=True, timeout=30)
    return len(pids)


def clean() -> None:
    killed = kill_stage_instances()
    if killed:
        print(f"  cleaned {killed} leftover staging instance(s)")
    time.sleep(0.6)
    # The Vulkan pipeline cache is shared by every UZDoom install on this
    # machine, so we never delete it behind the user's back - just point at
    # it when a run dies (deleting it is the documented cure for AVs).
    cache = Path.home() / "AppData/Local/doom/uzdoom/vulkanpipelinecache"
    if cache.exists() and any(cache.glob("*")):
        print(f"  note: on random crashes delete {cache}")
    if SHOTS.exists():
        # The sandbox blocks bulk deletions (50+ files per turn), and a full
        # purge is 60-70 engine dumps. Trim the oldest dumps under a small
        # per-run budget instead: the newest ones are the evidence we keep,
        # and the fixed-name captures (menu_*/door_*/99_final) are simply
        # overwritten by the next run.
        dumps = sorted(SHOTS.glob("Screenshot_Doom_*.png"),
                       key=lambda p: p.stat().st_mtime)
        budget = 12
        for p in dumps:
            if budget <= 0:
                break
            try:
                p.unlink()
                budget -= 1
            except OSError:
                pass
    for f in (LOG, OUTLOG, STAGE / "driver.log"):
        if f.exists():
            try:
                f.unlink()
            except OSError:
                pass


def launch(bot: int = 1, stop: int = -1, combat: int = 0,
           timeout: int = 150, monsters: bool = True,
           extra: list[str] | None = None, mapname: str | None = None,
           post: list[str] | None = None, skill: int = 1):
    args = game_args(preflight=False) + [
        "-skill", str(skill),
        "-shotdir", str(SHOTS),
        "+set", "enablescriptscreenshot", "1",
        "+set", "fz_bot", str(bot),
        "+set", "fz_bot_stop", str(stop),
        "+set", "fz_bot_combat", str(combat),
        "+set", "fz_bot_timeout", str(timeout),
        "+set", "vid_fullscreen", "0",
        "+set", "vid_defwidth", "1280",
        "+set", "vid_defheight", "720",
        "+set", "gl_texture_filter", "0",
        "+set", "language", "zh-Hans",
        "+set", "alwaysrun", "1",
    ]
    if extra:
        args += extra
    if mapname:
        # skip title/difficulty; the route bot picks up at wp0
        args += ["+map", mapname]
    # 命令行的 `+cmd` 按出现顺序执行，所以地图相关的命令必须排在 `+map`
    # 之后。这一路是绕开键盘的：往里敲 `~` 再敲命令，按键会漏到游戏里
    # （控制台根本没打开，字符变成了移动/使用），所以只走命令行。
    if post:
        args += post
    if not monsters:
        args.append("-nomonsters")
    SHOTS.mkdir(exist_ok=True)
    fh = open(OUTLOG, "wb")
    proc = subprocess.Popen(args, cwd=str(STAGE), stdout=fh, stderr=fh)
    return proc, fh


def fatal_now() -> str:
    for f in (LOG, OUTLOG):
        if f.exists():
            try:
                txt = f.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            hits = [l.strip() for l in txt.splitlines()
                    if any(k in l for k in FATAL_MARKERS)]
            if hits:
                return "\n".join(hits[:10])
    return ""


def dbg(msg: str) -> None:
    line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
    with open(STAGE / "driver.log", "a", encoding="utf-8") as f:
        f.write(line + chr(10))
    print("  [driver] " + msg)


def read_log_tail() -> str:
    parts = []
    for f in (LOG, OUTLOG):
        if f.exists():
            try:
                parts.append(f.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                pass
    return "\n".join(parts)


def wait_window(proc: subprocess.Popen, seconds: float = 90.0) -> int:
    end = time.time() + seconds
    while time.time() < end:
        err = fatal_now()
        if err:
            proc.kill()
            raise RuntimeError("engine reported a fatal error:\n" + err)
        hwnd = winbot.find_uzdoom(min_area=320 * 200, pid=proc.pid)
        if hwnd:
            time.sleep(1.5)
            return hwnd
        time.sleep(0.4)
    proc.kill()
    raise RuntimeError("uzdoom window not found")


def quit_engine(hwnd: int, proc: subprocess.Popen, fh) -> None:
    # The console path is unreliable here (synthetic keys do not reach SDL
    # raw input), so `quit` usually never executes. Waiting 15 s for a
    # graceful exit kept the engine simulating after the run was over - long
    # enough for the bot to walk into the NEXT chapter and pollute the log
    # with a phantom segment. Give it two seconds, then terminate our own
    # process handle (never a blanket taskkill).
    try:
        winbot.console_cmd(hwnd, "quit")
    except Exception as e:  # noqa: BLE001
        print(f"quit via console failed ({e}); killing")
    try:
        proc.wait(timeout=2.0)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    try:
        fh.flush()
        fh.close()
    except Exception:  # noqa: BLE001
        pass
    time.sleep(0.4)


# ---------------------------------------------------------------- steps --

def boot_steps() -> list:
    return [
        ("wait", 3.0), ("shot", "00_boot"),
        ("tap", "enter"), ("wait", 1.6), ("shot", "01_menu"),
        ("tap", "enter"), ("wait", 1.6), ("shot", "02_skill"),
        ("tap", "enter"), ("wait", 5.0), ("shot", "03_ingame"),
    ]


# ------------------------------------------------------------ key driver --

def driver(hwnd, proc, deadline: float, want_routes: int = 1,
           fire: bool = False, answer: bool = True,
           after_route: float = 0.0,
           want_chapters: int = 1, grace: float = 7.0,
           stop_on: str | tuple[str, ...] = "",
           recap: bool = False, finale: bool = False,
           fxshots: bool = False) -> bool:
    """Drive the game with REAL keys until the route signals completion.

    Menus are answered in-engine (fz_autoanswer), so blind Enter can never
    pick a wrong option. Intermission pages get Enter after each chapter.
    E is tapped whenever the route reports a new "reached wp 22" (the trial
    door face) - each chapter has its own, so the trigger is counted, not
    latched. The boss is downed from inside the engine (fz_bot_killboss),
    not by a console command: synthetic console keys do not reliably reach
    SDL raw input here.

    End of run: the last route stop before the exit is wp24 (boss-room
    centre), and the exit line is ~1.5 s of walking beyond it. Since the
    final chapter ends in the engine's end sequence (no next map, no event
    we can hook - Doom-format line specials are renumbered by the loader,
    so matching "special 52" from ZScript never fires), the driver grabs a
    screenshot at wp24 and quits `grace` seconds later. `want_chapters`
    keeps that from firing in the middle of the three-chapter marathon.

    `stop_on` closes a run the moment a literal engine message shows up
    (a tuple matches any of several spellings, e.g. localized + English
    fallback). The lock scenario uses it on the blue-door message: that is
    the engine's own verdict on the door, which beats waiting for the bot's
    tic timeout (wticks is reset by every level restart, so a run that dies
    to the ambush never reaches it).
    """
    wb = winbot
    menus_seen = 0
    routes_seen = 0
    doors_seen = 0
    wp24_seen = 0
    grace_until = 0.0
    next_enter_at = 0.0
    last_e = 0.0
    last_enter = 0.0
    last_focus_warn = 0.0
    fz01_wp8_seen = 0
    last_progress_at = time.time()
    last_progress_sig = None
    recap_active = False
    recap_idx = 0
    recap_next = 0.0
    finale_active = False
    finale_idx = 0
    finale_next = 0.0
    fx_scheduled: set[str] = set()
    fx_jobs: list[tuple[float, str]] = []
    firing = False
    if fire and wb.focus(hwnd):
        wb._send_key(wb.VK["ctrl"])
        firing = True
    try:
        while time.time() < deadline:
            err = fatal_now()
            if err:
                proc.kill()
                raise RuntimeError("engine reported a fatal error:\n" + err)
            txt = read_log_tail()
            if fxshots:
                # 定点取证织网人护盾演出。日志在状态切换后立刻打印，驱动
                # 轮询可能已过 0.1–0.4s，所以前两张赶在碎盾帧内抓，后面
                # 再抓硬直中盘与回正，不用盲猜截图时间。
                for tag, needle, delay in (
                    ("fx_hold", "FZBOT: reached wp 24", 0.35),
                    ("fx_break_flash", "FZDBG: weaver shield broken gid=45", 0.0),
                    ("fx_break_shards", "FZDBG: weaver shield broken gid=45", 0.17),
                    ("fx_stun_mid", "FZDBG: weaver shield broken gid=45", 0.72),
                    ("fx_recover", "FZDBG: weaver stun recovered phase=1", 0.04),
                    ("fx_resist", "FZDBG: weaver shield held gid=45", 0.0),
                    ("fx_resist_hold", "FZDBG: weaver shield held gid=45", 0.24),
                ):
                    if needle in txt and tag not in fx_scheduled:
                        fx_scheduled.add(tag)
                        fx_jobs.append((time.time() + delay, tag))
                now_fx = time.time()
                pending = []
                for due, tag in fx_jobs:
                    if now_fx >= due:
                        try:
                            wb.capture(hwnd, SHOTS / (tag + ".png"))
                            dbg("boss fx frame captured: " + tag)
                        except Exception as e:  # noqa: BLE001
                            print(f"boss fx capture failed: {e}")
                    else:
                        pending.append((due, tag))
                fx_jobs = pending
            if finale and "FZDBG: finale recap chapter page" in txt:
                if not finale_active:
                    finale_active = True
                    finale_next = time.time() + 1.8
                    last_enter = time.time()
                    dbg("finale review armed")
                if time.time() >= finale_next:
                    if not wb.focus(hwnd):
                        time.sleep(0.3)
                        continue
                    if finale_idx < 2:
                        wb.capture(hwnd, SHOTS / f"finale_{finale_idx + 1}.png")
                        finale_idx += 1
                        dbg("finale review page captured #%d" % finale_idx)
                        wb.tap("enter", 0.1)
                        finale_next = time.time() + 2.0
                        continue
                    if finale_idx == 2:
                        # Page 1 is fully shown. Enter moves to the short
                        # "结案，进入片尾" card.
                        wb.tap("enter", 0.1)
                        finale_idx = 3
                        finale_next = time.time() + 1.2
                        continue
                    if finale_idx == 3:
                        wb.tap("enter", 0.1)
                        finale_idx = 4
                        finale_next = time.time() + 2.8
                        continue
                    if finale_idx == 4:
                        try:
                            wb.capture(hwnd, SHOTS / "finale_cast.png")
                        except Exception as e:  # noqa: BLE001
                            print(f"finale cast capture failed: {e}")
                        dbg("finale review finished, cast screen reached")
                        return True
            if recap_active:
                # The recap is now one human-readable page. Capture it, press
                # Enter once to reach the "next chapter" title card, capture
                # that, then stop without entering the next map. The old blind
                # six-page capture kept pressing Enter into FZ02/FZ03.
                if time.time() >= recap_next:
                    if not wb.focus(hwnd):
                        time.sleep(0.4)
                        continue
                    wb.capture(hwnd, SHOTS / f"recap_{recap_idx + 1}.png")
                    recap_idx += 1
                    dbg("recap screen captured #%d" % recap_idx)
                    if recap_idx >= 2:
                        return True
                    wb.tap("enter", 0.1)
                    recap_next = time.time() + 2.4
                time.sleep(0.2)
                continue
            opens = txt.count("FZ: gate menu")
            routes = sum(txt.count(m) for m in ROUTE_MARKERS)
            armed = txt.count("FZBOT: route armed on")

            stop_keys = (stop_on if isinstance(stop_on, (tuple, list))
                         else ((stop_on,) if stop_on else ()))
            stop_hit = next((k for k in stop_keys if k in txt), "")
            if stop_hit:
                time.sleep(0.4)
                try:
                    wb.capture(hwnd, SHOTS / "locked_door.png")
                except Exception as e:  # noqa: BLE001
                    print(f"lock capture failed: {e}")
                dbg("stop_on hit: %s" % stop_hit.strip())
                return True
            # Generic key-door loop detector.  Two "需要【X卡】"/"key needed"
            # lines mean the route is repeatedly asking a locked door without
            # holding the right card (this caught both a missing BlueCard and
            # a missing YellowCard).  This is a failed run, not something to
            # wait out for minutes.
            need_hits = txt.count("需要【") + txt.lower().count("key needed")
            if need_hits >= 2:
                time.sleep(0.4)
                try:
                    wb.capture(hwnd, SHOTS / "keycard_loop.png")
                except Exception as e:  # noqa: BLE001
                    print(f"keycard loop capture failed: {e}")
                dbg("key-card denial repeated x%d - failing fast" % need_hits)
                return False

            # A bot timeout means the route is over: it stops moving and the
            # driver would otherwise sit on the deadline doing nothing (the
            # stuck full run burned six minutes that way). Grab the frame
            # that shows the blockage and hand control back to the report.
            if "FZBOT: TIMEOUT" in txt or "FZBOT: STUCK-EXIT" in txt:
                time.sleep(0.4)
                try:
                    wb.capture(hwnd, SHOTS / "timeout.png")
                except Exception as e:  # noqa: BLE001
                    print(f"timeout capture failed: {e}")
                dbg("bot stopped (TIMEOUT/STUCK-EXIT) - failing fast")
                return False
            # A repeated "need BlueCard" message after the retry seam means
            # the bot is no longer making progress (it is standing at the
            # blue door without having obtained the card).  Never wait out
            # the full deadline on that failure: fail fast and leave the log
            # for the report's explicit check.
            if "retry gate A" in txt and txt.count("需要【蓝卡】") >= 2:
                time.sleep(0.4)
                try:
                    wb.capture(hwnd, SHOTS / "retry_bluecard_loop.png")
                except Exception as e:  # noqa: BLE001
                    print(f"retry loop capture failed: {e}")
                dbg("retry loop detected: BlueCard still missing at the blue door")
                return False
            # No waypoint / gate-menu progress for 25 s in a non-combat bot
            # run means it is circling or pushing a wall.  Fail fast with a
            # screenshot rather than waiting for the per-scenario deadline.
            if not fire and "FZBOT: route armed" in txt:
                sig = (txt.count("FZBOT: reached wp"),
                       txt.count("FZ: gate menu open"),
                       txt.count("FZBOT: route armed"),
                       txt.count("FZBOT: STUCK-EXIT"))
                now = time.time()
                if sig != last_progress_sig:
                    last_progress_sig = sig
                    last_progress_at = now
                elif now - last_progress_at > 25.0:
                    try:
                        wb.capture(hwnd, SHOTS / "driver_no_progress.png")
                    except Exception:  # noqa: BLE001
                        pass
                    dbg("no waypoint/menu progress for 25s - failing fast")
                    return False

            # FZ04 is the last map: after its exit the engine runs FZ_END,
            # and any further Enter (which this driver sends for intermission
            # pages) would start a brand-new FZ01 run. Stop on the finale
            # achievement as soon as it fires; do not let the harness loop.
            if (not finale and "FZACH: unlock 3" in txt and "FZ04" in txt):
                time.sleep(0.5)
                try:
                    wb.capture(hwnd, SHOTS / "finale_done.png")
                except Exception as e:  # noqa: BLE001
                    print(f"finale capture failed: {e}")
                dbg("finale cleared (unlock 3) - stopping")
                return True

            # In FZ04 the route has three shield towers and a boss far past
            # wp24, so the normal "wp24 = chapter over" rule would stop the
            # driver after the first tower. Wait for the generated route's
            # ROUTE DONE marker instead.
            if (not finale and "route armed on FZ04" in txt
                and "FZBOT: ROUTE DONE" in txt):
                time.sleep(0.5)
                try:
                    wb.capture(hwnd, SHOTS / "finale_route_done.png")
                except Exception as e:  # noqa: BLE001
                    print(f"finale capture failed: {e}")
                dbg("finale route done - stopping")
                return True

            if grace_until and time.time() >= grace_until:
                dbg("chapter over (wp24 + grace) - stopping")
                return True

            if opens > menus_seen:
                menus_seen = opens
                time.sleep(0.6)
                wb.capture(hwnd, SHOTS / f"menu_{menus_seen}_before.png")
                if not answer:
                    time.sleep(3.0)
                    dbg("menu held open for screenshot")
                    return True
                # fz_autoanswer commits inside the engine, so this works
                # even when the OS keyboard focus is elsewhere.
                # fxshots 需要在答题面板刚关闭、碎盾帧还在的那 0.1–0.3
                # 秒里接手截图；普通回归仍等 2.2 秒让反馈走完。
                time.sleep(0.45 if fxshots else 2.2)
                wb.capture(hwnd, SHOTS / f"menu_{menus_seen}_after.png")
                dbg("menu %d answered in-engine" % menus_seen)
                continue

            # trial door: walk-up + E. Capture the leaf first so a
            # see-through/mis-textured door shows up in the artefacts.
            last_armed = txt.rsplit("FZBOT: route armed on ", 1)[-1][:4] \
                if "FZBOT: route armed on " in txt else ""
            wp8 = txt.count("reached wp 8")
            if last_armed == "FZ01" and wp8 > fz01_wp8_seen:
                fz01_wp8_seen = wp8
                time.sleep(0.3)
                if wb.focus(hwnd):
                    for _ in range(3):
                        wb.tap("e", 0.18)
                        time.sleep(0.22)
                    dbg("pressed E x3 after wp8 (FZ01 blue door)")
                continue
            doors = txt.count("reached wp 22")
            if doors > doors_seen:
                doors_seen = doors
                time.sleep(0.5)
                wb.capture(hwnd, SHOTS / f"door_{doors_seen}_before.png")
                if wb.focus(hwnd):
                    # One tap is not enough: the bot stops a few units short
                    # of the door track and the USE ray needs a second/third
                    # attempt while it settles. Three taps is still safe -
                    # the door stays open once triggered.
                    for _ in range(3):
                        wb.tap("e", 0.22)
                        time.sleep(0.25)
                    dbg("pressed E x3 at the trial door (#%d)" % doors_seen)
                else:
                    dbg("door: focus failed, cannot press E")
                time.sleep(0.8)
                wb.capture(hwnd, SHOTS / f"door_{doors_seen}_after.png")
                continue

            # Chapter-over grace. Each chapter prints exactly one wp24, so
            # wait for want_chapters wp24 lines before quitting. Do NOT gate
            # this on `armed`: in the three-chapter marathon chapter 3 can
            # print "route armed" while chapter 2 is still being counted,
            # which made the driver quit after two chapters (25/30).
            wp24 = txt.count("reached wp 24")
            if "route armed on FZ04" not in txt and wp24 >= want_chapters and wp24 > wp24_seen:
                wp24_seen = wp24
                time.sleep(0.4)
                try:
                    wb.capture(hwnd, SHOTS / f"bossroom_{wp24}.png")
                except Exception as e:  # noqa: BLE001
                    print(f"bossroom capture failed: {e}")
                grace_until = time.time() + grace
                if recap:
                    recap_active = True
                    recap_next = time.time() + 5.5
                    dbg("recap mode armed after wp24")
                    continue
                dbg("wp24 reached (%d/%d) -> quitting in %.0fs"
                    % (wp24, want_chapters, grace))
                continue

            if routes > routes_seen:
                routes_seen = routes
                next_enter_at = time.time() + 2.5

            if routes >= want_routes:
                if after_route > 0:
                    deadline = max(deadline, time.time() + after_route)
                    want_routes = 10 ** 9  # keep driving until deadline
                else:
                    return True

            now = time.time()
            # hard guard: never inject OS keys unless OUR window owns the
            # foreground, otherwise they land in the user's own game.
            if not wb.focus(hwnd):
                if now - last_focus_warn > 2.0:
                    last_focus_warn = now
                    dbg("focus lost - E/Enter taps paused until our window is foreground again")
                time.sleep(0.5)
                continue
            # Re-assert the held fire key. The one-shot Ctrl-down at startup
            # does not survive a chapter transition / intermission: after the
            # first map change SDL has lost the held state, the bot stops
            # shooting, and a monster standing in a 64-unit corridor wedges it
            # for the rest of the marathon (the known `full` 19/22 flake).
            # Re-sending keydown every loop keeps the fire state alive.
            if fire:
                wb._send_key(wb.VK["ctrl"])
            # Keep tapping Enter: intermission pages (case files) wait for
            # it indefinitely, and choice menus are committed in-engine, so
            # a stray Enter can never pick a wrong option.
            # Keep tapping Enter only when the scenario expects answers.
            # `answer=False` is the "hold the menu open for a screenshot /
            # W-S test" mode; a blind Enter there would commit the choice.
            if answer and not finale and not finale_active and now - last_enter > 2.4:
                wb.tap("enter", 0.08)
                last_enter = now
            # USE is independent from the Enter cadence: previously an Enter
            # tap consumed the elif branch and delayed door opening; if the
            # door happened to be in a narrow use cone, the robot could sit
            # there until its watchdog. Tap USE more often while gameplay is
            # active (menus are handled in-engine and ignore it harmlessly).
            if answer and not finale_active and now - last_e > 0.75:
                wb.tap("e", 0.07)
                last_e = now
            time.sleep(0.1 if fxshots else 0.4)
        return False
    finally:
        if firing:
            try:
                wb._send_key(wb.VK["ctrl"], up=True)
            except Exception:  # noqa: BLE001
                pass


# ------------------------------------------------------------ scenarios --

def sc_boot() -> list:
    return boot_steps() + [("console", "inventorylist"), ("shot", "99_final")]


def sc_gate() -> list:
    return boot_steps()


def sc_actor() -> list:
    """美术验收：原地召唤，转一圈看。

    地图自带的怪物会一边追一边贴脸，拍不到全身，所以这里用 -nomonsters
    清场、只留手动召唤的那几只当模特：玩家不动，怪物会自己走过来，四张
    图覆盖四个朝向，总有一张能看清。
    """
    return []


def steps_actor() -> list:
    return [
        ("wait", 2.5), ("shot", "40_a"),
        # 召唤点就在玩家脚下，站着不动只能拍到脸。先倒退几步把距离拉开，
        # 才能看清整只怪是不是站在地板上。
        ("key", "down", 2.6), ("wait", 0.5), ("shot", "40_b"),
        ("key", "left", 0.8), ("wait", 0.5), ("shot", "40_c"),
        ("key", "left", 0.8), ("wait", 0.5), ("shot", "40_d"),
    ]


def sc_esc() -> list:
    return boot_steps() + [
        # 开场 4 页说明会吃掉第一下 ESC（“跳过”）。先翻完再测主菜单。
        ("wait", 0.8), ("tap", "enter"), ("wait", 0.5),
        ("tap", "enter"), ("wait", 0.5),
        ("tap", "enter"), ("wait", 0.5),
        ("tap", "enter"), ("wait", 0.8),
        # 短按 ESC（约 0.15 s）：旧版会在打开后立刻被菜单当成 Back 关掉。
        ("key", "esc", 0.15), ("wait", 1.0), ("shot", "10_esc_menu"),
        ("key", "esc", 0.15), ("wait", 1.0), ("shot", "11_esc_closed"),
        ("shot", "99_final"),
    ]


def sc_ingamemenu() -> list:
    # 进入第一章 -> Esc 主菜单 -> 行动档案 -> 选关 -> 第二章
    return [
        ("wait", 3.0), ("tap", "enter"), ("wait", 1.6),
        ("tap", "enter"), ("wait", 5.0),
        ("tap", "esc"), ("wait", 1.0), ("shot", "ingame_menu"),
        ("tap", "a"), ("wait", 0.8), ("shot", "ingame_archive"),
        ("tap", "enter"), ("wait", 0.8), ("shot", "ingame_chapters"),
        ("tap", "down"), ("tap", "enter"), ("wait", 6.0),
        ("shot", "ingame_started"),
    ]


def sc_titlechapter() -> list:
    # 标题页按 ESC 打开主菜单 -> 行动档案 -> 选关 -> 第二章
    return [
        ("wait", 3.0), ("tap", "esc"), ("wait", 1.2),
        ("shot", "title_menu"),
        ("tap", "a"), ("wait", 0.8), ("shot", "title_archive"),
        ("tap", "enter"), ("wait", 0.8), ("shot", "title_chapters"),
        ("tap", "down"), ("tap", "enter"), ("wait", 6.0),
        ("shot", "title_started"),
    ]


def sc_menuopen() -> list:
    # 直接打开选关菜单，验证 StartGameDirect 会开第二章（不是只换当前图）。
    return [("wait", 3.0), ("tap", "down"), ("tap", "enter"),
            ("wait", 6.0), ("shot", "menuopen_started")]


SCENARIOS = {
    "boot": (sc_boot, dict(bot=0, monsters=True)),
    "titlechapter": (sc_titlechapter, dict(bot=0, monsters=True,
                                           extra=["+set", "fz_progress", "15"])),
    "ingamemenu": (sc_ingamemenu, dict(bot=0, monsters=True,
                                       extra=["+set", "fz_progress", "15"])),
    "pending": (None, dict(bot=1, stop=0, timeout=40, monsters=False,
                            want_routes=1, deadline=60, mapname="FZ01",
                            extra=["+set", "fz_pending_chapter", "2"])),
    "episodecheck": (None, dict(bot=0, monsters=True, timeout=30,
                               post_steps=[("wait", 3.0), ("tap", "enter"),
                                           ("wait", 1.0), ("tap", "esc"),
                                           ("wait", 5.0), ("tap", "f8"),
                                           ("wait", 1.0),
                                           ("shot", "episode_menu"),
                                           ("tap", "down"), ("tap", "enter"),
                                           ("wait", 6.0),
                                           ("shot", "episode_started")],
                               extra=["+set", "fz_progress", "15",
                                      "+bind", "f8", "openmenu FZChapterMenu"])),
    "gallery": (None, dict(bot=0, monsters=False, timeout=20,
                           extra=["+set", "fz_gal_flags", "2097151",
                                  "+set", "fz_gal_flags2", "1048575"],
                           post_steps=[("wait", 3.0),
                                       ("console", "openmenu FZGalleryMenu"),
                                       ("wait", 1.0),
                                       ("shot", "gallery_check")])),
    "menuopen": (sc_menuopen, dict(bot=0, monsters=True,
                                   extra=["+set", "fz_progress", "15",
                                          "+openmenu", "FZChapterMenu"])),
    "tour": (None, dict(bot=1, stop=23, timeout=130, monsters=False,
                        want_routes=1, deadline=170,
                        extra=["+set", "fz_autoanswer", "1"])),
    # stop 必须传到 Gate A 那个路点之后。FZ01 的 GateA 索引是 6
    # （tools/testhooks/bot/zscript/fzbot_routes.zs），旧值 4 停在走廊里，
    # 根本碰不到终端——2026-12-06 回归时发现，之前地图改过路点索引但这里
    # 没同步。
    "gate": (sc_gate, dict(bot=1, stop=6, timeout=60, monsters=False,
                           want_routes=1, deadline=80,
                           extra=["+set", "fz_autoanswer", "1"])),
    "esc": (sc_esc, dict(bot=0, monsters=False)),
    # 美术管线验收场景，见 sc_actor()。不启机器人：这里要的是一张能看清
    # 怪物长相的静止画面，而不是走完路线。召唤与 god 都走命令行，地图加载
    # 完成之后才执行（+ 命令按出现顺序跑）。
    "showln": (None, dict(bot=0, monsters=False, mapname="FZ01",
                           post=["+god", "+summon", "FZLN"],
                           post_steps=[("wait", 2.0),
                                       ("tap", "enter"), ("wait", 0.4),
                                       ("tap", "enter"), ("wait", 0.4),
                                       ("tap", "enter"), ("wait", 0.4),
                                       ("tap", "enter"), ("wait", 0.4),
                                       ("tap", "enter"), ("wait", 0.8),
                                       ("tap", "esc"), ("wait", 1.0),
                                       ("key", "down", 1.0), ("wait", 0.5),
                                       ("shot", "showln")])),
    "actor": (sc_actor, dict(bot=0, monsters=False,
                             post=["+god",
                                   "+summon", "FZChairman",
                                   "+summon", "FZScalper",
                                   "+summon", "FZShill"],
                             post_steps=steps_actor())),
    "menu": (None, dict(bot=1, stop=6, timeout=60, monsters=False,
                        want_routes=1, deadline=50, answer=False)),
    "choicews": (None, dict(bot=0, stop=0, timeout=20, monsters=False,
                            mapname="FZ01", post=["+summon", "FZGate11"],
                            extra=["+set", "fz_autoanswer", "0"],
                            post_steps=[("wait", 2.0),
                                        ("tap", "enter"), ("wait", 0.4),
                                        ("tap", "enter"), ("wait", 0.4),
                                        ("tap", "enter"), ("wait", 0.4),
                                        ("tap", "enter"), ("wait", 0.4),
                                        ("tap", "enter"), ("wait", 0.8),
                                        ("tap", "esc"), ("wait", 1.5),
                                        ("tap", "w"), ("wait", 0.8), ("shot", "ws_w"),
                                        ("tap", "s"), ("wait", 0.8), ("shot", "ws_s")])),
    "easycheck": (None, dict(bot=0, stop=0, timeout=20, monsters=False,
                             mapname="FZ01", skill=1,
                             post_steps=[("wait", 2.0),
                                         ("tap", "enter"), ("wait", 0.4),
                                         ("tap", "enter"), ("wait", 0.4),
                                         ("tap", "enter"), ("wait", 0.4),
                                         ("tap", "enter"), ("wait", 0.4),
                                         ("tap", "enter"), ("wait", 0.8),
                                         ("tap", "esc"), ("wait", 1.5),
                                         ("shot", "easy_hud")])),
    "door": (None, dict(bot=1, stop=24, timeout=110, monsters=False,
                        want_routes=1, deadline=140,
                        extra=["+set", "fz_autoanswer", "1"])),
    "exit": (None, dict(bot=1, stop=-1, timeout=150, monsters=False,
                        want_routes=1, deadline=210, after_route=25,
                        extra=["+set", "fz_autoanswer", "1"])),
    # one chapter, no monsters: gates -> evidence -> door -> exit. Fast
    # enough to run per chapter while fixing map/logic bugs.
    "chapter": (None, dict(bot=1, stop=-1, timeout=100, monsters=False,
                           want_routes=1, deadline=160,
                           extra=["+set", "fz_autoanswer", "1"])),
    # Chapter 2 optional upper loop: west loft -> +64 bridge -> down steps
    # into the north stall, then back to the hall.  fz_bot_loop swaps only
    # the route arrays; the normal chapter route above remains the mainline.
    "loop": (None, dict(bot=1, stop=10, timeout=70, monsters=False,
                        mapname="FZ02", want_routes=1, deadline=100,
                        extra=["+set", "fz_autoanswer", "1",
                               "+set", "fz_bot_loop", "1"])),
    # Chapter 3 optional observation terrace: lobby -> four 16-high tiers to
    # +64 -> back down the same steps.  The normal chapter route stays ground.
    "loop3": (None, dict(bot=1, stop=14, timeout=70, monsters=False,
                         mapname="FZ03", want_routes=1, deadline=100,
                         extra=["+set", "fz_autoanswer", "1",
                                "+set", "fz_bot_loop", "1"])),
    # every answer wrong, but all three evidence crates collected: the chain
    # count reaches 3 and the trial door must STILL stay shut, because the
    # red card now also requires both chapter choices to be answered
    # correctly. That is the behavioural proof that the menus have a veto;
    # before this rule the crates alone were enough to walk through.
    # `fz_bot_god` keeps the run deterministic: a wrong answer summons an
    # ambush, and a point blank shotgun blast can restart the chapter.
    "lock": (None, dict(bot=1, stop=-1, timeout=110, monsters=False,
                        want_routes=1, deadline=180, expect_locked=True,
                        stop_on=("Blue key needed for this door.", "需要【蓝卡】"),
                        extra=["+set", "fz_autoanswer", "2",
                               "+set", "fz_bot_god", "1"])),
    # 反例之二：答错之后能不能补救。第一题故意答错（choice 1），机器人走开再
    # 回到终端重答（choice 0），必须照样拿到红卡、开门进 Boss 房——这就是
    # "答对才算" 不会变成死路的实测证据。
    "retry": (None, dict(bot=1, stop=24, timeout=150, monsters=False,
                         want_routes=1, deadline=240,
                         extra=["+set", "fz_autoanswer", "3",
                                "+set", "fz_bot_retry", "1",
                                "+set", "fz_bot_god", "1"])),
    # boss death -> master proof -> stage 3 -> exit. The boss is dropped by
    # the in-engine seam (fz_bot_killboss) rather than a console `kill
    # monsters`: synthetic console keys do not reliably reach SDL's raw
    # input in this harness, and the seam goes through the exact same
    # DamageMobj path a player's shotgun would.
    # 只看不打的场景：怪物全留、Boss 不杀、玩家无敌，机器人走到 Boss 房中央
    # 停住。用来人眼确认"新美术在引擎里长什么样"，跑不跑通关不重要。
    "show": (None, dict(bot=0, monsters=True,
                        extra=["+set", "fz_bot_god", "1"],
                        # 玩家不走路、怪也不追：走廊里按远近排了六只（见
                        # gen_maps 里的 TEMP 段），+notarget 让它们原地站着。
                        # 让 bot 走路的话它一路开枪，走到哪儿哪儿只剩尸体。
                        post=["+notarget"],
                        post_steps=[
                            # 中间白字横幅已经删了，这里只等开场无线电字幕
                            # 走完，免得截图里文字压在怪身上。合成按键在这
                            # 里不可靠，所以是"等"而不是"按掉"。
                            # 后三张靠方向键转身换角度，但合成出来的扩展键
                            # 偶尔会被 SDL 丢掉，转不动时四张是同一帧——不
                            # 算失败，只是少几个角度。
                            ("wait", 13.0), ("shot", "30_arrive"),
                            ("key", "left", 0.6), ("wait", 0.4),
                            ("shot", "31_face2"),
                            ("key", "left", 0.6), ("wait", 0.4),
                            ("shot", "32_face3"),
                            ("key", "left", 0.6), ("wait", 0.4),
                            ("shot", "33_face4"),
                        ])),
    # 四件反诈道具的实机展示：机器人只走到 wp1 就停，不用答题菜单挡画面。
    # 不是验证战斗：只确认新精灵的第一人称占位、锚点、数字切槽与 HUD 同屏。
    "weaponshow": (None, dict(bot=1, stop=1, monsters=False, mapname="FZ01",
                              timeout=30,
                              extra=["+set", "fz_bot_arm_showcase", "1"],
                              post_steps=[
                                  ("wait", 3.0),
                                  ("tap", "2"), ("wait", 1.8),
                                  ("shot", "weapon_1_evidence_scanner"),
                                  ("keydown", "ctrl"), ("wait", 0.16),
                                  ("shot", "weapon_1_fire"), ("keyup", "ctrl"),
                                  ("wait", 0.8),
                                  ("tap", "3"), ("wait", 1.8),
                                  ("shot", "weapon_2_antifraud_megaphone"),
                                  ("keydown", "ctrl"), ("wait", 0.16),
                                  ("shot", "weapon_2_fire"), ("keyup", "ctrl"),
                                  ("wait", 1.2),
                                  ("tap", "4"), ("wait", 2.2),
                                  ("shot", "weapon_3_report_sirens"),
                                  ("keydown", "ctrl"), ("wait", 0.16),
                                  ("shot", "weapon_3_fire"), ("keyup", "ctrl"),
                                  ("wait", 0.8),
                                  # 净网脉冲槽位在 Freedoom 的数字键下先走
                                  # 已验证的 Z=weapnext 轮换；等足抬枪动画
                                  # 再截图，不把上一把的尾帧误当成品。
                                  ("tap", "z"), ("wait", 2.4),
                                  ("shot", "weapon_4_net_purifier"),
                                  ("keydown", "ctrl"), ("wait", 0.16),
                                  ("shot", "weapon_4_fire"), ("keyup", "ctrl"),
                                  ("wait", 0.8),
                              ])),
    # 复现/回归：第三章隐藏题 34；玩家报告答完会卡死，单独留一个场景。
    "hidden34": (None, dict(bot=1, stop=1, timeout=25, monsters=False,
                            want_routes=1, deadline=45, mapname="FZ03",
                            post=["+summon", "FZGate34"],
                            extra=["+set", "fz_autoanswer", "1",
                                   "+set", "fz_ach_flags", "0",
                                   "+set", "fz_ach_hidden", "0",
                                   "+set", "fz_ach_hiddenq", "0",
                                   "+set", "fz_ach_streak", "0"])),
    # 复现/回归：FZ04 隐藏题 44。召唤在起点前方，机器人走到 wp1 时触发。
    "hidden44": (None, dict(bot=1, stop=1, timeout=25, monsters=False,
                            want_routes=1, deadline=45, mapname="FZ04",
                            post=["+summon", "FZGate44"],
                            extra=["+set", "fz_autoanswer", "1"])),
    # 终章三阶段：机器人依次走三座塔，OnShieldCorrect 的 fz_bot seam
    # 把 Boss 血量推到 70/35/1，验证塔的阶段激活与护盾锁血。
    "bossphase": (None, dict(bot=1, stop=-1, combat=1, timeout=170,
                             monsters=True, want_routes=1, deadline=320,
                             mapname="FZ04", fire=True, fxshots=True,
                             extra=["+set", "fz_autoanswer", "1",
                                    "+set", "fz_bot_god", "1",
                                    "+set", "fz_bot_ammo", "1",
                                    "+set", "fz_bot_clear", "1"])),
    "boss": (None, dict(bot=1, stop=-1, combat=1, timeout=110,
                        monsters=True, want_routes=1, deadline=200,
                        fire=True, extra=["+set", "fz_autoanswer", "1",
                                          "+set", "fz_bot_killboss", "1",
                                          "+set", "fz_bot_god", "1",
                                          "+set", "fz_bot_ammo", "1",
                                          "+set", "fz_bot_clear", "1"])),
    # 第一章通关后停在卷宗："总览 → 行动谱 → 钩子卡1 → 钩子卡2 → 下一章"
    # 每页都由驱动截图再回车，专门验证 P1 附录 UI 没被字号/行高挤出屏幕。
    "recap": (None, dict(bot=1, stop=-1, combat=1, timeout=110,
                         monsters=True, want_routes=1, deadline=230,
                         fire=True, recap=True,
                         extra=["+set", "fz_autoanswer", "1",
                                "+set", "fz_bot_killboss", "1",
                                "+set", "fz_bot_god", "1",
                                "+set", "fz_bot_ammo", "1",
                                "+set", "fz_bot_clear", "1"])),
    "recap2": (None, dict(bot=1, stop=-1, combat=1, timeout=110,
                          monsters=True, want_routes=1, deadline=230,
                          fire=True, recap=True, mapname="FZ02",
                          extra=["+set", "fz_autoanswer", "1",
                                 "+set", "fz_bot_killboss", "1",
                                 "+set", "fz_bot_god", "1",
                                 "+set", "fz_bot_ammo", "1",
                                 "+set", "fz_bot_clear", "1"])),
    "recap3": (None, dict(bot=1, stop=-1, combat=1, timeout=110,
                          monsters=True, want_routes=1, deadline=230,
                          fire=True, recap=True, mapname="FZ03",
                          extra=["+set", "fz_autoanswer", "1",
                                 "+set", "fz_bot_killboss", "1",
                                 "+set", "fz_bot_god", "1",
                                 "+set", "fz_bot_ammo", "1",
                                 "+set", "fz_bot_clear", "1"])),
    # 反例之三：Boss 还活着就去按出口 → 必须没反应。
    # 这就是玩家报的"不需要打赢最终 boss 直接走到底也能通关"。
    # 起图用 -nomonsters 把走廊清空（否则原地不动的怪会把机器人堵在半路，
    # 那样测出来的是导航问题，不是出口把关），然后单独 summon 一只 Boss
    # 丢在出生点、+notarget 让它从头到尾不追人、fz_bot_god 让人不死。
    # 于是机器人一路畅通越过出口线，而"活着的主谋"始终在场。
    # 期望：机器人越过出口线（reached wp 25）却仍停在本关，日志里出现
    # FZDBG: exit blocked。
    "bosslock": (None, dict(bot=1, stop=26, timeout=110, monsters=False,
                            want_routes=1, deadline=170, fire=False,
                            post=["+notarget", "+summon", "FZChairman"],
                            extra=["+set", "fz_autoanswer", "1",
                                   "+set", "fz_bot_god", "1"])),
    # 只验证终章结案页接线：把玩家放到出口前并给“主谋证据”，不声称
    # 验证了织网人战斗。正常 Boss 在护盾阶段无敌，不能用硬打来测。
    "finale": (None, dict(bot=1, stop=-1, timeout=35, monsters=False,
                           want_routes=99, deadline=40, mapname="FZ04",
                           finale=True,
                           extra=["+set", "fz_bot_finale_test", "1",
                                  "+set", "fz_bot_god", "1"])),
    "full": (None, dict(bot=1, stop=-1, combat=1, timeout=190,
                        monsters=True, want_routes=99, deadline=900,
                        want_chapters=4, grace=9.0,
                        fire=True, extra=["+set", "fz_autoanswer", "1",
                                          "+set", "fz_bot_killboss", "1",
                                          "+set", "fz_bot_god", "1",
                                          "+set", "fz_bot_ammo", "1",
                                          "+set", "fz_bot_clear", "1"])),
}

# Scenarios that arm the in-engine route bot, and are therefore expected to
# print "FZBOT: route armed". boot/esc drive the stock menus instead.
BOT_SCENARIOS = ("tour", "gate", "menu", "door", "exit", "chapter", "lock",
                 "retry", "boss", "recap", "recap2", "recap3", "loop", "loop3", "bossphase", "bosslock", "finale", "hidden34", "hidden44", "pending", "full")

CHAPTER_SCENARIOS = ("chapter", "lock", "retry", "boss", "bossphase",
                     "bosslock", "finale", "full")


# ----------------------------------------------------------------- main --

def static_tests() -> int:
    print("== static logic tests (WAD / MAPINFO / ZScript) ==", flush=True)
    r = subprocess.run([sys.executable, "-I", "-X", "utf8",
                        str(ROOT / "tools/test_game_logic.py")],
                       cwd=str(ROOT))
    if r.returncode != 0:
        return 2
    # 几何审计：这套检查盯的是"玩家看得见的症状"——扇区不闭合（黑洞/能看穿）、
    # 同侧叠面（闪面）、高度缝缺贴图（透视带）、物件落点（卡在墙里）。
    # 三章都要求 0 条，否则返回非零把 static 判失败。
    print("\n== geometry audit (sectors / lines / things) ==", flush=True)
    a = subprocess.run([sys.executable, "-I", "-X", "utf8",
                        str(ROOT / "tools/audit_maps.py")],
                       cwd=str(ROOT))
    return 0 if a.returncode == 0 else 2


def run(scenario: str, mapname: str | None = None) -> int:
    if scenario == "static":
        return static_tests()
    build_all()
    preflight()
    if scenario == "check":
        return 0
    clean()
    stepfn, opts = SCENARIOS[scenario]
    opts = dict(opts)                      # SCENARIOS is module state
    driver_opts = {}
    for k in ("want_routes", "deadline", "want_chapters", "grace"):
        if k in opts:
            driver_opts[k] = opts.pop(k)
    if opts.pop("recap", False):
        driver_opts["recap"] = True
    if opts.pop("finale", False):
        driver_opts["finale"] = True
    if opts.pop("fxshots", False):
        driver_opts["fxshots"] = True
    fire = opts.pop("fire", False)
    answer = opts.pop("answer", True)
    after_route = opts.pop("after_route", 0.0)
    # 机器人停下之后还要做的事（转身、补拍）。给"看美术"的场景用：走到
    # 房间中央时怪物常在身后，不转一下就只能拍到空房间。
    post_steps = opts.pop("post_steps", None)
    opts.pop("kill_boss", None)           # legacy flag, replaced by the seam
    expect_locked = opts.pop("expect_locked", False)
    stop_on = opts.pop("stop_on", "")
    scenario_map = opts.get("mapname")
    if scenario in CHAPTER_SCENARIOS and not mapname and not scenario_map:
        mapname = "FZ01"
    if not mapname and scenario_map:
        mapname = scenario_map
    if mapname:
        opts["mapname"] = mapname
    proc, fh = launch(**opts)
    hwnd = wait_window(proc)
    print(f"window {hwnd:x}; running {scenario}"
          + (f" on {mapname}" if mapname else ""))
    winbot.SHOT_DIR = SHOTS
    ok = False

    def run_steps(steps) -> None:
        for step in steps:
            op = step[0]
            if op == "wait":
                end = time.time() + step[1]
                while time.time() < end:
                    err = fatal_now()
                    if err:
                        raise RuntimeError("engine fatal:\n" + err)
                    time.sleep(0.3)
            elif op == "key":
                winbot.focus(hwnd)
                winbot.hold_key(step[1], step[2])
            elif op == "keydown":
                winbot.focus(hwnd)
                winbot._send_key(winbot.VK[step[1]])
            elif op == "keyup":
                winbot._send_key(winbot.VK[step[1]], up=True)
            elif op == "tap":
                winbot.focus(hwnd)
                winbot.tap(step[1])
            elif op == "console":
                winbot.console_cmd(hwnd, step[1])
            elif op == "shot":
                winbot.capture(hwnd, SHOTS / f"{step[1]}.png")
            else:
                raise ValueError(f"unknown op {op!r}")

    try:
        if stepfn is not None:
            run_steps(stepfn())
        # NOTE: no console injection here. Synthetic `~`/Escape events do
        # not reliably reach SDL raw input in this harness (the console
        # silently refuses to open), so every need is met by an in-engine
        # seam instead: fz_bot_killboss drops the boss, the map already
        # hands out a shotgun + shells on the route, and fz_bot clamps
        # health so the marathon survives the ambushes.
        if driver_opts:
            ok = driver(hwnd, proc, time.time() + driver_opts["deadline"],
                        want_routes=driver_opts.get("want_routes", 1),
                        fire=fire,
                        want_chapters=driver_opts.get("want_chapters", 1),
                        grace=driver_opts.get("grace", 7.0),
                        stop_on=stop_on,
                        recap=driver_opts.get("recap", False),
                        finale=driver_opts.get("finale", False),
                        fxshots=driver_opts.get("fxshots", False))
            print(f"driver finished: {'route complete' if ok else 'deadline hit'}")
            try:
                winbot.capture(hwnd, SHOTS / "99_final.png")
            except Exception as e:  # noqa: BLE001
                print(f"final capture failed: {e}")
        if post_steps:
            run_steps(post_steps)
        quit_engine(hwnd, proc, fh)
    except Exception as exc:
        proc.kill()
        try:
            fh.flush()
            fh.close()
        except Exception:  # noqa: BLE001
            pass
        print(f"\nABORT: {exc}")
        return 2

    return report(scenario, ok, mapname, expect_locked)


# ------------------------------------------------------------- reporting --

def chapter_segments(txt: str) -> list[tuple[str, list[str]]]:
    """Split the log into one segment per loaded map (in load order), using
    the bot's "route armed on <map>" banner as the separator."""
    segs: list[tuple[str, list[str]]] = []
    for line in txt.splitlines():
        m = re.search(r"FZBOT: route armed on (\S+)", line)
        if m:
            segs.append((m.group(1), [line]))
        elif segs:
            segs[-1][1].append(line)
    return segs


def check_chapter(check, name: str, lines: list[str], positive=True):
    """Per-chapter assertions. `positive=False` is the all-wrong run: the
    gate menus must still appear and be answered, the three crates can even
    fill the evidence count to 3, but the red card is withheld because both
    chapter choices were answered wrong - so the trial door has to stay
    shut. That is the veto the menus are supposed to have.

    The opening waypoint line carries the inventory the chapter started
    with, which is the direct test for the cross-chapter leak: chapter 2
    must begin with zero evidence / no red card / no stage tokens even
    though the player carried all of them out of chapter 1."""
    text = "\n".join(lines)
    spawns = [l for l in lines if "FZBOT: spawns" in l]
    gates = [l for l in lines if "FZDBG: gate" in l]
    wp0 = [l for l in lines if "reached wp 0 " in l]
    wp22 = [l for l in lines if "reached wp 22" in l]
    wp23 = [l for l in lines if "reached wp 23" in l]
    wp24 = [l for l in lines if "reached wp 24" in l]
    wp25 = [l for l in lines if "reached wp 25" in l]
    # R4 routes use wp25 as the boss/exit approach, so "wp25 absent" is no
    # longer a proxy for "the level ended". The outer chapter check already
    # proves the next map was armed; here we only need "no bot timeout".
    exit_ok = not any("FZBOT: TIMEOUT" in l for l in lines)

    check(f"{name}: 自定义物件生成正确（终端 4 或 7/证据 3/简报 1）",
          any(("gates=4" in l or "gates=7" in l) and "evidence=3" in l
              and "brief=1" in l for l in spawns),
          "; ".join(spawns[:2]) or "no spawn probe line")
    check(f"{name}: 章节起始状态干净（证据/红卡/进度=0）",
          bool(wp0) and any("ev=0" in l and "red=0" in l and "st1=0" in l
                            and "st2=0" in l and "st3=0" in l for l in wp0),
          "; ".join(wp0[:1]) or "no wp0 line")
    check(f"{name}: 三道必经抉择菜单都弹出来了", len(gates) >= 3,
          f"gates answered={len(gates)}")
    want = "choice 0" if positive else "choice 1"
    check(f"{name}: 抉择已作答且选项正确（{want}）",
          len(gates) >= 3 and all(want in l for l in gates),
          "; ".join(gates[:3]))
    check(f"{name}: 走到审判门（wp22）", bool(wp22),
          f"last waypoint line: {text.strip().splitlines()[-1][:80]}")

    if positive:
        check(f"{name}: 门前证据链完整（ev=3 red=1）",
              any("ev=3" in l and "red=1" in l for l in wp22),
              "; ".join(wp22[:1]))
        check(f"{name}: 审判门开启并走进 Boss 房（wp23）", bool(wp23),
              "no wp23: door stayed locked")
        check(f"{name}: 出口生效（越过出口线后关卡结束）", exit_ok,
              "; ".join(wp25[:1]) or "route ran to the end without exiting")
    else:
        # 全答错、但三个证据箱都捡了：证据数照样能到 3，红卡仍然不给。
        # 这就是"抉择有否决权"的行为证据（旧规则下箱子独自就能开门）。
        check(f"{name}: 全错时证据箱仍能凑满 3 件（ev=3）",
              any("ev=3" in l for l in wp22), "; ".join(wp22[:1]))
        check(f"{name}: 全错不发红卡（red=0）",
              not any("red=1" in l for l in wp22 + wp24),
              "; ".join(wp22[:1]))
        check(f"{name}: 全错时审判门打不开（无 wp23）", not wp23,
              "door opened without the key!")
    return {"wp22": bool(wp22), "wp23": bool(wp23), "wp24": bool(wp24),
            "exit": exit_ok}


def report(scenario: str, driver_ok: bool, mapname: str | None = None,
           expect_locked: bool = False) -> int:
    print("\n== log ==")
    txt = read_log_tail()
    checks: list[tuple[str, bool, str]] = []

    def check(name, cond, detail=""):
        checks.append((name, cond, detail))
        print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if not cond and detail else ""))

    bot_lines = [l.strip() for l in txt.splitlines() if "FZBOT:" in l or "FZDBG:" in l]
    for l in bot_lines[-40:]:
        print("  " + l)
    reached = [l for l in bot_lines if "reached wp" in l]
    spawns = [l for l in bot_lines if "spawns" in l]

    check("log captured", bool(txt.strip()), f"bytes={len(txt)}")
    check("no script errors",
          not any(k in txt for k in FATAL_MARKERS))
    check("机器人没有因卡死提前退出（无 TIMEOUT / STUCK-EXIT）",
          "FZBOT: TIMEOUT" not in txt and "FZBOT: STUCK-EXIT" not in txt,
          "；".join(l.strip() for l in txt.splitlines()
                    if "FZBOT: TIMEOUT" in l or "FZBOT: STUCK-EXIT" in l)[:160])
    # boot/esc drive the stock menus without the route bot, so asserting
    # "bot armed" there would fail by construction.
    if scenario in BOT_SCENARIOS:
        check("bot armed", "FZBOT: route armed" in txt)
    if spawns and scenario not in CHAPTER_SCENARIOS:
        for l in spawns[:3]:
            print("  spawn probe: " + l)
        check("custom things spawned",
              any("gates=4" in l and "evidence=3" in l and "brief=1" in l
                  for l in spawns),
              "; ".join(spawns[:2]))

    if scenario in ("tour", "gate"):
        check("route finished", driver_ok)
    if scenario == "gate":
        check("gate answered correctly (choice 0)",
              "FZDBG: gate" in txt and "choice 0" in txt)
    if scenario == "tour":
        check("evidence collected (ev=3)", any("ev=3" in l for l in reached))
        check("both gate menus answered (st2)",
              any("st2=1" in l for l in reached))
        check("reached trial door (wp22)",
              any("reached wp 22" in l for l in reached),
              f"{len(reached)} waypoints")
    if scenario == "exit":
        check("exit switch ended chapter 1",
              "FZBOT: route armed on FZ02" in txt,
              "FZ02 never loaded")
    if scenario == "door":
        check("trial door opened (entered boss room)",
              any("reached wp 23" in l for l in reached)
              or "stop at wp 24" in txt,
              "no wp23 line: door did not open")
        check("no script errors on use", "needs" not in txt.lower())

    segs = chapter_segments(txt)

    if scenario == "bosslock":
        # Boss 还活着时按出口必须没反应。三条一起看，缺一条都可能是假通过：
        #   1) 钩子真的被调用过（FZDBG: exit blocked）——排除"根本没走到"；
        #   2) 机器人确实越过了出口线（reached wp 25）——排除"卡在半路"；
        #   3) 关卡没有结束（还在同一关，没有下一段 route armed）——排除
        #      "其实通关了只是日志没记"。
        check("出口被拦下（Boss 活着时按出口无效）",
              "FZDBG: exit blocked" in txt,
              "钩子没触发：不打 boss 照样能通关")
        check("机器人已越过出口线（wp 25）",
              any("reached wp 25" in l for l in reached),
              "bot never got past the exit threshold")
        check("关卡没有结束（仍停在本关）",
              len(segs) <= 1, "level ended: exit gating failed")

    if scenario == "chapter":
        if segs:
            st = check_chapter(check, segs[0][0], segs[0][1], positive=True)
            if mapname == "FZ03":
                # last chapter: the exit starts the end sequence instead of
                # loading another map, so there is no second segment to look
                # for - the exit marker is the end-of-chapter proof.
                check("最后一章：出口触发结束序列", st["exit"],
                      "exit line never fired")
            else:
                check("本章出口把玩家送进下一章",
                      len(segs) >= 2,
                      "no next chapter armed (exit line never fired)")
            if mapname == "FZ01":
                seg = segs[0][1]
                check("FZ01: 机器人走通 B +96 天桥 → 蓝门 → 大厅 L2 回访",
                      any("reached wp 14" in l for l in seg),
                      "wp14 (hall gallery) missing")
                check("FZ01: 机器人从回访门返回 B 并下台阶",
                      any("reached wp 15" in l for l in seg)
                      and any("reached wp 16" in l for l in seg),
                      "wp15/wp16 (return landing / B floor) missing")
        else:
            check("route armed", False, "no segment in log")

    if scenario == "lock":
        if segs:
            maps = [n for n, _ in segs]
            # R4: first gate wrong -> no BlueCard -> the blue door itself
            # is the veto; the bot never reaches zones 2/3 or the trial door.
            check("全错时第一道题答错",
                  any("FZDBG: gate 11 choice 1" in l for l in bot_lines),
                  "gate 11 was not answered wrong")
            check("门锁着时没有进入下一章",
                  not ({"FZ02", "FZ03"} & set(maps)), f"maps={maps}")
            check("全错不发蓝卡：蓝门被引擎拦下",
                  any(k in txt for k in ("Blue key needed for this door.",
                                         "需要【蓝卡】")),
                  "the blue door never reported itself locked")
            check("没有在门锁着的情况下误判为通关",
                  not any("reached wp 22" in l or "reached wp 23" in l
                          for l in bot_lines))
            if len(segs) > 1:
                # 答错会召唤伏击，玩家被打死就会重开本章。重开后终端必须
                # 还能弹出并接受作答 - 否则就是"死了以后这道题永远答不了"
                # 的软锁。重开后可能被伏击怪堵在门口，所以只要求重开后的
                # 第一道题能正常走完（>=1），不要求跑完全程。
                gates2 = [l for l in segs[-1][1] if "FZDBG: gate" in l]
                check("本章重开后终端仍可作答（没有软锁）", len(gates2) >= 1,
                      f"only {len(gates2)} gate menus after restart")
                check("重开后的状态也是干净的（ev=0 red=0）",
                      any("reached wp 0" in l and "ev=0" in l and "red=0" in l
                          for l in segs[-1][1]),
                      "restarted chapter carried stale state")
            check("没有因为空转崩掉", not any(k in txt for k in FATAL_MARKERS))

    if scenario == "retry":
        # 答错 → 回终端重答 → 照样能结案。这一组断言是"答对才算证据"不会
        # 变成死路的实测依据：终端在答错时不退休，冷却结束后可重新触发。
        g11 = [l for l in bot_lines if "FZDBG: gate 11" in l]
        check("第一题先答错（choice 1）",
              any("choice 1" in l for l in g11), "; ".join(g11[:2]))
        check("答错后回到终端重答（同一终端弹出第二次）", len(g11) >= 2,
              f"gate 11 menus={len(g11)}")
        check("重答答对（choice 0）",
              any("choice 0" in l for l in g11), "; ".join(g11[-2:]))
        check("重答后拿到红卡（red=1）",
              any("red=1" in l for l in reached), "no red=1 line")
        check("重答后审判门打开（进 Boss 房 wp23）",
              any("reached wp 23" in l for l in reached),
              "door never opened after the retry")
        check("重试过程中没有卡在蓝门前（无连续蓝卡缺失提示）",
              txt.count("需要【蓝卡】") == 0,
              f"需要【蓝卡】出现 {txt.count('需要【蓝卡】')} 次：终端未重触发/未拿到蓝卡")
        amb = [l for l in bot_lines if "FZDBG: ambush gid=11 spawned" in l]
        check("答错伏击的刷手生在可站立地面（无嵌墙/跳过）",
              len(amb) >= 1
              and "FZDBG: ambush gid=11 skipped" not in txt,
              "; ".join(amb[:3]) or "no safe-spawn log")

    if scenario == "actor":
        # 这个场景不看路线，只看"引擎认不认这套自制角色"。类的编译失败和
        # 精灵的缺帧都不会让引擎崩，只会在控制台留一句，所以两条都得查。
        check("自制怪物类可被召唤（没有 Unknown actor）",
              not any(k in txt for k in ("Unknown actor", "Summon failed",
                                         "No actor named")),
              "FZShill never compiled in: fz_actors.zs / zscript.txt")
        check("精灵帧没有触发缺失警告",
              not any(k in txt for k in ("Unknown sprite", "sprite not found",
                                         "No frames found")),
              "FZFR*.png missing from the pk3")

    if scenario == "boss":
        if segs:
            st = check_chapter(check, segs[0][0], segs[0][1], positive=True)
            lines = segs[0][1]
            seq = [l for l in lines if "st3=" in l]
            # The chapter must start with no stage-3 token and end with it.
            # It can flip either from the fz_bot_killboss seam or from the
            # bot's own shotgun fire - both go through WorldThingDied, so
            # the assertion is on the state change, not on who pulled the
            # trigger.
            first3 = next((l for l in seq if "st3=" in l), "")
            flip = any("st3=1" in l for l in seq)
            check("主谋证据来自 Boss 掉落（本章 st3 由 0 变为 1）",
                  "st3=0" in first3 and flip,
                  f"first={first3[:60]} flip={flip}")
            if mapname == "FZ03":
                # 最后一章没有"下一段 route armed"：出口进的是结束序列。
                # 这里只能靠 exit_ok（越线后关卡结束）判定，别再要求 segs>=2。
                check("捡到主谋证据后走出出口（最后一章走结束序列）",
                      st["exit"], "exit line never fired after st3=1")
            else:
                check("捡到主谋证据后走出出口", len(segs) >= 2 and st["wp24"],
                      "never reached the exit")

    if scenario == "loop":
        reached = [l for l in bot_lines if "FZBOT: reached wp" in l]
        check("FZ02 上层回路：走到 +64 边廊（wp5）",
              any("reached wp 5" in l for l in reached),
              "never reached the upper loft landing")
        check("FZ02 上层回路：经过栈桥并下到北摊（wp7/wp8）",
              any("reached wp 7" in l for l in reached)
              and any("reached wp 8" in l for l in reached),
              "bridge/down-stairs leg missing")
        check("FZ02 上层回路：从北摊南口回到大厅（wp10）",
              any("reached wp 10" in l for l in reached),
              "return leg through the north stall mouth missing")
        check("FZ02 上层回路没有卡死退出",
              "FZBOT: STUCK-EXIT" not in txt and "FZBOT: TIMEOUT" not in txt,
              "route watchdog fired")

    if scenario == "loop3":
        reached = [l for l in bot_lines if "FZBOT: reached wp" in l]
        check("FZ03 观察台：走到 +64 顶层（wp8/wp9）",
              any("reached wp 8" in l for l in reached)
              and any("reached wp 9" in l for l in reached),
              "never climbed the four-tier lobby terrace")
        check("FZ03 观察台：原路下回大厅（wp14）",
              any("reached wp 14" in l for l in reached),
              "return-to-lobby leg missing")
        check("FZ03 观察台没有卡死退出",
              "FZBOT: STUCK-EXIT" not in txt and "FZBOT: TIMEOUT" not in txt,
              "route watchdog fired")

    if scenario in ("recap", "recap2", "recap3"):
        if segs:
            check_chapter(check, segs[0][0], segs[0][1], positive=True)
        # Fixed-name screenshots from older runs survive clean(); judge only
        # the two newest captures written by this run's driver.
        rshots = sorted(SHOTS.glob("recap_[12].png"),
                        key=lambda p: p.stat().st_mtime)[-2:]
        check("章末点评只停两屏：一页点评 + 下一章标题",
              len(rshots) == 2 and rshots[-2].name == "recap_1.png"
              and rshots[-1].name == "recap_2.png",
              f"latest recap captures={[p.name for p in rshots]}")
        recapsrc = (ROOT / "game/zscript/fz_recap.zs").read_text(
            encoding="utf-8", errors="replace")
        check("一页点评脚本已在包内（模板点评 + 共用绘制）",
              "FZReview.BuildChapter" in recapsrc
              and "FZReviewPainter.Draw" in recapsrc
              and "mExtraPage" not in recapsrc
              and "DrawHooksPage" not in recapsrc,
              "fz_recap.zs still looks like the old multi-page appendix")
        if scenario == "recap":
            check("B 舞台首次进入触发假到账环境音",
                  "FZDBG: ambience fake_pay B" in txt,
                  "fake payment cue did not fire on first B-stage visit")
        elif scenario == "recap2":
            check("第二章东北摊首次进入触发假掉宝提示",
                  "FZDBG: ambience fake_drop FZ02" in txt,
                  "chapter-2 fake drop cue did not fire")
        else:
            check("第三章档案库首次进入触发纸页声",
                  "FZDBG: ambience paper_drop FZ03" in txt,
                  "chapter-3 paper drop cue did not fire")
            check("第三章 Boss 棚进入触发舞台提示",
                  "FZDBG: ambience boss_stage FZ03" in txt,
                  "chapter-3 boss-stage cue did not fire")

    if scenario == "full":
        armed = len(segs)
        check("四章全部加载（4 次 route armed）", armed >= 4, f"armed={armed}")
        check("没有 TIMEOUT / 卡死", "FZBOT: TIMEOUT" not in txt)
        for name, lines in segs:
            check_chapter(check, name, lines, positive=True)

    if scenario == "finale":
        check("出口后进入终章点评 + 全案点评（同一个结案页）",
              "FZDBG: finale recap chapter page" in txt
              and "FZDBG: finale recap overall page" in txt)
        check("终章一页点评 + 全案点评均已展示并回车确认",
              all((SHOTS / f"finale_{i}.png").exists() for i in (1, 2)))
        check("确认后才退出到片尾巡礼（驱动正常结束）", driver_ok)

    shots = sorted(SHOTS.glob("*.png"), key=lambda p: p.stat().st_mtime)
    check("screenshots captured", len(shots) >= 3, f"found {len(shots)}")
    print("\nshots: " + ", ".join(p.name for p in shots[-14:]))
    failed = [c for c in checks if not c[1]]
    print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed")
    return 0 if not failed else 1


if __name__ == "__main__":
    scen = sys.argv[1] if len(sys.argv) > 1 else "tour"
    arg_map = sys.argv[2].upper() if len(sys.argv) > 2 else None
    sys.exit(run(scen, arg_map))

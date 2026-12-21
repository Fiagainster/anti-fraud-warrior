#!/usr/bin/env python3
"""Build the distributable demo folder (and zip) from the repo.

Layout of dist/fanzha-demo-v1.8.0:
  uzdoom.exe + engine pk3s/dlls   (vendor/uzdoom-5.0.3)
  freedoom1.wad                   (vendor/freedoom-0.13.0, BSD)
  fanzha-demo.pk3                 (build/, our content)
  maps/FZ01-04.wad                (build/maps)
  uzdoom.cfg                      (known-good config; ESC=menu_main + guarded FZMainMenu)
  run.bat                         (ASCII launcher)
  README.txt                      (player-facing, UTF-8 BOM)
  docs/玩法与剧情.md                (design/story)
  docs/验收.md                      (manual checklist)
  LICENSES/                       (engine + iwad + font licenses)
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
NAME = "fanzha-demo-v1.8.0"
PKG = DIST / NAME

ENGINE = ROOT / "vendor/uzdoom-5.0.3"
IWAD = ROOT / "vendor/freedoom-0.13.0/freedoom1.wad"
FONT_DIR = ROOT / "vendor/fusion-pixel-2026.11.10"

ENGINE_FILES = [
    "uzdoom.exe", "uzdoom.pk3", "game_support.pk3", "lights.pk3",
    "brightmaps.pk3", "game_widescreen_gfx.pk3",
    "libcurl-x64.dll", "sndfile.dll", "soft_oal.dll",
]

RUN_BAT = """@echo off
setlocal EnableExtensions
rem Keep this file pure ASCII: cmd.exe parses .bat in the system code page.
rem Never trust the caller's working directory: anchor everything on %~dp0.

set "HERE=%~dp0"
pushd "%HERE%" 2>nul
if errorlevel 1 goto nodir

rem Double-clicking run.bat from inside a zip preview makes Explorer extract
rem only this .bat to a temp folder, so every game file looks "missing".
if /i not "%HERE%"=="%HERE:AppData\\Local\\Temp=%" goto inzip

set "STOP="
call :need "uzdoom.exe"      "game engine"
call :need "freedoom1.wad"   "game data"
call :need "fanzha-demo.pk3" "game content"
call :need "uzdoom.cfg"      "default settings"
call :need "maps\\FZ01.wad"   "chapter 1"
call :need "maps\\FZ02.wad"   "chapter 2"
call :need "maps\\FZ03.wad"   "chapter 3"
call :need "maps\\FZ04.wad"   "chapter 4"
if defined STOP goto missing

rem uzdoom.cfg is a read-only template. The engine rewrites the file it is
rem handed via -config, so play on a copy - delete fz-settings.cfg to reset.
if not exist "fz-settings.cfg" copy "uzdoom.cfg" "fz-settings.cfg" >nul

start "" "uzdoom.exe" -config "fz-settings.cfg" -logfile "fz-play.log" -iwad "freedoom1.wad" ^
 -file "maps\\FZ01.wad" -file "maps\\FZ02.wad" -file "maps\\FZ03.wad" -file "maps\\FZ04.wad" ^
 -file "fanzha-demo.pk3" ^
 +set vid_fullscreen 0 +set vid_defwidth 1280 +set vid_defheight 720 ^
 +set language "zh-Hans" +set gl_texture_filter 0 ^
 +bind MWheelUp weapprev +bind MWheelDown weapnext ^
 +bind Q weapprev +bind Z weapnext ^
 +bind F1 "openmenu FZHelpMenu" +bind H "openmenu FZHelpMenu" ^
 +bind F10 menu_main +bind K "openmenu FZQuitMenu"
if errorlevel 1 goto nocreate
popd
exit /b 0

:need
if exist "%~1" exit /b 0
echo   missing: %~1  (%~2)
echo     expected at %HERE%%~1
set "STOP=1"
exit /b 0

:inzip
echo [Anti-Fraud Warrior] This window runs from a temporary folder inside the ZIP.
echo Please EXTRACT the whole ZIP to a normal folder, then double-click run.bat there.
pause
popd
exit /b 1

:nodir
echo [Anti-Fraud Warrior] Cannot open the folder that holds this file:
echo   %HERE%
echo Try extracting to a simple path such as D:\\fanzha and run again.
pause
exit /b 1

:missing
echo.
echo [Anti-Fraud Warrior] Files missing. Re-extract the whole package.
echo If ONLY uzdoom.exe is reported, an antivirus (Defender / 360 / Huorong)
echo probably quarantined it: restore it from the quarantine list, whitelist
echo this folder, then run run.bat again. Details in README.txt.
pause
popd
exit /b 1

:nocreate
echo [Anti-Fraud Warrior] uzdoom.exe could not start. See README.txt.
pause
popd
exit /b 1
"""

# 临时测试版启动器：把每章进度位都置 1，标题页的「选关」直接全开。
FREE_BAT = RUN_BAT.replace(
    "+set vid_fullscreen 0 +set vid_defwidth 1280 +set vid_defheight 720",
    "+set vid_fullscreen 0 +set fz_progress 15 +set fz_cleared 1 "
    "+set vid_defwidth 1280 +set vid_defheight 720",
)

README = """反诈战士 · 四章完整演示 v1.8.0
=================================

一款用 DOOM 引擎制作的反诈宣传 FPS（公安 / 社区 / 校园向）。
（v1.8.0：四章收成一页结案点评＋终章全案点评；织网人改为停火拆盾与三秒破绽；四件原创反诈道具取证终端/反诈喇叭/连环举报阵列/净网脉冲净化器；伏兵先预警再现身）

启动
----
1. 先把整个 zip 完整解压到一个普通文件夹（例如 D:/fanzha-demo），
   不要在压缩包预览窗口里直接双击 run.bat。
2. 双击 反诈战士启动器.exe（或 run.bat）直接进入游戏；标题画面按回车 → 开始。
   右键启动器 →「发送到桌面快捷方式」即可创建桌面图标。
   临时测试：双击 run-free.bat 可解锁全部章节，方便直接选关。

macOS
------
本包里的 uzdoom.exe / 反诈战士启动器.exe 是 Windows 程序，Mac 上不能直接运行。
Mac 请先安装 macOS 版 UZDoom 5.0.3，再双击 run-mac.command（需要时先执行
chmod +x run-mac.command）；脚本会调用已安装的 UZDoom，加载本包内容。
详见 docs/Mac适配.md。当前包不包含 macOS 引擎，也未做 Apple 签名/公证。

打不开？
--------
- 窗口提示 This window runs from a temporary folder inside the ZIP：
  说明是在压缩包里直接双击的，先完整解压再运行。
- 窗口提示 Files missing / 只缺 uzdoom.exe：多半是杀毒软件（Windows
  Defender / 360 / 火绒）把引擎当可疑程序隔离了。到隔离区恢复该文件、
  把解压目录加入信任，再双击 run.bat。
- 没反应也没报错：确认解压目录能写入（不要放在 Program Files 下），
  或换一个简单路径重试。

操作
----
W A S D        移动
鼠标            转向
鼠标左键        开火
E              使用（开门 / 出口开关；拾取自动）
空格           使用（备用）
R              重播周队上一条
H / F1         操作与目标帮助（暂停）
ESC            打开主菜单（短按即可；FZMainMenu 会吃掉开门那一下 Back）
F10            主菜单备用键
↑ ↓ / W S / 回车  菜单选择与确认
W / S          抉择菜单里等价于 ↑ / ↓

玩法
----
进入本章广场/大厅，三道必经的「数据终端」各在一个区域。走近会自动
弹出抉择菜单（↑↓ 选择，回车确认）。
- 选对：防骗盾 +10，并按顺序拿到蓝卡 / 黄卡 / 红卡（HUD 写「抉择 x/3」，底部三色卡槽里已拿到的那张亮起）
- 选错：前两章警惕值 -15、后两章 -20；反向视野内先出现预警点，约半秒后最多 2 只妖魔现身（最简难度 1 只）
  最低难度「见习反诈员」额外减伤 50%、普通怪血量 70%、伏击只来 1 只、缓慢回血
蓝卡开东侧黄区，黄卡开南侧红区，红卡 + 3 件证据开审判门（Boss 房）。三个区域各有 1 件
证据，用于章末评分与开门；证据只来自箱子。广场西侧蓝门后是隐藏区，
多一道隐藏题和补给，可选。击败 Boss 拾取主谋证据，走进出口小间即结案。
四章各有主题布局：刷单流水线 / 八角夜市 / L 形假警局 / 核心数据塔；前三章有传送带台、
下沉沟、露天天空顶、三阶看台等高差，第四章是核心塔平地大厅 + 切角 Boss 房。
每章结束是一页「结案点评」（按首答结果给一句结论、两三句人话和一句可带走的动作，保留卷宗底图与档案分）；
终章看完第四章点评后按回车再看一页四章合起来的「全案结案」，再进片尾。新游戏第一次进第一章有 4 页开场说明，
主菜单「设置」含灵敏度、视野、晃屏、音量与一键防晕眩。
周队会在底部半透明字幕里引导（按 R 重播）；主菜单「行动档案」可翻图鉴、
10 条真实案例的「案例档案」、20 项成就与行动简报，成就解锁时右上角有
滑入弹窗。终章 Boss 三阶段、三座护盾塔，顶部有实时血条与阶段刻度；转阶段只让 Boss 停火举盾，**不会清除已有小怪或弹幕**，答对才破盾并给 3 秒输出窗口，
答错护盾不破、按普通题扣警惕并召对应题号的伏兵，但织网人不回血不额外召怪。答对破盾、答错吸收、硬直与回正都有音画反馈。

四件第一人称反诈道具（不画真实军火）：
2 证据链取证终端（镜片扫描焦点） · 3 反诈喇叭（声波广播） · 4 连环举报阵列（四只警示喇叭逐一亮起） · 5 净网脉冲净化器（线圈放电）。
每件都有独立的 4–6 阶段后坐动作，待机正向朝前、后坐不横甩；旧武器的枪口闪光已用透明覆盖移除。第一人称道具已放大约1.36倍并下移，让手退到HUD后、道具本体更饱满；其中连环举报阵列按实测再收至约1.25倍并放低，四只警示喇叭完整可见又不压住准星周围。
四件开火音不是枪声：终端是带光学扫频的三连读码提示；反诈喇叭每次从17条已确认反诈喊话中随机抽一条、不连续重复（别转账、警惕诈骗、不要共享屏幕、验证码别给等）；连环举报是短促回执音、净网脉冲是气流加线圈铃声。
底部常驻蓝 / 黄 / 红三色卡槽，已拿到的亮色；准星保持游戏原生 crosshair=1。
图鉴装备页的四个武器图标与说明已同步这四件新道具。怪物中弹迸出青白/琥珀色数字坏点碎片，不再飙血。
每章结算是一页结案点评：背景换成提亮的案件卷宗桌面，半透明阅览卡上显示结论、档案分和带得走的动作。
标题音乐已换成更饱满的《净网追缉》（104 BPM，9轨，83秒，前奏后无缝循环）。

提示：游戏内按 H 打开操作与目标帮助（F1 备用）；如遇启动崩溃，删除
%LOCALAPPDATA%\\doom\\uzdoom\\vulkanpipelinecache 后重试。
按键/画面设置想恢复默认：删掉 fz-settings.cfg 再启动（uzdoom.cfg 是模板）。

内容说明
--------
- 11 种敌人（含三章主谋与织网人）与三个流程物件（数据终端 / 证据箱 / 主谋证据）
  已全部换成自研像素图，不再出现 Freedoom 的护甲 / 背包 / 蓝钥匙
- 墙地贴图部分自研、部分沿用 Freedoom 同名素材
- 音效为程序化合成；五首配乐为本次自制（标题 + 前三章 + 终章 Boss）
- 周队 98 条 + 敌人 36 条真人配音已入库；无线电默认出声（fz_radio_voice=1），
  只想看字幕可用控制台 `set fz_radio_voice 0`
- 四件第一人称反诈道具为 AI 生成成品概念后像素化的原创造型（非 Freedoom 枪壳），详见仓库 `assets_src/CREDITS.md`；
  弹药 / 护甲 / 血包 / 拾取武器为自绘像素图；每章隐藏区有
  「国家反诈中心 APP」（警惕值 +50），图鉴同步收录
- 抉择菜单三项随机排序，仅键盘操作
- 本包为宣传演示用途；玩法、剧情与数值见 docs/玩法与剧情.md

许可
----
UZDoom 5.0.3        GPL-3.0（源码见 https://github.com/UZDoom/UZDoom）
Freedoom 0.13.0     BSD 3-Clause（freedoom1.wad）
Fusion Pixel 字体    SIL Open Font License 1.1
本作剧情 / 地图 / 脚本 / 界面素材：项目自产
配乐：项目自制，音源与 AI 参与说明见 LICENSES/music-credits.txt
详见 LICENSES/ 目录。
"""

PACKAGE_INDEX = """# 交付包文档索引

本包只带玩家/验收需要的文档；完整开发文档见仓库 `docs/`。

| 文档 | 用途 |
|---|---|
| [玩法与剧情.md](玩法与剧情.md) | 四章流程、19 道抉择、武器数值与结算口径 |
| [验收.md](验收.md) | 手动验收步骤与预期画面 |
| [Mac适配.md](Mac适配.md) | Mac 上用自备 UZDoom 运行的方式 |

游戏内操作：WASD 移动、鼠标转向、左键开火、E 使用、R 重播周队台词、
H 打开帮助、ESC 短按开主菜单（F10 备用）。
完整说明见包根目录 `README.txt`。
"""


MUSIC_CREDITS = """反诈战士 · 配乐来源说明

游戏内 BGM（game/music/title.ogg、ch1.ogg、ch2.ogg、ch3.ogg、boss.ogg）为本项目自制：
2026-11-23 由 DSH Agent 编写乐谱，再用本地 SoundFont 渲染成音频。旋律、和声与编排
均为本次原创，未使用任何第三方采样，也未使用既有曲目的旋律。

音源：GeneralUser GS（GeneralUser GS License v2.0）。它只在制作时于本机用于渲染，
不随本包分发；本包内是渲染后的音频，不含 SoundFont 文件本身。

乐谱源文件与 AI 参与登记见仓库：
  assets_src/audio/music/   乐谱 JSON 与循环点清单
  assets_src/CREDITS.md     工具、日期、提示词摘要、人工修改程度
"""


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=str(ROOT))


def main() -> int:
    # always package from freshly generated content
    run([sys.executable, "-I", "tools/gen_maps.py"])
    run([sys.executable, "-I", "tools/build.py"])
    run([sys.executable, "-I", "tools/patch_freedoom_deh.py"])

    if PKG.exists():
        shutil.rmtree(PKG)
    (PKG / "maps").mkdir(parents=True)
    (PKG / "docs").mkdir()
    (PKG / "LICENSES").mkdir()

    for name in ENGINE_FILES:
        src = ENGINE / name
        if src.exists():
            shutil.copy2(src, PKG / name)
        else:
            print(f"WARN missing engine file: {src}")
    shutil.copy2(ROOT / "build/freedoom1.wad", PKG / "freedoom1.wad")
    shutil.copy2(ROOT / "build/fanzha-demo.pk3", PKG / "fanzha-demo.pk3")

    for w in ("FZ01.wad", "FZ02.wad", "FZ03.wad", "FZ04.wad"):
        shutil.copy2(ROOT / "build/maps" / w, PKG / "maps" / w)

    # known-good config: Escape=menu_main + guarded FZMainMenu, backtick=toggleconsole,
    # WASD/mouse binds, windowed 1280x720, zh-Hans, nearest filtering
    shutil.copy2(ROOT / "config/uzdoom.cfg", PKG / "uzdoom.cfg")

    # Optional Windows GUI launcher. Build it with tools/build_launcher.py;
    # if it is absent the ASCII run.bat remains a complete fallback.
    launcher = ROOT / "build" / "launcher" / "反诈战士启动器.exe"
    if launcher.is_file():
        shutil.copy2(launcher, PKG / "反诈战士启动器.exe")
    else:
        print("WARN launcher missing: run python tools/build_launcher.py")

    (PKG / "run.bat").write_text(RUN_BAT, encoding="ascii", newline="\r\n")
    (PKG / "run-free.bat").write_text(FREE_BAT, encoding="ascii", newline="\r\n")

    mac_launcher = ROOT / "tools" / "run-mac.command"
    if mac_launcher.is_file():
        shutil.copy2(mac_launcher, PKG / "run-mac.command")
        try:
            (PKG / "run-mac.command").chmod(0o755)
        except OSError:
            pass
    mac_doc = ROOT / "docs" / "Mac适配.md"
    if mac_doc.is_file():
        shutil.copy2(mac_doc, PKG / "docs" / "Mac适配.md")
    (PKG / "README.txt").write_text(README, encoding="utf-8-sig",
                                    newline="\r\n")

    story = ROOT / "docs/玩法与剧情.md"
    if story.exists():
        shutil.copy2(story, PKG / "docs/玩法与剧情.md")
    checklist = ROOT / "docs/验收.md"
    if checklist.exists():
        shutil.copy2(checklist, PKG / "docs/验收.md")
    (PKG / "docs/索引.md").write_text(PACKAGE_INDEX,
                                       encoding="utf-8-sig", newline="\r\n")

    lic = PKG / "LICENSES"
    for src, dst in [
        (ENGINE / "licenses.zip", "uzdoom-licenses"),
        (ROOT / "vendor/freedoom-0.13.0/COPYING.txt", "freedoom-COPYING.txt"),
        (ROOT / "vendor/freedoom-0.13.0/CREDITS.txt", "freedoom-CREDITS.txt"),
    ]:
        if src.exists():
            if src.suffix == ".zip":
                # 解包成目录而不是整包拷贝：交付包内不允许 zip 套 zip
                # （发布下载页时会被平台的嵌套归档审计拦下）
                shutil.unpack_archive(src, lic / dst)
            else:
                shutil.copy2(src, lic / dst)
    for p in FONT_DIR.glob("*OFL*"):
        shutil.copy2(p, lic / p.name)
    for name in ("OFL.txt", "LICENSE"):
        p = FONT_DIR / name
        if p.exists():
            shutil.copy2(p, lic / f"fusion-pixel-{name}")

    # 配乐不是第三方素材，但音源与 AI 参与要留痕，别让成品包说不清来源
    (lic / "music-credits.txt").write_text(MUSIC_CREDITS, encoding="utf-8-sig",
                                           newline="\r\n")

    print(f"\npackage ready: {PKG}")
    total = sum(f.stat().st_size for f in PKG.rglob("*") if f.is_file())
    print(f"files: {sum(1 for f in PKG.rglob('*') if f.is_file())}, "
          f"{total/1e6:.1f} MB")

    # zip next to the folder (ASCII name for portability)
    zpath = DIST / (NAME + ".zip")
    if zpath.exists():
        zpath.unlink()
    shutil.make_archive(str(DIST / NAME), "zip", root_dir=str(DIST),
                        base_dir=NAME)
    print(f"zip: {zpath}  {zpath.stat().st_size/1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())

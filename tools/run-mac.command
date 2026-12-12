#!/bin/bash
# 反诈战士 · macOS 启动脚本
#
# 这个包提供的是游戏内容（PK3/WAD），不包含 macOS 版 UZDoom 引擎。
# 先安装 UZDoom 5.0.3 的 macOS 版，然后双击本文件；或在终端里：
#   UZDOOM_APP="/Applications/UZDoom.app" ./run-mac.command
#
# 如果没有 UZDoom.app，可以把 UZDOOM_BIN 指向任意可执行的 uzdoom：
#   UZDOOM_BIN="$HOME/Applications/UZDoom.app/Contents/MacOS/uzdoom" ./run-mac.command

set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE" || exit 1

need() {
    if [ ! -f "$1" ]; then
        echo "缺少游戏文件：$1"
        echo "请把整个压缩包解压后再运行，不要只拖出 run-mac.command。"
        read -r -p "按回车退出..."
        exit 1
    fi
}

for f in fanzha-demo.pk3 freedoom1.wad uzdoom.cfg \
         maps/FZ01.wad maps/FZ02.wad maps/FZ03.wad maps/FZ04.wad; do
    need "$f"
done

if [ ! -f fz-settings.cfg ]; then
    cp uzdoom.cfg fz-settings.cfg
fi

UZDOOM_APP="${UZDOOM_APP:-/Applications/UZDoom.app}"
if [ -n "${UZDOOM_BIN:-}" ]; then
    ENGINE="$UZDOOM_BIN"
elif [ -x "$UZDOOM_APP/Contents/MacOS/uzdoom" ]; then
    ENGINE="$UZDOOM_APP/Contents/MacOS/uzdoom"
elif command -v uzdoom >/dev/null 2>&1; then
    ENGINE="$(command -v uzdoom)"
else
    echo "找不到 UZDoom 引擎。"
    echo "请安装 macOS 版 UZDoom 5.0.3，或设置 UZDOOM_BIN 指向 uzdoom 可执行文件。"
    echo "详见 docs/Mac适配.md。"
    read -r -p "按回车退出..."
    exit 1
fi

echo "使用引擎：$ENGINE"
exec "$ENGINE" \
    -config "$HERE/fz-settings.cfg" \
    -logfile "$HERE/fz-play.log" \
    -iwad "$HERE/freedoom1.wad" \
    -file "$HERE/maps/FZ01.wad" \
    -file "$HERE/maps/FZ02.wad" \
    -file "$HERE/maps/FZ03.wad" \
    -file "$HERE/maps/FZ04.wad" \
    -file "$HERE/fanzha-demo.pk3" \
    +set vid_fullscreen 0 \
    +set vid_defwidth 1280 \
    +set vid_defheight 720 \
    +set language "zh-Hans" \
    +set gl_texture_filter 0 \
    +bind MWheelUp weapprev +bind MWheelDown weapnext \
    +bind Q weapprev +bind Z weapnext \
    +bind F1 "openmenu FZHelpMenu" +bind H "openmenu FZHelpMenu" \
    +bind F10 menu_main +bind K "openmenu FZQuitMenu"

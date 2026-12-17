# 源素材目录（assets_src）

这里放**可编辑的源文件**，游戏实际使用的资源由工具生成/导入到 `game/`。

```
pixelorama/ Pixelorama 源文件（.pxo）：道具图标、UI、贴图、手绘 sprite
blender/    Blender 源文件（敌人、武器、徽标、道具）
textures/   墙面/地面/天花源图（krita/psd/aseprite）
ui/         HUD/标题/菜单/结算页源文件
audio/      音效/配音/BGM 源文件
maps_src/   手工地图源文件（Ultimate Doom Builder）
CREDITS.md  所有外部/AI 素材的来源与授权登记
```

美术主线是**手工像素画（Pixelorama）**，Blender 只负责敌人/武器的 8 方向
sprite 渲染。所以 `pixelorama/` 是这套流程里最先会被填满的目录。

## 当前状态（2026-11-23）

子目录大部分还是空的，现有资源基本由脚本生成（`tools/gen_*.py`）：

- 敌人精灵、地面拾取道具、墙地贴图、武器 underlay 均为自制；玩家手持武器按设计
  使用 IWAD 原版帧（`PISG*` / `SHTG*`）；
- 音效为程序化合成（源是 `tools/gen_sfx.py`，成品在 `game/sounds/`，预听包在
  `sfx_preview/`），不占 `audio/` 目录；
- **`audio/music/` 已有内容**：五首配乐的乐谱 JSON（`title/ch1/ch2/ch3/boss.json`）
  与循环点清单 `manifest.json`。音频成品在 `game/music/*.ogg`，渲染链见该目录的 README。
  真人配音仍待补。

`CREDITS.md` 登记引擎 / IWAD / 字体的第三方条目，以及五首配乐的 AI 参与情况。

手绘产物的接线步骤（sprite 命名、`States` 改动、碰撞体调整）：先照现有同类资产改，
再 `python tools\build.py`、进游戏 `summon` 验证——**画完不接线，游戏里看不到**。

## 规则

- 大文件走 Git LFS：`.gitattributes` 已声明 `.blend/.psd/.kra/.aseprite/.pxo/.wav/.ogg`
  等过滤器，但**新克隆必须先执行 `git lfs install`**，否则这些文件会被当普通
  二进制提交，之后无法追溯。当前仓库尚未启用 LFS（`git lfs ls-files` 为空）。
- 命名全小写+下划线，不带中文；精灵/贴图等按引擎 lump 规则用 8 字符大写名，
  音效走 SNDINFO 的逻辑名，不受这条限制。
- 每个外部素材必须在 `CREDITS.md` 登记：来源、作者、许可证、AI 参与情况
  （AI 参与还必须写工具/模型、日期、提示词摘要、人工修改程度）。
- 导入与验收的常用命令见 [tools/README.md](../tools/README.md) 与 `docs/协作.md`。

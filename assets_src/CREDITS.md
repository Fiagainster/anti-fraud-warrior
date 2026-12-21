# 素材来源与授权登记

每个外部素材 / AI 参与文件都登记一行。自制素材也请注明"自制"。
发布前由负责人复核。

| 文件/目录 | 类型 | 来源 | 作者/工具 | 许可证 | AI 参与 | 备注 |
|---|---|---|---|---|---|---|
| `vendor/uzdoom-5.0.3/*` | 引擎 | github.com/UZDoom/UZDoom | UZDoom Team | GPL-3.0 | 无 | 未修改源码 |
| `vendor/freedoom-0.13.0/freedoom1.wad` | IWAD/贴图/音效 | freedoom.github.io | Freedoom Team | BSD-3-Clause | 无 | 保留 COPYING/CREDITS |
| `vendor/fusion-pixel-2026.11.10/*.ttf` | 字体 | github.com/TakWolf/fusion-pixel-font | TakWolf | OFL-1.1 | 无 | 预着色图集由 gen_font.py 生成 |
| `tools/blender/emblem_render.py` | 脚本 | 自制 | 本项目 | GPL-3.0 | 无 | Blender 无头渲染示例 |
| `game/graphics/*.png` | UI 图 | 自制（脚本生成） | 本项目 | CC BY-NC-SA 4.0* | 无 | gen_title/gen_panel 等生成 |
| `game/zscript/*`, `tools/*` | 代码 | 自制 | 本项目 | GPL-3.0 | 无 | |
| `game/sprites/PISGA0..E0.png`、`SHTGA0..D0.png`、`CHGGA0..F0.png`、`PLSGA0..E0.png` | 四件第一人称反诈道具共 20 帧（证据链取证终端 / 反诈喇叭 / 连环举报阵列 / 净网脉冲净化器） | 自制（AI 生成成品概念后抠图/量化/重排帧） | Ark Seedream 5.0 Pro `doubao-seedream-5-0-pro-260628`（pixelpipe 调用，2026-12-21）/ 本项目后处理 | CC BY-NC-SA 4.0* | 是 | 每组先试 1–2 轮第一人称白底图，挑出符合名称且不指向镜头的版本；最终采用 `art/weapons/raw/{pistol,shotgun,chaingun,plasma}_af1.jpg`，提示词在同目录 `*_af1.prompt.txt`。`tools/gen_weapon_frames.py` 去白底→缩到 320×200 像素→36色量化→1px暗描边→手腕锚定的拉伸/旋转/回位帧→自绘声波/火花/扫描焦点。**已不再以 Freedoom 帧为底**；旧枪口 `PISF/SHTF` 由武器 Flash 状态屏蔽。早期枪形概念留在 `art/weapons/exploration/` 不入构建。 |
| `game/sprites/MGUNA0/PLASA0/CELLA0/CELPA0.png` | 新武器/弹药拾取图 | 自制（AI 生成后量化） | DashScope `wanx2.1-t2i-turbo` / 本项目 pixelpipe / 2026-12-07 | CC BY-NC-SA 4.0* | 是 | 2K 草稿 → 白底抠图 → 缩到原版画布 → 8 色量化 → 重画 1px 描边；提示词摘要见下文 AI 登记 |
| `game/sounds/fz_device_scanner.wav`、`fz_device_report.wav`、`fz_device_purifier.wav` | 三件非人声道具开火提示音（`fz/scanner` / `fz/report` / `fz/purify`） | 自制（程序化合成） | 本项目 `tools/gen_device_sfx.py`（已移除旧喇叭汽笛生成） | CC BY-NC-SA 4.0* | 无 | 44.1k / 16-bit / 单声道；取证终端 0.415s 光学扫频 + D6-G6-C7 三连读码；举报为短促回执音；净化器为气流与线圈铃声。无枪声/爆炸采样 |
| `game/sounds/fz_broadcast_01..03.wav` | 反诈喇叭已确认轮换人声（`fz/broadcast_01..03`） | 电子合成语音（离线 Windows SAPI 中文男/女声）+ 本项目 PA 喇叭后处理 | Microsoft Kangkang（男声）/ Microsoft Huihui Desktop（女声）离线 TTS；`tools/gen_broadcast_voices.py` 做带通/过载/短回声 | CC BY-NC-SA 4.0*（本项目处理版；使用方仍应遵守本机语音引擎条款） | 是 | 01 男「别转账！」0.837s、02 女「警惕诈骗！」1.000s、03 男「这是诈骗！」1.037s，按轮换器顺序播放；原料 `art/audio/broadcast_raw/`，元数据 `art/audio/broadcast_voices.json`。另有14条候选只在 `dist/audio_preview/` 试听，未入库未打包；旧0.62s汽笛、纯铜管号角已弃用 |
| `game/sounds/fz_pistol.wav`、`fz_shotgun.wav`、`fz_chaingun.wav`、`fz_plasma.wav` | 旧武器开火音（已停用留档） | 自制（旧 `gen_sfx.py` 程序化合成） | 本项目 | CC BY-NC-SA 4.0* | 无 | 不再在 SNDINFO 挂载，仅保留历史音色便于对照；四件道具改用上一行的装置音 |
| `game/sprites/FZAPA0.png` | 国家反诈中心 APP | 自制（脚本绘制） | 本项目 `tools/gen_props.py` | CC BY-NC-SA 4.0* | 无 | 16×22 手机图标，隐藏区拾取 |
| `game/sprites/FZSVA0/FZNSA0/FZDSA0/FZCRA0.png` | 场景道具 | 自制（脚本绘制） | 本项目 `tools/gen_props.py` | CC BY-NC-SA 4.0* | 无 | 机柜/霓虹招牌/前台/证据箱；替代 Doom 原版树灯桶柱 |
| `game/sprites/FZLN*/FZCD*/FZLG*/FZUZ*.png` | 新怪独立帧 | 自制（AI 生成精灵表 + 抠图/量化） | DashScope `wanx2.1-t2i-turbo` / 本项目后处理 / 2026-12-07 | CC BY-NC-SA 4.0* | 是 | 四只新怪 FZLN/FZCD/FZLG/FZUZ 的 13 帧精灵表；白底抠图、去边框、缩到 64×72、32 色 |
| `game/textures/FZ1*/FZ3*.png`、`game/flats/FZ1*/FZ3*.png` | FZ01 工厂 / FZ03 警局材质 | 自制（AI 生成后无缝化/量化） | DashScope `wanx2.1-t2i-turbo` / `tools/gen_fz01_textures.py`、`gen_fz03_textures.py` / 2026-12-07 | CC BY-NC-SA 4.0* | 是 | 各 8 张 1024 底稿 → 128×128、48 色；服务器/电缆/警示条/CRT/瓷砖/证物柜等 |
| `game/flats/FZ1CONV.png`、`game/textures/FZ1BOARD/FZ1WIN/FZ1FRZ/FZ1BRAND/FZ1TRAINSIGN.png`、`game/sprites/FZPHA0.png` | 第一章垂直化新增：传送带、任务板、晒单墙、冻结屏、品牌墙、培训室门牌、小陈手机 | 自制（程序化像素画） | `tools/gen_chapter1_assets.py` / 2026-12-19 | CC BY-NC-SA 4.0* | 无（Pillow 绘制；门牌使用系统字体光栅化，未用 AI 生图） | 可重跑脚本改图案；FZ1BRAND/FZ1TRAINSIGN 已备份进包，地图主要使用 CONV/BOARD/WIN/FRZ |
| `game/sounds/radio/FZRADIO_1801/1802/1803/1731/1804/1805/1806/1807.wav` | 第一章新周队文本占位音 | 本项目 | 2026-12-19 | CC BY-NC-SA 4.0* | 无 | **44.1k 单声道静音占位**；字幕和触发已接好，等周队补录同名 WAV 后替换即可 |
| `game/sounds/fz_conveyor.wav`、`fz_chat_ping.wav`、`fz_fake_pay.wav`、`fz_lamp_break.wav` | 第一章环境音 / 假到账音 / 补光灯碎裂 | 自制（numpy 程序化合成） | `tools/gen_chapter1_sfx.py` / 2026-12-19 | CC BY-NC-SA 4.0* | 无 | 44.1k 单声道 16-bit；可重跑脚本调音；SNDINFO 映射已接 |
| `game/textures/FZ2PRICE/FZ2ESCW/FZ2PHISH/FZ2LIVE.png`、`game/sprites/FZTA/FZTB/FZTC/FZTD A0.png` | 第二章：拍卖账本墙、担保盾牌、钓鱼屏、直播摊棚；四个落点的地灯/号牌 sprite | 自制（程序化像素画） | `tools/gen_chapter2_assets.py` / 2026-12-19 | CC BY-NC-SA 4.0* | 无 | Pillow 绘制；`FZ2ESCW` 是 8 字符 Doom 纹理名；地灯编号 1–4、非碰撞，与 `FZAuction1..4` 对应 |
| `game/sounds/fz_market_pa.wav`、`fz_holo_drone.wav`、`fz_fake_drop.wav`、`fz_auction_bell.wav` | 第二章夜市环境音 / 引流客嗡鸣 / 假掉宝 / 拍卖槌 | 自制（numpy 程序化合成） | `tools/gen_chapter2_sfx.py` / 2026-12-19 | CC BY-NC-SA 4.0* | 无 | 44.1k 单声道 16-bit；SNDINFO 映射已接 |
| `game/sounds/radio/FZRADIO_2811/2812/2813/2814.wav` | 第二章新周队文本占位音 | 本项目 | 2026-12-19 | CC BY-NC-SA 4.0* | 无 | 44.1k 单声道静音占位；文本/触发/时长表已接，等周队补录替换 |
| `art/intro/raw/FZIN21/FZIN22/FZIN23.png`、`game/graphics/FZIN21/FZIN22/FZIN23.png` | 第二章开场插画（夜市低价皮肤、高低两层摊位、拍卖厅） | 自制（AI 生成） | Ark Seedream 5.0 Pro `doubao-seedream-5-0-pro-260628` / 2026-12-19 | CC BY-NC-SA 4.0* | 是 | 2048×1152 → 320×180 / 48 色；`FZIN23` 后期提亮 1.85×；提示词见 `tools/gen_intro.py` PAGES |
| `game/textures/FZ3STAGE/FZ3RAW/FZ3LAMP/FZ3PAPER.png`、`game/sprites/FZCM/FZUR/FZCB A0.png` | 第三章：假视频指挥棚背景板、后台木架、灯架、空白通缉令墙；摄像机、无徽章道具制服架、现金快递箱 | 自制（程序化像素画） | `tools/gen_chapter3_assets.py` / 2026-12-19 | CC BY-NC-SA 4.0* | 无 | Pillow 绘制；无可识别真实警徽/警号/机关名/公章；仅作静态陈设与叙事道具 |
| `game/sounds/fz_station_pa.wav`、`fz_ring_light.wav`、`fz_paper_drop.wav`、`fz_stage_break.wav` | 第三章假警局广播 / 灯光电流 / 纸页 / 布景木架崩裂 | 自制（numpy 程序化合成） | `tools/gen_chapter3_sfx.py` / 2026-12-19 | CC BY-NC-SA 4.0* | 无 | 44.1k 单声道 16-bit；SNDINFO 映射已接 |
| `game/sounds/radio/FZRADIO_3811/3812/3813/3814/3815.wav` | 第三章新周队文本占位音 | 本项目 | 2026-12-19 | CC BY-NC-SA 4.0* | 无 | 44.1k 单声道静音占位；文本/触发/时长表已接，等周队补录替换 |
| `art/intro/raw/FZIN31/FZIN32/FZIN33.png`、`game/graphics/FZIN31/FZIN32/FZIN33.png` | 第三章开场插画（通知/道具制服、假警局正反两面、假视频指挥棚） | 自制（AI 生成） | Ark Seedream 5.0 Pro `doubao-seedream-5-0-pro-260628` / 2026-12-19 | CC BY-NC-SA 4.0* | 是 | 2048×1152 → 320×180 / 48 色；提示词见 `tools/gen_intro.py` PAGES；要求无真实警徽文字，生成后人工核对 |
| `game/textures/FZ4ROOT/FZ4LIFTCTRL/FZ4LIFT/FZ4L1F/FZ4L2F/FZ4L3F/FZ4LEDG/FZ4W1/FZ4W2/FZ4W3.png`、`game/sprites/FZBT A–E0.png` | 第四章：三线根核墙、电梯控制盘、升降台钢格地板、L1/L2/L3 平铺、账本墙、按层暗蓝/暗铜/暗酒红实体墙；1F/2F/3F/根核上行/下行按钮 sprite | 自制（程序化像素画） | `tools/gen_chapter4_assets.py` / 2026-12-19 | CC BY-NC-SA 4.0* | 无 | Pillow 绘制；按钮 sprite 已补 grAb 偏移；无真实机构/银行标识；FZ4W1/W2/W3 为第二轮墙纸配色修正新增 |
| `game/sounds/fz_lift_start.wav`、`fz_lift_loop.wav`、`fz_lift_stop.wav`、`fz_lift_deny.wav`、`fz_root_hum.wav` | 第四章升降台启动/运行/停靠/权限不足/根核底噪 | 自制（numpy 程序化合成） | `tools/gen_chapter4_sfx.py` / 2026-12-19 | CC BY-NC-SA 4.0* | 无 | 44.1k 单声道 16-bit，已进 SNDINFO；部分入场调度留后续 |
| `game/sounds/radio/FZRADIO_4810/4811/4812/4813/4814.wav` | 第四章新周队文本占位音（权限不足/开场/到层/红门前） | 本项目 | 2026-12-19 | CC BY-NC-SA 4.0* | 无 | 44.1k 静音占位；4810/4811 已接，4812–4814 文本/SNDINFO 已写，触发调度留后续 |
| `game/flats/FZ1GRATE/FZ1CONV/FZ2GRATE/FZ2CANO/FZ3OFF/FZ4FLOOR/FZ4CEIL/FZ4L2C/FZ4L3C.png` | 美术审计：低对比地面/天花替换（钢格栅、传送带、夜市雨棚、起始舱地砖、数据核心与分楼层天花） | 自制（程序化像素画） | `tools/gen_comfort_flats.py` / 2026-12-19 | CC BY-NC-SA 4.0* | 无 | Pillow 重绘；旧版高亮青色平铺大面积重复造成视觉不适，旧 AI 图被替换的平铺在 `art/textures/fz02/base` 保留原版墙贴备份 |
| `game/textures/FZ2NEON/FZ2TARP/FZ2BRCK.png`（调色版） | 第二章霓虹墙/橙青棚布/红砖的降饱和降亮版本 | 自制（AI 生成 + 调色后处理） | 原版见 `art/textures/fz02/base`；`gen_comfort_flats.py` 从 base 非累积调色 / 2026-12-19 | CC BY-NC-SA 4.0* | 是（原版 AI） | 每次从 base 读再调色，幂等；不改构图，仅降饱和/亮度/对比 |
| `game/textures/FZ2*.png`、`game/flats/FZ2*.png` | FZ02 夜市材质 | 自制（AI 生成后无缝化/量化） | DashScope `wanx2.1-t2i-turbo` / `tools/gen_fz02_textures.py` / 2026-12-07 | CC BY-NC-SA 4.0* | 是 | 8 张 1024 底稿 → wrap 边带混合 → 128×128、48 色；成品为砖/霓虹/防水布/瓦楞钢/沥青/格栅/天花板 |
| `game/sprites/BAL1*/BAL2*/BAL7*/PUFF*/BLUD*.png` | 弹道与命中特效 | Freedoom 原帧 + 自研重上色 | Freedoom Team / 本项目 | BSD-3-Clause（底稿）+ CC BY-NC-SA 4.0*（改色） | 无 | `tools/gen_projectiles.py`；红包弹/验证码弹/话术冲击/数据碎屑/数据残渣 |
| `tools/gen_weapon_frames.py`、`tools/gen_weapon_frames_recolor.py`、`tools/gen_projectiles.py` | 生成脚本 | 自制 | 本项目 | GPL-3.0 | 无 | `gen_weapon_frames.py` 为当前原创反诈道具帧；`*_recolor.py` 仅保留为 v1.7 历史备份（不再运行）。弹道仍沿用原版时序 |
| `game/sprites/FZSHA0..M0.png`、`game/graphics/FZBRK0..5.png` | 织网人蛛网护盾/破盾碎片与屏幕叠加层 | 自制（脚本像素绘制） | 本项目 `tools/gen_weaver_shield_fx.py` | CC BY-NC-SA 4.0* | 无 | 13 帧世界内蛛网+碎片；同一 H–M 画面用于准星周围的 0.86 秒叠层；无外部图源 |
| `game/sounds/fz_shield_seal/break/resist/recover.wav` | 织网人护盾四拍短音效 | 自制（程序化合成） | 本项目 `tools/gen_weaver_shield_sfx.py` | CC BY-NC-SA 4.0* | 无 | 44.1k 单声道 0.27–0.82s；锁网/碎盾/吸收/硬直恢复四种听感可区分 |
| `art/sky/raw/SKY1..4.png`、`game/textures/SKY1..4.png` | 章节天空 | 自制（AI 生成） | Ark Seedream 5.0 Pro `doubao-seedream-5-0-pro-260628` / 2026-12-07 | CC BY-NC-SA 4.0* | 是 | 2:1 全景出图，缩到 256×128、64 色，左右 24px 交叉淡化做水平循环；提示词见 `tools/gen_sky.py` |
| `game/sounds/fz_*.wav`（门/开关/升降/传送/爆炸/受伤/成就/无线电杂音） | 通用音效 | 自制（程序化合成） | 本项目 / `tools/gen_misc_sfx.py` | CC BY-NC-SA 4.0* | 无 | numpy 合成，44.1k 单声道；覆盖引擎 `doors/*` `switches/*` 等逻辑名 |
| `game/music/title.ogg` | 音乐 | 自制（AI 辅助；v2 乐谱由本项目编写，乐器采样由本地插件渲染） | DSH Agent + anyaudio 本地 SoundFont 插件 / v2 2026-12-21 | CC BY-NC-SA 4.0* | 是 | 《净网追缉》v2：104 BPM D 小调，9轨1523音符，前奏4小节+32小节循环，83.047s，−16.1 LUFS；旧《悬置》见 git 历史。喇叭喊话候选仅试听、不进包，未登记为现役素材 |
| `game/music/ch1.ogg` | 音乐 | 自制（AI 辅助） | DSH Agent + anyaudio 0.4.2 / 2026-11-23 | CC BY-NC-SA 4.0* | 是 | 128 BPM A 小调，8 小节前奏 + 32 小节循环 |
| `game/music/ch2.ogg` | 音乐 | 自制（AI 辅助） | DSH Agent + anyaudio 0.4.2 / 2026-11-23 | CC BY-NC-SA 4.0* | 是 | 92 BPM E 小调，A16 + B16 |
| `game/music/ch3.ogg` | 音乐 | 自制（AI 辅助） | DSH Agent + anyaudio 0.4.2 / 2026-11-23 | CC BY-NC-SA 4.0* | 是 | 110 BPM C 小调，16 小节慢起 + 32 小节进行 |
| `game/music/boss.ogg` | 音乐 | 自制（AI 辅助） | DSH Agent + anyaudio 0.4.2 / 2026-11-23 | CC BY-NC-SA 4.0* | 是 | 140 BPM F 小调，8 小节进场 + 16 小节循环 |
| `art/title/cover.jpg`、`art/title/ending.jpg` | 插画源 | 自制（AI 生成） | Ark Seedream 5.0 `doubao-seedream-5-0-260128` / 2026-11-23 | CC BY-NC-SA 4.0* | 是 | 标题与终章插画底稿，提示词见下 |
| `game/graphics/TITLEPIC.png`、`FZENDPIC.png` | 标题 / 终章图 | 上述插画 + 脚本叠字 | 同左 + `tools/gen_title.py` | CC BY-NC-SA 4.0* | 是 | 中文标题、压暗、降色数由脚本完成 |
| `art/intro/raw/FZINTRO1..4.png`、`game/graphics/FZINTRO1..4.png` | 开场说明插画 | 自制（AI 生成） | Ark Seedream 5.0 Pro `doubao-seedream-5-0-pro-260628` / **2026-12-19 重绘第一章** | CC BY-NC-SA 4.0* | 是 | 2048×1152 底稿；`tools/gen_intro.py` 缩到 320×180、48 色。画面无文字，中文由 `fz_ui.zs` 叠字；提示词见脚本 PAGES（雨夜小陈、立体分拣大厅、补光灯晒单舞台、行动谱式剖面全景） |
| `art/recap/raw/FZBKGRD.png`、`game/graphics/FZBKGRD1..4.png` | 章末卷宗底图 | 自制（AI 生成） | Ark Seedream 5.0 Pro `doubao-seedream-5-0-pro-260628` / 2026-12-06；2026-12-21 二版提亮 | CC BY-NC-SA 4.0* | 是 | 案件卷宗桌面；`tools/gen_recap_bg.py` 缩到 1280×720，gamma 0.58 提亮/饱和度1.12/轻章节染色各出一版。文字全部由 `fz_recap.zs` 叠字 |
| `game/sprites/FZHTA0..D0.png` | 怪物非血腥受击碎片（16×16四帧） | 自制（脚本逐像素绘制） | 本项目 `tools/gen_hit_feedback.py` | CC BY-NC-SA 4.0* | 无 | 青白/琥珀坏点像素；`FZDataChip` 由八类敌人 `BloodType` 引用，替代 `BLUD` 血滴；中心锚点 (8,8) |
| `art/portrait/raw/FZPORTRAIT.png`、`game/graphics/FZPORT.png` | 周队头像 | 自制（AI 生成） | Ark Seedream 5.0 Pro `doubao-seedream-5-0-pro-260628` / 2026-12-06 | CC BY-NC-SA 4.0* | 是 | 48×48、28 色像素头像；`tools/gen_portrait.py` 裁切/降采样/量化 |
| `game/sounds/radio/FZRADIO_*.wav`、`SNDINFO` 无线电段 | 无线电（现为真人录音；早年 TTS 占位已在 2026-12-13 同名替换） | 项目组录制 / 早期系统语音合成占位 | 本项目 / Microsoft Huihui · Windows SAPI（早期占位） | 自制；早期占位素材不再分发 | 否 | `tools/gen_radio_voice.py` 只补缺；真人录音由 `tools/import_voice.py --radio` 入库 |
| `game/graphics/FZCRED1.png`、`FZCRED2.png`、`FZCASTBG.png` | 轮播页 / 巡礼底图 | 自制（纯脚本绘制） | 本项目 | CC BY-NC-SA 4.0* | 无 | `tools/gen_title.py` 生成，无 AI 插画 |
| `game/graphics/FZSELECT.png` | 难度菜单光标 | 自制（纯脚本绘制） | 本项目 | CC BY-NC-SA 4.0* | 无 | `tools/gen_menu_cursor.py` 画放大镜，16×16 放大 2 倍 |
| `docs/玩法与剧情.md` 等 | 文案 | 自制 | 本项目 | CC BY-NC-SA 4.0* | 无 | 发布前需宣传口径审校 |

\* 内容授权待单位确认，确认后请更新此表与根目录 `LICENSE`。

### 标题插画的 AI 登记

| 项 | 内容 |
|---|---|
| 模型 / 工具 | 火山方舟 Ark，Seedream 5.0（`doubao-seedream-5-0-260128`），2560×1440 |
| 日期 | 2026-11-23 |
| 提示词摘要 | 封面（第二版，采用）："像素风厚涂，深蓝黑数据空间，反诈特勤队队员背影（深色战术制服、反光条、臂章），面对一整面悬浮聊天窗口墙——刷单群/红包/转账/二维码的抽象图形，部分窗口伸出黑色的手与剪影，地面发光网格与数据碎片，冷蓝主调、青绿与品红点缀，上方留白给标题，不要文字/logo"；终章（第二版）："数据空间崩塌，聊天窗口碎裂成像素，六道妖魔剪影消散，三枚证据碎片聚拢，深蓝过渡到破晓青，上下留暗部给文字" |
| 人工修改 | 裁切为 16:9、左上/底部压暗、降色数到 56 色保住像素块面；中文标题、章节名、"按 ENTER"、96110、操作提示全部由 `tools/gen_title.py` 用 Fusion Pixel 字体叠加，未使用模型生成文字 |

### 章节天空的 AI 登记

| 项 | 内容 |
|---|---|
| 模型 / 工具 | 火山方舟 Ark，Seedream 5.0 Pro（`doubao-seedream-5-0-pro-260628`），2048×1024 |
| 日期 | 2026-12-07 |
| 提示词摘要 | SKY1 数据空间/聊天窗口/红包雨；SKY2 霓虹夜市雨夜；SKY3 假公检法大楼黄昏/探照灯；SKY4 金黑资金核心/屏幕脸；统一像素画、2:1 全景、水平循环、不要文字 |
| 人工修改 | 缩到 256×128、64 色；左右各 24px 交叉淡化消除接缝 |
### 周队头像的 AI 登记

| 项 | 内容 |
|---|---|
| 模型 / 工具 | 火山方舟 Ark，Seedream 5.0 Pro（`doubao-seedream-5-0-pro-260628`），1024×1024 |
| 日期 | 2026-12-06 |
| 提示词摘要 | "像素画，16-bit 游戏头像，48x48 像素风格，扁平色块、清晰像素颗粒、有限 16 色调色板；52 岁中国男性刑警，短发、鬓角微白，深蓝黑战术夹克、反光条、悬臂麦克风耳机，正面半身，深蓝黑背景，不要文字" |
| 人工修改 | 居中裁切、缩到 48×48、量化到 28 色（不抖动）；HUD 以 34×34 绘制，保持像素块面 |
### 章末卷宗底图的 AI 登记

| 项 | 内容 |
|---|---|
| 模型 / 工具 | 火山方舟 Ark，Seedream 5.0 Pro（`doubao-seedream-5-0-pro-260628`），2048×1152 |
| 日期 | 2026-12-06 |
| 提示词摘要 | "深蓝黑刑警案件卷宗桌面，摊开的档案夹、打印的转账流水与聊天记录（纸上只有抽象灰色条块）、红线绳与图钉连成证据链、右侧冷蓝数据终端、左侧暖橙台灯；中央留暗部给统计文字；不要任何可读文字/字母/数字/logo"；完整提示词见 `tools/gen_recap_bg.py` |
| 人工修改 | 缩到 1280×720，与深蓝黑底色混合 35% 压暗，再按三章强调色（青蓝/琥珀/品红）各染 9%；中文标题、分数、评级、明细、提示全部由 `fz_recap.zs` 用 Fusion Pixel 字体叠加 |
### 开场说明插画的 AI 登记

| 项 | 内容 |
|---|---|
| 模型 / 工具 | 火山方舟 Ark，Seedream 5.0 Pro（`doubao-seedream-5-0-pro-260628`），2048×1152 |
| 日期 | 2026-12-06 |
| 提示词摘要 | 四页：①雨夜出租屋，学生被手机冷光照着，身后悬浮聊天窗口伸出黑手；②战术制服队员背影站在数据隧道入口；③戴战术手套的手伸向终端，上方三块抽象选择面板，阴影里潜伏红眼妖魔；④巨大妖魔剪影碎裂成像素，身后红色锁门打开，三枚绿色证据碎片指向门口。统一像素风厚涂、冷蓝主调、上下留暗部、禁止文字/logo（完整提示词见 `tools/gen_intro.py`） |
| 人工修改 | 按页裁成 16:9、LANCZOS 缩到 320×180、中位切分量化为 48 色（不抖动）；中文标题、正文、页码、操作提示全部由 `fz_ui.zs` 用 Fusion Pixel 字体叠加，模型未生成任何可读文字 |

### 音乐素材的 AI 登记

| 项 | 内容 |
|---|---|
| 模型 / 工具 | DeepSeek Harness Agent 编谱；anyaudio 0.4.2 用本地 SoundFont（GeneralUser GS，GeneralUser GS License v2.0）渲染成音频；ffmpeg 做循环折叠后的 OGG 封装 |
| 日期 | 2026-11-23 |
| 提示词摘要 | "按音乐 brief 做五首：标题+三章+Boss，工业暗黑底子、中国乐器点缀、能无缝循环、不抢枪声" |
| 人工修改 | 调式、BPM、配器、段落结构、循环点由人根据 brief 指定；逐轨电平按角色目标标定；接缝不干净的曲子用 30 ms 交叉淡化处理 |
| 版权说明 | 旋律、和声、编排全部为本次原创，未使用任何第三方采样或既有曲目的旋律；音源只在本机渲染，不随包分发 |

## 模板（新增素材时复制）

```
| 文件名 | 类型 | 来源 | 作者/工具 | 许可证 | AI 参与 | 备注 |
| assets_src/blender/enemy_scammer.blend | 3D 源文件 | 自制 | 张三 | CC BY-NC-SA 4.0 | 无 | |
| assets_src/textures/wall_office.png | 贴图 | AI 辅助 | SDXL / 2026-11-20 | 自制 | 是（提示词见下） | 人工修整 60% |
```

AI 登记需额外写明：模型名、日期、提示词摘要、人工修改内容。


### 新武器拾取图的 AI 登记

| 项 | 内容 |
|---|---|
| 模型 / 工具 | 阿里云 DashScope `wanx2.1-t2i-turbo`，1024×1024（Ark Seedream 端点本轮返回 ClosedEndpoint） |
| 日期 | 2026-12-07 |
| 提示词摘要 | 连环举报：三管反诈机枪侧视、枪灰、橙警示条、青数据条、红枪口灯、纯白底、平涂、1px 描边、无文字；净网脉冲：青灰能量步枪、青绿能量芯、铜线圈、纯白底；净网能量：青绿电池单体/四联包 |
| 人工修改 | 白底抠图 → 缩到 Freedoom 原画布（MGUN 50×25 / PLAS 51×16 / CELL 19×12 / CELP 32×20）→ 8 色量化 → 重画 1px 描边；生成/处理脚本在 `D:\Project\音乐美术生成\pixelpipe\gen_weapon_pickups.py` |
| 备注 | 第一人称帧没有采用 AI image-edit：会退化成渐变圆顶并改坏手/枪关系，最终用 IWAD 骨架重皮 |

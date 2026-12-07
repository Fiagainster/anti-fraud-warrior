# 反诈战士

基于 Doom 引擎（UZDoom 5.0.3 + Freedoom）的公安反诈宣传游戏。

开源仓库：<https://github.com/Fiagainster/anti-fraud-warrior>（GPL-3.0）
**当前状态：v0.7（R4 收口）三章演示可玩，已出交付包** —— 刷单深渊 / 装备黑市 / 警服幻影。

## 交付包

```
dist/fanzha-demo-v0.7.zip        ← 发给别人玩这个（56 MB）
dist/fanzha-demo-v0.7/           ← 解压即玩的目录
  run.bat                        ← 双击启动
  README.txt                     ← 玩家说明（操作/流程/许可）
```

包内自带引擎、IWAD、地图、配置与许可文件，**不依赖本仓库**。
打包命令：`python tools\make_dist.py`（会先重生成地图与 PK3）。

**交付包必须重出，否则你玩的是旧版。** 这里踩过一次真实的坑：改完代码只跑了
测试、没跑 `make_dist.py`，`dist/` 里还是九小时前的 PK3 和地图，于是"所有修复
都没生效"。为了避免再犯，版本号写进了窗口标题（`game/gameinfo/GAMEINFO` 的
`STARTUPTITLE`）：**标题栏显示 v0.7 才是新构建**，看不到版本号就是旧包。

**人工待办**（配音、试玩、反诈口径审校、素材授权）集中在
**[docs/人工待办.md](docs/人工待办.md)**；周队 54 条真人配音是当前最优先的人工项。

## 团队协作（开发入口）

新同学从 **[docs/协作/README.md](docs/协作/README.md)** 开始：

```powershell
python tools\doctor.py                 # 环境自检（缺什么会告诉你）
python tools\fetch_vendor.py status    # 校验引擎/IWAD/字体（大文件不入库）
python tools\build.py                  # 缺地图/字体会自动生成
python tools\fz_ctl.py check           # 编译预检
```

- 角色手册：美术 / 地图 / 程序 / 剧情 / 音频（`docs/协作/角色-*.md`）
- 仓库与分支、资源命名、构建验收、授权与 AI 合规：`docs/协作/`
- 系统结构与"新增一章要动哪些文件"：`docs/架构与扩展.md`

## 本仓库内一键游玩

```powershell
python tools\build.py   # 打包（已预构建，可直接跳过）
run.bat                 # 双击启动
```

`config/uzdoom.cfg` 是**只读模板**（在 git 里）。`run.bat` 首次启动会把它复制成
`build/uzdoom.cfg`，引擎只改写后者——否则每次退出都会把窗口位置、时间戳回写进
仓库，`git status` 永远是脏的。想恢复默认按键/画面设置：删掉 `build/uzdoom.cfg`
再启动。

游戏内：新游戏第一次进第一章会先播 4 页**开场说明**（回车翻页、ESC 跳过），
之后可在「设置 → 行动档案」回看。走近闪烁的**数据终端**自动弹出抉择菜单
（↑↓ 选择，回车确认，ESC 走开；**三个选项每次随机排序**，光标起始位置也随机），
**集齐 3 件证据 + 答对本章两道抉择**（HUD 右下出现红字「红卡」）后到审判门按 E：
门升起并保持敞开，走进去击败幕后主谋，走到出口（绿色开关墙前的小间）即结算本章。
出口后是自制的**章末卷宗**：反诈知识分 + 评级 + 抉择/证据/清剿/阵亡明细，
答错的题会把正确选项抄在卷宗上；**按回车进入下一章**。
主菜单的「设置」是自家的中文菜单，含灵敏度、视野、晃屏、音量和**一键防晕眩**。
**周队会接管引导**：进图、靠近终端、答对/答错、拿红卡、警惕值过低都会在
底部半透明字幕里说话，按 **R** 重播上一条；中间不再刷“简报/提示”三条横幅。
主菜单 →「行动档案」可翻**图鉴**（人物/妖魔/装备/骗术）、**20 项成就**与
**行动简报**；成就解锁时右上角会滑入一个金边弹窗。
**R3 换皮**：手枪/霰弹按原版构图重皮（枪灰 + 橙色警示条 + 青色数据条 +
深蓝战术手套）；弹道改成红包弹/验证码弹/话术冲击/数据碎屑；四个章节天空、
门/开关/升降/传送/爆炸/受伤/成就音效全部自制；标题页不再播 Freedoom 演示。
**R4 地图**：三章换成钥匙链结构——露天广场 → 蓝区/黄区/红区 → 审判门 → Boss；
三道必经终端分别给蓝/黄/红卡，另有一道隐藏终端和隐藏区；HUD 写 `抉择 x/3`。
**ESC 需要按住约 2 秒**才能稳定打开主菜单（UZDoom 的按键重复机制会吞短按，
已实测确认；配置文件里已写入 `Escape=menu_main`）。

**敌人会说话**：六种怪各有自己的中文台词（发现你、挨打、倒下），真人录音，
18 条在 `game/sounds/voice/`。但**不是每只怪每次都开口**——数量多的三类
（刷手/跑分马仔/黄牛）登场白是「8 秒冷却 + 39% 概率」，受击不挂；死亡一律
「全局 5 秒一句」，一枪打碎三只只留一句。规则见 `docs/配音设计.md` §8.3。

## 三章内容

| 章 | 骗术 | 抉择点 | Boss |
|---|---|---|---|
| 第一章：刷单深渊 | 刷单返利 | 垫付 299？共享屏幕？ | 群主"闪电哥" |
| 第二章：装备黑市 | 游戏交易诈骗 | 微信直转？钓鱼链接？ | 黑市商人"暗影" |
| 第三章：警服幻影 | 冒充公检法 | 安全账户？协查 APP？ | 影子会长 |

选错抉择会扣警惕值并引来妖魔伏击，选对得防骗盾 +10 与一道进度（HUD 上写 `抉择 x/2`）。
**每章只有两个抉择终端**，所以分母是 2；第三件事是打死本章主谋、取走主谋证据，
由 HUD 那行目标文字表达（`击败暗影商人` → `前往出口结案`）。
**红卡需要两个条件同时满足**：证据碎片集齐 3 件（3 个证据箱正好凑满，得全捡），
并且本章两道抉择都答对——只捡箱子不答题，HUD 会显示 `证据 3/3` 但**不发红卡**,
审判门不开，同时弹出提示让你回终端重答。这样反诈题才有否决权，而不是"捡箱子就能过"。
**证据只由证据箱提供**，答对抉择只给防骗盾和进度：三箱↔三片一一对应，
地上不会出现"已经满了所以按不动"的死道具（以前答对也发证据，于是答对两题 +
捡一箱就凑满，剩下两箱永远捡不起来）。
**出口也是把门的**：本章的幕后主谋还活着时按出口开关不会有任何反应，只弹一句
"案子还没结"——想结案必须真的打赢 Boss、取走掉落的主谋证据。Boss 一旦倒下
（哪怕证据还没来得及捡）出口就解锁，不会因为掉落物被尸体顶飞而卡死。
**答错不会卡关**：终端在答错后不退休，冷却 4 秒走开再靠近就重新弹菜单，
代价是掉警惕值 + 伏击；`fz_ctl retry` 场景实测了这条路径（错一次 → 重答 → 开门）。
章节衔接：出口 → 卷宗结算 → 回车 → 下一章；第三章出口直接进结局巡礼
（引擎在“没有下一张图”时不走 statscreen，第四章接上后第三章也会先出卷宗）。
抉择菜单从两项改成**三项**：一个正确项 + 一个明显错误项 + 一个“看似稳妥的折中项”，
三项每次随机排序、光标也随机起手——**回车不再等于答对**，必须真的读懂话术。
自动化的 `fz_autoanswer 1/2/3` 仍按语义作答（正确项 / 错误项 / 先错后对），
不受屏幕顺序影响。

## 自动化接管（我自己玩 + 验证用的回路）

```powershell
python tools\fz_ctl.py static        # 静态逻辑测试 + 几何审计（不启动引擎，全过才算过）
python tools\fz_ctl.py check         # 只做脚本编译预检（无窗口、无弹窗）
python tools\fz_ctl.py tour          # 第一章全程：走位/证据/两道抉择门
python tools\fz_ctl.py gate          # 只到第一道终端并作答
python tools\fz_ctl.py menu          # 只展示抉择菜单（不作答，拍排版）
python tools\fz_ctl.py esc           # ESC 主菜单开合（长按 2 秒）
python tools\fz_ctl.py chapter FZ02  # 单章全流程（FZ01 / FZ02 / FZ03 任选）
python tools\fz_ctl.py lock          # 反例：全答错但捡满证据 → 审判门必须打不开
python tools\fz_ctl.py retry         # 正例：第一题答错 → 回终端重答 → 照样开门
python tools\fz_ctl.py boss          # Boss 死亡 → 主谋证据 → 抉择 2/2 → 出口
python tools\fz_ctl.py bosslock FZ03 # 反例：Boss 活着时按出口 → 必须没反应
python tools\fz_ctl.py full          # 三章马拉松（战斗/过场/换关）
```

组成：
- `tools/fz_ctl.py` —— 编排：构建 → 预检 → 启动 → 驱动 → 截图 → 断言
- `tools/test_game_logic.py` —— 静态测试：解析三张 WAD 的 THINGS/LINEDEFS/SECTORS、
  MAPINFO 换关链、ZScript 源码，不需要引擎就能拦住"终端编号错、门锁死、
  空气墙"这类问题（`fz_ctl static` 转调它）
- `tools/audit_maps.py` —— 几何审计：扇区边界闭合性（不闭合 = 黑洞/能看穿）、
  同侧叠面（闪面）、两面条高度缝缺贴图（透视带）、物件落点（卡在墙里）、
  扇区重叠、净空。每项都对应一种玩家能看见的症状，三章都必须 0 条；
  `fz_ctl static` 会把它一起跑，有问题就返回非零。单跑：`python tools\audit_maps.py FZ02`
- `tools/dump_sector.py` —— 审计的配套工具：打印某个扇区的入度/出度不平衡顶点
  和全部边，用来定位"缺口到底缺在哪个角"
- `tools/winbot.py` —— 真实键鼠注入（SendInput 扫描码）+ 窗口截图（DPI 感知，
  按 **进程 PID** 锁定本脚本启动的窗口，绝不误操作玩家自己的窗口）
- `tools/testhooks/bot/` —— 引擎内路线机器人（真实物理走位、卡点/实体探针、
  菜单内自动作答 cvar、侧移避障）+ 引擎截图

断言口径（`fz_ctl` 的 `report()`）：每章必须
物件生成 4 终端（3 必经 + 1 隐藏）/3 证据/1 简报 → 起点状态干净（ev/red/st 全 0）→
三道必经抉择都弹且作答 → 走到审判门（wp22，正例要求 ev=3 red=1）→ 门开进 Boss
房（wp23）→ 出口生效（越过出口线后关卡结束）。
`lock` 反例不看机器人超时，而看**第一题答错后没有蓝卡时，引擎自己打印的
`Blue key needed for this door.`**：那是门确实锁着的第一手证据
（机器人卡住可能只是被怪挡住）。

清理时也只按**可执行文件路径**匹配 `_staging/fztest/uzdoom.exe`，不会像
`taskkill /IM uzdoom.exe` 那样把你正在玩的游戏一起关掉。

预检用 `-errorlog` 的 batchrun 模式：脚本/MAPINFO 编译错误直接打印并退出
（返回码 1337），**不会弹出阻塞式错误窗口**。

最近一次全套结果（2026-12-07，R4 收口后）：
`static` **341/341 + 几何审计三章各 0 条**、`chapter FZ01/FZ02/FZ03` 各 **13/13**、
`lock` **9/9**、`retry` **9/9**、`boss` **14/14**、`bosslock FZ03` **7/7**、
`full` **30/30**（三章连跑，卷宗结算已接管，靠 Enter 推进）、`check` PASS。

### 自动化里踩过的坑（别重新踩）

- **出口把门不能用 UDMF 里的 special 编号**：地图是 `namespace = "ZDoomTranslated"`，
  装载时走 xlat 翻译表，`xlat/base.txt` 里 `11 = USE, Exit_Normal (0)` 会把
  `Line.special` 改写成引擎内部编号（`Exit_Normal = 243`，`Exit_Secret = 244`）。
  照字面的 11/52 去比，`WorldLinePreActivated` 一次都不会命中——钩子写了等于没写。
  闸门必须比 `Exit_Normal` / `Exit_Secret` 这两个常量。
- **否决激活只有 `WorldLinePreActivated` 一个钩子**：`WorldLineActivated` 是事后
  通知，改不了结果；`WorldEvent.ShouldActivate = false` 会让引擎在
  `P_ExecuteSpecial` 之前就 `return false`（`playsim/p_spec.cpp`），连门锁检查
  都省了。
- **终端 ednum 必须查表**：`gen_maps.py` 里 `3920 + (gate_a - 11)` 这种算术会让
  第二章生成 3930/3931（证据箱/主谋证据）、第三章 3940/3941（未注册，被引擎静默
  丢弃）——表现就是"第二关走到头要钥匙但没有""第三关没法验证"。现在用
  `GATE_EDNUM` 显式映射 + 生成期 `check_things()` 断言。
- **换关会继承背包**：自定义令牌随 `ObtainInventory` 带到下一章，导致下一章终端
  自认"已答过"直接关闭、门要么天然开要么永远锁死。已在 `WorldLoaded` 里
  `ClearChapterState()` 清零（读档不触发，对存档安全）。
- **一个上限道具配多个来源 = 地上留一堆捡不动的死道具**：证据上限 3，而来源曾经
  有 3 个箱子 + 2 道答对奖励，于是"答对两题 + 捡一箱"就满了，剩下两箱永远捡不
  起来（玩家报的"有些道具满了就捡不了了"）。现在证据只由三个箱子提供，箱子与
  碎片一一对应，`Grant()` 只负责判定而不负责给分（答题后走 `Recheck()` 复核）。
- **`CHAN_VOICE` 挡不住叠音**：它是每个 actor 自己的通道，只保证同一只怪的两句话不重叠；十只怪照样十条一起播。真要限并发得用 SNDINFO 的 `$limit <名字> <路数> [<距离>]`，再配上玩家身上的冷却令牌（`FZVoiceCoolBase`）。
- **`A_XScream` 不播 `DeathSound`**：怪物被霰弹/爆炸打成碎块时走 `XDeath`，那里调的是 `A_XScream`，播的是 IWAD 的 `misc/gibbed`（源码 `actor.zs` 可直接看到）。只改 `DeathSound` 的话，被打碎的怪还是会响原版声音——必须把 `XDeath` 里的动作一起换掉。
- **短句上 `loudnorm` 不可靠**：2 秒以内的语音，linear 模式不敢给增益（同峰值下响度能差 6 dB），dynamic 模式又忽轻忽重。用 `speechnorm=p=0.8:e=8:c=4:r=0.001` 一次拉平，再只降不升地补增益；`tools/import_voice.py` 就是这么做的。
- **横幅文案每行最多 17 个全角字**：`DrawMessages()` 是在 4:3 画布里居中画的，一行 18 个全角字就会两头被裁（玩家看到的是断句）。所有 `MsgText` 的行都按「全角=1、ASCII=0.5」算过，别再写长句；`tools/check_charset.py` 只管字符是否在字体里，管不了宽度。
- **合成控制台按键进不去**：`~`/Esc 的 SendInput 事件在这里到不了 SDL raw input，
  所以测试不依赖 `kill monsters`/`god`，改用引擎内 cvar 接缝。
- **带怪跑图的三个必踩点**：弹药会打光（`fz_bot_ammo` 补弹）、怪物会把机器人顶出
  凹室口（卡三次同点自动回退到洞口重进）、贴脸伤害能一 tic 打死（`fz_bot_god`
  续无敌）。这三条只在 `full` 这种连续带怪场景才会同时触发。


## 截图

| 标题页 | 抉择菜单 |
|---|---|
| ![标题页](docs/images/title.png) | ![抉择菜单](docs/images/chapter1-gate.png) |

| 竞技场与 HUD | Boss 战 |
|---|---|
| ![第一章 HUD](docs/images/chapter1-hud.png) | ![Boss 战](docs/images/chapter1-boss.png) |

## 目录

| 目录 | 用途 |
|---|---|
| `game/` | PK3 工程：ZScript、UDMF 地图、字体、图形（含 `sprites/`、`sounds/`）、语言表 |
| `config/` | 配置**模板**（绑定/分辨率/语言），勿手写精简版；引擎改写的是 `build/uzdoom.cfg` |
| `assets_src/` | 美术/音频/手工地图**源文件**（LFS），含 CREDITS 登记 |
| `tools/` | 地图/字体生成、构建、打包、测试、几何审计、环境自检 |
| `tools/testhooks/` | 自动化测试钩子（与正式内容隔离） |
| `vendor/` | UZDoom/Freedoom/字体；只提交 `manifest.json`，用 `fetch_vendor.py` 导入 |
| `source/` | 参考源码：1997 DOOM、UZDoom trunk、Freedoom、字体 |
| `dist/` | 交付包（zip + 解压目录） |
| `docs/` | 方案、剧情设定稿、验收清单、截图 |

## 已踩过的坑（重要留档）

1. **.bat 不能写中文**（cmd 用 GBK 解析，UTF-8 中文破坏解析）。
2. **模糊根因**：Windows 125% DPI 全屏被 DWM 拉伸 + 默认纹理过滤。
   对策：窗口模式 + `gl_texture_filter 0`；截图工具必须声明 DPI 感知。
3. **主菜单是图片补丁**（M_NGAME 等），语言表翻不到 → 中文 PNG 覆盖。
4. **调色板 translation 压暗真彩字体** → HUD 用预着色字体 + CR_UNTRANSLATED。
5. **ZScript 作用域**：EventHandler 默认 play，UiTick 是 ui，跨域赋值 =
   "Expression must be a modifiable value"。ui 侧状态用 `ui` 字段。
6. **顶层自由函数不存在**：函数必须挂在类里（static play 方法）。
7. **struct 赋值/返回未实现** → 用 primitive switch 函数替代 struct 传值。
8. **地图必须打成 PWAD 磁盘文件**（PK3 内散装 `maps/xxx.map` 在 5.0.3 启动即
   Access Violation 读 `0x8`；`maps/xxx.wad` 名字查找也不可靠）。UDMF 本身没问题，
   装进 WAD 的 `TEXTMAP` lump 就行。
9. **WAD 目录条目顺序**：filepos 在前、size 在后，写反 = 加载即崩。
10. **纹理/扁平名必须 NUL 填充**（空格填充 → 查不到 → 棋盘格）。
11. **THINGS 的 type 按有符号 16 位读**：ednum > 32767 变负数，物件被当
    "Unknown type" 丢弃（自定义编号请用 3920-3932 这类 <32768 的值）。
12. **THINGS 的 options 位 16 = 仅多人**：写成 7|16 会让单机下所有物品消失。
13. **`level.CreateActorIterator(0)` 是空迭代器**（源码里 id==0 直接返回 null）；
    要遍历实体请给 TID 或用 `ThinkerIterator.Create('Actor')`。
14. **矩形房间边界只能画一次**：重复调用 rect_walls 会把先前留的门洞重新封死
    （表现为"空气墙"）；所有 gap 必须一次给全。
15. **凹室必须在主房间之外**、与主房间共享边线；扇区空间重叠会毁掉 BSP。
16. **自定义 -config 会清空默认绑定**：引擎先 `C_SetDefaultBindings()` 再
    `UnbindAll()`，配置文件里没写的键全部失效（我们曾因此丢掉 ESC 和 ` 键）。
    正式配置必须包含完整绑定；本作已加 `Escape=menu_main`、`` `=toggleconsole ``。
17. **ESC 要长按约 2 秒**（短按被按键重复机制吞掉）。
18. **截图/按键必须按 PID 锁定自己启动的窗口**：否则会抓到玩家自己的
    uzdoom 窗口，把按键打进玩家游戏里。
19. **`-logfile` 偶发不落盘**；自动化以引擎内截图 + stdout 重定向为准。
20. **门的三个坑**：special 26/27/28 是蓝/黄/红 **DR**（会自动关上），
    31/32/33 才是对应的 **D1**（开一次常开）；门面图形必须放在 sidedef 的
    **upper** 纹理（放 middle 会透明，看起来像空气墙）；双面门扇线**不能**
    带 ML_BLOCKING(1)，否则门开了也永远走不过去。
21. **Vulkan 管线缓存损坏**（强杀进程残留）→ 随机 Access Violation；
    删除 `%LOCALAPPDATA%\doom\uzdoom\vulkanpipelinecache` 即愈。
22. **`build.py` 曾只打包 `zscript/fonts/graphics`**，`sprites/`、`sounds/` 被
    默默漏掉——美术把 PNG 放进 `game/sprites/` 却看不见效果，且没有任何报错。
    已修（现在五个目录都打）。加新资源目录时记得同步这份清单。

## 许可

- 本仓库代码与自制内容：**GPL-3.0**（见 [LICENSE](LICENSE)）
- 第三方组件（UZDoom / Freedoom / Fusion Pixel）许可见交付包 `LICENSES/`
  与 [docs/协作/素材授权与AI合规.md](docs/协作/素材授权与AI合规.md)

## 已知行为（不是崩溃）

- **标题页与轮播页已是自家的**：雨夜封面 → 两页介绍（三章 / 反诈提示）→ 之后仍会播
  IWAD 自带的 DEMO1–3 回放。要连回放也换成自己的，得录 3 段 demo 覆盖同名 lump（下一轮）。
  按任意键可跳过回放回标题。
- 通关第三章后是自家结局：六个敌人逐个登场（按使用键让当前这只倒下），最后一张终章图，
  按键回标题；中途想走可以 ESC 开菜单。详见 `docs/标题与片尾设计.md`。
- 单集演示：标题按回车后只有一个章节，引擎会自动跳过章节选择，直接到难度菜单。

## 已知待办

- [x] 敌人 / 武器 sprite —— 6 套骨架各 13 帧、2 把武器 9 帧已全部自研
      （锚点规则见 `docs/角色美术设计.md` §2.1）
- [x] 三个流程必经物件（终端 / 证据箱 / 主谋证据）—— 占位图已落地并接线，
      等正式美术按同名覆盖（步骤见 `docs/协作/角色-美术.md`）
- [x] 音效第一批 —— 12 个自制音效（武器 2、拾取 4、门禁/警报 3、菜单 3），
      逻辑名见 `game/sndinfo/SNDINFO`，设计见 `docs/音频设计.md`
- [x] 五首自制配乐 —— 标题 + 三章 + Boss，OGG q5 / −16 LUFS / 采样级循环点，
      接在 `MAPINFO` 与 `gameinfo.titleMusic` 上，规格见 `docs/音频设计.md` §4.1
- [x] 敌人配音 —— 2026-12-06 已换成 18 条中文真人录音，六种怪不再有原版怪叫；
      密度规则与调法见 `docs/配音设计.md` §8.3
- [x] 弹药 / 护甲 / 血包 / 拾取武器 —— 2026-11-22 已换成自绘、按原版画布覆盖同名 lump
      （`CLIP` `SHEL` `ARM1` `MEDI` `STIM` `BPAK` `BKEY`）
- [ ] 玩家手持武器仍是 Freedoom 原版帧（`PISG*` / `SHTG*`），设计稿见
      `docs/角色美术设计.md` §4.2；重画骨架参考 `tools/weapon_ref.py`
- [ ] 三章地图差异化（目前共用同一套房间布局，仅换材质与敌人）；
      走 `gen_maps.py` 参数化，不换手工地图（理由见 `docs/协作/角色-地图.md`）
- [x] 抉择三项随机排序 + 随机起手光标（R1，2026-12-06）
- [x] 章末卷宗结算（评分 / 评级 / 复盘，背景图 FZBKGRD1-3）
- [x] 中文设置菜单（含一键防晕眩）与 4 页开场说明（R1，2026-12-06）
- [ ] 抉择菜单的鼠标点击（当前键盘 ↑↓/回车/ESC）
- [ ] 选项子菜单的个别英文残留（引擎语言表补翻）
- [x] 机器人"被怪堵住"导致的 `full` 偶发卡死 —— 2026-12-06 修了两个脆点
      （换图后驱动丢失按住开火、被怪挤偏后路过终端没碰到），`full` 30/30

**配音改做**：不做对话系统，只做 6 个敌人发现 / 受伤 / 死亡的三句短句，直接挂
`SeeSound` / `PainSound` / `DeathSound`，不需要脚本逻辑。声线、台词与录音规范见
`docs/音频设计.md` §5。

## 下一步

按玩家感知强度排，详细口径见 **[docs/下一步.md](docs/下一步.md)**：

1. **配音**（P2）：先录刷单业务员的 3 条试音，接入 FZ01 实机确认，再铺开 6 个角色；
   暂时找不到人可用中文 TTS 占位。
2. **剩下的 5 个道具图**（P3）：弹夹 / 霰弹 / 防骗盾 / 警惕值 / 简报，不阻塞试玩。
3. Boss 关：`boss.ogg` 已经做好，等 Boss 房做成独立地图后写进它的 `Music =`。
4. 用交付包做一轮真实玩家试玩（重点：抉择文案是否好读、难度曲线）。
5. 三章地图差异化：`gen_maps.py` 参数化，不上 UDB。

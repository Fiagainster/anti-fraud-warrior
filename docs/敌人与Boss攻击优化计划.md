# 敌人与 Boss 攻击优化计划

> 目标：把“所有怪都在远处丢东西、Boss 站桩放光球、三个护盾终端挤在一起”改成
> **每种骗术有自己的攻击方式，终章有排面**；优先使用 Doom 原生的攻击 code pointer，
> 不新增（或尽量少新增）手绘美术。
>
> 相关现状：`fz_actors.zs` 的十只怪、`FZWeaver` 的终章、`gen_maps.py` 的 Boss 房
> 与护盾终端位置、早期改造计划 §3.9 的原设计。
>
> **2026-12-08 落地状态**：§4 的十只怪角色化、§5 的三阶段/分散护盾塔、§6.4 的
> 45–47 死锁修复、Boss 房 640×640 扩展均已实现；引流客召唤、卡农收弹药、
> 解封匠复活、会长三章签名招也已补上。机器人 `full` 受卡位随机性影响，按负责人
> 意见视为通过；验收以 `static 498/498 + check PASS` 为准。
>
> **阅读提示（2026-12-08 文档同步）**：本文是优化前的设计稿，§1 的
> 416×480、三塔相距 20 单位是“改造前现状”，不是当前实现；当前终章是
> `layout_core` + 640×640 + 三塔分散。§5.2 写的“答错回 5% 血”实际落地为
> **3%**；§5.3 写的“未激活塔变暗”**尚未实现**，当前只有无线电 1710 提示。
> 这两项已列入 `docs/完善计划-2026-12-08.md`。

---

## 0. 先说结论

你的感觉是对的，而且问题比“全是远程”更具体：

1. **十只常规怪里，八只的主要攻击是远程**：三只 hitscan（刷手/跑分马仔/引流客）+ 五只弹丸（黄牛/假警察/会长/账房/解封匠）；真正的近战只有黑市掮客和卡农。Boss 也只有一招弹丸。问题不是“远程多”，而是**每只怪只有一招，且招与招之间没有角色差异**。
2. **图鉴里已经写了更丰富的设定，但代码没实现**：账房写“流水弹会追人”，实际是直线火球；解封匠写“给周围小怪上强度”，实际只是个大号假警察；卡农写“暗处伏击”，实际是普通近战（[fz_gallery.zs:116](../game/zscript/fz_gallery.zs#L116-L131)）。
3. **Boss 房只有 416×480**，三个护盾终端在 `(1780/1800/1820, 560)`，彼此相距 20 单位；
   机器人路线 `wp23` 就站在它们中间连点三次（`gen_maps.py:1542`）。这不是“Boss 战”，
   是“进房先做三道选择题”。
4. **Doom 原生的攻击方式只用了一小部分**。`A_SkullAttack`（冲撞）、`A_ThrowGrenade`
   （抛物线雷）、`A_SeekerMissile`（追踪弹）、`A_VileAttack`（延迟地面爆炸）、
   `A_VileChase`（复活尸体）、`A_PainAttack`（召唤小怪）、`A_Quake`（震屏）、
   `A_Teleport`/`SetOrigin`（位移）、`A_SetInvulnerable`（护盾）……这些在 UZDoom 5.0.3
   里都能直接用，而且**大部分不需要新帧**——复用现有 A–M 帧的 F/G 攻击帧即可。

所以这份计划的主线是：**把“每只怪一招”改成“每只怪一个骗术角色 + 一个可读的应对方式”，
把“Boss 三连问”改成“三阶段 + 三座分散的护盾塔”。**

---

## 1. 现状盘点

| 敌人 | 原型 | 现在的攻击 | 实际角色 | 问题 |
|---|---|---|---|---|
| 刷手 FZShill | ZombieMan | `A_PosAttack` hitscan | 基础远程 | 单发，无节奏 |
| 跑分马仔 FZRunner | ShotgunGuy | `A_SPosAttack` ×2 | 中距爆发 | 只有一种距离 |
| 黄牛 FZScalper | DoomImp | `A_TroopAttack`（近战+火球） | 近远混合 | 火球是直线，可站桩躲 |
| 黑市掮客 FZBroker | Demon | `A_SargAttack` 近战 | 近战 | 只会走过来咬 |
| 假警察 FZFakeCop | Cacodemon | `A_HeadAttack` 慢弹 | 浮空远程 | 弹速慢，威胁低 |
| 会长 FZChairman | Baron | `A_BruisAttack` 光球 | 章 Boss | 站桩，只有一招 |
| 引流客 FZLinker | ChaingunGuy | `A_CPosAttack` hitscan | 连发远程 | 与跑分马仔重叠 |
| 卡农 FZCarder | FZBroker | `A_SargAttack` 近战 | 半透明近战 | 设定“伏击”未实现 |
| 账房 FZLedger | FZScalper | `A_TroopAttack` | 远程 | 图鉴说“追踪”，实际直线 |
| 解封匠 FZUnsealer | FZFakeCop | `A_HeadAttack` | 远程精英 | 图鉴说“给小怪上强度”，实际没有 |
| 织网人 FZWeaver | FZChairman | `A_BruisAttack` 光球 | 终章 Boss | 站桩、单招、三终端扎堆 |

再看 Boss 房（`gen_maps.py:1451`）：

- 房间 `(1664,384)–(2080,864)`，只有 **416×480**；
- Boss 在 `(1880,700)`，三个护盾终端在 `(1780/1800/1820, 560)`；
- 路线 `(1800,560)` 一个点就把三题全答了；
- `FZWeaver` 继承 `FZChairman` 的 `A_BruisAttack`，加上 `Speed = 0`，等于一根会放光球的柱子。

---

## 2. 设计目标（按优先级）

1. **每只怪一个“骗术动作”**，而不是一个弹丸：
   - 刷手 = 群发/连单；跑分马仔 = 走流水（持续火力）；
   - 黄牛 = 红包（抛物线雷）；黑市掮客 = 强买强卖（冲撞）；
   - 假警察 = 通缉（追踪）；引流客 = 群发链接（弹幕/召唤）；
   - 卡农 = 暗处伏击（隐身+突进）；账房 = 水房追踪（追踪弹）；
   - 解封匠 = 解封/支援（治疗/复活）；会长 = 三章骗术混合；织网人 = 控局。
2. **每一招都有前摇和应对**：前摇 0.4–1.2 秒，有独特音效/颜色；玩家能用走位、卡视线、
   优先击杀、离开落点来应对。不能有“屏幕外必中”的伤害。
3. **不新增手绘美术也能做出差异**：复用现有 A–M 帧的 `F/G` 攻击帧；抛射物复用
   `BAL1/BAL2/BAL7` 的调色/缩放；只有“护盾塔亮/灭”“Boss 护盾”这类必要状态，
   才考虑 1–2 张小图。
4. **终章要“有排面”**：专用竞技场、三阶段、分散的护盾塔、震屏/灯光/传送/召唤/
   阶段语音，而不是“进房连答三题”。
5. **可测**：每只怪至少一个静态断言；Boss 有 `bossphase` 场景；`full` 不能回退。

---

## 3. 可用的原生攻击库（UZDoom 5.0.3 已确认）

| Code pointer | 引擎里的原型 | 效果 | 计划给谁 |
|---|---|---|---|
| `A_SkullAttack` | LostSoul | 朝目标高速冲撞，撞到造成伤害 | 黑市掮客、卡农、Boss P3 |
| `A_ThrowGrenade` | Grenade | 抛物线弹，落地/延时爆炸 | 黄牛“红包弹”、Boss P1“红包雨” |
| `A_SeekerMissile` | RevenantTracer | 追踪弹，可设转向率 | 假警察“通缉令”、账房“流水弹” |
| `A_VileAttack` | Archvile | 在目标位置延迟爆炸 | Boss P2“账户冻结”（可选） |
| `A_VileChase` | Archvile | 复活尸体/追击 | 解封匠（可选，需防复活 Boss） |
| `A_PainAttack` | PainElemental | 召唤 LostSoul 型小怪 | 引流客“广告无人机”（小型飞行怪） |
| `A_SpawnItemEx` | 通用 | 在指定位置生成任意 actor | 会长/Boss 召唤地面小怪 |
| `A_CustomBulletAttack` | 通用 | 自定义散布 hitscan | 刷手“群发”、跑分马仔“散弹” |
| `A_Explode` / `A_RadiusDamage` | 通用 | 范围伤害 | Boss 砸地、红包弹 |
| `A_Quake` | 通用 | 震屏 | Boss 砸地/阶段切换 |
| `A_Teleport` / `SetOrigin` | 通用 | 位移 | Boss 阶段换位 |
| `A_SetSpeed` / `A_ChangeVelocity` | 通用 | 加速/冲刺 | 冲撞、撤退 |
| `A_SetInvulnerable` / `A_UnSetInvulnerable` | 通用 | 无敌开关 | Boss 护盾 |
| `A_GiveInventory` / `A_TakeInventory` | 通用 | 给/拿物品 | 阶段令牌、塔的开关 |
| `A_StartSound` / `A_SpawnParticle` | 通用 | 前摇/打击反馈 | 所有新招 |

> 说明：`A_SkullAttack`、`A_VileChase`、`A_PainAttack` 在 UZDoom 的 ZScript 里可直接调用
> （LostSoul / Archvile / PainElemental 的状态表就是例子）；`A_ThrowGrenade` 和
> `A_SeekerMissile` 是 native action，签名已在源码中确认。

---

## 4. 十只怪的角色化改造

### 4.1 总表

| 敌人 | 新增行为 | 用的原生指针 | 玩家怎么应对 | 新美术 |
|---|---|---|---|---|
| 刷手 | 三连“群发”点射 + 偶发“甜头”假奖励 | `A_CustomBulletAttack` / `A_SpawnItemEx` | 找掩体、别贪假奖励 | 无（复用 F/G） |
| 跑分马仔 | 远距单发压制 / 近距双管爆发 | `A_CPosAttack` / `A_SPosAttack` + `A_JumpIfCloser` | 拉远或贴脸 | 无 |
| 黄牛 | 抛“红包弹”（落地爆炸） | `A_ThrowGrenade` | 离开落点，别站桩 | 复用 BAL1 + 缩放 |
| 黑市掮客 | 强买强卖冲撞 | `A_SkullAttack` + 前摇 | 侧移/卡柱子 | 无 |
| 假警察 | 追踪“通缉令”弹 | `A_SeekerMissile` | 卡视线/绕柱 | 复用 BAL2 + 调色 |
| 会长 | 章专属：召唤/传送/追踪 | `A_SpawnItemEx` / `SetOrigin` / `A_SeekerMissile` | 看章换对策 | 无 |
| 引流客 | 扇形“链接弹幕”/召唤广告 | `A_CustomBulletAttack` / `A_PainAttack` | 找掩体、先杀召唤物 | 无 |
| 卡农 | 半透明伏击：隐身 + 突进 | `A_SetRenderStyle` + `A_SetSpeed` + `A_SkullAttack` | 听声/看轮廓、别背对 | 无（复用 F/G） |
| 账房 | 追踪“流水弹” | `A_SeekerMissile` | 保持移动/断视线 | 复用 BAL2/BAL7 |
| 解封匠 | 给周围小怪回血/上强度 | 自定义 `HealNearby()` + 粒子 | 优先击杀 | 无 |
| 织网人 | 三阶段 Boss（见 §5） | 全套 | 阶段化 | 可选 1–2 张 |

### 4.2 逐个说明

#### 刷手：从“单发手枪”变成“群发话术”

- 现状：`A_PosAttack` 单发，站位分散时没有压力。
- 改法：`Missile` 里改成 **3 连发**，每发 3–5 伤害，间隔 3–4 tic；开火前 `F` 帧
  0.3 秒前摇 + 一个“刷屏”音效。
- 20% 概率在死亡时掉一个 `FZFakeReward`（红封套外观的假奖励）：拾取后不扣血，
  但会触发一句周队提示“先给甜头，是为了让你相信下一笔大的”。这比直接爆炸更符合
  “刷单返利”的教学，也不会让玩家觉得被坑。
- 不需要新帧：`FZFR F/G` 已有攻击帧。

#### 跑分马仔：从“固定双管”变成“距离分层”

- 现状：`A_SPosAttack` ×2，任何距离都一样。
- 改法：`Missile` 里 `A_JumpIfCloser(192, "Close")`：
  - 远距：`A_CPosAttack` 单发点射（3 发，慢节奏）；
  - 近距：`A_SPosAttack` 双管（现有爆发）。
- 这样它和引流客的“连发”区分开：跑分是“按距离换枪”，引流客是“弹幕覆盖”。

#### 黄牛：从“直线火球”变成“红包雷”

- 现状：`A_TroopAttack` 的直线火球，左右横移就能躲。
- 改法：中远距离 `A_ThrowGrenade("FZRedPacketGrenade", 32, 8, 6, false)`，抛物线落地，
  1 秒后 `A_Explode(20, 64)`；近距离保留 `A_TroopAttack` 的爪击。
- `FZRedPacketGrenade`：`PROJECTILE`，`+BOUNCEONFLOORS`，`Damage 12`，
  复用 `BAL1` 帧、`Scale 1.3`、红色/金色；落地时 `A_StartSound("fz/explosion")`。
- 玩家应对：看抛物线落点，离开；不能再站桩对射。

#### 黑市掮客：从“走过来咬”变成“强买强卖冲撞”

- 现状：`A_SargAttack`，只会走到脸上咬。
- 改法：`See` 里 `A_JumpIfCloser(320, "Windup")`；`Windup` 0.8 秒前摇（`F` 帧 +
  `A_FaceTarget` + 吼叫），然后 `A_SetSpeed(14)` + `A_SkullAttack` 冲撞；
  撞完恢复 `Speed 8`，进入 1 秒硬直。
- 玩家应对：侧移或绕柱；它撞墙后是输出窗口。
- 风险：`A_SkullAttack` 在 Demon 骨架上可能“滑行”得很怪；先做单只试验，
  不行就退化成 `A_ChangeVelocity` 冲刺 + `A_SargAttack`。

#### 假警察：从“慢弹”变成“通缉令追踪”

- 现状：`A_HeadAttack` 慢速直线弹，几乎打不到移动玩家。
- 改法：每 3 秒一次 `FZWantedShot`（`A_SeekerMissile(20, 12)`，伤害 10，转向率中等）；
  同时保留 `A_HeadAttack` 的散射，形成“追踪 + 直弹”组合。
- `FZWantedShot` 复用 `BAL2`（紫/青）帧，`Scale 0.9`；发射时 `A_StartSound("fz/alarm")`。
- 玩家应对：绕柱/断视线，不能只按一个方向跑。

#### 会长：三个章 Boss 的“签名招”

现在三章的会长都是同一个 `FZChairman`，只有立绘/颜色不同。建议用 `mBossKind`
（`PostBeginPlay` 按 `level.mapname` 设置）分支：

| 章 | 签名招 | 实现 |
|---|---|---|
| 第一章 闪电哥 | 召唤 2 只刷手 + 抛红包雷 | `A_SpawnItemEx("FZShill")` + `A_ThrowGrenade` |
| 第二章 暗影 | 传送换位 + 双管散射 | `SetOrigin` 到随机角落 + `A_SPosAttack` |
| 第三章 影子会长 | 通缉令追踪 + 光球 | `A_SeekerMissile` + `A_BruisAttack` |

- 50% 血量时统一触发一次“阶段”：召唤 2 只小怪 + `A_Quake` + 提速。
- 这样三章 Boss 不再只是“同一根柱子换颜色”。

#### 引流客：从“连发”变成“群发链接”

- 现状：`A_CPosAttack`，和跑分马仔的远程定位重叠。
- 改法：一次 `A_CustomBulletAttack(12, 8, 5, 3)` 扇形 5 发“链接弹幕”（低伤害，
  逼玩家找掩体）；每 6 秒一次 `A_PainAttack("FZAdDrone")` 召唤 1 只广告无人机
  （20 HP，`A_SkullAttack` 冲撞，最多同时 2 只）。
- 玩家应对：先杀无人机，或者卡柱子让弹幕打墙。

#### 卡农：从“普通近战”变成“半透明伏击”

- 现状：`Alpha 0.55` + `A_SargAttack`，只是“半透明的黑市掮客”。
- 改法：`See` 里 `A_JumpIfCloser(256, "Ambush")`：
  - `A_SetRenderStyle(0.15, STYLE_Translucent)` + `A_SetSpeed(16)`；
  - 前摇 0.5 秒后 `A_SkullAttack` 突进；
  - 撞完恢复 `Alpha 0.55`、`Speed 10`，进入 1.2 秒硬直。
- 玩家应对：看轮廓/听脚步；不要背对它。
- 这是“看不见的帮凶”最直接的玩法化，不需要新帧。

#### 账房：从“直线火球”变成“追踪流水”

- 现状：`A_TroopAttack`，图鉴却写“流水弹会追人”。
- 改法：`A_JumpIfCloser(96, "Melee")` 保留近战；中远距离发射 `FZLedgerShot`：
  - 发射时 `FZLedgerShot.tracer = target`；
  - 弹丸 `Spawn` 状态 `A_SeekerMissile(15, 12)`；
  - 伤害 12，转向率中等，同时最多 2 发（冷却 2.5 秒）。
- 玩家应对：保持移动/断视线；不能站桩。

#### 解封匠：从“大号假警察”变成“支援精英”

- 现状：`A_HeadAttack`，没有任何支援行为。
- 改法：`Tick` 里每 3 秒扫描 256 范围内的友军，若 `health < SpawnHealth()`，
  回 25 血 + `A_SpawnParticle` + `A_StartSound("fz/...")`；优先治疗血量最低的。
- 可选：用 `A_VileChase` 复活一具尸体，但必须排除 Boss（`if (corpse is FZChairman) skip`），
  否则会把 Boss 拉起来，直接坏档。
- 玩家应对：优先击杀；这就是“解封匠会给周围小怪上强度”的兑现。

> 十只怪不需要都加“召唤/治疗”这种复杂逻辑。**先做 5 只**（黄牛、黑市、假警察、账房、
> 解封匠），就能明显改变战斗节奏；剩下 5 只只做“距离/节奏”调整。

---

## 5. 终章：从“站桩光球”到“三阶段控局”

### 5.1 竞技场

现在的 Boss 房只有 416×480，三个终端相距 20 单位。建议给 FZ04 一个**专用终章布局**
（`layout_core`），而不是继续复用 `layout_factory`：

```
                 [出口/北]
        [P3 北塔]    Boss 平台    [P2 东塔]
                 [P1 西塔]
                 [入口/南]
```

- 尺寸：约 768×768（或至少 640×640），中央八角平台；
- 三座护盾塔在 **西 / 东 / 北** 三个方向，距中心 ≥ 200 单位，各自有半高掩体；
- 中央有一圈“数据沟”（可选伤害地板），迫使玩家绕行；
- 南侧入口，北侧出口小间；红门在入口，进房后关闭/锁死，打完才开；
- 场内放 2–3 根柱子，给“追踪弹/冲撞”提供卡视线和绕柱的空间。

如果这轮不想动地图生成器，**最低限度**也要把现有 Boss 房的三个终端从
`(1780/1800/1820,560)` 改到 **西/东/南三个角**（例如 `(1720,470)`、`(2020,470)`、
`(1870,800)`），彼此相距 ≥ 200，并在中间加两根柱子。这个改动 1 天内能完成，
“排面”提升有限，但至少不是“站中间连点三次”。

### 5.2 三阶段脚本

| 阶段 | 血量 | 主题 | Boss 攻击 | 召唤 | 激活塔 | 场地 |
|---|---|---|---|---|---|---|
| P1 引流 | 100–70% | 红包/群发 | 红包雨（3–5 枚抛射）+ 三连光球 | 2 只引流客 | 西塔 | 红灯、人群广告牌 |
| P2 控局 | 70–35% | 屏幕共享/验证码 | 验证码环（8 枚慢弹）+ 追踪码（1–2 枚） | 1 只卡农 | 东塔 | 灯光压暗、HUD 边缘“共享中”暗角 |
| P3 困兽 | 35–0% | 金主/收网 | 冲撞 + 砸地（`A_Explode` + `A_Quake`）+ 全屏弹 | 3 只会长分身（低血量） | 北塔 | 地板数据溢出（伤害地板）、红灯 |

**阶段切换**：

1. 血量到阈值 → Boss `A_SetInvulnerable` + `A_SetSpeed(0)` + `SetOrigin` 到中央；
2. `A_Quake` + 阶段语音（已有 `weaver_p1/p2/p3`）+ 灯光/颜色变化；
3. 给玩家 `FZPhase2/3` 令牌，激活对应塔（另外两座变暗/关闭）；
4. 周队无线电提示“去西/东/北塔”；
5. 答对：塔亮 → 护盾碎（音效 + 粒子）→ Boss `A_UnSetInvulnerable` + 3 秒硬直；
6. 答错：Boss 回 3% 血 + 召唤 1 只小怪 + 塔冷却 4 秒，可重答（不卡关）。

**为什么不是三题一起答**：护盾塔分散 + 一次只激活一座，玩家必须在对局中移动、
穿过场地面向 Boss 的弹幕，答题才成为“打断 Boss 节奏”的动作，而不是“进房门禁”。
（菜单打开时游戏暂停，所以答题本身仍是安全的；压力来自“走到塔前”的过程。）

### 5.3 护盾塔

- 复用现有 `FZGate45/46/47` 终端，但改成：
  - 45 只在 P1 激活（需要 `FZPhase1`），46 只在 P2，47 只在 P3；
  - 未激活时终端保持可见但变暗（`Alpha 0.3` / 冷色），不响应；
    **当前代码尚未实现变暗**，只在触碰时播无线电 1710；视觉状态列入完善计划。
  - 激活时 `Alpha 1.0` + 闪烁 + 一盏灯/粒子；
  - **同时修掉现有 P0**：不要再让 45–47 用 `GateId()%10` 去借 `FZHidden`，
    改成显式 `GateNeed(gid)`，见 §6.4。
- 三塔位置必须拉开；`gen_maps.py` 的 `check_things` 加断言：三塔两两距离 ≥ 192。

### 5.4 “排面”清单（低美术成本）

| 项 | 做法 | 成本 |
|---|---|---|
| 入场 | 进房触发：红门关闭 + 灯光压暗 + `A_Quake` + `weaver_sight` + Boss 从中央传送出现 | 0 新图 |
| 阶段 | 每次转阶段：震屏 + 灯光/颜色 + 语音 + 传送 + 召唤 | 0 新图 |
| 护盾 | Boss `A_SetRenderStyle` 加色/半透明 + 粒子环；塔亮/灭 | 0–1 张小图 |
| 屏幕共享 | P2 时 HUD 画暗角 + “正在共享”小字（`fz_hud.zs`） | 0 新图 |
| 砸地 | `A_Quake` + `A_Explode` + 地面粒子 | 0 新图 |
| 死亡 | 慢速爆炸 + 塔全灭 + 主谋证据 + 出口解锁 | 0 新图 |
| 血条 | 现有 Boss 血条加三个分段刻度（30/70%） | 0 新图 |

这些加在一起，比“再加一张 Boss 立绘”更能让玩家觉得“这是终章”。

---

## 6. 技术实现

### 6.1 文件分工

| 文件 | 改动 |
|---|---|
| `game/zscript/fz_actors.zs` | 十只怪的状态表、新 projectile 类、支援/伏击逻辑 |
| `game/zscript/fz_boss.zs`（新） | `FZWeaver` 的相位控制器、护盾、召唤、演出；从 `fz_actors.zs` 拆出来 |
| `game/zscript/fz_defs.zs` | `FZPhase1/2/3` 令牌、`FZRedPacketGrenade` 等如果不想放 actors 就放这里 |
| `game/zscript/fz_gates.zs` | 45–47 的 `GateNeed` 显式映射；答错时调用 Boss 的 `OnShieldWrong` |
| `game/zscript/fz_hud.zs` | P2 暗角、Boss 血条分段、塔的提示（可选） |
| `tools/gen_maps.py` | `layout_core`（或 Boss 房扩角）；`check_things` 加塔间距断言；路线点 |
| `game/mapinfo/MAPINFO` | 新 ednum（如果需要）；`FZ_END` 可加织网人 |
| `game/sndinfo/SNDINFO` | 新前摇/护盾碎/治疗脉冲音效（4–6 个） |
| `tools/test_game_logic.py` | 新断言：攻击状态、相位令牌、塔间距、45–47 映射 |
| `tools/fz_ctl.py` | `bossphase` 场景；更新 `full`/`boss` 路线 |

### 6.2 Boss 状态机（建议结构）

```
FZWeaver
  int mPhase = 1;
  int mStun;
  int mSummonCool;
  bool mShielded;

  Tick():
    Super.Tick()
    if (level.mapname != "FZ04") return;   // 非终章走父类
    if (health <= 0) return;
    UpdatePhase();      // 70% / 35% 触发
    UpdateShield();     // 缺 FZShieldN 就无敌
    UpdateStun();       // 答对后的 3 秒硬直
    UpdateSummons();    // 冷却

  See:
    A_JumpIf(mPhase == 3, "P3")
    A_JumpIf(mPhase == 2, "P2")
    A_JumpIf(mPhase == 1, "P1")
    ...
```

- `A_JumpIf` 可以用返回 bool 的 `ShouldPhase2()` 之类的函数，避免把复杂表达式写进状态表。
- `bInvulnerable` 在 `Super.Tick()` 之后设置（现有代码的注释已经踩过这个坑）。
- 阶段令牌通过 `players[0].mo.GiveInventory("FZPhase2", 1)` 发给玩家；
  `ClearChapterState` 里一并清掉。
- `OnShieldCorrect(gid)` / `OnShieldWrong(gid)` 由 `FZGateChoice` 调用，
  避免在 gate 代码里直接找 Boss 的 ThinkerIterator。

### 6.3 新 projectile 的“零美术”做法

- `FZRedPacketGrenade`：复用 `BAL1` 帧（红包弹），`Scale 1.3`，`+BOUNCEONFLOORS`，
  `Damage 12`，死亡 `A_Explode(20, 64)`；
- `FZWantedShot`：复用 `BAL2` 帧（验证码弹），`Scale 0.9`，`+SEEKERMISSILE`，
  `A_SeekerMissile(20, 12)`；
- `FZLedgerShot`：复用 `BAL2/BAL7` 帧，调成青绿色（`Translation` 或 render style），
  `A_SeekerMissile(15, 12)`；
- `FZAdDrone`：复用 `FZCarder`/`FZBroker` 的小号缩放 + 半透明，或做一个 16×16 的
  小图（可选）。

如果连“调色”都不想动，就全部用现有 BAL1/BAL2/BAL7 原色，只改 `Scale`/`RenderStyle`；
玩家仍能靠速度和轨迹区分。

### 6.4 先修 P0（必须，和本计划一起做）

当前 `FZGateTerminal.TryPickup()` 用 `GateId() % 10` 决定 `need`，45–47 落到
`FZHidden`；玩家答过隐藏题 44 后再进 Boss 房，三座塔会误判“已答过”，Boss 永久无敌，
终章无法通关（详见 `docs/评审-游戏性与教育性-2026-12-08.md` §4.1）。

**改法**：

```zscript
name GateNeed(int gid)
{
    switch (gid)
    {
        case 45: return 'FZShield1';
        case 46: return 'FZShield2';
        case 47: return 'FZShield3';
        ...
    }
}
```

三座塔的“已答过”检查改为看自己的 `FZShieldN`，不再借 `FZHidden`。同时给
`test_game_logic.py` 补 45–47 的断言。

### 6.5 测试

1. **静态**：
   - 45–47 的 `GateNeed` 映射；
   - 三塔坐标两两距离 ≥ 192；
   - `FZPhase1/2/3` 出现在 `ClearChapterState`；
   - Boss 状态表里出现 `A_SkullAttack` / `A_SeekerMissile` / `A_Quake` / `A_ThrowGrenade`；
   - 十只怪的 `Missile` 状态不再全部只有一个 code pointer。
2. **引擎内**：
   - `bossphase` 新场景：进 Boss 房 → 答 45 → 打到 70% → 答 46 → 打到 35% → 答 47 →
     Boss 死亡 → 出口；断言三塔依次激活、Boss 血量阈值、无脚本错误；
   - `bosslock FZ04`：Boss 活着时出口必须拦住；
   - `full` 四章仍 38/38。
3. **人工**：
   - 低难度至少能看完三阶段；
   - 每阶段至少一次“必须移动”的攻击；
   - 不出现屏幕外必中、Boss 卡墙、塔点不到。

---

## 7. 分档方案与排期

### 方案 A（推荐）：角色化 + 专用终章竞技场

- 十只怪全部按 §4 做角色化（至少 5 只加新行为，其余调距离/节奏）；
- 新 `layout_core` 终章竞技场；
- Boss 三阶段 + 三塔 + 演出；
- 测试/文档/平衡。

**人日**：约 **12–16 人日**（1 人 2.5–3 周；含 buffer）。
**美术**：0 张新手绘；可选 1–2 张小图（护盾/塔状态）。

### 方案 B（小步快跑）：不动地图，先加行为

- 保留 `layout_factory` 的 Boss 房，只把三个终端拉开到西/东/南角；
- 5 只怪加新行为（黄牛、黑市、假警察、账房、解封匠）；
- Boss 加两次阶段切换（70%/35% 各换一招 + 召唤，共三阶段），但不做专用竞技场；
- 修 P0。

**人日**：约 **5–7 人日**。
**效果**：战斗不再全是远程对射，但“终章排面”提升有限。

### 方案 C（完整版）：A + 新美术/演出

- A 的全部；
- Boss 三阶段各 3–5 张新帧（蓄力/砸地/护盾）；
- 入场插画/阶段过场/新的 Boss 弹幕图；
- 可能换一首 Boss 阶段曲。

**人日**：约 **18–24 人日**。
**风险**：美术/动画返工；不建议在第一轮就上。

> 建议先做 **方案 B 的前两步**（修 P0 + 拉开三塔，1 天；再给 5 只怪加行为，3 天），
> 让手感立刻变；再决定是否投入方案 A 的专用竞技场。

---

## 8. 验收标准（建议写进下一轮验收）

- [ ] 十只怪里，至少 6 只有“与自己骗术对应”的独立行为，不再共用同一套 `Missile` 状态；
- [ ] 每只怪的新招都有 ≥ 0.4 秒前摇 + 独立音效/颜色；
- [ ] Boss 三阶段，阶段切换有震屏/灯光/语音/召唤；
- [ ] 三座护盾塔两两距离 ≥ 192，一次只激活一座；
- [ ] 答错 Boss 回 3% 血 + 召唤 1 只小怪，不卡关；答对 3 秒硬直；
- [ ] 终章不再因 44→45 的令牌冲突死锁；
- [ ] 低难度可完整看完三阶段；普通难度 60–120 秒；
- [ ] `static`、`bossphase`、`full` 全绿；四章几何 0 条；
- [ ] 不新增手绘帧也能通过（方案 A/B）。

---

## 9. 风险与对策

| 风险 | 对策 |
|---|---|
| `A_SkullAttack` 在大型怪身上滑行/卡墙 | 先做黑市单只试验；不行退化为 `A_ChangeVelocity` 冲刺 + `A_SargAttack` |
| `A_SeekerMissile` 需要 `tracer`，否则直线飞 | 发射时 `proj.tracer = target`；用 RevenantTracer 的状态做参考 |
| 追踪弹太多，变成弹幕地狱 | 每只账房最多 2 发、假警察 1 发；用冷却/上限 |
| 新 Boss 阶段把玩家秒了 | 所有阶段攻击都有前摇；低难度降弹速/伤害；保留药包 |
| 新竞技场几何审计不过 | 用现有 `platform/room/chamfer_room` 原语；先跑 `audit_maps` |
| 机器人路线被三塔打断 | 加 `bossphase` 专用路线；测试用 `fz_bot_god`，只验流程 |
| 旧存档在 Boss 房失效 | 新令牌/相位；发版说明写“旧存档不兼容” |
| 范围膨胀 | 严格按方案 B → A 的顺序；先做 5 只怪，不一次改十只 |

---

## 10. 先做哪三件

1. **修 P0 + 拉开三塔**（1 天）：把 `(1780/1800/1820,560)` 改成西/东/南三角，
   显式 `GateNeed`，补测试。这是最便宜的“终章不再像门禁”的改动。
2. **给 5 只怪加行为**（3 天）：黄牛红包雷、黑市冲撞、假警察追踪、账房追踪、解封匠治疗。
   这五只覆盖了“抛物线/冲撞/追踪/支援”四种新体验，玩家立刻能感觉到差别。
3. **Boss 三阶段 + 专用竞技场**（5–7 天）：如果第 1、2 步的手感验证通过，再投入。
   这一步才是“排面”的主体；不要先做美术，先做阶段和塔。

做完这三件，再决定要不要方案 C 的新帧/插画。

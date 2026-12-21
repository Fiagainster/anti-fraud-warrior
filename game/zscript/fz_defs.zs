// 反诈战士 · gameplay definitions
// Custom inventory tokens, message carriers, and the interactive
// choice-gate / evidence actors. Menu + outcomes live in fz_gates.zs.

// ---------------------------------------------------------------- tokens --

class FZStage1 : Inventory
{
	Default { Inventory.MaxAmount 1; }
}

class FZStage2 : Inventory
{
	Default { Inventory.MaxAmount 1; }
}

class FZStage3 : Inventory
{
	Default { Inventory.MaxAmount 1; }
}

// R4 钥匙链：三个必经终端各给一张卡；隐藏终端只给 FZHidden 令牌。
// 蓝/黄/红卡直接用引擎标准类（BlueCard / YellowCard / RedCard），这样门锁
// 用标准 key special，不需要自定义逐线判定。
class FZStageC : Inventory
{
	Default { Inventory.MaxAmount 1; }
}

class FZHidden : Inventory
{
	Default { Inventory.MaxAmount 1; }
}
// 第四章 Boss 房的三道护盾题：按阶段逐个生效，当前阶段的没拿到时织网人无敌。
class FZShield1 : Inventory { Default { Inventory.MaxAmount 1; } }
class FZShield2 : Inventory { Default { Inventory.MaxAmount 1; } }
class FZShield3 : Inventory { Default { Inventory.MaxAmount 1; } }

// 终章阶段令牌：由 FZWeaver 在阶段切换时发给玩家；45/46/47 三座护盾塔
// 只认自己那一阶段的令牌，避免三座塔同时可答、也避免借用 FZHidden。
class FZPhase1 : Inventory { Default { Inventory.MaxAmount 1; } }
class FZPhase2 : Inventory { Default { Inventory.MaxAmount 1; } }
class FZPhase3 : Inventory { Default { Inventory.MaxAmount 1; } }

// 看过开场说明。新游戏进第一章时 HUD 发现没有它就弹 FZIntroMenu；看完由
// FZPlayEvents 发放。不随章节清零，读档也不受影响。
class FZIntroSeen : Inventory
{
	Default { Inventory.MaxAmount 1; }
}
// 第二/三/四章的开场引导各记一份（看完由 FZPlayEvents 按当前章节发放）。
// 用独立类而不是一个计数器，是为了和 ClearChapterState 的那批令牌区分开：
// 这几个不随换章清零，读档也不影响。
class FZIntroSeen2 : FZIntroSeen {}
class FZIntroSeen3 : FZIntroSeen {}
class FZIntroSeen4 : FZIntroSeen {}

// Held while a choice menu is open; the HUD (ui scope) watches for it and
// pushes FZChoiceMenu. Outcomes take it away again and hand out FZGateCool
// so the same touch does not instantly re-open the menu.
class FZEvidence : Inventory
{
	Default { Inventory.MaxAmount 3; }
}

class FZGateLock : Inventory
{
	int GateId;
	Default { Inventory.MaxAmount 1; }
}

class FZGateCool : Inventory
{
	Default { Inventory.MaxAmount 1; }
}

// 语音限频。挂在玩家身上，Life 走完自毁。
// 只有"每次必响"和"整局一次"两档都不像活人：前者一房间十只怪一起喊，
// 后者一整局只听见一句。概率 + 冷却（见 fz_actors.zs 的 A_VoiceOn*）才像
// 有人在说话——听得到，但不吵。
class FZVoiceCoolBase : Inventory abstract
{
	int Life;

	Default
	{
		Inventory.MaxAmount 1;
		Height 0;
		Radius 0;
		RenderStyle "None";
		+INVENTORY.UNDROPPABLE
	}

	override void Tick()
	{
		Super.Tick();
		if (Life > 0)
		{
			Life--;
			// Destroy(), not Amount = 0: a bare Amount=0 leaves a zero-count
			// ghost in the inventory (the old message queue was bitten by
			// exactly that, see the git history).
			if (Life <= 0) Destroy();
		}
	}

	static void Arm(Actor pl, name cls, int tics)
	{
		if (pl == null || pl.player == null) return;
		pl.TakeInventory(cls, 1);
		let c = FZVoiceCoolBase(Actor.Spawn(cls));
		if (c == null) return;
		c.Life = tics;
		c.AttachToOwner(pl);
	}

	// 三个闸门。ZScript 没有顶层自由函数，只能挂在类上当 static。
	static void Sight(Actor mo, sound snd, int chance)
	{
		if (mo == null || mo.target == null || mo.target.player == null) return;
		Actor p = mo.target;
		if (p.CountInv("FZVoiceSightCool") > 0) return;
		if (Random(0, 255) >= chance) return;
		Arm(p, 'FZVoiceSightCool', 8 * TICRATE);
		mo.A_StartSound(snd, CHAN_VOICE);
	}

	// 低出现频率的怪（引流客/账房）不能用高频怪的 8 秒全局限频：
	// 它可能整章只出现一两次，再叠 39% 概率就几乎听不到。这里只保留
	// SNDINFO 的 $limit 1 防同句叠音，不参与概率与玩家冷却。
	static void SightAlways(Actor mo, sound snd)
	{
		if (mo == null) return;
		mo.A_StartSound(snd, CHAN_VOICE);
	}

	static void DeathAlways(Actor mo, sound snd)
	{
		if (mo != null) mo.A_StartSound(snd, CHAN_VOICE);
	}

	static void Pain(Actor mo, sound snd, int chance)
	{
		if (mo == null || mo.target == null || mo.target.player == null) return;
		Actor p = mo.target;
		if (p.CountInv("FZVoicePainCool") > 0) return;
		if (Random(0, 255) >= chance) return;
		Arm(p, 'FZVoicePainCool', 4 * TICRATE);
		mo.A_StartSound(snd, CHAN_VOICE);
	}

	static void Death(Actor mo, sound snd)
	{
		// 有玩家当前目标时才走冷却：一枪打死三只只留一句。
		// 环境致死（掉坑/脚本）没有目标，正常播。
		Actor p = mo == null ? null : mo.target;
		if (p != null && p.player != null)
		{
			if (p.CountInv("FZVoiceDeathCool") > 0) return;
			Arm(p, 'FZVoiceDeathCool', 5 * TICRATE);
		}
		if (mo != null) mo.A_StartSound(snd, CHAN_VOICE);
	}
}

class FZVoiceSightCool : FZVoiceCoolBase {}
class FZVoicePainCool : FZVoiceCoolBase {}
class FZVoiceDeathCool : FZVoiceCoolBase {}

// --------------------------------------------------------- evidence -------

// Single source of truth for "a piece of evidence was just obtained".
//
// The trial door only ever checks the RedCard, so the card has to appear
// exactly when the chain is complete - handing it out on the first correct
// choice (as the demo used to) opened the door while the HUD still read
// 1/3, contradicting both the banner text and the README.
class FZEvidenceChain : Object play
{
	// R4 钥匙链：三张卡由三道必经终端发放（蓝→黄→红），红门即审判门；
	// 证据链 3 件只用于卷宗评分和成就，不再参与发卡。
	//
	// 保留这条历史教训：早期"凑满 3 件证据就发红卡"让三个箱子自己就能开门，
	// 两题全答错也照样通关——抉择对开门没有任何否决权，反诈题白答。
	// 现在必须答对第三题才拿红卡，抉择才真正有否决权。
	//
	// 不会卡关：答错时 FZGateTerminal 不置 done（只有答对或已持有该题进度
	// 才置），冷却 4 秒后走开再靠近就会重新弹菜单，代价是掉警惕值 + 伏击。
	// 所以"答错"只是暂时开不了门，永远有重答这条路。
	//
	// R4：证据只记数（卷宗/成就用），不再发红卡。三张卡由三道必经终端给：
	// 蓝门 / 黄门 / 红门，红门就是审判门。证据箱仍然是三件，一一对应。
	static void Grant(Actor pl, int amount = 1, bool remind = true)
	{
		if (pl == null || pl.player == null) return;
		pl.GiveInventory("FZEvidence", amount); // MaxAmount 3，超出的自动吞掉
	}

	// 保留给旧调用点；R4 不再需要“答题后补发红卡”。
	static void Recheck(Actor pl)
	{
		Grant(pl, 0, false);
	}
}

// ------------------------------------------------------- choice gate ------

// Holographic scam terminals. Walk into one to open its choice menu.
// One class per gate (vanilla-format maps have no thing args), each carrying
// its gate id via a virtual method.
class FZGateTerminal : Inventory abstract
{
	bool done;
	bool mSaidApproach;
	bool mSaidInactive;
	// Once answered, the terminal stays disarmed until the player actually
	// leaves its radius. Without this, standing still for the 4 s cooldown
	// re-opened the menu on the next tick (FZGateCool is only consumed by
	// the next touch), which could chain-damage a player reading the radio.
	bool mArmed;
	// Finale shield towers: -1 = not a tower / not initialised, 0 = dim,
	// 1 = lit for the current boss phase. Cached so we only touch render
	// state when it actually changes.
	int mTowerState;
	// Per-terminal cooldown in tics. The player-level FZGateCool token is a
	// one-shot (the next touch eats it), which is useless while the player
	// stands inside the terminal: the very next tic opens the menu again.
	// After a wrong answer that turned into "forced to answer again and
	// again until you drop dead, then the chapter restarts".
	int mCool;

	override void Tick()
	{
		Super.Tick();
		if (mCool > 0) mCool--;
		if (!mArmed)
		{
			Actor p = players[0].mo;
			// Stepping clear re-arms the terminal even while the 4 s cooldown
			// is still running.  mCool separately blocks TryPickup until the
			// cooldown ends, so returning early is safe; it no longer leaves
			// the terminal permanently asleep if the player leaves and comes
			// back before the cooldown expires (caught by the retry robot:
			// it left, returned within 4 s, then stood at a dead terminal
			// without a BlueCard and could never open the first blue door).
			if (p == null || Distance3D(p) > 56.0) mArmed = true;
		}
		UpdateTowerLight();
	}

	// 45/46/47 are the three boss-room shield towers. They should read as
	// dead until the matching boss phase gives the player FZPhase1/2/3.
	// The old code had no visual state at all, so the player had to walk to
	// all three and press E to find the live one.
	private void UpdateTowerLight()
	{
		name phase = FZGateData.PhaseNeed(GateId());
		if (phase == '') return;
		Actor p = players[0].mo;
		int want = (p != null && p.CountInv(phase) > 0) ? 1 : 0;
		if (want == mTowerState) return;
		mTowerState = want;
		if (want == 1) A_SetRenderStyle(1.0, STYLE_Add);
		else A_SetRenderStyle(0.28, STYLE_Translucent);
	}

	void StartCool(int ticks)
	{
		mCool = ticks;
	}

	// 4 seconds (35 tics per second) before the same terminal may pop its
	// menu again. Long enough that standing still lets you read the banner.
	static int CoolTics()
	{
		return 140;
	}

	Default
	{
		Inventory.MaxAmount 1;
		Height 48;
		Radius 16;
		RenderStyle "Translucent";
		Alpha 0.85;
		+INVENTORY.UNDROPPABLE
	}
	States
	{
	Spawn:
		FZGT A -1 Bright;
		Stop;
	}

	virtual int GateId() const { return 11; }

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		ChangeTid(3942); // shared gate tid: lets play code find terminals
		mArmed = true;
		mTowerState = -1;
	}

	override bool TryPickup(in out Actor toucher)
	{
		if (done || mCool > 0 || !mArmed) return false;
		if (toucher == null || toucher.player == null) return false;
		// Already answered this gate? Its stage token is already carried.
		// Gate ids end in 1/2 (11/12, 21/22, 31/32), i.e. "first/second
		// gate of this chapter", and FZPlayEvents.WorldLoaded clears the
		// tokens on every map load - so this check is per chapter and can
		// never be satisfied by the previous chapter's progress.
		name need = FZGateData.Need(GateId());
		name phase = FZGateData.PhaseNeed(GateId());
		if (need == '')
		{
			done = true;
			return false;
		}
		if (phase != '' && toucher.CountInv(phase) == 0)
		{
			// 这一阶段的护盾塔还没通电：保持可见、不弹菜单，等 Boss 换阶段。
			if (!mSaidInactive)
			{
				mSaidInactive = true;
				FZRadioHandler.SayGlobal(1710, 1);
			}
			return false;
		}
		if (toucher.CountInv(need) > 0) { done = true; return false; }
		if (toucher.CountInv("FZGateLock") > 0) return false;
		if (toucher.CountInv("FZGateCool") > 0)
		{
			toucher.TakeInventory("FZGateCool", 1);
			return false;
		}
		if (!mSaidApproach)
		{
			mSaidApproach = true;
			FZRadioHandler.SayNowGlobal(FZRadioData.Approach(GateId()), 1);
		}

		let lock = FZGateLock(Actor.Spawn("FZGateLock"));
		if (lock != null)
		{
			lock.GateId = GateId();
			lock.AttachToOwner(toucher);
		}
		return false;
	}
}

class FZGate11 : FZGateTerminal { override int GateId() const { return 11; } }
class FZGate12 : FZGateTerminal { override int GateId() const { return 12; } }
class FZGate21 : FZGateTerminal { override int GateId() const { return 21; } }
class FZGate22 : FZGateTerminal { override int GateId() const { return 22; } }
class FZGate31 : FZGateTerminal { override int GateId() const { return 31; } }
class FZGate32 : FZGateTerminal { override int GateId() const { return 32; } }
class FZGate13 : FZGateTerminal { override int GateId() const { return 13; } }
class FZGate14 : FZGateTerminal { override int GateId() const { return 14; } }
class FZGate23 : FZGateTerminal { override int GateId() const { return 23; } }
class FZGate24 : FZGateTerminal { override int GateId() const { return 24; } }
class FZGate33 : FZGateTerminal { override int GateId() const { return 33; } }
class FZGate34 : FZGateTerminal { override int GateId() const { return 34; } }
// 第四章终局：三张卡题 + 隐藏题 + 三道护盾题（护盾题在 Boss 房，答对给
// FZShield1/2/3；三枚齐了 FZChairman 才不再无敌）。
class FZGate41 : FZGateTerminal { override int GateId() const { return 41; } }
class FZGate42 : FZGateTerminal { override int GateId() const { return 42; } }
class FZGate43 : FZGateTerminal { override int GateId() const { return 43; } }
class FZGate44 : FZGateTerminal { override int GateId() const { return 44; } }
class FZGate45 : FZGateTerminal { override int GateId() const { return 45; } }
class FZGate46 : FZGateTerminal { override int GateId() const { return 46; } }
class FZGate47 : FZGateTerminal { override int GateId() const { return 47; } }

// --------------------------------------------------------- pickups ------

// Evidence crate: gives evidence count + the RedCard "证据链" key that opens
// the trial gate. Sprite is a placeholder drawn by tools/gen_props.py; the
// final art replaces art/sprites/FZEV/A.png and keeps the same name.
class FZEvidencePickup : Inventory
{
	Default
	{
		Height 32;
		Radius 24;
		Inventory.PickupSound "fz/evidence";
		+FLOORCLIP
		+INVENTORY.UNDROPPABLE
	}
	States
	{
	Spawn:
		FZEV A -1 Bright;
		Stop;
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		ChangeTid(3943);
	}

	override bool TryPickup(in out Actor toucher)
	{
		if (toucher == null || toucher.player == null) return false;
		// 满三件就不再收。现在证据只由三个证据箱提供（答对抉择不再发证据），
		// 箱子和碎片一一对应，这条分支正常情况下走不到，留着是防止以后
		// 再加证据来源时又出现"地上躺着捡不起来的箱子"。
		if (toucher.CountInv("FZEvidence") >= 3) return false;
		FZEvidenceChain.Grant(toucher);
		GoAwayAndDie();
		return true;
	}
}

// Dropped by the chapter boss; completes the stage.
class FZMasterProof : Inventory
{
	Default
	{
		Height 16;
		Radius 12;
		Inventory.PickupSound "fz/keycard";
		+FLOORCLIP
		+INVENTORY.UNDROPPABLE
	}
	States
	{
	Spawn:
		FZPF A -1 Bright;
		Stop;
	}

	override bool TryPickup(in out Actor toucher)
	{
		if (toucher == null || toucher.player == null) return false;
		toucher.GiveInventory("FZStage3", 1);
		FZRadioHandler.SayGlobal(1402, 1);
		GoAwayAndDie();
		return true;
	}
}

// -------------------------------------------------------------- APP ------
//
// 国家反诈中心 APP：R4 起每章隐藏区一个。MegaSphere 的“+50 上限”语义，
// 但精灵/提示/图鉴都是自家的。放在隐藏区，答隐藏题才拿得到。
//
// 注意：拾取物本身不能 GiveInventory("FZApp") —— GiveInventory 会走
// CallTryPickup，于是 TryPickup 递归调用自己，进隐藏区一捡 APP 就栈溢出。
// 用一个单独的、没有 TryPickup 的 FZAppToken 做“已安装”标记。
class FZApp : Inventory
{
	Default
	{
		Height 16;
		Radius 12;
		Inventory.PickupSound "fz/health";
		Inventory.PickupMessage "安装【国家反诈中心 APP】！警惕值 +50";
		+FLOORCLIP
		+INVENTORY.UNDROPPABLE
	}
	States
	{
	Spawn:
		FZAP A -1 Bright;
		Stop;
	}

	override bool TryPickup(in out Actor toucher)
	{
		if (toucher == null || toucher.player == null) return false;
		// UZDoom's max health is a read-only player property; health itself
		// may exceed 100, so the APP is a +50 heal that can push past the
		// normal cap instead of a silent no-op.
		toucher.health += 50;
		// Keep a token in the inventory so the gallery scan can see it.
		// Must be a different class: giving FZApp here would re-enter
		// TryPickup and recurse until the engine crashes.
		if (toucher.CountInv("FZAppToken") < 1)
			toucher.GiveInventory("FZAppToken", 1);
		GoAwayAndDie();
		return true;
	}
}

// 已安装 APP 的标记；无精灵、无拾取逻辑，只给图鉴/成就扫描用。
class FZAppToken : Inventory
{
	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
	}
}

// ------------------------------------------------------ map props --------
//
// Purpose-built set dressing instead of Doom's lamps/trees/barrels. One
// silhouette per theme: server rack (factory), neon sign (bazaar), reception
// desk (precinct), evidence crate (all). Kept sparse: 4-6 per chapter.
// 反诈知识卡：地图上的小道具，拾取时用一条中文消息把一条可执行知识砸给
// 玩家。不打开菜单、不挡视野，和案例档案互为补充。
class FZKnowledgeCard : Inventory
{
	Default
	{
		Height 20;
		Radius 12;
		Inventory.PickupSound "fz/evidence";
		+FLOORCLIP
		+INVENTORY.UNDROPPABLE
	}
	States { Spawn: FZKN A -1 Bright; Stop; }
}
class FZKnow1 : FZKnowledgeCard
{
	Default { Inventory.PickupMessage "知识卡：刷单先垫付，就是拿你的本金。"; }
}
class FZKnow2 : FZKnowledgeCard
{
	Default { Inventory.PickupMessage "知识卡：公检法不会电话办案，也没有安全账户。"; }
}
class FZKnow3 : FZKnowledgeCard
{
	Default { Inventory.PickupMessage "知识卡：出借银行卡/收款码走流水，可能构成帮信罪。"; }
}

class FZServerProp : Actor
{
	Default { Radius 14; Height 40; +SOLID; ProjectilePassHeight -16; }
	States { Spawn: FZSV A -1; Stop; }
}
class FZNeonProp : Actor
{
	Default { Radius 10; Height 40; +SOLID; ProjectilePassHeight -16; }
	States { Spawn: FZNS A -1 Bright; Stop; }
}
class FZDeskProp : Actor
{
	Default { Radius 20; Height 28; +SOLID; ProjectilePassHeight -16; }
	States { Spawn: FZDS A -1; Stop; }
}
class FZCrateProp : Actor
{
	Default { Radius 12; Height 22; +SOLID; ProjectilePassHeight -16; }
	States { Spawn: FZCR A -1; Stop; }
}

// ------------------------------------------------ 房间叙事道具 (R6) ------
//
// 四章的"这是诈骗现场"不靠字幕：靠屋里摆什么。六个摆件各管一句没说出口的话——
//   扫码海报（扫码进群）= 拉人头的入口
//   招聘广告（境外客服）= 窝点怎么招人
//   补光灯+手机架       = 收益截图是这么拍出来的
//   POS 机+一叠卡       = 摊主当场收钱
//   话术本              = "亲，在吗"是照本念的
//   封条                = 这里已经被封停（出口/门口的心理落点）
// 全部只占用原来通用摆件（机柜/霓虹/木箱）的位置，不动几何、不动玩法。
class FZPosterProp : Actor
{
	Default { Radius 9; Height 40; +SOLID; ProjectilePassHeight -16; }
	States { Spawn: FZQR A -1; Stop; }
}
class FZAdProp : Actor
{
	Default { Radius 10; Height 40; +SOLID; ProjectilePassHeight -16; }
	States { Spawn: FZAD A -1; Stop; }
}
class FZPosProp : Actor
{
	Default { Radius 10; Height 18; +SOLID; ProjectilePassHeight -16; }
	States { Spawn: FZPO A -1; Stop; }
}
class FZLightProp : Actor
{
	Default { Radius 8; Height 48; +SOLID; ProjectilePassHeight -16; }
	States { Spawn: FZLS A -1; Stop; }
}
class FZSealProp : Actor
{
	Default { Radius 8; Height 26; +SOLID; ProjectilePassHeight -16; }
	States { Spawn: FZSF A -1; Stop; }
}
class FZScriptProp : Actor
{
	Default { Radius 12; Height 18; +SOLID; ProjectilePassHeight -16; }
	States { Spawn: FZSB A -1; Stop; }
}

// P1 第一章培训室：补光灯可以打灭，三盏全灭只会触发一次周队提示。
// 外形沿用 FZLS，不新增美术；死亡帧用引擎隐形占位，让灯直接消失。
class FZTrainLight : FZLightProp
{
	Default
	{
		Health 18;
		+SHOOTABLE
		+NOBLOOD
	}
	States
	{
	Spawn:
		FZLS A -1 Bright;
		Stop;
	Death:
		TNT1 A 0;
		Stop;
	}
}

class FZLightDown : Inventory
{
	Default { Inventory.MaxAmount 3; +INVENTORY.UNDROPPABLE; }
}

// 第二章拍卖台 Boss 房：四个换位落点的全息地灯/号牌。
// 不参与碰撞、不受重力，Boss/玩家/Boss 证据都能直接站在落点上。
class FZAuctionLamp : Actor
{
	Default
	{
		Radius 10;
		Height 48;
		+NOBLOCKMAP
		+NOGRAVITY
		RenderStyle "Normal";
	}
}
class FZAuction1 : FZAuctionLamp
{
	States { Spawn: FZTA A -1 Bright; Stop; }
}
class FZAuction2 : FZAuctionLamp
{
	States { Spawn: FZTB A -1 Bright; Stop; }
}
class FZAuction3 : FZAuctionLamp
{
	States { Spawn: FZTC A -1 Bright; Stop; }
}
class FZAuction4 : FZAuctionLamp
{
	States { Spawn: FZTD A -1 Bright; Stop; }
}

// 第三章假警局布景道具：三脚架摄像机、无徽章的道具制服架、现金快递箱。
class FZStageCamProp : Actor
{
	Default { Radius 9; Height 44; +SOLID; ProjectilePassHeight -16; }
	States { Spawn: FZCM A -1; Stop; }
}
class FZUniformRackProp : Actor
{
	Default { Radius 14; Height 52; +SOLID; ProjectilePassHeight -16; }
	States { Spawn: FZUR A -1; Stop; }
}
class FZCashBoxProp : Actor
{
	Default { Radius 14; Height 24; +SOLID; ProjectilePassHeight -16; }
	States { Spawn: FZCB A -1; Stop; }
}

// 第四章：三台独立升降台（A: L1<->L2, B: L2<->L3, C: L3<->根核 576）。
// 按钮都是车台内的可交互实体，各自跟随自己的车台地板；移动用原版
// Doom 的 Floor_MoveToValue（A_CallSpecial 37，速度 12），不是传送。
class FZElevatorButton : Actor
{
	Default
	{
		Radius 8;
		Height 28;
		+SOLID
		+NOBLOOD
		+NOGRAVITY
		+NOTELEPORT
	}
	virtual int TargetFloor() const { return 0; }
	virtual name NeedCard() const { return ''; }
	virtual int LiftTag() const { return 4041; }
	virtual double LiftX() const { return 1376.0; }
	virtual double LiftY() const { return 1248.0; }
	// 外呼按钮站在固定楼层，不能跟着车台升降；车内按钮才跟随车台。
	virtual bool TracksCar() const { return true; }

	override void Tick()
	{
		Super.Tick();
		if (!TracksCar()) return;
		Sector car = level.PointInSector((LiftX(), LiftY()));
		if (car != null && abs(Z - car.CenterFloor()) > 0.5)
			SetZ(car.CenterFloor());
	}

	override bool Used(Actor user)
	{
		if (user == null || user.player == null) return false;
		name need = NeedCard();
		if (need != '' && user.CountInv(need) == 0)
		{
			user.A_StartSound("fz/lift_deny", CHAN_AUTO, 0, 0.7);
			FZRadioHandler.SayNowGlobal(4810, 2);
			Console.Printf("FZDBG: lift deny need=%s", need);
			return true;
		}
		int target = TargetFloor();
		Sector car = level.PointInSector((LiftX(), LiftY()));
		if (car == null) return true;
		double cur = car.CenterFloor();
		if (abs(cur - target) < 1.0)
		{
			Console.Printf("FZDBG: lift already floor=%d", target);
			return true;
		}
		bool ok = A_CallSpecial(37, LiftTag(), 12, target, 0, 0);
		Console.Printf("FZDBG: lift request tag=%d target=%d from=%.0f ok=%d", LiftTag(), target, cur, ok ? 1 : 0);
		if (ok) user.A_StartSound("fz/lift_start", CHAN_AUTO, 0, 0.8);
		return true;
	}
}
class FZFloorBtn1 : FZElevatorButton
{
	override int TargetFloor() const { return 0; }
	States { Spawn: FZBT A -1 Bright; Stop; }
}
class FZFloorBtn2 : FZElevatorButton
{
	override int TargetFloor() const { return 192; }
	override name NeedCard() const { return 'BlueCard'; }
	States { Spawn: FZBT B -1 Bright; Stop; }
}
class FZLiftBUp : FZElevatorButton
{
	override int TargetFloor() const { return 384; }
	override name NeedCard() const { return 'YellowCard'; }
	override int LiftTag() const { return 4042; }
	override double LiftX() const { return 2240.0; }
	override double LiftY() const { return 1472.0; }
	States { Spawn: FZBT C -1 Bright; Stop; }
}
class FZLiftBDown : FZElevatorButton
{
	override int TargetFloor() const { return 192; }
	override int LiftTag() const { return 4042; }
	override double LiftX() const { return 2240.0; }
	override double LiftY() const { return 1472.0; }
	States { Spawn: FZBT E -1 Bright; Stop; }
}
class FZLiftCUp : FZElevatorButton
{
	override int TargetFloor() const { return 576; }
	override name NeedCard() const { return 'RedCard'; }
	override int LiftTag() const { return 4043; }
	override double LiftX() const { return 2464.0; }
	override double LiftY() const { return 1056.0; }
	States { Spawn: FZBT D -1 Bright; Stop; }
}
class FZLiftCDown : FZElevatorButton
{
	override int TargetFloor() const { return 384; }
	override int LiftTag() const { return 4043; }
	override double LiftX() const { return 2464.0; }
	override double LiftY() const { return 1056.0; }
	States { Spawn: FZBT E -1 Bright; Stop; }
}

// 下层候梯侧的“召回”按钮。只负责把已经升到上层、空置的车台叫回
// 你这一层（目标就是本层地板），不改变车内原有的上下行按钮权限。
// 这样就算玩家阵亡重生、意外离开或旧存档里车台留在上层，也不会卡关。
class FZLiftACallLow : FZFloorBtn1
{
	override bool TracksCar() const { return false; }
}
class FZLiftBCallLow : FZLiftBDown
{
	override bool TracksCar() const { return false; }
}
class FZLiftCCallLow : FZLiftCDown
{
	override bool TracksCar() const { return false; }
}

class FZPhoneRead : Inventory
{
	Default { Inventory.MaxAmount 1; +INVENTORY.UNDROPPABLE; }
}

// 小陈留下的手机：可选拾取，拿到的只是只读线索和三条周队旁白，
// 不加货币、不改分、不参与三道门禁。
class FZVictimPhone : Inventory
{
	Default
	{
		Radius 12;
		Height 10;
		+FLOORCLIP
		+INVENTORY.UNDROPPABLE
		Inventory.PickupSound "fz/keycard";
	}
	States
	{
	Spawn:
		FZPH A -1 Bright;
		Stop;
	}

	override bool TryPickup(in out Actor toucher)
	{
		if (toucher == null || toucher.player == null) return false;
		toucher.GiveInventory("FZPhoneRead", 1);
		FZRadioHandler.SayGlobal(1804, 0);
		FZRadioHandler.SayGlobal(1805, 0);
		FZRadioHandler.SayGlobal(1806, 0);
		GoAwayAndDie();
		return true;
	}
}

// 地上的"红包"诱饵：捡了不是白捡 —— 身后立刻冒出两只伏击的刷手，不掉血。
// 教的是"天上不会掉红包"，但只用一次心跳，不用一个字。
// 用 TryPickup + GoAwayAndDie（和 FZApp 同一套路）：不进背包，所以摆几个
// 就能触发几次，不会出现"背包里已经有一个、第二个捡不起来"。
class FZRedPacketBait : Inventory
{
	Default
	{
		Height 8;
		Radius 8;
		+FLOORCLIP
		+INVENTORY.UNDROPPABLE
		Inventory.PickupSound "";
	}
	States
	{
	Spawn:
		FZRT A -1 Bright;
		Stop;
	}

	override bool TryPickup(in out Actor toucher)
	{
		if (toucher == null || toucher.player == null) return false;
		// 伏击从身后冒出来：比"正前方刷怪"更像被算计，也不挡玩家枪口。
		FZMonsterUtil.SpawnAdds(toucher, "FZShill", 2, 64);
		A_StartSound("fz/alarm", CHAN_AUTO);
		GoAwayAndDie();
		return true;
	}
}

// -------------------------------------------------------- briefing ------

// Invisible map actor. It used to stream three briefing banners; since R2 the
// radio carries the briefing, so this is kept only as a map/probe anchor (and
// self-destructs after a short delay). Do not push text from here.
class FZBriefingActor : Actor
{
	int mTimer;

	Default
	{
		Height 1;
		Radius 1;
		RenderStyle "None";
		+NOGRAVITY
		+NOBLOCKMAP
		+INVISIBLE
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		ChangeTid(3944);
		mTimer = 45;
	}

	override void Tick()
	{
		Super.Tick();
		// R2 起开场引导由无线电（周队）承担，中间不再刷三条简报横幅。
		// 物件保留：地图生成与 FZBOT: spawns brief=1 的探针仍要能看见它。
		if (--mTimer > 0) return;
		Destroy();
	}
}

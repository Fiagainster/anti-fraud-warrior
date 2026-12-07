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

// 看过开场说明。新游戏进第一章时 HUD 发现没有它就弹 FZIntroMenu；看完由
// FZPlayEvents 发放。不随章节清零，读档也不受影响。
class FZIntroSeen : Inventory
{
	Default { Inventory.MaxAmount 1; }
}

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
			// Dispose like FZMsgItemBase: Destroy(), not Amount = 0, or a
			// zero-count ghost stays in the inventory and keeps blocking.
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

// ------------------------------------------------------------ messages --

// Message carrier attached to the player. The HUD (ui scope) reads MsgId and
// draws the matching text; the item destroys itself when Life runs out.
// Three slots are enough because the banner only ever shows one line group.
class FZMsgItemBase : Inventory abstract
{
	int MsgId;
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
			// Destroy(), not "Amount = 0": the engine only removes an
			// inventory item whose amount hit zero when it goes through
			// DepleteOrDestroy, and a bare Amount=0 leaves a zero-count
			// item behind. FZMsgItemBase.Push() looks for a free slot with
			// FindInventory, which still found those ghosts - so after the
			// three briefing lines every later banner (识破/正确/红卡)
			// silently never appeared again.
			if (Life <= 0) Destroy();
		}
	}

	// Push a message onto the player's banner queue (play scope).
	static void Push(Actor pl, int id, int life)
	{
		if (pl == null || pl.player == null) return;
		name slot;
		if (pl.FindInventory("FZMsg1") == null) slot = 'FZMsg1';
		else if (pl.FindInventory("FZMsg2") == null) slot = 'FZMsg2';
		else if (pl.FindInventory("FZMsg3") == null) slot = 'FZMsg3';
		else return;
		let m = FZMsgItemBase(Actor.Spawn(slot));
		if (m == null) return;
		m.MsgId = id;
		m.Life = life;
		m.AttachToOwner(pl);
	}
}

class FZMsg1 : FZMsgItemBase {}
class FZMsg2 : FZMsgItemBase {}
class FZMsg3 : FZMsgItemBase {}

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
	}

	override bool TryPickup(in out Actor toucher)
	{
		if (done || mCool > 0) return false;
		if (toucher == null || toucher.player == null) return false;
		// Already answered this gate? Its stage token is already carried.
		// Gate ids end in 1/2 (11/12, 21/22, 31/32), i.e. "first/second
		// gate of this chapter", and FZPlayEvents.WorldLoaded clears the
		// tokens on every map load - so this check is per chapter and can
		// never be satisfied by the previous chapter's progress.
		name need;
		switch (GateId() % 10)
		{
			case 1: need = 'FZStage1'; break;
			case 2: need = 'FZStage2'; break;
			case 3: need = 'FZStageC'; break;
			default: need = 'FZHidden'; break;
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
			FZRadioHandler.SayGlobal(FZRadioData.Approach(GateId()), 1);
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

// --------------------------------------------------------- pickups ------

// Evidence crate: gives evidence count + the RedCard "证据链" key that opens
// the trial gate. Sprite is a placeholder drawn by tools/gen_props.py; the
// final art replaces art/sprites/FZEV/A.png and keeps the same name.
class FZEvidencePickup : Inventory
{
	Default
	{
		Height 16;
		Radius 12;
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
		FZMsgItemBase.Push(toucher, 901, 210);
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
		FZMsgItemBase.Push(toucher, 903, 260);
		GoAwayAndDie();
		return true;
	}
}

// -------------------------------------------------------- briefing ------

// Invisible map actor that streams the chapter briefing as banner messages.
class FZBriefingActor : Actor
{
	int mLine;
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

	private int NextBriefId()
	{
		int base = 0;
		if (level.mapname == "FZ01") base = 100;
		else if (level.mapname == "FZ02") base = 200;
		else if (level.mapname == "FZ03") base = 300;
		if (base == 0) return 0;
		mLine++;
		if (mLine <= 3) return base + mLine;
		return 0;
	}
}

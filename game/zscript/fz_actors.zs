// fz_actors.zs - 自制角色：把原版 6 个怪物全部换成自研美术
//
// 原则：换皮不换脑子。每个类都 `: 原版类 replaces 原版类`，健康/速度/伤害/
// 寻路/掉落全部继承，一个字都不改；只覆盖 `States` 里的精灵名和帧序列。
// 地图侧也不用动——地图里放的是 3004/3001/3002/3003/3005 这些原版 ednum，
// 引擎在生成时自动换成本类（这就是 replaces 的作用）。
//
// 帧字母与状态一一对应，13 帧用满 A-M（docs/角色美术设计.md §3）：
//   A 待机 / B-E 行走 / F-G 攻击 / H 受击 / I-M 死亡
//
// 死亡帧必须保留原版的三个关键调用，否则玩法会坏：
//   A_Scream      死亡音效
//   A_NoBlocking  解除碰撞（漏了地上会留一堵看不见的墙）
//   A_BossDeath   只有 Boss 有，漏了关卡结束不了
//
// 美术来源：art/sprites/<精灵名>/<帧>.png（生成端见仓库外的 生图/pixelpipe）
//   FZFR 刷手      ← 原 ZombieMan   （家族 A 原型）
//   FZLN 跑分马仔  ← 原 ShotgunGuy   （FZFR 土黄变体）
//   FZSC 黄牛      ← 原 DoomImp      （家族 B 原型）
//   FZBK 黑市掮客  ← 原 Demon        （FZSC 褐变体）
//   FZCP 假警察    ← 原 Cacodemon    （家族 C 原型）
//   FZCH 影子会长  ← 原 BaronOfHell  （FZCP 黑红变体，放大 1.7 倍当 Boss）

// ------------------------------------------------------- 语音闸门 --
// 三类怪（刷手/跑分马仔/黄牛）数量最多，三类最少（黑市/假警察/会长）就几只。
// 两头的做法都不对：
//   - 每只都喊：一个房间十只刷手同时看见你，十条"亲，刷单返利"叠在一起；
//   - 每章只喊一次：一整局就听见一句，太假。
// 所以用"冷却 + 概率"：同一个玩家 8 秒内只会触发一次登场白，且只有约 4 成
// 概率真的开口。一章打下来能听到十来次，但同一时刻不会叠。
// 死亡/受伤的冷却更短（5 s / 4 s），因为一枪打死一片时更该"只留一句"。
//
// 逻辑放在这里，各类只留一层薄包装（A_SightVoice 等），免得三份拷贝走样。

// ---------------------------------------------------------------- 刷手
class FZShill : ZombieMan replaces ZombieMan
{
	Default
	{
		Health 32;
		Speed 8;
		PainChance 190;
		BloodColor "50 55 45";
		Obituary "%o 被刷手拉着一起刷了单，再没醒。";
		// 登场白交给下面的 A_SightVoice（每章只响一次），所以 SeeSound 必须留空：
		// 不写的话引擎转 See 时会先播一遍继承来的原版叫声，等于多一层"怪叫"。
		SeeSound "";
		// 受击不挂：刷手数量最多，PainChance 190 意味着几乎每发子弹都触发，
		// 挂上就是"整场都有人在喊别打了"。受击的反馈靠血花和退步已经够了。
		// 素材仍在包里（FZSHL_PAIN），要改回来只需把这里指回去。
		PainSound "";
		DeathSound "fz/voice/shill_death";
	}

	// 薄包装：逻辑在文件顶部的 FZVoiceSight / FZVoiceDeath
	action void A_SightVoice() { FZVoiceCoolBase.Sight(self, "fz/voice/shill_sight", 100); }
	action void A_DeathVoice() { FZVoiceCoolBase.Death(self, "fz/voice/shill_death"); }

	States
	{
	Spawn:
		FZFR A 10 A_Look;
		Loop;
	See:
		FZFR B 1 A_SightVoice;
		FZFR B 3 A_Chase;
		FZFR C 4 A_Chase;
		FZFR D 4 A_Chase;
		FZFR E 4 A_Chase;
		Loop;
	Missile:
		FZFR F 6 A_FaceTarget;
		FZFR G 6 A_PosAttack;
		Goto See;
	Pain:
		FZFR H 3 A_Pain;
		Goto See;
	Death:
		FZFR I 5 A_DeathVoice;
		FZFR J 5 A_Fall;
		FZFR K 5;
		FZFR L 5 A_NoBlocking;
		FZFR M -1;
		Stop;
	// 原版 ZombieMan 有 XDeath（被霰弹/爆炸打成碎块时走这条），不覆盖的话
	// 引擎会回退到原版的 POSS 帧，玩家就会看见一张 Freedoom 图。
	// 注意 XDeath 走的是 A_XScream——它播的是 IWAD 的 misc/gibbed，
	// 跟 DeathSound 无关。不换成自己的语音，被打碎时还是会听见原版响声。
	XDeath:
		FZFR I 5 A_DeathVoice;
		FZFR J 5 A_Fall;
		FZFR K 5;
		FZFR L 5 A_NoBlocking;
		FZFR M -1;
		Stop;
	}
}

// ---------------------------------------------------------------- 跑分马仔
// 原 ShotgunGuy：中距连射。保持"一梭两发"的节奏。
class FZRunner : ShotgunGuy replaces ShotgunGuy
{
	Default
	{
		Obituary "%o 的流水跑到头了。";
		SeeSound "";                                  // 见 A_SightVoice
		PainSound "";                                 // 理由同 FZShill：中距连射怪，受击太密
		DeathSound "fz/voice/runner_death";
	}

	action void A_SightVoice() { FZVoiceCoolBase.Sight(self, "fz/voice/runner_sight", 100); }
	action void A_DeathVoice() { FZVoiceCoolBase.Death(self, "fz/voice/runner_death"); }

	States
	{
	Spawn:
		FZLN A 10 A_Look;
		Loop;
	See:
		FZLN B 1 A_SightVoice;
		FZLN B 2 A_Chase;
		FZLN C 3 A_Chase;
		FZLN D 3 A_Chase;
		FZLN E 3 A_Chase;
		Loop;
	Missile:
		FZLN F 8 A_FaceTarget;
		FZLN G 8 A_SPosAttack;
		FZLN F 8 A_FaceTarget;
		FZLN G 8 A_SPosAttack;
		Goto See;
	Pain:
		FZLN H 3 A_Pain;
		Goto See;
	Death:
		FZLN I 5 A_DeathVoice;
		FZLN J 5 A_Fall;
		FZLN K 5;
		FZLN L 5 A_NoBlocking;
		FZLN M -1;
		Stop;
	XDeath:
		FZLN I 5 A_DeathVoice;
		FZLN J 5 A_Fall;
		FZLN K 5;
		FZLN L 5 A_NoBlocking;
		FZLN M -1;
		Stop;
	}
}

// ---------------------------------------------------------------- 黄牛
// 原 DoomImp：近战爪击 + 远程抛射，两个状态指向同一动作函数。
class FZScalper : DoomImp replaces DoomImp
{
	Default
	{
		Obituary "%o 成了又一茬韭菜。";
		SeeSound "";                                  // 见 A_SightVoice
		PainSound "";                                 // 理由同 FZShill：远程火球手，挨打频率高
		DeathSound "fz/voice/scalper_death";
	}

	action void A_SightVoice() { FZVoiceCoolBase.Sight(self, "fz/voice/scalper_sight", 100); }
	action void A_DeathVoice() { FZVoiceCoolBase.Death(self, "fz/voice/scalper_death"); }

	States
	{
	Spawn:
		FZSC A 10 A_Look;
		Loop;
	See:
		FZSC B 1 A_SightVoice;
		FZSC B 2 A_Chase;
		FZSC C 3 A_Chase;
		FZSC D 3 A_Chase;
		FZSC E 3 A_Chase;
		Loop;
	Melee:
	Missile:
		FZSC F 8 A_FaceTarget;
		FZSC G 8 A_TroopAttack;
		Goto See;
	Pain:
		FZSC H 3 A_Pain;
		Goto See;
	Death:
		FZSC I 5 A_DeathVoice;
		FZSC J 5 A_Fall;
		FZSC K 5;
		FZSC L 5 A_NoBlocking;
		FZSC M -1;
		Stop;
	// 原版 DoomImp 有 XDeath，理由同 FZShill。
	XDeath:
		FZSC I 5 A_DeathVoice;
		FZSC J 5 A_Fall;
		FZSC K 5;
		FZSC L 5 A_NoBlocking;
		FZSC M -1;
		Stop;
	}
}

// ---------------------------------------------------------------- 黑市掮客
// 原 Demon：只会近身冲撞，所以只给 Melee。
class FZBroker : Demon replaces Demon
{
	Default
	{
		Obituary "%o 被中间人抽走了最后一笔。";
		// 数量少，登场白直接用原生 SeeSound，不需要闸门
		SeeSound "fz/voice/broker_sight";
		// 受击/死亡改用 A_PainVoice / A_DeathVoice（概率 + 冷却），这里必须留空，
		// 否则 A_Pain 先播一遍、自定义的再叠一遍。
		PainSound "";
		DeathSound "";
	}

	action void A_PainVoice() { FZVoiceCoolBase.Pain(self, "fz/voice/broker_pain", 150); }
	action void A_DeathVoice() { FZVoiceCoolBase.Death(self, "fz/voice/broker_death"); }

	States
	{
	Spawn:
		FZBK A 10 A_Look;
		Loop;
	See:
		FZBK B 3 A_Chase;
		FZBK C 3 A_Chase;
		FZBK D 3 A_Chase;
		FZBK E 3 A_Chase;
		Loop;
	Melee:
		FZBK F 8 A_FaceTarget;
		FZBK G 8 A_SargAttack;
		Goto See;
	Pain:
		FZBK H 2 A_PainVoice;
		Goto See;
	Death:
		FZBK I 8 A_DeathVoice;
		FZBK J 8 A_Fall;
		FZBK K 8;
		FZBK L 8 A_NoBlocking;
		FZBK M -1;
		Stop;
	}
}

// ---------------------------------------------------------------- 假警察
// 原 Cacodemon：浮空 + 远程咬击。不画腿，袍角下垂，正好对上浮空。
class FZFakeCop : Cacodemon replaces Cacodemon
{
	Default
	{
		Obituary "%o 被「王警官」要求配合调查，再没回来。";
		SeeSound "fz/voice/cop_sight";
		PainSound "";
		DeathSound "";
	}

	action void A_PainVoice() { FZVoiceCoolBase.Pain(self, "fz/voice/cop_pain", 150); }
	action void A_DeathVoice() { FZVoiceCoolBase.Death(self, "fz/voice/cop_death"); }

	States
	{
	Spawn:
		FZCP A 10 A_Look;
		Loop;
	See:
		FZCP B 3 A_Chase;
		FZCP C 3 A_Chase;
		FZCP D 3 A_Chase;
		FZCP E 3 A_Chase;
		Loop;
	Melee:
	Missile:
		FZCP F 5 A_FaceTarget;
		FZCP G 5 A_HeadAttack;
		Goto See;
	Pain:
		FZCP H 3 A_PainVoice;
		Goto See;
	Death:
		FZCP I 8 A_DeathVoice;
		FZCP J 8 A_Fall;
		FZCP K 8;
		FZCP L 8 A_NoBlocking;
		FZCP M -1;
		Stop;
	}
}

// ---------------------------------------------------------------- 影子会长
// 原 BaronOfHell：Boss。Scale 只放大表现，不动碰撞盒（Height 继承原版），
// 所以玩法手感与原版 Boss 完全一致。
class FZChairman : BaronOfHell replaces BaronOfHell
{
	// Finale only: three boss-room shield questions (FZGate45..47) must be
	// answered before the "织网人" can be hurt. Other chapters keep the
	// original boss behaviour because the map name is not FZ04.
	int mFinaleShieldState;
	int mFormPhase;

	override void Tick()
	{
		Super.Tick();
		// Same silhouette, three escalating forms for the three case bosses.
		if (level.mapname != "FZ04")
		{
			int phase = health * 3 <= SpawnHealth() ? 2
				: (health * 3 <= SpawnHealth() * 2 ? 1 : 0);
			if (phase != mFormPhase)
			{
				mFormPhase = phase;
				A_SetScale(1.7 + 0.14 * phase);
				A_SetRenderStyle(1.0, phase == 0 ? STYLE_Normal : STYLE_Add);
				A_SpawnParticle(phase == 2 ? 0xFF4020 : 0xFFB040, SPF_FULLBRIGHT, 18, 2.0);
			}
		}
		if (level.mapname == "FZ04")
		{
			// True knowledge shield: all three boss-room terminals (45/46/47)
			// must be answered before the 织网人 can be hurt. Set the flag
			// AFTER Super.Tick(): some actor state changes run inside the
			// base tick and can otherwise re-enable damage.
			Actor p = players[0].mo;
			bool shielded = p == null
				|| p.CountInv("FZShield1") == 0
				|| p.CountInv("FZShield2") == 0
				|| p.CountInv("FZShield3") == 0;
			bInvulnerable = shielded;
			Speed = 0;
		}
	}

	Default
	{
		Scale 1.7;
		Obituary "%o 在影子会长的判决书上签了字。";
		// Boss 三个槽位全挂：全场只有一只，不会叠音，也值一句完整的话
		SeeSound "fz/voice/chairman_sight";
		PainSound "fz/voice/chairman_pain";
		DeathSound "fz/voice/chairman_death";
	}

	States
	{
	Spawn:
		FZCH A 10 A_Look;
		Loop;
	See:
		FZCH B 3 A_Chase;
		FZCH C 3 A_Chase;
		FZCH D 3 A_Chase;
		FZCH E 3 A_Chase;
		Loop;
	Melee:
	Missile:
		FZCH F 8 A_FaceTarget;
		FZCH G 8 A_BruisAttack;
		Goto See;
	Pain:
		FZCH H 2 A_Pain;
		Goto See;
	Death:
		FZCH I 8 A_Scream;
		FZCH J 8 A_Fall;
		FZCH K 8;
		FZCH L 8 A_NoBlocking;
		FZCH M -1 A_BossDeath;
		Stop;
	}
}


// ------------------------------------------------------- 织网人（终章） --
// A separate class, not another recolor of FZChairman: the finale boss gets
// its own 96x120 sprite, cast, voice and three phases.
class FZWeaver : FZChairman
{
	int mWeaverPhase;

	override void Tick()
	{
		Super.Tick();
		int pct = health * 100 / max(1, SpawnHealth());
		int phase = pct <= 33 ? 3 : (pct <= 66 ? 2 : (pct <= 85 ? 1 : 0));
		if (phase > mWeaverPhase)
		{
			mWeaverPhase = phase;
			A_SetScale(1.0 + 0.05 * phase);
			A_SetRenderStyle(phase >= 2 ? 0.92 : 1.0, phase >= 2 ? STYLE_Add : STYLE_Normal);
			A_SpawnParticle(phase >= 2 ? 0xFF3020 : 0xFFC040, SPF_FULLBRIGHT, 28, 2.4);
			if (phase == 1) A_StartSound("fz/voice/weaver_p1", CHAN_VOICE);
			if (phase == 2) A_StartSound("fz/voice/weaver_p2", CHAN_VOICE);
			if (phase == 3) A_StartSound("fz/voice/weaver_p3", CHAN_VOICE);
		}
	}

	Default
	{
		Health 3200;
		Radius 30;
		Height 112;
		Mass 900;
		Scale 1.0;
		PainChance 12;
		Speed 1;
		Obituary "%o 被织网人收进了最后一张网。";
		SeeSound "fz/voice/weaver_sight";
		PainSound "fz/voice/weaver_pain";
		DeathSound "fz/voice/weaver_death";
	}

	States
	{
	Spawn:
		FZWV A 10 A_Look;
		Loop;
	See:
		FZWV B 4 A_Chase;
		FZWV C 4 A_Chase;
		FZWV D 4 A_Chase;
		FZWV E 4 A_Chase;
		FZWV F 4 A_Chase;
		Loop;
	Melee:
	Missile:
		FZWV G 8 A_FaceTarget;
		FZWV H 8 A_BruisAttack;
		Goto See;
	Pain:
		FZWV H 3 A_Pain;
		Goto See;
	Death:
		FZWV I 8 A_Scream;
		FZWV J 8 A_Fall;
		FZWV K 8;
		FZWV L 8 A_NoBlocking;
		FZWV M -1 A_BossDeath;
		Stop;
	}
}

// ------------------------------------------------- R4/R5 预留：新怪占位 --
//
// R3 先把“原型 + 自定义 ednum + 类”留好，R4 地图可以直接放怪；R5 只换精灵/
// 调色板/攻击帧，不换 AI、不改地图编号。四只都继承现有家族，避免新开骨架。
//
//   3950 FZLinker   引流客   ← ChaingunGuy（连发）
//   3951 FZCarder   卡农     ← FZBroker（Demon）半透明
//   3952 FZLedger   账房     ← FZScalper（Imp）占位；R5 换追踪弹
//   3953 FZUnsealer 解封匠   ← FZFakeCop（Cacodemon）精英；R5 加增益

class FZLinker : ChaingunGuy
{
	Default
	{
		Health 45;
		Speed 9;
		Obituary "%o 被引流客的链接埋了。";
		SeeSound "";
		PainSound "";
		DeathSound "fz/voice/runner_death";
	}

	action void A_SightVoice() { FZVoiceCoolBase.Sight(self, "fz/voice/runner_sight", 100); }
	action void A_DeathVoice() { FZVoiceCoolBase.Death(self, "fz/voice/runner_death"); }

	States
	{
	Spawn:
		FZLN A 10 A_Look;
		Loop;
	See:
		FZLN B 1 A_SightVoice;
		FZLN B 2 A_Chase;
		FZLN C 3 A_Chase;
		FZLN D 3 A_Chase;
		FZLN E 3 A_Chase;
		Loop;
	Missile:
		FZLN F 5 A_FaceTarget;
		FZLN G 3 A_CPosAttack;
		FZLN F 4 A_FaceTarget;
		FZLN G 3 A_CPosAttack;
		Goto See;
	Pain:
		FZLN H 3 A_Pain;
		Goto See;
	Death:
		FZLN I 5 A_DeathVoice;
		FZLN J 5 A_Fall;
		FZLN K 5;
		FZLN L 5 A_NoBlocking;
		FZLN M -1;
		Stop;
	XDeath:
		FZLN I 5 A_DeathVoice;
		FZLN J 5 A_Fall;
		FZLN K 5;
		FZLN L 5 A_NoBlocking;
		FZLN M -1;
		Stop;
	}
}

class FZCarder : FZBroker
{
	Default
	{
		Health 70;
		Speed 10;
		Alpha 0.55;
		RenderStyle "Translucent";
		Obituary "%o 被卡农收走了最后一张卡。";
	}
	States
	{
	Spawn:
		FZCD A 10 A_Look;
		Loop;
	See:
		FZCD B 3 A_Chase;
		FZCD C 3 A_Chase;
		FZCD D 3 A_Chase;
		FZCD E 3 A_Chase;
		Loop;
	Melee:
		FZCD F 8 A_FaceTarget;
		FZCD G 8 A_SargAttack;
		Goto See;
	Pain:
		FZCD H 2 A_PainVoice;
		Goto See;
	Death:
		FZCD I 8 A_DeathVoice;
		FZCD J 8 A_Fall;
		FZCD K 8;
		FZCD L 8 A_NoBlocking;
		FZCD M -1;
		Stop;
	}
}

class FZLedger : FZScalper
{
	Default
	{
		Health 60;
		Scale 0.95;
		Obituary "%o 的流水被账房记到了最后一页。";
	}
	States
	{
	Spawn:
		FZLG A 10 A_Look;
		Loop;
	See:
		FZLG B 1 A_SightVoice;
		FZLG B 2 A_Chase;
		FZLG C 3 A_Chase;
		FZLG D 3 A_Chase;
		FZLG E 3 A_Chase;
		Loop;
	Melee:
	Missile:
		FZLG F 8 A_FaceTarget;
		FZLG G 8 A_TroopAttack;
		Goto See;
	Pain:
		FZLG H 3 A_Pain;
		Goto See;
	Death:
		FZLG I 5 A_DeathVoice;
		FZLG J 5 A_Fall;
		FZLG K 5;
		FZLG L 5 A_NoBlocking;
		FZLG M -1;
		Stop;
	XDeath:
		FZLG I 5 A_DeathVoice;
		FZLG J 5 A_Fall;
		FZLG K 5;
		FZLG L 5 A_NoBlocking;
		FZLG M -1;
		Stop;
	}
}

class FZUnsealer : FZFakeCop
{
	Default
	{
		Health 180;
		Scale 1.15;
		Obituary "%o 被解封匠从名单里划掉了。";
	}
	States
	{
	Spawn:
		FZUZ A 10 A_Look;
		Loop;
	See:
		FZUZ B 3 A_Chase;
		FZUZ C 3 A_Chase;
		FZUZ D 3 A_Chase;
		FZUZ E 3 A_Chase;
		Loop;
	Melee:
	Missile:
		FZUZ F 5 A_FaceTarget;
		FZUZ G 5 A_HeadAttack;
		Goto See;
	Pain:
		FZUZ H 3 A_PainVoice;
		Goto See;
	Death:
		FZUZ I 8 A_DeathVoice;
		FZUZ J 8 A_Fall;
		FZUZ K 8;
		FZUZ L 8 A_NoBlocking;
		FZUZ M -1;
		Stop;
	}
}

// ------------------------------------------------------- ending cards ---
//
// Engine `cast` can only draw an actor's sprite and cannot print text. The
// 10 case cards are therefore full 320x200 sprites; the cast sequence after
// the enemy lineup becomes the educational "因果巡演". No gameplay state,
// no map impact.
class FZCaseCard1 : Actor
{
	Default { +NOBLOCKMAP +NOGRAVITY; Height 200; Radius 1; }
	States { Spawn: FZ01 A -1; Stop; }
}
class FZCaseCard2 : Actor
{
	Default { +NOBLOCKMAP +NOGRAVITY; Height 200; Radius 1; }
	States { Spawn: FZ02 A -1; Stop; }
}
class FZCaseCard3 : Actor
{
	Default { +NOBLOCKMAP +NOGRAVITY; Height 200; Radius 1; }
	States { Spawn: FZ03 A -1; Stop; }
}
class FZCaseCard4 : Actor
{
	Default { +NOBLOCKMAP +NOGRAVITY; Height 200; Radius 1; }
	States { Spawn: FZ04 A -1; Stop; }
}
class FZCaseCard5 : Actor
{
	Default { +NOBLOCKMAP +NOGRAVITY; Height 200; Radius 1; }
	States { Spawn: FZ05 A -1; Stop; }
}
class FZCaseCard6 : Actor
{
	Default { +NOBLOCKMAP +NOGRAVITY; Height 200; Radius 1; }
	States { Spawn: FZ06 A -1; Stop; }
}
class FZCaseCard7 : Actor
{
	Default { +NOBLOCKMAP +NOGRAVITY; Height 200; Radius 1; }
	States { Spawn: FZ07 A -1; Stop; }
}
class FZCaseCard8 : Actor
{
	Default { +NOBLOCKMAP +NOGRAVITY; Height 200; Radius 1; }
	States { Spawn: FZ08 A -1; Stop; }
}
class FZCaseCard9 : Actor
{
	Default { +NOBLOCKMAP +NOGRAVITY; Height 200; Radius 1; }
	States { Spawn: FZ09 A -1; Stop; }
}
class FZCaseCard10 : Actor
{
	Default { +NOBLOCKMAP +NOGRAVITY; Height 200; Radius 1; }
	States { Spawn: FZ10 A -1; Stop; }
}

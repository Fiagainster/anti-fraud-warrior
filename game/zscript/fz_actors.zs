// fz_actors.zs - 自制角色：把原版 6 个怪物全部换成自研美术
//
// 原则：换皮不换脑子。每个类都 `: 原版类 replaces 原版类`，健康/速度/伤害/
// 寻路/掉落全部继承，一个字都不改；只覆盖 `States` 里的精灵名和帧序列。
// 地图侧也不用动——地图里放的是 3004/3001/3002/3003/3005 这些原版 ednum，
// 引擎在生成时自动换成本类（这就是 replaces 的作用）。
//
// 帧字母与状态一一对应，13 帧用满 A-M：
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

// 非血腥受击：怪物是网络空间的数据实体，被打中时迸出的是坏点碎片，
// 不是血。引擎在受伤/死亡时按 BloodType 生成这些小颗粒；三档都指到
// 同一套青白/琥珀像素，避免暴击/贯穿仍回退到 Freedoom 的 BLUD 血滴。
class FZDataChip : Actor
{
	Default
	{
		Radius 2;
		Height 4;
		Mass 5;
		+NOBLOCKMAP
		+NOBLOOD
		+NOTELEPORT
		+MISSILE
		+DROPOFF
		+CANNOTPUSH
		+ALLOWPARTICLES
		+DONTTRANSLATE
		RenderStyle "Add";
		Alpha 0.95;
	}
	States
	{
	Spawn:
		FZHT A 3 Bright;
		FZHT B 3 Bright;
		FZHT C 4 Bright;
		FZHT D 5 Bright;
		Stop;
	}
}

// ---------------------------------------------------------------- 刷手
class FZShill : ZombieMan replaces ZombieMan
{
	Default
	{
		Health 32;
		Speed 8;
		PainChance 190;
		BloodType "FZDataChip", "FZDataChip", "FZDataChip";
		BloodColor "110 235 255";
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
		FZFR F 3 A_FaceTarget;
		FZFR G 2 A_PosAttack;
		FZFR F 2 A_FaceTarget;
		FZFR G 2 A_PosAttack;
		FZFR G 12;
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
		BloodType "FZDataChip", "FZDataChip", "FZDataChip";
		BloodColor "110 235 255";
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
		FZRN A 10 A_Look;
		Loop;
	See:
		FZRN B 1 A_SightVoice;
		FZRN B 2 A_Chase;
		FZRN C 3 A_Chase;
		FZRN D 3 A_Chase;
		FZRN E 3 A_Chase;
		Loop;
	Missile:
		FZRN F 6 A_FaceTarget;
		TNT1 A 0 A_JumpIfCloser(192, "Close");
		FZRN G 3 A_CPosAttack;
		FZRN F 3 A_FaceTarget;
		FZRN G 3 A_CPosAttack;
		Goto See;
	Close:
		FZRN G 6 A_SPosAttack;
		FZRN F 6 A_FaceTarget;
		FZRN G 6 A_SPosAttack;
		Goto See;
	Pain:
		FZRN H 3 A_Pain;
		Goto See;
	Death:
		FZRN I 5 A_DeathVoice;
		FZRN J 5 A_Fall;
		FZRN K 5;
		FZRN L 5 A_NoBlocking;
		FZRN M -1;
		Stop;
	XDeath:
		FZRN I 5 A_DeathVoice;
		FZRN J 5 A_Fall;
		FZRN K 5;
		FZRN L 5 A_NoBlocking;
		FZRN M -1;
		Stop;
	}
}

// ---------------------------------------------------------------- 黄牛
// 原 DoomImp：近战爪击 + 远程抛射，两个状态指向同一动作函数。
class FZScalper : DoomImp replaces DoomImp
{
	Default
	{
		BloodType "FZDataChip", "FZDataChip", "FZDataChip";
		BloodColor "110 235 255";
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
		FZSC F 5 A_FaceTarget;
		TNT1 A 0 A_JumpIfCloser(128, "Claw");
		FZSC G 4 A_ThrowGrenade("FZRedPacketGrenade", 32, 8, 6, false);
		FZSC F 4 A_FaceTarget;
		FZSC G 6 A_TroopAttack;
		Goto See;
	Claw:
		FZSC G 6 A_TroopAttack;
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
	int mChargeCool;

	override void Tick()
	{
		Super.Tick();
		if (mChargeCool > 0) mChargeCool--;
	}

	Default
	{
		BloodType "FZDataChip", "FZDataChip", "FZDataChip";
		BloodColor "110 235 255";
		Obituary "%o 被中间人抽走了最后一笔。";
		// A_SkullAttack 撞到目标时用的是 actor 的 Damage 属性，不写就是 0——
		// 只会把人撞开、不掉血（织网人踩过一次，这里同样漏了）。
		Damage 10;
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
		TNT1 A 0 A_JumpIf(mChargeCool > 0, "SeeLoop");
		TNT1 A 0 A_JumpIfCloser(320, "Windup");
	SeeLoop:
		FZBK B 3 A_Chase;
		FZBK C 3 A_Chase;
		FZBK D 3 A_Chase;
		FZBK E 3 A_Chase;
		Loop;
	Windup:
		FZBK F 8 A_FaceTarget;
		FZBK F 8 A_FaceTarget;
		FZBK F 2 A_StartSound("fz/alarm", CHAN_VOICE);
		FZBK G 1 A_SetSpeed(14);
		FZBK G 1 A_SkullAttack;
		FZBK G 20;
		FZBK G 0 A_SetSpeed(8);
		FZBK G 0 { mChargeCool = 3 * TICRATE; }
		Goto See;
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
		BloodType "FZDataChip", "FZDataChip", "FZDataChip";
		BloodColor "110 235 255";
		Obituary "%o 被「王警官」要求配合调查，再没回来。";
		SeeSound "fz/voice/cop_sight";
		PainSound "";
		DeathSound "";
	}

	action void A_PainVoice() { FZVoiceCoolBase.Pain(self, "fz/voice/cop_pain", 150); }
	action void A_DeathVoice() { FZVoiceCoolBase.Death(self, "fz/voice/cop_death"); }
	action void A_FireSeeker() { FZMonsterUtil.LaunchSeeker(self, "FZWantedShot"); }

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
		TNT1 A 0 A_Jump(64, "Seek");
		FZCP G 5 A_HeadAttack;
		Goto See;
	Seek:
		FZCP G 0 A_FireSeeker;
		FZCP G 10;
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
	bool mHalfDone;
	int mChapter;
	int mTeleCool;
	int mTeleWarn;
	double mWarnX;
	double mWarnY;

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		if (level.mapname == "FZ01") mChapter = 1;
		else if (level.mapname == "FZ02") mChapter = 2;
		else if (level.mapname == "FZ03") mChapter = 3;
		else mChapter = 4;
	}

	override void Tick()
	{
		Super.Tick();
		if (mTeleCool > 0) mTeleCool--;
		if (mTeleWarn > 0)
		{
			mTeleWarn--;
			if (mTeleWarn == 0)
			{
				SetOrigin((mWarnX, mWarnY, 0), false);
				mTeleCool = 4 * TICRATE;
				A_Quake(2.0, 0.5, 0, 0);
				A_SpawnParticle(0xE0A850, SPF_FULLBRIGHT, 24, 1.8);
			}
		}
		// Same silhouette, three escalating forms for the three case bosses.
		// The finale (FZ04) is driven by FZWeaver's own phase controller, so
		// this class must not touch the invulnerability/speed there.
		if (level.mapname != "FZ04")
		{
			if (!mHalfDone && health * 2 <= SpawnHealth())
			{
				mHalfDone = true;
				A_Quake(2.0, 0.8, 0, 0);
				if (mChapter == 3) A_StartSound("fz/stage_break", CHAN_AUTO, 0, 0.78);
				if (mChapter == 2) FZMonsterUtil.SpawnAdds(self, "FZRunner", 1, 96);
				else if (mChapter == 3) FZMonsterUtil.SpawnAdds(self, "FZFakeCop", 1, 96);
				else FZMonsterUtil.SpawnAdds(self, "FZShill", 1, 96);
			}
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
	}

	// 三章会长各一套签名招：刷单哥扔红包、暗影传送换位、影子会长追踪令。
	action void A_ChairmanAttack()
	{
		FZChairman c = FZChairman(self);
		if (c == null) return;
		A_FaceTarget();
		if (c.mChapter == 1)
		{
			A_ThrowGrenade("FZRedPacketGrenade", 48, 10, 6, false);
			A_BruisAttack();
		}
		else if (c.mChapter == 2)
		{
			if (c.mTeleCool <= 0 && c.mTeleWarn <= 0) c.TeleportBoss();
			A_SPosAttack();
			A_SPosAttack();
		}
		else if (c.mChapter == 3)
		{
			FZMonsterUtil.LaunchSeeker(self, "FZWantedShot");
			A_BruisAttack();
		}
		else
		{
			A_BruisAttack();
		}
	}

	void TeleportBoss()
	{
		// 黑市 Boss 房：拍卖台外四角的可读落点（只在 FZ02 生效）。
		// 全部在地面0，不写进台面/柱子；四个落点都能从舞台中央看见。
		int pick = random(0, 3);
		double tx = 1750;
		double ty = 288;
		if (pick == 1) { tx = 2010; ty = 288; }
		else if (pick == 2) { tx = 1750; ty = 448; }
		else if (pick == 3) { tx = 2010; ty = 448; }
		// 先给 10 tic 的落点预警（固定四角 + 警铃），Tic 归零才真正换位。
		// 玩家能根据“先去哪个角”做走位，而不是被背后零帧开火。
		mWarnX = tx;
		mWarnY = ty;
		mTeleWarn = 10;
		A_StartSound("fz/alarm", CHAN_AUTO, 0, 0.45);
	}

	Default
	{
		Health 800;
		BloodType "FZDataChip", "FZDataChip", "FZDataChip";
		BloodColor "110 235 255";
		// 新 FZCH 母版是 96x120，不再靠 1.7 倍放大。
		Scale 1.0;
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
		FZCH G 8 A_ChairmanAttack;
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
// ------------------------------------------------------------- helpers ---
//
// Shared monster helpers. Kept as a play-scope class because ZScript has no
// top-level functions; action states call these static methods.
class FZMonsterUtil : Object play
{
	// Spawn a homing projectile. SpawnMissile aims and gives it velocity; the
	// projectile's Spawn state calls A_SeekerMissile once tracer is set.
	static void LaunchSeeker(Actor self, class<Actor> kind)
	{
		if (self == null || self.target == null) return;
		Actor m = self.SpawnMissile(self.target, kind);
		if (m != null) m.tracer = self.target;
	}

	// A candidate must have head-height floor space all the way round its
	// 18-unit body.  The map is built from tiled sectors, so the samples
	// also accept flat neighbouring grid tiles (floor height within 24) but
	// reject void cells, solid covers/pillars and closed doors.
	static bool IsClearSpot(double x, double y, double clearance = 18.0)
	{
		Sector sec = level.PointInSector((x, y));
		if (sec == null) return false;
		double fz = sec.CenterFloor();
		if (sec.CenterCeiling() - fz < 64.0) return false;
		for (int i = 0; i < 8; i++)
		{
			double a = i * 45.0;
			double sx = x + cos(a) * clearance;
			double sy = y + sin(a) * clearance;
			if (!level.IsPointInLevel((sx, sy, fz + 24.0))) return false;
			Sector s = level.PointInSector((sx, sy));
			if (s == null) return false;
			if (abs(s.CenterFloor() - fz) > 24.0) return false;
		}
		return true;
	}

	static Actor SpawnOnGround(class<Actor> kind, double x, double y)
	{
		Sector sec = level.PointInSector((x, y));
		if (sec == null) return null;
		return Actor.Spawn(kind, (x, y, sec.CenterFloor() + 4.0), NO_REPLACE);
	}

	// Spawn ground adds in a small arc behind the caller. Used by the finale,
	// chapter bosses at 50% HP and the red-packet bait. The old version took
	// the first point at a fixed radius even when it was inside a wall or a
	// void cell, which is exactly how a Shill ended up stuck in the FZ01
	// terminal nook partition. Search outward and sideways for a clear spot.
	static void SpawnAdds(Actor self, class<Actor> kind, int count, double dist)
	{
		if (self == null) return;
		for (int i = 0; i < count; i++)
		{
			double base = self.angle + 180.0 + (i - (count - 1) * 0.5) * 36.0;
			Actor m = null;
			for (int ring = 0; ring < 5 && m == null; ring++)
			{
				double d = dist + ring * 32.0;
				for (int k = 0; k < 10 && m == null; k++)
				{
					int step = (k + 1) / 2;
					double off = (k % 2 == 0) ? -step * 36.0 : step * 36.0;
					double a = base + off;
					double x = self.pos.X + cos(a) * d;
					double y = self.pos.Y + sin(a) * d;
					if (!IsClearSpot(x, y, 18.0)) continue;
					m = SpawnOnGround(kind, x, y);
				}
			}
			if (m != null && self.target != null) m.target = self.target;
		}
	}
}

// ------------------------------------------------------- 伏兵出场预警 -----
// 答错后先生成一个不碰撞、不阻挡的预警点：半秒内闪出琥珀色粒子和警铃，
// 再在该点生成指定怪并立刻把它设为玩家目标。这样伏兵不是凭空从墙后
// “刷成功”，玩家有一拍可读的反应时间；落点仍须与玩家有视线。
class FZAmbushPortal : Actor
{
	name mKind;
	Actor mVictim;
	int mGid;
	int mLife;
	bool mReleased;

	Default
	{
		+NOBLOCKMAP
		+NOGRAVITY
		+NOTARGET
		Height 32;
		Radius 16;
		RenderStyle "Add";
		Alpha 0.7;
	}

	override void Tick()
	{
		Super.Tick();
		if (mReleased) return;
		if (mLife > 0) mLife--;
		if (mLife % 3 == 0)
			A_SpawnParticle(0xE0A850, SPF_FULLBRIGHT, 8, 1.1);
		if (mLife > 0) return;
		mReleased = true;
		if (mKind == '' || mVictim == null) { Destroy(); return; }
		Actor m = FZMonsterUtil.SpawnOnGround(mKind, pos.X, pos.Y);
		if (m != null)
		{
			m.target = mVictim;
			if (m.bIsMonster) m.SetStateLabel("See");
			CVar dbg = CVar.FindCVar("fz_bot");
			if (dbg != null && dbg.GetInt() == 1)
				Console.Printf("FZDBG: ambush gid=%d spawned at (%.0f, %.0f)",
					mGid, pos.X, pos.Y);
		}
		Destroy();
	}

	States
	{
	Spawn:
		TNT1 A -1;
		Stop;
	}
}

// --------------------------------------------------- 织网人蛛网护盾特效 --
// 只画“状态”，不参与碰撞和伤害。贴着 Boss 的脚底生成，所以和 96x120 本体
// 共用底部锚点；帧 A–C 是网线绷开，D/E 是待答呼吸，F/G 是答错收紧，
// H–M 是破盾白闪→碎片→熄灭。状态动画由引擎 Ticker 自动走，坐标每 tick
	// 跟随 Boss，不额外占用一个怪物槽；换阶段只移动护盾特效，不碰其他怪物。
class FZWeaverShield : Actor
{
	FZWeaver mOwner;

	Default
	{
		+NOBLOCKMAP
		+NOGRAVITY
		+NOTARGET
		+BRIGHT
		RenderStyle "Add";
		Alpha 0.80;
		Radius 1;
		Height 1;
	}

	void SetWebScale(double s)
	{
		A_SetScale(s);
	}

	void Resist()
	{
		SetStateLabel("Resist");
	}

	void Shatter()
	{
		SetStateLabel("Break");
	}

	action void A_EndWebFx()
	{
		Destroy();
	}

	override void Tick()
	{
		if (mOwner == null || mOwner.health <= 0)
		{
			Destroy();
			return;
		}
		// Boss 转阶段会被 SetOrigin 拉回核心；护盾跟着走，不能留在旧位置。
		SetOrigin(mOwner.pos, false);
		Super.Tick();
	}

	States
	{
	Spawn:
		FZSH A 4;
		FZSH B 4;
		FZSH C 4;
	Hold:
		FZSH D 8;
		FZSH E 8;
		Loop;
	Resist:
		FZSH F 3;
		FZSH G 3;
		Goto Hold;
	Break:
		FZSH H 3;
		FZSH I 3;
		FZSH J 4;
		FZSH K 4;
		FZSH L 4;
		FZSH M 4;
		FZSH M 0 A_EndWebFx;
		Stop;
	}
}

// ------------------------------------------------------- 织网人（终章） --
// A separate class, not another recolor of FZChairman: the finale boss gets
// its own sprite, voice, three phases and a real phase controller.
//
// Phase 1 (100-70%) 引流：红包雷 + 光球，西塔通电；
// Phase 2 (70-35%)  控局：扇形弹幕 + 追踪码，召唤引流客，东塔通电；
// Phase 3 (35-0%)   困兽：冲撞，召唤卡农 + 会长分身，北塔通电。
// 每阶段进入后先停火缩盾，让玩家去亮塔答题；答对才破盾并给 3 秒硬直。
// 答错按普通题扣血、召伏兵，但 Boss 本人不破盾、不回血、不攻击，
// 玩家清掉伏兵后可回来重答。Boss 的额外召怪只在答题结束后出现。
class FZWeaver : FZChairman
{
	int mPhase;
	int mStun;
	int mSummonCool;
	bool mShielded;
	bool mInit;
	bool mStaggering;
	int mBreakFlash;
	int mBotDropHP;
	FZWeaverShield mShieldFx;

	override void Tick()
	{
		Super.Tick();
		if (level.mapname != "FZ04") return;
		if (health <= 0) return;
		if (!mInit) InitFinale();
		UpdatePhase();
		UpdateShield();
		if (mBreakFlash > 0)
		{
			mBreakFlash--;
			if (mBreakFlash == 0)
				A_SetRenderStyle(1.0, STYLE_Normal);
		}
		if (mStun > 0) mStun--;
		if (mStaggering && mStun == 0)
		{
			mStaggering = false;
			mBreakFlash = 0;
			A_SetRenderStyle(1.0, mPhase == 3 ? STYLE_Add : STYLE_Normal);
			SetStateLabel("See");
			A_StartSound("fz/shield_recover", CHAN_AUTO, 0, 0.62);
			CVar dbgRecover = CVar.FindCVar("fz_bot");
			if (dbgRecover != null && dbgRecover.GetInt() == 1)
				Console.Printf("FZDBG: weaver stun recovered phase=%d", mPhase);
			// 自动化专用：让伤害阈值在硬直结束才落下。以前在答题回调里
			// 立刻改 health，下一 tick 就被 UpdatePhase 重新入盾，把真正
			// 玩家会看到的 3 秒破绽吃掉了；普通游玩 mBotDropHP 永远为 0。
			if (mBotDropHP > 0)
			{
				CVar dbgDrop = CVar.FindCVar("fz_bot");
				if (dbgDrop != null && dbgDrop.GetInt() == 1)
					health = mBotDropHP;
				mBotDropHP = 0;
			}
		}
		if (mSummonCool > 0) mSummonCool--;
	}

	private void InitFinale()
	{
		mInit = true;
		mPhase = 1;
		mShielded = true;
		mStun = 0;
		mSummonCool = 0;
		bInvulnerable = true;
		Speed = 0;
		A_SetScale(1.0);
		A_SetRenderStyle(1.0, STYLE_Normal);
		Actor p = players[0].mo;
		if (p != null)
		{
			p.GiveInventory("FZPhase1", 1);
			p.TakeInventory("FZPhase2", 1);
			p.TakeInventory("FZPhase3", 1);
		}
		A_StartSound("fz/voice/weaver_p1", CHAN_VOICE);
		A_Quake(3.0, 1.0, 0, 0);
		A_SpawnParticle(0xFFC040, SPF_FULLBRIGHT, 30, 2.0);
		SetStateLabel("Sealed");
		SpawnShieldFx();
	}

	private void UpdatePhase()
	{
		if (mPhase == 1 && health * 100 <= SpawnHealth() * 70) BeginPhase(2);
		else if (mPhase == 2 && health * 100 <= SpawnHealth() * 35) BeginPhase(3);
	}

	private void BeginPhase(int n)
	{
		mPhase = n;
		mShielded = true;
		bInvulnerable = true;
		Speed = 0;
		mStun = 0;
		mStaggering = false;
		mBreakFlash = 0;
		A_SetScale(n == 2 ? 1.06 : 1.12);
		A_SetRenderStyle(1.0, n == 3 ? STYLE_Add : STYLE_Normal);
		A_Quake(4.0, 1.0, 0, 0);
		if (n == 2) A_StartSound("fz/voice/weaver_p2", CHAN_VOICE);
		else A_StartSound("fz/voice/weaver_p3", CHAN_VOICE);
		// 转阶段只让 Boss 停火举盾，绝不清场：上一阶段已经出场的随从、
		// 无人机和飞行弹都继续存在，玩家要自己决定先清谁再去亮塔。
		// 新一轮阶段随从仍在答题破盾后由 OnShieldCorrect 追加。
		Actor p = players[0].mo;
		if (p != null)
		{
			if (n == 2)
			{
				p.TakeInventory("FZPhase1", 1);
				p.GiveInventory("FZPhase2", 1);
			}
			else
			{
				p.TakeInventory("FZPhase2", 1);
				p.GiveInventory("FZPhase3", 1);
			}
		}
		SetOrigin((2912, 992, pos.z), false);
		SetStateLabel("Sealed");
		SpawnShieldFx();
	}

	private void SpawnShieldFx()
	{
		if (mShieldFx != null)
		{
			mShieldFx.Destroy();
			mShieldFx = null;
		}
		FZWeaverShield fx = FZWeaverShield(Actor.Spawn(
			"FZWeaverShield", pos, NO_REPLACE));
		if (fx == null) return;
		fx.mOwner = self;
		fx.A_SetScale(mPhase == 3 ? 1.16 : (mPhase == 2 ? 1.08 : 1.03));
		fx.A_StartSound("fz/shield_seal", CHAN_AUTO, 0, 0.86);
		mShieldFx = fx;
		CVar dbg = CVar.FindCVar("fz_bot");
		if (dbg != null && dbg.GetInt() == 1)
			Console.Printf("FZDBG: weaver shield raised phase=%d", mPhase);
	}

	private void SpawnAdds(int n)
	{
		if (n == 2)
		{
			FZMonsterUtil.SpawnAdds(self, "FZLinker", 1, 96);
		}
		else if (n == 3)
		{
			FZMonsterUtil.SpawnAdds(self, "FZCarder", 1, 96);
			FZMonsterUtil.SpawnAdds(self, "FZClone", 1, 120);
		}
	}

	private void UpdateShield()
	{
		// mShielded 表示“护盾阶段，停火等待答题”。答错不破盾，只有答对
		// 才清掉；因此不能用是否持有 FZShieldN 判断。
		bInvulnerable = mShielded;
		if (mShielded) Speed = 0;
		else if (mStun <= 0) Speed = (mPhase == 3 ? 8 : 1);
	}

	// GateChoice calls these two; they keep all phase bookkeeping here.
	void OnShieldCorrect(int gid)
	{
		if (!mShielded) return;
		mStun = 3 * TICRATE;
		mShielded = false;
		bInvulnerable = false;
		Speed = 0;
		mStaggering = true;
		mBreakFlash = 2;
		if (mShieldFx != null)
		{
			mShieldFx.Shatter();
			mShieldFx = null;
		}
		SetStateLabel("Stagger");
		A_SetRenderStyle(1.0, STYLE_Add);
		A_Quake(2.0, 0.35, 0, 0);
		A_StartSound("fz/shield_break", CHAN_AUTO);
		A_SpawnParticle(0x50A8E0, SPF_FULLBRIGHT, 24, 2.0);
		if (mPhase >= 2) SpawnAdds(mPhase);
		CVar dbgShield = CVar.FindCVar("fz_bot");
		if (dbgShield != null && dbgShield.GetInt() == 1)
			Console.Printf("FZDBG: weaver shield broken gid=%d phase=%d stun=%d",
				gid, mPhase, mStun);

		// Automation seam: let the bot walk the three towers in order without
		// needing to grind 3200 HP between them. Only active under fz_bot=1.
		CVar dbg = CVar.FindCVar("fz_bot");
		if (dbg != null && dbg.GetInt() == 1)
		{
			if (gid == 45) mBotDropHP = SpawnHealth() * 70 / 100;
			else if (gid == 46) mBotDropHP = SpawnHealth() * 35 / 100;
			else if (gid == 47) mBotDropHP = 1;
		}
	}

	void OnShieldWrong(int gid)
	{
		if (health <= 0 || !mShielded) return;
		// 答错只记录首答错误并给纠正，不破盾。扣血和伏兵由通用答错分支
		// 负责；这里保持护盾与停火状态，不回血、不额外召怪。玩家必须
		// 答对才能进入下一段输出窗口。A_PhaseAttack 仍被 mShielded 拦住。
		mStun = 0;
		Speed = 0;
		bInvulnerable = true;
		if (mShieldFx != null)
		{
			mShieldFx.Resist();
			mShieldFx.A_StartSound("fz/shield_resist", CHAN_AUTO, 0, 0.82);
		}
		A_SpawnParticle(0xE0A850, SPF_FULLBRIGHT, 12, 1.2);
		CVar dbgShield = CVar.FindCVar("fz_bot");
		if (dbgShield != null && dbgShield.GetInt() == 1)
			Console.Printf("FZDBG: weaver shield held gid=%d phase=%d",
				gid, mPhase);
	}

	action void A_PhaseAttack()
	{
		FZWeaver w = FZWeaver(self);
		if (w == null) return;
		// 停火缩盾阶段连攻击状态里的伤害动作也不能执行，光把速度设 0
		// 并不能阻止 A_BruisAttack / A_SkullAttack 继续出招。
		if (w.mShielded || w.mStun > 0) return;
		A_FaceTarget();
		if (w.mPhase == 1)
		{
			A_ThrowGrenade("FZRedPacketGrenade", 48, 10, 6, false);
			A_BruisAttack();
		}
		else if (w.mPhase == 2)
		{
			A_CustomBulletAttack(14.0, 0, 6, 6, "BulletPuff");
			FZMonsterUtil.LaunchSeeker(self, "FZWantedShot");
		}
		else
		{
			A_SkullAttack();
		}
	}

	action void A_RouteAfterPain()
	{
		FZWeaver w = FZWeaver(self);
		if (w == null) return;
		if (w.mShielded) w.SetStateLabel("Sealed");
		else if (w.mStun > 0) w.SetStateLabel("Stagger");
		else w.SetStateLabel("See");
	}

	Default
	{
		Health 2400;
		Radius 30;
		Height 112;
		Mass 900;
		Scale 1.0;
		PainChance 12;
		// 第三阶段用 A_SkullAttack（Lost Soul 式扑击）。这个 action 读的是
		// actor 的 Damage 属性；Weaver 之前没写，默认 0，所以会扑但撞不出伤害。
		Damage 12;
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
	Sealed:
		FZWV D 9;
		FZWV E 9;
		Loop;
	Stagger:
		FZWV H 10;
		FZWV G 10;
		Loop;
	Melee:
	Missile:
		FZWV G 6 A_FaceTarget;
		FZWV H 0 A_PhaseAttack;
		FZWV H 10;
		Goto See;
	Pain:
		FZWV H 3 A_Pain;
		FZWV H 0 A_RouteAfterPain;
		Stop;
	Death:
		FZWV I 8 A_Scream;
		FZWV J 8 A_Fall;
		FZWV K 8;
		FZWV L 8 A_NoBlocking;
		FZWV M -1 A_BossDeath;
		Stop;
	}
}

// A low-HP clone summoned in phase 3. It must NOT be a plain FZChairman:
// WorldThingDied matches FZChairman and would drop a second master proof,
// and CountBosses would keep the exit locked until every clone died.
class FZClone : FZChairman
{
	Default
	{
		Health 400;
		Scale 0.9;
		Speed 6;
		Obituary "%o 被织网人的分身拖进了数据流。";
		SeeSound "";
		PainSound "";
		DeathSound "";
	}

	States
	{
	Death:
		FZCH I 8 A_Scream;
		FZCH J 8 A_Fall;
		FZCH K 8;
		FZCH L 8 A_NoBlocking;
		FZCH M -1;
		Stop;
	}
}

// ------------------------------------------------------- projectiles ---
//
// Reuse the recolored IWAD projectile sprites (BAL1 / BAL2 / BAL7) so the
// new attack behaviors need zero new hand-drawn art.
class FZRedPacketGrenade : Actor
{
	Default
	{
		Radius 8;
		Height 8;
		Mass 5;
		Damage 0;
		Speed 10;
		Projectile;
		RenderStyle "Add";
		Scale 1.3;
	}

	States
	{
	Spawn:
		BAL1 A 1 Bright;
		Loop;
	Death:
		BAL1 A 0 A_StartSound("weapons/explode", CHAN_AUTO);
		BAL1 A 0 A_Explode(12, 64, 0);
		BAL1 A 2 Bright;
		Stop;
	}
}

class FZWantedShot : Actor
{
	Default
	{
		Radius 6;
		Height 8;
		Damage 7;
		Speed 9;
		Projectile;
		+SEEKERMISSILE
		+NOGRAVITY
		RenderStyle "Add";
		Scale 0.9;
	}

	States
	{
	Spawn:
		BAL2 A 1 Bright A_SeekerMissile(20, 12);
		Loop;
	Death:
		BAL2 A 0 A_Explode(8, 32, 0);
		Stop;
	}
}

class FZLedgerShot : Actor
{
	Default
	{
		Radius 6;
		Height 8;
		Damage 8;
		Speed 8;
		Projectile;
		+SEEKERMISSILE
		+NOGRAVITY
		RenderStyle "Add";
		Scale 1.0;
	}

	States
	{
	Spawn:
		BAL7 A 1 Bright A_SeekerMissile(15, 12);
		Loop;
	Death:
		BAL7 A 0 A_Explode(10, 36, 0);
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
		BloodType "FZDataChip", "FZDataChip", "FZDataChip";
		BloodColor "110 235 255";
		Health 45;
		Speed 9;
		Obituary "%o 被引流客的链接埋了。";
		SeeSound "";
		PainSound "";
		DeathSound "fz/voice/linker_death";
	}

	action void A_SightVoice() { FZVoiceCoolBase.SightAlways(self, "fz/voice/linker_sight"); }
	action void A_DeathVoice() { FZVoiceCoolBase.DeathAlways(self, "fz/voice/linker_death"); }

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
		TNT1 A 0 A_Jump(64, "Fan");
		TNT1 A 0 A_Jump(32, "Ads");
		FZLN G 3 A_CPosAttack;
		FZLN F 4 A_FaceTarget;
		FZLN G 3 A_CPosAttack;
		Goto See;
	Fan:
		FZLN G 0 A_CustomBulletAttack(12.0, 0, 3, 3, "BulletPuff");
		FZLN G 10;
		Goto See;
	Ads:
		FZLN G 0 A_PainAttack("FZAdDrone", 0, 0, 2);
		FZLN G 8;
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

// ------------------------------------------------------ 广告无人机 (引流客) --
// A tiny LostSoul-type summoned by the linker. It inherits the skull's
// A_SkullAttack, so it needs no new AI; the carder sprite scaled down reads
// as a floating ad/card. Capped by A_PainAttack(..., limit=2).
class FZAdDrone : LostSoul
{
	Default
	{
		BloodType "FZDataChip", "FZDataChip", "FZDataChip";
		BloodColor "110 235 255";
		Health 15;
		Speed 10;
		Damage 3;
		Scale 0.55;
		RenderStyle "Add";
		Alpha 0.85;
		SeeSound "";
		PainSound "";
		DeathSound "";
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
	Missile:
		FZCD C 8 A_FaceTarget;
		FZCD D 4 A_SkullAttack;
		FZCD CD 4;
		Goto Missile+2;
	Death:
		FZCD I 6;
		FZCD J 6 A_Scream;
		FZCD K 6 A_NoBlocking;
		FZCD L 6;
		FZCD M -1;
		Stop;
	}
}

class FZCarder : FZBroker
{
	Default
	{
		Health 70;
		Speed 10;
		// 半透明伏击（Ambush: A_SkullAttack）撞人伤害；不写就是 0，只会穿过你不掉血。
		Damage 8;
		Alpha 0.55;
		RenderStyle "Translucent";
		Obituary "%o 被卡农收走了最后一张卡。";
		SeeSound "fz/voice/carder_sight";
		PainSound "";
		DeathSound "";
	}
	action void A_PainVoice() { FZVoiceCoolBase.Pain(self, "fz/voice/carder_pain", 150); }
	action void A_DeathVoice() { FZVoiceCoolBase.Death(self, "fz/voice/carder_death"); }
	// “收卡”只收弹药，不碰钥匙：偷走蓝/黄/红卡会直接卡关，不能做。
	action void A_CarderStrike()
	{
		if (target == null || !CheckMeleeRange())
		{
			A_SargAttack();
			return;
		}
		A_SargAttack();
		if (target != null && target.player != null)
		{
			target.TakeInventory("FZClip", 12);
			target.TakeInventory("Clip", 12);
			target.TakeInventory("FZShell", 4);
			target.TakeInventory("Shell", 4);
			target.TakeInventory("FZCell", 8);
			target.TakeInventory("Cell", 8);
			A_StartSound("fz/gate_close", CHAN_AUTO);
		}
	}

	States
	{
	Spawn:
		FZCD A 10 A_Look;
		Loop;
	See:
		TNT1 A 0 A_JumpIf(mChargeCool > 0, "SeeLoop");
		TNT1 A 0 A_JumpIfCloser(256, "Ambush");
	SeeLoop:
		FZCD B 3 A_Chase;
		FZCD C 3 A_Chase;
		FZCD D 3 A_Chase;
		FZCD E 3 A_Chase;
		Loop;
	Ambush:
		FZCD G 0 A_SetRenderStyle(0.15, STYLE_Translucent);
		FZCD G 0 A_SetSpeed(16);
		FZCD F 8 A_FaceTarget;
		FZCD G 1 A_SkullAttack;
		FZCD G 20;
		FZCD G 0 A_SetSpeed(10);
		FZCD G 0 A_SetRenderStyle(0.55, STYLE_Translucent);
		FZCD G 0 { mChargeCool = 3 * TICRATE; }
		Goto See;
	Melee:
		FZCD F 8 A_FaceTarget;
		FZCD G 8 A_CarderStrike;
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
		SeeSound "";
		PainSound "";
		DeathSound "fz/voice/ledger_death";
	}
	action void A_SightVoice() { FZVoiceCoolBase.SightAlways(self, "fz/voice/ledger_sight"); }
	action void A_DeathVoice() { FZVoiceCoolBase.DeathAlways(self, "fz/voice/ledger_death"); }
	action void A_FireSeeker() { FZMonsterUtil.LaunchSeeker(self, "FZLedgerShot"); }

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
		FZLG F 5 A_FaceTarget;
		TNT1 A 0 A_JumpIfCloser(96, "Claw");
		TNT1 A 0 A_Jump(96, "Seek");
		FZLG G 6 A_TroopAttack;
		Goto See;
	Seek:
		FZLG G 0 A_FireSeeker;
		FZLG G 10;
		Goto See;
	Claw:
		FZLG G 6 A_TroopAttack;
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
	int mHealCool;
	int mReviveCool;

	override void Tick()
	{
		Super.Tick();
		// Dead support monsters still get Tick(): without this guard the
		// corpse kept healing/reviving every 4 seconds, which players saw as
		// "解封匠死了还在不断复活小怪". A dead actor must do nothing.
		if (health <= 0) return;
		if (mReviveCool > 0) mReviveCool--;
		if (mHealCool > 0)
		{
			mHealCool--;
			return;
		}
		mHealCool = 4 * TICRATE;
		HealNearby();
	}

	private void HealNearby()
	{
		if (health <= 0) return;
		Actor best = null;
		int bestMiss = 0;
		let it = ThinkerIterator.Create("Actor");
		while (true)
		{
			let t = it.Next();
			if (t == null) break;
			Actor a = Actor(t);
			if (a == null || a == self || !a.bIsMonster || a.health <= 0) continue;
			if (a.health >= a.SpawnHealth()) continue;
			// 只能治疗/复活自己看得见的怪。旧逻辑只算 256 距离，
			// 隔墙也会触发，玩家会看到“没见到解封匠，尸体却站起来”。
			if (self.Distance3D(a) > 256 || !CheckSight(a)) continue;
			name cls = a.GetClassName();
			// Never heal the chapter/finale boss: a support monster that
			// undoes boss damage would make the finale unwinnable.
			if (cls == 'FZChairman' || cls == 'FZWeaver' || cls == 'FZClone') continue;
			int missing = a.SpawnHealth() - a.health;
			if (missing > bestMiss) { bestMiss = missing; best = a; }
		}
		if (best != null)
		{
			best.health = min(best.SpawnHealth(), best.health + 15);
			A_StartSound("fz/health", CHAN_AUTO);
			A_SpawnParticle(0x50E0A0, SPF_FULLBRIGHT, 20, 1.4);
		}
		else if (mReviveCool <= 0)
		{
			if (TryReviveOne()) mReviveCool = 10 * TICRATE;
		}
	}

	private bool TryReviveOne()
	{
		if (health <= 0) return false;
		let it = ThinkerIterator.Create("Actor");
		while (true)
		{
			let t = it.Next();
			if (t == null) break;
			Actor a = Actor(t);
			if (a == null || a == self || !a.bIsMonster || a.health > 0) continue;
			if (self.Distance3D(a) > 256 || !CheckSight(a)) continue;
			name cls = a.GetClassName();
			// 复活 Boss 会直接坏档；分身/无人机可以拉起来，但也不值得。
			if (cls == 'FZChairman' || cls == 'FZWeaver' || cls == 'FZClone'
				|| cls == 'FZAdDrone')
				continue;
			a.Revive();
			a.SetStateLabel("See");
			if (target != null) a.target = target;
			A_StartSound("fz/health", CHAN_AUTO);
			// 复活要有明确反馈：大片绿色粒子 + 周队提醒，避免“怪突然又活了”。
			for (int k = 0; k < 3; k++)
				A_SpawnParticle(0x50E0A0, SPF_FULLBRIGHT, 28, 2.2);
			FZRadioHandler.SayGlobal(1720, 1);
			return true;
		}
		return false;
	}

	Default
	{
		Health 180;
		Scale 1.15;
		Obituary "%o 被解封匠从名单里划掉了。";
		SeeSound "fz/voice/unsealer_sight";
		PainSound "";
		DeathSound "";
	}
	action void A_PainVoice() { FZVoiceCoolBase.Pain(self, "fz/voice/unsealer_pain", 150); }
	action void A_DeathVoice() { FZVoiceCoolBase.Death(self, "fz/voice/unsealer_death"); }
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

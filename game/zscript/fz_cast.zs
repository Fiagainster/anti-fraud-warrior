// 终章怪物巡礼（MAPINFO intermission FZ_END）专用“演员”类。
//
// 引擎放 cast 时只读 actor 的 SeeSound（登场）和 DeathSound（按键倒下），
// 不走 See/Pain/Death 状态里的 A_SightVoice 等动作，所以吃不到游戏内那套
// 概率 + 冷却闸门；而原类为了战斗里不叠音，很多把 SeeSound 留空了 —
// 结果就是巡礼时有的怪会说话、有的不说话，像“概率触发”。
//
// 这些子类只给巡礼用：登场必说 sight，按键必说 death，永远固定在 FZ_END 场景，
// 不会刷进任何地图。新增怪物上巡礼时：加一个子类 + 改 MAPINFO 的 CastClass。
// 例外：巡礼第一位 FZCastShill 不设登场 SeeSound——玩家刚踩出口线时引擎
// 立刻进入 FZ_END，若它一登场就喊，会被误听成 Boss 后残留小怪堵路。它的
// 倒下 DeathSound 仍然保留，后面 10 只（含织网人）登场/倒下都照常报台词。

class FZCastShill : FZShill
{
	Default
	{
		DeathSound "fz/voice/shill_death";
	}
}

class FZCastRunner : FZRunner
{
	Default
	{
		SeeSound "fz/voice/runner_sight";
		DeathSound "fz/voice/runner_death";
	}
}

class FZCastScalper : FZScalper
{
	Default
	{
		SeeSound "fz/voice/scalper_sight";
		DeathSound "fz/voice/scalper_death";
	}
}

class FZCastBroker : FZBroker
{
	Default
	{
		SeeSound "fz/voice/broker_sight";
		DeathSound "fz/voice/broker_death";
	}
}

class FZCastLinker : FZLinker
{
	Default
	{
		SeeSound "fz/voice/linker_sight";
		DeathSound "fz/voice/linker_death";
	}
}

class FZCastCarder : FZCarder
{
	Default
	{
		SeeSound "fz/voice/carder_sight";
		DeathSound "fz/voice/carder_death";
	}
}

class FZCastLedger : FZLedger
{
	Default
	{
		SeeSound "fz/voice/ledger_sight";
		DeathSound "fz/voice/ledger_death";
	}
}

class FZCastUnsealer : FZUnsealer
{
	Default
	{
		SeeSound "fz/voice/unsealer_sight";
		DeathSound "fz/voice/unsealer_death";
	}
}

class FZCastFakeCop : FZFakeCop
{
	Default
	{
		SeeSound "fz/voice/cop_sight";
		DeathSound "fz/voice/cop_death";
	}
}

class FZCastChairman : FZChairman
{
	Default
	{
		SeeSound "fz/voice/chairman_sight";
		DeathSound "fz/voice/chairman_death";
	}
}

class FZCastWeaver : FZWeaver
{
	Default
	{
		SeeSound "fz/voice/weaver_sight";
		DeathSound "fz/voice/weaver_death";
	}
}

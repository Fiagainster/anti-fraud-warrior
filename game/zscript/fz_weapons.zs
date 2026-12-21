// 玩家手感调参：武器伤害、弹药供给与开火音效。
//
// 四件第一人称道具已有原创反诈造型（证据链终端/反诈喇叭/连环举报阵列/
// 净网脉冲净化器）。槽位、弹药和开火节奏沿用原武器，只重调精灵状态：
//   * 每个 Fire 周期仍是原来的总 tic 数；多出的 D/E/F 帧只把后坐、
//     回摆、蓄能释放画出来，不改每次开火的伤害/次数。
//   * 开火音效走四套反诈装置自己的合成声：扫描读码、喇叭提示音、
//     举报回执提示、净化器气流与线圈铃声（tools/gen_device_sfx.py）。
//   * 弹药拾取物直接改 Inventory.Amount，地图里的 Clip / Shell 都是同一批
//     类名，replaces 之后生成时自动换成新数值。
// 2026-11-22 首版：试玩反馈"太难"，伤害约 ×2，拾取量 ×2，出生自带 100 发
// 手枪弹 + 16 发霰弹。

class FZPistol : Pistol replaces Pistol
{
	Default
	{
		Inventory.PickupMessage "拾取了【证据链】取证终端！";
		AttackSound "fz/scanner";
	}

	States
	{
	Fire:
		PISG A 4;
		PISG B 3
			{
				A_PlaySound("fz/scanner", CHAN_WEAPON);
				A_FireBullets(5.6, 0, 1, 18, "BulletPuff");
			}
		PISG D 3;
		PISG C 4;
		PISG E 2;
		// 显式传 "Flash" 会把主武器层切进闪光状态（连发后整把枪消失），
		// 因此保留无参 A_ReFire；旧 PISF/SHTF 用资源层的透明覆盖归零。
		PISG C 3 A_ReFire;
		Goto Ready;
	Flash:
		// 父类 Pistol 的 PISF 是旧手枪枪口火焰，位置对不上新取证终端。
		// 枪口的扫描星已经画在 PISGB/C 帧上；这里只保留一帧亮度反馈。
		TNT1 A 0 A_Light1;
		Goto LightDone;
	}
}

class FZShotgun : Shotgun replaces Shotgun
{
	Default
	{
		Inventory.PickupMessage "拾取了【反诈喇叭】！";
		// 音效由下面的 Fire Action 按开火次数轮换；关闭 A_FireBullets 的自动播报，
		// 否则它会拿默认 AttackSound 叠在轮换语音上。
		AttackSound "";
	}

	States
	{
	Fire:
		SHTG A 3;
		SHTG A 7
			{
				FZPlayer voicePl = FZPlayer(self);
				if (voicePl != null)
					A_PlaySound(voicePl.NextBroadcastVoice(), CHAN_WEAPON);
				A_FireBullets(5.6, 0, 7, 12, "BulletPuff");
			}
		SHTG B 5;
		SHTG C 5;
		SHTG D 4;
		SHTG C 5;
		SHTG B 5;
		SHTG A 3;
		SHTG A 7 A_Refire;
		Goto Ready;
	Flash:
		// 父类 Shotgun 的 SHTF 是旧霰弹枪烟火，会飘在喇叭外面。
		// 声波弧已画在 B/C/D 帧上，这里只用 TNT1 不叠旧图。
		TNT1 A 0 A_Light1;
		Goto LightDone;
	}
}

// ---------------------------------------------------------------- 新武器
// 连环举报：CHAINGUN 的连发手感，弹丸/伤害沿用原版 A_FireCGun；只换皮、
// 声音与拾取提示。净网脉冲：PlasmaRifle 的能量弹，A_FirePlasma 负责弹道，
// 弹药走 Cell（新道具 FZCell）。
class FZChaingun : Chaingun replaces Chaingun
{
	Default
	{
		Inventory.PickupMessage "拾取了【连环举报阵列】！";
		AttackSound "fz/report";
	}

	States
	{
	Fire:
		CHGG A 1;
		CHGG B 1
			{
				// A_FireCGun hard-codes weapons/chngun, so use the generic
				// bullet action and our report-relay tick instead.
				A_PlaySound("fz/report", CHAN_WEAPON);
				A_FireBullets(5.6, 0, 1, 12, "BulletPuff");
				A_Light2();
			}
		CHGG C 1;
		CHGG D 1;
		CHGG E 2;
		CHGG F 0
			{
				A_Light0();
				A_ReFire();
			}
		Goto Ready;
	Flash:
		TNT1 A 0 A_Light1;
		Goto LightDone;
	}
}

class FZPlasmaBall : PlasmaBall replaces PlasmaBall
{
	Default
	{
		// 8 时持续输出（约 35 DPS）只有连环举报（约 70 DPS）的一半，
		// 后期拿到的能量武器反而不如机枪。24 → 约 105 DPS，配得上晚出场。
		Damage 24;
	}
}

class FZPlasma : PlasmaRifle replaces PlasmaRifle
{
	Default
	{
		Inventory.PickupMessage "拾取了【净网脉冲净化器】！";
		AttackSound "fz/purify";
	}

	States
	{
	Fire:
		PLSG A 1
			{
				A_PlaySound("fz/purify", CHAN_WEAPON);
				A_FirePlasma();
			}
		PLSG B 2 A_Light2;
		PLSG C 2;
		PLSG D 2 A_Light0;
		PLSG E 1 A_ReFire;
		Goto Ready;
	Flash:
		TNT1 A 0 A_Light1;
		Goto LightDone;
	}
}

// ---------------------------------------------------------------- 弹药
// 拾取提示写在 actor 上：Freedoom 的 DEHACKED 把 GOTxxx 全改成了英文，
// LANGUAGE 覆盖不了，所以每个可拾取物都自带一条中文提示。
class FZClip : Clip replaces Clip
{
	Default
	{
		Inventory.Amount 20;
		Inventory.PickupSound "fz/ammo";
		Inventory.PickupMessage "拾取了一盒【线索】！";
	}
}

class FZClipBox : ClipBox replaces ClipBox
{
	Default
	{
		Inventory.Amount 100;
		Inventory.PickupSound "fz/ammo";
		Inventory.PickupMessage "拾取了一箱【线索】！";
	}
}

class FZShell : Shell replaces Shell
{
	Default
	{
		Inventory.Amount 8;
		Inventory.PickupSound "fz/ammo";
		Inventory.PickupMessage "拾取了一盒【话术弹】！";
	}
}

class FZShellBox : ShellBox replaces ShellBox
{
	Default
	{
		Inventory.Amount 40;
		Inventory.PickupSound "fz/ammo";
		Inventory.PickupMessage "拾取了一堆【话术弹】！";
	}
}

class FZCell : Cell replaces Cell
{
	Default
	{
		Inventory.Amount 20;
		Inventory.PickupSound "fz/ammo";
		Inventory.PickupMessage "拾取了一节【净网能量】！";
	}
}

class FZCellPack : CellPack replaces CellPack
{
	Default
	{
		Inventory.Amount 100;
		Inventory.PickupSound "fz/ammo";
		Inventory.PickupMessage "拾取了一包【净网能量】！";
	}
}

// ---------------------------------------------------------------- 医疗
// 地图里的 2011/2012 是原版 Stimpack / Medikit，替换后只改拾取音。
class FZStimpack : Stimpack replaces Stimpack
{
	Default
	{
		Inventory.PickupSound "fz/health";
		Inventory.PickupMessage "喝了一罐【警惕能量】！";
	}
}

class FZMedikit : Medikit replaces Medikit
{
	Default
	{
		Inventory.PickupSound "fz/health";
		Inventory.PickupMessage "打开【防骗急救包】！警惕值回满";
	}
}

// 防骗盾 / 证据链：原版类是 GreenArmor / ArmorBonus / RedCard，
// 只为了改拾取提示而替换，数值与行为全部继承。
class FZArmorBonus : ArmorBonus replaces ArmorBonus
{
	Default
	{
		Inventory.PickupMessage "防骗盾 +1";
	}
}

class FZGreenArmor : GreenArmor replaces GreenArmor
{
	Default
	{
		Inventory.PickupMessage "拾取了【防骗盾】！话术攻击被吸收";
	}
}

class FZRedCard : RedCard replaces RedCard
{
	Default
	{
		Inventory.PickupMessage "拾取了【证据链】！审判门已解锁";
	}
}

// 出生补给：在 DoomPlayer 自带的 Fist / Pistol / Clip 50 之上追加。
// Player.StartItem 在子类里是累加的，不会覆盖父类那几条。
class FZPlayer : DoomPlayer replaces DoomPlayer
{
	// 反诈喇叭已确认的17条人声。每次开火从01..17随机抽一条；如果抽到
	// 上一发同一句，就向前随机跳1..16位，保证不会连续两次重复同一句。
	// 文案与声线见 art/audio/broadcast_voices.json；全部成品都短于
	// 1.257秒开火间隔。
	int mLastBroadcast;
	int mBroadcastPicks;

	sound NextBroadcastVoice()
	{
		int idx = Random(0, 16);
		if (mBroadcastPicks > 0 && idx == mLastBroadcast)
			idx = (idx + Random(1, 16)) % 17;
		mLastBroadcast = idx;
		mBroadcastPicks++;
		switch (idx)
		{
			case 0: return "fz/broadcast_01";
			case 1: return "fz/broadcast_02";
			case 2: return "fz/broadcast_03";
			case 3: return "fz/broadcast_04";
			case 4: return "fz/broadcast_05";
			case 5: return "fz/broadcast_06";
			case 6: return "fz/broadcast_07";
			case 7: return "fz/broadcast_08";
			case 8: return "fz/broadcast_09";
			case 9: return "fz/broadcast_10";
			case 10: return "fz/broadcast_11";
			case 11: return "fz/broadcast_12";
			case 12: return "fz/broadcast_13";
			case 13: return "fz/broadcast_14";
			case 14: return "fz/broadcast_15";
			case 15: return "fz/broadcast_16";
			case 16: return "fz/broadcast_17";
		}
		return "fz/broadcast_01";
	}

	Default
	{
		// 2026-12-08 difficulty pass: the new monster abilities made even the
		// lowest skill punishing. Buff the baseline instead of only watering
		// down individual attacks; the hardest skills still get the same gear.
		Health 200;
		Player.MaxHealth 200;
		// Explicit starting weapons: with MAPINFO playerclasses pointing at
		// FZPlayer, do not rely on the parent class' start-item inheritance
		// for the actual playable pawn.
		// 必须直接发 FZPistol。Player.StartItem 不吃 replaces 映射；写
		// "Pistol" 实际拿到的是原版类——只共用 PISG 贴图，仍会播
		// weapons/pistol 硬编码枪声，并绕过本类的 Fire/A_ReFire 状态。
		Player.StartItem "FZPistol";
		Player.StartItem "Fist";
		Player.StartItem "Clip", 100;
		Player.StartItem "Shell", 24;
		Player.StartItem "ArmorBonus", 100;
		// Re-state the slots with the replacement class names: after a pickup
		// the inherited DoomPlayer slot table pointed at the original names,
		// so weapnext/weapprev stopped finding the new weapons.
		// Keep both the IWAD names and the replacement names in each slot.
		// UZDoom resolves replaces at spawn time, but the slot table is built
		// from these strings; listing both makes wheel/Q/Z work after pickup
		// regardless of which name the replacement cache exposes.
		Player.WeaponSlot 1, "Fist";
		Player.WeaponSlot 2, "Pistol", "FZPistol";
		Player.WeaponSlot 3, "Shotgun", "FZShotgun";
		Player.WeaponSlot 4, "Chaingun", "FZChaingun";
		Player.WeaponSlot 5, "PlasmaRifle", "FZPlasma";
	}

	// 最低难度（见习反诈员）的伤害减半。放在玩家身上而不是逐个改怪物，
	// 近战、子弹、火球、Boss 技能和答错扣血都能覆盖；其他难度原样。
	override int DamageMobj(Actor inflictor, Actor source, int damage, Name mod,
		int flags, double angle)
	{
		if (damage > 1 && FZPlayEvents.IsEasy())
			damage = max(1, damage * 50 / 100);
		return Super.DamageMobj(inflictor, source, damage, mod, flags, angle);
	}
}

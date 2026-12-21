// 反诈战士 · 图鉴
//
// 四个页签：人物 / 妖魔 / 装备 / 骗术。条目数据集中在本文件的
// FZGalleryData 里（纯函数，改内容不改菜单）；解锁状态走 CVARINFO 的两个
// 位掩码，和成就一样写进 fz-settings.cfg。
//
// 当前：人物 2、妖魔 11、装备 20、骗术 19。四只新怪、织网人、
// 三张钥匙卡、APP、两种净网能量、反诈知识卡和 FZ04 六道护盾题都在
// 本文件里；解锁按击杀/拾取/答题走。

class FZGalleryData
{
	static int TabCount() { return 4; }

	static String TabName(int tab)
	{
		switch (tab)
		{
			case 0: return "人物";
			case 1: return "妖魔";
			case 2: return "装备";
			case 3: return "骗术";
		}
		return "";
	}

	static int Count(int tab)
	{
		switch (tab)
		{
			case 0: return 2;
			case 1: return 11;
			case 2: return 20;
			case 3: return 19;
		}
		return 0;
	}

	static String Name(int tab, int idx)
	{
		if (tab == 0)
		{
			switch (idx)
			{
				case 0: return "反诈战士";
				case 1: return "周队";
			}
		}
		else if (tab == 1)
		{
			switch (idx)
			{
				case 0: return "刷手";
				case 1: return "跑分马仔";
				case 2: return "黄牛";
				case 3: return "黑市掮客";
				case 4: return "假警察";
				case 5: return "影子会长";
				case 6: return "引流客";
				case 7: return "卡农";
				case 8: return "账房";
				case 9: return "解封匠";
				case 10: return "织网人";
			}
		}
		else if (tab == 2)
		{
			switch (idx)
			{
				case 0: return "证据链取证终端";
				case 1: return "反诈喇叭";
				case 2: return "连环举报阵列";
				case 3: return "净网脉冲净化器";
				case 4: return "拳头";
				case 5: return "一盒线索";
				case 6: return "一盒话术弹";
				case 7: return "警惕能量";
				case 8: return "防骗急救包";
				case 9: return "防骗盾";
				case 10: return "防骗盾碎片";
				case 11: return "证据碎片";
				case 12: return "红卡";
				case 13: return "主谋证据";
				case 14: return "国家反诈中心 APP";
				case 15: return "蓝卡";
				case 16: return "黄卡";
				case 17: return "净网能量";
				case 18: return "净网能量包";
				case 19: return "反诈知识卡";
			}
		}
		else if (tab == 3)
		{
			int gid = GateId(idx);
			return FZGateData.Get(gid).title;
		}
		return "???";
	}

	static String Desc(int tab, int idx)
	{
		if (tab == 0)
		{
			switch (idx)
			{
				case 0: return "净网特勤队最年轻的见习探员。";
				case 1: return "52 岁，刑警转反诈十二年，话少、准。";
			}
		}
		else if (tab == 1)
		{
			switch (idx)
			{
				case 0: return "三段手机连射；别站开阔处对枪。";
				case 1: return "远距三连、贴脸两连；保持中距离。";
				case 2: return "抛红包雷、近身抓；抬手就横移。";
				case 3: return "蓄力冲撞；侧移让开再回身打。";
				case 4: return "追踪通缉令会拐弯；绕柱断锁定。";
				case 5: return "三章签名招：红包雷/传送/追踪；半血召唤。";
				case 6: return "扇形链接弹+召无人机；先清无人机。";
				case 7: return "半透明伏击，近战收弹药；别贴脸。";
				case 8: return "追踪流水弹；保持移动、用掩体。";
				case 9: return "回血、复活视线内尸体；看不到就不会触发，优先集火。";
				case 10: return "三阶段；二阶段分散、三阶段召唤；先答三塔。";
			}
		}
		else if (tab == 2)
		{
			switch (idx)
			{
				case 0: return "取证终端：镜片扫描读码，线索弹点射稳、适合中距离。";
				case 1: return "反诈喇叭：贴近一次公告广播，话术弹能放倒一片。";
				case 2: return "连环举报阵列：四只警示喇叭轮巡，连续发射线索弹。";
				case 3: return "净网脉冲净化器：线圈气流放电，发射净网能量弹。";
				case 4: return "事实核查：没有弹药时靠冲拳，近身才有效。";
				case 5: return "线索弹药，拾取 +20。";
				case 6: return "话术弹，拾取 +8。";
				case 7: return "恢复警惕值的小罐能量。";
				case 8: return "防骗急救包，警惕值回满。";
				case 9: return "吸收话术伤害的护甲。";
				case 10: return "防骗盾碎片，拾取 +1。";
				case 11: return "聊天记录、资金流水、话术剧本的碎片。";
				case 12: return "第三道必经终端发放，审判门的钥匙。";
				case 13: return "主谋伏法后掉落，结案凭证。";
				case 14: return "每章隐藏区 1 个，安装后警惕值 +50（可超过 100）。";
				case 15: return "第一道必经终端发放，开东侧黄区的蓝门。";
				case 16: return "第二道必经终端发放，开南侧红区的黄门。";
				case 17: return "净网脉冲的弹药，拾取 +20。";
				case 18: return "净网脉冲的弹药包，拾取 +100。";
				case 19: return "三张知识卡：①刷单先垫付就是拿你的本金；②公检法不会电话办案，也没有安全账户；③出借银行卡/收款码走流水可能构成帮信罪。";
			}
		}
		else if (tab == 3)
		{
			switch (idx)
			{
				case 0: return "垫付 299 抢大单：刷单返利都是诈骗，没有安全的小单；被骗不是你的错。";
				case 1: return "共享屏幕「指导返款」：短信验证码会直接跳给对方。";
				case 2: return "加微信直转：脱离平台就失去一切保障。";
				case 3: return "钓鱼信号：陌生短链接 + 索要账号密码“验证资格”。";
				case 4: return "安全账户：公检法没有这种账户，转账就是被骗。";
				case 5: return "协查 APP + 保密：真警察不会电话办案，更不会让你瞒家人。";
				case 6: return "已被骗：停手、留证据、拨 110 报案；解冻金是二次诈骗。";
				case 7: return "收益截图：群里晒单的多是托儿，截图可以伪造。";
				case 8: return "家长实名：客服没权起诉你父母，退出并告诉家长。";
				case 9: return "代收款：借收款码走流水就是跑分，涉嫌帮信罪。";
				case 10: return "通缉令：身份证号泄露不等于对方是警察，挂断拨 96110。";
				case 11: return "现金/黄金已装车：立刻取消订单并报警，别先送一半。";
				case 12: return "终局护盾一：推流任务就是刷单返利，别充钱。";
				case 13: return "终局护盾二：出借银行卡走流水，可能构成帮信罪。";
				case 14: return "终局护盾三：视频里的警服和通缉令都可以伪造。";
				case 15: return "隐藏·境外高薪：包机票食宿的客服，多半是窝点招工。";
				case 16: return "终局护盾四：再投一笔就能提现，是最后一刀。";
				case 17: return "终局护盾五：共享屏幕，等于把验证码递给他。";
				case 18: return "终局护盾六：安全账户不存在。";
			}
		}
		return "";
	}

	static String Reality(int tab, int idx)
	{
		if (tab == 1)
		{
			switch (idx)
			{
				case 0: return "现实对应：刷单返利类发案率最高。";
				case 1: return "现实对应：跑分洗钱，涉嫌帮信罪。";
				case 2: return "现实对应：账号、皮肤私下交易诈骗。";
				case 3: return "现实对应：黑市中间人抽成后失联。";
				case 4: return "现实对应：冒充公检法，最容易被恐吓的一类。";
				case 5: return "现实对应：诈骗集团的金主/盘总。";
				case 6: return "现实对应：为诈骗引流，按帮信罪追责。";
				case 7: return "现实对应：收卡、买卖银行卡，帮信罪高发。";
				case 8: return "现实对应：水房洗钱，资金链的核心环节。";
				case 9: return "现实对应：技术解封、养号，给诈骗续命。";
				case 10: return "现实对应：诈骗集团的金主/盘总，拿分红、不直接打电话。";
			}
		}
		if (tab == 2 && idx >= 9 && idx <= 13)
			return "现实对应：反诈取证里的物证与凭证。";
		if (tab == 2 && idx == 14)
			return "现实对应：96110 与官方 APP 是免费的反诈工具。";
		if (tab == 2 && idx == 19)
			return "现实对应：96110 与官方 APP 里的反诈知识。";
		if (tab == 2 && idx >= 15 && idx <= 16)
			return "现实对应：门禁卡只是钥匙，卡号与密码谁都不能给。";
		if (tab == 3)
			return "记住 96110：接到可疑电话，先挂断再核实。";
		return "";
	}

	static String Sprite(int tab, int idx)
	{
		if (tab == 0)
		{
			switch (idx)
			{
				// 开场第 2 页那张 320x180 的场景插画曾被硬塞进 64x72 的图鉴框，
				// 拉成了细长条。改用它正中裁出的 64x72 头像（tools 里留了生成方法）。
				case 0: return "FZHERO";
				case 1: return "FZPORT";
			}
		}
		else if (tab == 1)
		{
			switch (idx)
			{
				case 0: return "FZFRA0";
				case 1: return "FZRNA0";
				case 2: return "FZSCA0";
				case 3: return "FZBKA0";
				case 4: return "FZCPA0";
				case 5: return "FZCHA0";
				case 6: return "FZLNA0";
				case 7: return "FZCDA0";
				case 8: return "FZLGA0";
				case 9: return "FZUZA0";
				case 10: return "FZWVA0";
			}
		}
		else if (tab == 2)
		{
			switch (idx)
			{
				case 0: return "PISGA0";
				case 1: return "SHTGA0";
				case 2: return "CHGGA0";
				case 3: return "PLSGA0";
				case 4: return "";
				case 5: return "CLIPA0";
				case 6: return "SHELA0";
				case 7: return "STIMA0";
				case 8: return "MEDIA0";
				case 9: return "ARM1A0";
				case 10: return "BONUA0";
				case 11: return "FZEVA0";
				case 12: return "BKEYA0";
				case 13: return "FZPFA0";
				case 14: return "FZAPA0";
				case 15: return "BLUKA0";
				case 16: return "YELKA0";
				case 17: return "CELLA0";
				case 18: return "CELPA0";
				case 19: return "FZKNA0";
			}
		}
		else if (tab == 3)
			return "FZGTA0";
		return "";
	}

	static int GateId(int idx)
	{
		switch (idx)
		{
			case 0: return 11;
			case 1: return 12;
			case 2: return 21;
			case 3: return 22;
			case 4: return 31;
			case 5: return 32;
			case 6: return 13;
			case 7: return 14;
			case 8: return 23;
			case 9: return 24;
			case 10: return 33;
			case 11: return 34;
			case 12: return 41;
			case 13: return 42;
			case 14: return 43;
			case 15: return 44;
			case 16: return 45;
			case 17: return 46;
			case 18: return 47;
		}
		return 11;
	}

	static int GateIndex(int gid)
	{
		switch (gid)
		{
			case 11: return 0;
			case 12: return 1;
			case 21: return 2;
			case 22: return 3;
			case 31: return 4;
			case 32: return 5;
			case 13: return 6;
			case 14: return 7;
			case 23: return 8;
			case 24: return 9;
			case 33: return 10;
			case 34: return 11;
			case 41: return 12;
			case 42: return 13;
			case 43: return 14;
			case 44: return 15;
			case 45: return 16;
			case 46: return 17;
			case 47: return 18;
		}
		return -1;
	}
}

class FZGallery : Object play
{
	static clearscope CVar Cv(String name) { return CVar.FindCVar(name); }

	static clearscope int Flags()
	{
		CVar c = Cv("fz_gal_flags");
		return c == null ? 0 : c.GetInt();
	}

	static clearscope int Flags2()
	{
		CVar c = Cv("fz_gal_flags2");
		return c == null ? 0 : c.GetInt();
	}

	// 人物 0/1（主角、周队）开局即 unlocked；其余按位。
	static clearscope bool Has(int tab, int idx)
	{
		if (tab == 0)
		{
			if (idx <= 1) return true;
			return (Flags2() & (1 << idx)) != 0;
		}
		if (tab == 1)
		{
			// 前 6 只沿用 fz_gal_flags 的低 6 位；R3/R4 的四只新怪放到
			// fz_gal_flags2 的 17..20 位，避免和装备页的 6..22 位打架。
			if (idx < 6) return (Flags() & (1 << idx)) != 0;
			if (idx < 10) return (Flags2() & (1 << (17 + idx - 6))) != 0;
			return (Flags2() & (1 << 28)) != 0;
		}
		if (tab == 2)
			return (Flags() & (1 << (6 + idx))) != 0;
		if (tab == 3)
			return (Flags2() & (1 << (idx < 12 ? 5 + idx : 21 + idx - 12))) != 0;
		return false;
	}

	static void SetFlag(int bit)
	{
		if (bit < 0 || bit >= 32) return;
		CVar c = Cv("fz_gal_flags");
		if (c != null)
		{
			int next = Flags() | (1 << bit);
			if (next != Flags())
			{
				c.SetInt(next);
				CVar.SaveConfig();
			}
		}
	}

	static void SetFlag2(int bit)
	{
		if (bit < 0 || bit >= 32) return;
		CVar c = Cv("fz_gal_flags2");
		if (c != null)
		{
			int next = Flags2() | (1 << bit);
			if (next != Flags2())
			{
				c.SetInt(next);
				CVar.SaveConfig();
			}
		}
	}

	static void CheckAll(Actor pl)
	{
		// 装备 0..18（含 APP/新弹药）→ fz_gal_flags 的 6..24 位；新怪 6..9 →
		// fz_gal_flags2 的 17..20 位。两组全亮才算“图鉴全收集”。
		bool gear = (Flags() & 0x3FFFFFF) == 0x3FFFFFF;
		bool newmob = (Flags2() & 0x1E0000) == 0x1E0000; // bits 17..20
		bool hive = (Flags2() & (1 << 28)) != 0;
		if (gear && newmob && hive) FZAch.Unlock(pl, 16);
	}

	static void UnlockMonster(Actor pl, name cls)
	{
		int idx = -1;
		if (cls == 'FZShill') idx = 0;
		else if (cls == 'FZRunner') idx = 1;
		else if (cls == 'FZScalper') idx = 2;
		else if (cls == 'FZBroker') idx = 3;
		else if (cls == 'FZFakeCop') idx = 4;
		else if (cls == 'FZChairman' || cls == 'BaronOfHell') idx = 5;
		else if (cls == 'FZLinker') idx = 6;
		else if (cls == 'FZCarder') idx = 7;
		else if (cls == 'FZLedger') idx = 8;
		else if (cls == 'FZUnsealer') idx = 9;
		if (idx < 0) return;
		if (idx < 6) SetFlag(idx);
		else SetFlag2(17 + idx - 6);
		CheckAll(pl);
	}

	static void UnlockHive(Actor pl)
	{
		SetFlag2(28);
		CheckAll(pl);
	}

	static void UnlockQuestion(Actor pl, int gid)
	{
		int idx = FZGalleryData.GateIndex(gid);
		if (idx < 0) return;
		if (idx < 12) SetFlag2(5 + idx);
		else SetFlag2(21 + idx - 12);
	}

	// 每 35 tics 扫一次玩家背包，把当前持有的武器/道具点亮。
	static void Scan(Actor pl)
	{
		if (pl == null || pl.player == null) return;
		if (pl.CountInv("FZPistol") > 0 || pl.CountInv("Pistol") > 0) SetFlag(6);
		if (pl.CountInv("FZShotgun") > 0 || pl.CountInv("Shotgun") > 0) SetFlag(7);
		if (pl.CountInv("FZChaingun") > 0 || pl.CountInv("Chaingun") > 0) SetFlag(8);
		if (pl.CountInv("FZPlasma") > 0 || pl.CountInv("PlasmaRifle") > 0) SetFlag(9);
		if (pl.CountInv("Fist") > 0) SetFlag(10);
		if (pl.CountInv("FZClip") > 0 || pl.CountInv("Clip") > 0) SetFlag(11);
		if (pl.CountInv("FZShell") > 0 || pl.CountInv("Shell") > 0) SetFlag(12);
		if (pl.CountInv("FZStimpack") > 0 || pl.CountInv("Stimpack") > 0) SetFlag(13);
		if (pl.CountInv("FZMedikit") > 0 || pl.CountInv("Medikit") > 0) SetFlag(14);
		if (pl.CountInv("FZGreenArmor") > 0 || pl.CountInv("GreenArmor") > 0) SetFlag(15);
		if (pl.CountInv("FZArmorBonus") > 0 || pl.CountInv("ArmorBonus") > 0) SetFlag(16);
		if (pl.CountInv("FZEvidence") > 0) SetFlag(17);
		if (pl.CountInv("RedCard") > 0 || pl.CountInv("FZRedCard") > 0) SetFlag(18);
		if (pl.CountInv("FZStage3") > 0) SetFlag(19);
		// R4 钥匙链的另外两张卡：标准引擎类，没有 FZ 包装。
		if (pl.CountInv("BlueCard") > 0) SetFlag(21);
		if (pl.CountInv("YellowCard") > 0) SetFlag(22);
		if (pl.CountInv("FZAppToken") > 0) SetFlag(20);
		if (pl.CountInv("FZCell") > 0 || pl.CountInv("Cell") > 0) SetFlag(23);
		if (pl.CountInv("FZCellPack") > 0 || pl.CountInv("CellPack") > 0) SetFlag(24);
		if (pl.CountInv("FZKnow1") > 0 || pl.CountInv("FZKnow2") > 0
			|| pl.CountInv("FZKnow3") > 0) SetFlag(25);
		CheckAll(pl);
	}
}

class FZGalleryMenu : Menu
{
	int mTab;
	int mSel;
	Font mFont;
	Font mGold;
	Font mGray;
	Font mGreen;
	Font mRed;

	private int VH()
	{
		int sw = int(screen.GetWidth());
		int sh = int(screen.GetHeight());
		if (sw <= 0 || sh <= 0) return 225;
		int vh = int(400 * double(sh) / double(sw));
		if (vh < 200) vh = 200;
		if (vh > 330) vh = 330;
		return vh;
	}

	private void VT(Font f, double x, double y, String s, double scale = 1.0)
	{
		int vh = VH();
		screen.DrawText(f, Font.CR_UNTRANSLATED, x, y, s,
			DTA_VirtualWidth, 400, DTA_VirtualHeight, vh,
			DTA_ScaleX, scale, DTA_ScaleY, scale);
	}

	static void Open()
	{
		let m = new("FZGalleryMenu");
		m.Init(Menu.GetCurrentMenu());
		m.Setup();
		m.ActivateMenu();
	}

	private void Setup()
	{
		mTab = 0;
		mSel = 0;
		mFont = "fzfont";
		mGold = "fzfont_gold";
		mGray = "fzfont_gray";
		mGreen = "fzfont_green";
		mRed = "fzfont_red";
	}

	private void DrawTabs()
	{
		int x = 24;
		for (int i = 0; i < FZGalleryData.TabCount(); i++)
		{
			String t = FZGalleryData.TabName(i);
			Font f = (i == mTab) ? mGold : mGray;
			VT(f, x, 42, t, 1.0);
			x += 64;
		}
	}

	private void DrawEntry()
	{
		int n = FZGalleryData.Count(mTab);
		if (mSel < 0 || mSel >= n) return;
		bool got = FZGallery.Has(mTab, mSel);
		int vh = VH();

		// list (left)
		int y = 86;
		int first = max(0, mSel - 5);
		for (int i = first; i < n && i < first + 8; i++)
		{
			bool ok = FZGallery.Has(mTab, i);
			String nm = ok ? FZGalleryData.Name(mTab, i) : "？？？";
			Font f = (i == mSel) ? mGreen : (ok ? mFont : mGray);
			VT(f, 24, y, nm, 1.0);
			y += 16;
		}

		// detail (right)：立绘放进独立框，固定在标题/页签下方的 100..164。
		// DTA_NOOFFSET 很关键——sprite 自带偏移会把图顶到标题上。
		double dx = 190;
		if (got)
		{
			String sp = FZGalleryData.Sprite(mTab, mSel);
			TextureID tex = TexMan.CheckForTexture(sp, TexMan.Type_Any);
			double sx = screen.GetWidth() / 400.0;
			double sy = screen.GetHeight() / double(vh);
			screen.Dim(0xff10202c, 0.35, (dx - 4) * sx, 96 * sy,
				72 * sx, 72 * sy);
			if (tex.IsValid())
			{
				// 按原图长宽比缩放进 64x72 的框：以前固定 64x72 会把武器/道具
				// （30x20、7x12……）全拉变形。宽高都按比例算，居中摆放。
				int tw, th;
				[tw, th] = TexMan.GetSize(tex);
				if (tw > 0 && th > 0)
				{
					int dw = 64, dh = 72;
					if (tw * 72 >= th * 64)
						dh = int(64.0 * th / tw);
					else
						dw = int(72.0 * tw / th);
					screen.DrawTexture(tex, true,
						dx + (64 - dw) / 2.0, 96 + (72 - dh) / 2.0,
						DTA_VirtualWidth, 400, DTA_VirtualHeight, vh,
						DTA_DestWidth, dw, DTA_DestHeight, dh,
						DTA_TopLeft, true, DTA_NoOffset, true);
				}
			}
			VT(mGold, dx + 76, 100, FZGalleryData.Name(mTab, mSel), 1.0);
			let dl = mFont.BreakLines(FZGalleryData.Desc(mTab, mSel), 124);
			double yy = 122;
			for (int i = 0; i < min(dl.Count(), 3); i++)
			{
				VT(mFont, dx + 76, yy, dl.StringAt(i), 1.0);
				yy += 15;
			}
			String r = FZGalleryData.Reality(mTab, mSel);
			if (r != "")
			{
				let rl = mFont.BreakLines(r, 124);
				for (int i = 0; i < min(rl.Count(), 2); i++)
				{
					VT(mGray, dx + 76, yy, rl.StringAt(i), 1.0);
					yy += 15;
				}
			}
		}
		else
		{
			VT(mGray, dx, 100, "？？？", 2.0);
			VT(mRed, dx, 130, "尚未解锁", 1.0);
			VT(mGray, dx, 148, "在游戏里首次遭遇/拾取后出现。", 1.0);
		}
	}

	override void Drawer()
	{
		int vh = VH();
		screen.Dim(0, 0.9, 0, 0, screen.GetWidth(), screen.GetHeight());
		VT(mGold, 24, 4, "图鉴", 2.0);
		DrawTabs();
		screen.Dim(0xff2a4050, 0.5, 24 * (screen.GetWidth() / 400.0),
			76 * (screen.GetHeight() / double(vh)),
			352 * (screen.GetWidth() / 400.0), 1);
		DrawEntry();
	}

	override bool MenuEvent(int mkey, bool fromcontroller)
	{
		switch (mkey)
		{
			case MKEY_Left:
				mTab = (mTab + FZGalleryData.TabCount() - 1) % FZGalleryData.TabCount();
				mSel = 0;
				MenuSound("menu/cursor");
				return true;
			case MKEY_Right:
				mTab = (mTab + 1) % FZGalleryData.TabCount();
				mSel = 0;
				MenuSound("menu/cursor");
				return true;
			case MKEY_Up:
				if (mSel > 0) mSel--;
				MenuSound("menu/cursor");
				return true;
			case MKEY_Down:
				if (mSel + 1 < FZGalleryData.Count(mTab)) mSel++;
				MenuSound("menu/cursor");
				return true;
			case MKEY_Back:
				MenuSound("menu/backup");
				Close();
				return true;
		}
		return Super.MenuEvent(mkey, fromcontroller);
	}
}

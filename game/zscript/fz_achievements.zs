// 反诈战士 · 成就
//
// 引擎没有成就系统，这一套全部自己来：
//   * 进度存在 CVARINFO 的 server CVar 里（位掩码），退出游戏写进
//     fz-settings.cfg，和存档无关；
//   * 解锁时给玩家挂一个 FZAchPopup 令牌，HUD 在右上角画 3 秒；
//   * 档案里的成就列表读同一组 CVar。
//
// 和卷宗一样：类里不能放 static 变量（UZDoom 5.0.3 只允许 static 函数），
// 所以这里只有纯函数 + CVar。

class FZAchData
{
	static int Count() { return 20; }

	static String Category(int id)
	{
		if (id <= 3) return "流程";
		if (id <= 7) return "知识";
		if (id <= 11) return "战斗";
		if (id == 12) return "探索";
		return "趣味";
	}

	static String Name(int id)
	{
		switch (id)
		{
			case 0: return "第一章结案";
			case 1: return "第二章结案";
			case 2: return "第三章结案";
			case 3: return "全案告破";
			case 4: return "单章全首答";
			case 5: return "三章全首答";
			case 6: return "隐藏题全找到";
			case 7: return "破盾三题";
			case 8: return "单章零阵亡";
			case 9: return "净化 200";
			case 10: return "一枪三只";
			case 11: return "事实核查";
			case 12: return "隐藏点全找到";
			case 13: return "交学费";
			case 14: return "连续答对 9 题";
			case 15: return "满警惕结案";
			case 16: return "全图鉴";
			case 17: return "首杀";
			case 18: return "第一件隐藏点";
			case 19: return "记住 96110";
		}
		return "???";
	}

	static String Desc(int id)
	{
		switch (id)
		{
			case 0: return "完成第一章：刷单深渊。";
			case 1: return "完成第二章：装备黑市。";
			case 2: return "完成第三章：警服幻影。";
			case 3: return "四章全部结案。";
			case 4: return "同一章三道抉择都第一次就答对。";
			case 5: return "前三章六道抉择全部第一次就答对。";
			case 6: return "四章隐藏题都答对。";
			case 7: return "答对终章三道护盾题。";
			case 8: return "一个章节里没有阵亡。";
			case 9: return "累计净化 200 只骗徒。";
			case 10: return "用霰弹在 1 秒内连续打倒三只。";
			case 11: return "用拳头击倒幕后主谋。";
			case 12: return "四章隐藏区全部找到。";
			case 13: return "累计答错 10 次，学费交够了。";
			case 14: return "连续答对 9 题（R4 开放）。";
			case 15: return "结案时警惕值满格。";
			case 16: return "解锁图鉴里全部妖魔与装备条目。";
			case 17: return "第一次净化骗徒。";
			case 18: return "找到第一个隐藏区。";
			case 19: return "在行动简报里记住 96110。";
		}
		return "";
	}
}

class FZAch : Object play
{
	// ---- CVar 小工具 ---------------------------------------------------
	// 成就列表是 ui 作用域，读进度必须走 clearscope；写进度只在 play 侧。
	static clearscope CVar Cv(String name) { return CVar.FindCVar(name); }

	static clearscope int Flags()
	{
		CVar c = Cv("fz_ach_flags");
		return c == null ? 0 : c.GetInt();
	}

	static clearscope bool Has(int id)
	{
		if (id < 0 || id >= 32) return false;
		return (Flags() & (1 << id)) != 0;
	}

	static void SetFlag(int id)
	{
		if (id < 0 || id >= 32) return;
		CVar c = Cv("fz_ach_flags");
		if (c != null) c.SetInt(Flags() | (1 << id));
	}

	// ---- 解锁 + 弹窗 ---------------------------------------------------
	static void Unlock(Actor pl, int id)
	{
		if (id < 0 || id >= 32 || Has(id)) return;
		SetFlag(id);
		CVar.SaveConfig();
		if (pl != null && pl.player != null)
			pl.A_StartSound("fz/achievement", CHAN_AUTO, CHANF_UI, 0.7);
		// 同一时刻可能连解好几个（章节结案 + 零阵亡 + 满警惕）。交给
		// FZPlayEvents 排队，每 3 秒弹一个；打包瞬间不会互相盖掉。
		let ev = FZPlayEvents(EventHandler.Find('FZPlayEvents'));
		if (ev != null) ev.QueueAch(id);
		else if (pl != null && pl.player != null) FZAchPopupBase.Push(pl, id);
		CVar dbg = Cv("fz_bot");
		if (dbg != null && dbg.GetInt() == 1)
			Console.Printf("FZACH: unlock %d", id);
	}

	// ---- 触发 -----------------------------------------------------------
	static void OnKill(Actor pl)
	{
		CVar c = Cv("fz_ach_kills");
		int n = (c == null ? 0 : c.GetInt()) + 1;
		if (c != null) c.SetInt(n);
		if (n == 1) Unlock(pl, 17);
		if (n >= 200) Unlock(pl, 9);

		// 一枪三只：霰弹在 1 秒窗口内连续三次击杀。Doom 的一发霰弹
		// 命中多只不会产生“同一 tic 三次 WorldThingDied”的可靠信号，
		// 用 1 秒窗口比假装能精确检测更诚实。
		if (pl == null) return;
		PlayerPawn pp = PlayerPawn(pl);
		if (pp == null) return;
		Actor w = pp.player == null ? null : pp.player.ReadyWeapon;
		if (w == null) return;
		name wn = w.GetClassName();
		if (wn != 'FZShotgun' && wn != 'Shotgun') return;
		CVar t = Cv("fz_ach_shottime");
		CVar k = Cv("fz_ach_shotkills");
		if (t == null || k == null) return;
		if (level.time - t.GetInt() > 35) k.SetInt(0);
		t.SetInt(level.time);
		k.SetInt(k.GetInt() + 1);
		if (k.GetInt() >= 3) Unlock(pl, 10);
	}

	static void OnWrong(Actor pl)
	{
		CVar c = Cv("fz_ach_wrongs");
		int n = (c == null ? 0 : c.GetInt()) + 1;
		if (c != null) c.SetInt(n);
		CVar s = Cv("fz_ach_streak");
		if (s != null) s.SetInt(0);
		if (n >= 10) Unlock(pl, 13);
	}

	static void OnCorrect(Actor pl)
	{
		CVar s = Cv("fz_ach_streak");
		int n = (s == null ? 0 : s.GetInt()) + 1;
		if (s != null) s.SetInt(n);
		CVar b = Cv("fz_ach_best");
		if (b != null && n > b.GetInt()) b.SetInt(n);
		if (n >= 9) Unlock(pl, 14);
	}

	// 每次答对都会调用；gid 用来点亮隐藏题/护盾题成就。
	static void OnGateCorrect(Actor pl, int gid)
	{
		if (gid % 10 == 4)
		{
			int bit = gid / 10 - 1; // 14->0, 24->1, 34->2, 44->3
			if (bit >= 0 && bit < 4)
			{
				CVar c = Cv("fz_ach_hiddenq");
				if (c != null)
				{
					c.SetInt(c.GetInt() | (1 << bit));
					if ((c.GetInt() & 15) == 15) Unlock(pl, 6);
				}
			}
		}
		if (gid >= 45)
		{
			let ev = FZPlayEvents(EventHandler.Find('FZPlayEvents'));
			if (ev != null && ev.SolvedOf(45) && ev.SolvedOf(46) && ev.SolvedOf(47))
				Unlock(pl, 7);
		}
	}

	// 隐藏区只要走到终端就算“找到”，不要求答对；给没答对的人留一次
	// “我发现了”的正反馈。
	static void OnHiddenFound(Actor pl, int gid)
	{
		if (gid % 10 != 4) return;
		int bit = gid / 10 - 1;
		if (bit < 0 || bit >= 4) return;
		CVar c = Cv("fz_ach_hidden");
		if (c == null) return;
		c.SetInt(c.GetInt() | (1 << bit));
		Unlock(pl, 18);
		if ((c.GetInt() & 15) == 15) Unlock(pl, 12);
	}

	// 拳头放倒章 Boss / 终章 Boss。
	static void OnBossKill(Actor pl)
	{
		if (pl == null) return;
		PlayerPawn pp = PlayerPawn(pl);
		if (pp == null) return;
		Actor w = pp.player == null ? null : pp.player.ReadyWeapon;
		if (w == null) return;
		name wn = w.GetClassName();
		if (wn == 'Fist') Unlock(pl, 11);
	}

	// 出口放行那一刻调用一次。
	static void OnChapterExit(Actor pl, int ch)
	{
		if (ch < 1 || ch > 3) return;
		Unlock(pl, ch - 1);

		let ev = FZPlayEvents(EventHandler.Find('FZPlayEvents'));
		if (ev == null) return;

		int g1 = ch * 10 + 1;
		int g2 = ch * 10 + 2;
		int g3 = ch * 10 + 3;
		if (ev.FirstOf(g1) == 1 && ev.FirstOf(g2) == 1 && ev.FirstOf(g3) == 1)
		{
			Unlock(pl, 4);
			CVar f = Cv("fz_ach_first");
			if (f != null)
			{
				f.SetInt(f.GetInt() | (1 << (ch - 1)));
				if ((f.GetInt() & 7) == 7) Unlock(pl, 5);
			}
		}
		if (ev.Deaths() == 0) Unlock(pl, 8);
		if (pl != null && pl.health >= 200) Unlock(pl, 15);
	}

	// 章节 Boss 倒下就先记一次流程成就；出口结算再补零阵亡/满警惕。
	static void OnChapterBossDown(Actor pl, int ch)
	{
		if (ch >= 1 && ch <= 4) Unlock(pl, ch - 1);
	}

	static void OnFinaleExit(Actor pl)
	{
		Unlock(pl, 3);
	}

	static void OnIntroDone(Actor pl)
	{
		Unlock(pl, 19);
	}
}

// ------------------------------------------------------------ 弹窗令牌 --

class FZAchPopupBase : Inventory abstract
{
	int AchId;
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
			if (Life <= 0) Destroy();
		}
	}

	static void Push(Actor pl, int id)
	{
		if (pl == null || pl.player == null) return;
		name slot;
		if (pl.FindInventory("FZAch1") == null) slot = 'FZAch1';
		else if (pl.FindInventory("FZAch2") == null) slot = 'FZAch2';
		else if (pl.FindInventory("FZAch3") == null) slot = 'FZAch3';
		else return;
		let p = FZAchPopupBase(Actor.Spawn(slot));
		if (p == null) return;
		p.AchId = id;
		p.Life = 3 * TICRATE;
		p.AttachToOwner(pl);
	}
}

class FZAch1 : FZAchPopupBase {}
class FZAch2 : FZAchPopupBase {}
class FZAch3 : FZAchPopupBase {}

// ------------------------------------------------------------ 成就列表 --

class FZAchMenu : Menu
{
	int mTop;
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
		let m = new("FZAchMenu");
		m.Init(Menu.GetCurrentMenu());
		m.Setup();
		m.ActivateMenu();
	}

	private void Setup()
	{
		mTop = 0;
		mFont = "fzfont";
		mGold = "fzfont_gold";
		mGray = "fzfont_gray";
		mGreen = "fzfont_green";
		mRed = "fzfont_red";
	}

	override void Drawer()
	{
		int vh = VH();
		screen.Dim(0, 0.92, 0, 0, screen.GetWidth(), screen.GetHeight());
		VT(mGold, 24, 4, "成就", 2.0);
		VT(mGray, 24, 42, String.Format("共 %d 项；↑↓ 滚动，ESC 返回", FZAchData.Count()));
		screen.Dim(0xff2a4050, 0.5, 24 * (screen.GetWidth() / 400.0),
			56 * (screen.GetHeight() / double(vh)),
			352 * (screen.GetWidth() / 400.0), 1);

		int rowH = 34;
		int y = 68;
		for (int i = mTop; i < FZAchData.Count() && y < vh - 24; i++)
		{
			bool got = FZAch.Has(i);
			Font f = got ? mGreen : mGray;
			String mark = got ? "[已]" : "[—]";
			String line = String.Format("%s %s", mark, FZAchData.Name(i));
			VT(f, 24, y, line, 1.0);
			VT(mGray, 220, y + 2, FZAchData.Category(i), 1.0);
			if (got) VT(mGray, 24, y + 17, FZAchData.Desc(i), 1.0);
			else VT(mRed, 24, y + 17, String.Format("未解锁：%s", FZAchData.Desc(i)), 1.0);
			y += rowH;
		}
	}

	override bool MenuEvent(int mkey, bool fromcontroller)
	{
		switch (mkey)
		{
			case MKEY_Up:
				if (mTop > 0) mTop--;
				MenuSound("menu/cursor");
				return true;
			case MKEY_Down:
				if (mTop + 1 < FZAchData.Count()) mTop++;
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

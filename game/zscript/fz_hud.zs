// 反诈战士 · status bar
// Live stats row + objective + message banner. All CJK text uses the
// pre-colored fzfont families (palette translations darken truecolor glyphs).
// Also watches for FZGateLock (set by choice-gate pickups in play scope) and
// opens the choice menu from the ui side — the only scope-clean way to push
// a custom menu object.

class FZStatusBar : BaseStatusBar
{
	HUDFont mWhite;
	HUDFont mRed;
	HUDFont mBlue;
	HUDFont mGold;
	HUDFont mGreen;
	HUDFont mCyan;
	HUDFont mYellow;
	HUDFont mGray;

	// Gate id we already pushed a menu for. The play side takes FZGateLock
	// away through a network event, which lands a tic or two later - and
	// Draw() runs every frame, so without this the same lock opened the
	// same menu twice and the choice was committed twice (两件证据 from one
	// gate, double shield bonus). Cleared as soon as the lock disappears.
	int mHandledGate;

	override void Init()
	{
		Super.Init();
		SetSize(48, 320, 200);

		Font f0 = "fzfont";
		Font f1 = "fzfont_red";
		Font f2 = "fzfont_blue";
		Font f3 = "fzfont_gold";
		Font f4 = "fzfont_green";
		Font f5 = "fzfont_cyan";
		Font f6 = "fzfont_yellow";
		Font f7 = "fzfont_gray";
		mWhite = HUDFont.Create(f0, 0, Mono_Off, 1, 1);
		mRed = HUDFont.Create(f1, 0, Mono_Off, 1, 1);
		mBlue = HUDFont.Create(f2, 0, Mono_Off, 1, 1);
		mGold = HUDFont.Create(f3, 0, Mono_Off, 1, 1);
		mGreen = HUDFont.Create(f4, 0, Mono_Off, 1, 1);
		mCyan = HUDFont.Create(f5, 0, Mono_Off, 1, 1);
		mYellow = HUDFont.Create(f6, 0, Mono_Off, 1, 1);
		mGray = HUDFont.Create(f7, 0, Mono_Off, 1, 1);

		Console.Printf("FZ HUD: ready, canPrintCN=%s", f0.CanPrint("反诈战士") ? "yes" : "no");
	}

	// -- helpers -----------------------------------------------------------

	// !! 这里曾经叫 StageCount()，返回 0..3，HUD 上写"进度 %d/3"。
	// 那是错的标法：第三格不是第三道题，而是"打死本章主谋、拿到主谋证据"，
	// R4：每章 3 道必经终端，第三题给红卡；另有一道隐藏终端不计入进度。
	//   抉择 x/3   —— 三张卡三件事
	//   目标      —— 由 ObjectiveText() 说下一步做什么
	private int ChoiceCount()
	{
		let mo = CPlayer == null ? null : CPlayer.mo;
		if (mo == null) return 0;
		int c = 0;
		if (mo.CountInv("FZStage1") > 0) c = 1;
		if (mo.CountInv("FZStage2") > 0) c = 2;
		if (mo.CountInv("FZStageC") > 0) c = 3;
		return c;
	}

	// 主谋证据到手 = 可以结案（出口闸门也认这一条）。
	private bool CaseClosed()
	{
		let mo = CPlayer == null ? null : CPlayer.mo;
		return mo != null && mo.CountInv("FZStage3") > 0;
	}

	private String ObjectiveText()
	{
		int c = ChoiceCount();
		bool closed = CaseClosed();
		if (level.mapname == "FZ01")
		{
			if (c == 0) return "答题拿蓝卡";
			if (c == 1) return "识破共享屏幕陷阱";
			if (c == 2) return "追查解冻金骗局";
			if (!closed) return "击败群主闪电哥";
		}
		else if (level.mapname == "FZ02")
		{
			if (c == 0) return "潜入游戏黑市";
			if (c == 1) return "识破钓鱼链接";
			if (c == 2) return "识破家长实名骗局";
			if (!closed) return "击败暗影商人";
		}
		else if (level.mapname == "FZ03")
		{
			if (c == 0) return "接听恐吓来电";
			if (c == 1) return "识破协查APP";
			if (c == 2) return "识破伪造通缉令";
			if (!closed) return "擒获影子会长";
		}
		else if (level.mapname == "FZ04")
		{
			if (c == 0) return "潜入核心数据塔";
			if (c == 1) return "识破出借银行卡";
			if (c == 2) return "识破视频办案";
			if (!closed)
			{
				let g = FZPlayEvents(EventHandler.Find('FZPlayEvents'));
				if (g != null && g.BossSealed()) return "织网人停火了：去亮塔";
				if (g != null && g.BossStunTics() > 0)
					return String.Format("破绽 %.1f秒 输出", g.BossStunTics() / 35.0);
				if (g != null && g.BossLive()) return "趁破盾攻击织网人";
				return "破盾，击败织网人";
			}
		}
		return "前往出口结案";
	}

	// -- intro opener (ui side) ---------------------------------------------

	// 新游戏第一次进第一章、还没看过开场说明 → 弹 FZIntroMenu。世界在菜单期间
	// 暂停，所以三条简报会在开场关掉之后才排队出现。fz_bot=1 时直接标记看过：
	// 自动化不该被剧情卡住。
	private void CheckIntro()
	{
		let mo = CPlayer == null ? null : CPlayer.mo;
		if (mo == null) return;
		// 每一章都有自己的开场引导（第一章讲背景+操作，后三章只讲故事与衔接），
		// 看过记在各自的令牌上，所以换章会重新弹。
		if (FZIntroMenu.SeenFor(mo, level.mapname)) return;
		if (mo.CountInv("FZGateLock") > 0) return; // 终端抉择优先
		if (Menu.GetCurrentMenu() != null) return;
		CVar dbg = CVar.FindCVar("fz_bot");
		if (dbg != null && dbg.GetInt() == 1)
		{
			EventHandler.SendNetworkEvent('FZIntroDone', 0, 0);
			return;
		}
		FZIntroMenu.Open(FZIntroMenu.ChapterFor(level.mapname), false);
	}

	// -- gate menu opener (ui side) ----------------------------------------

	private void CheckGateMenu()
	{
		let mo = CPlayer == null ? null : CPlayer.mo;
		if (mo == null) return;
		if (Menu.GetCurrentMenu() != null) return;
		if (mo.CountInv("FZGateCool") > 0) return;

		let lock = FZGateLock(mo.FindInventory("FZGateLock"));
		if (lock == null)
		{
			mHandledGate = 0; // lock resolved -> re-arm for the next gate
			return;
		}
		if (mHandledGate == lock.GateId) return; // already opened for this lock

		mHandledGate = lock.GateId;
		let m = new("FZChoiceMenu");
		m.Setup(lock.GateId);
		m.ActivateMenu();
		mo.A_StartSound("fz/gate_open", CHAN_AUTO);
	}

	// 曾经这里画“正中间的白字横幅”（证据/红卡/出口被拦提示）。R4 起周队
	// 无线电已经覆盖了全部引导，且横幅会压在准星和敌人身上，所以整套
	// FZMsgItemBase 队列连同绘制一起删掉了；拾取反馈靠拾取音 + HUD 数字。

	// -- top overlays -------------------------------------------------------
	//
	// 用 screen.DrawTexture/DrawText + 显式 320x200 虚拟画布，而不是
	// DrawImage/DrawString：后两者是状态栏画布，顶部会被裁掉（实机截图里
	// 只有文字、没有面板，就是这里踩的坑）。

	private void OverlayTexture(String name, double x, double y,
		int w, int h, double alpha = 1.0)
	{
		TextureID t = TexMan.CheckForTexture(name, TexMan.Type_Any);
		if (!t.IsValid()) return;
		screen.DrawTexture(t, false, x, y,
			DTA_VirtualWidth, 320, DTA_VirtualHeight, 200,
			DTA_DestWidth, w, DTA_DestHeight, h,
			DTA_Alpha, alpha);
	}

	private void OverlayText(Font f, double x, double y, String s,
		double scale = 1.0)
	{
		screen.DrawText(f, Font.CR_UNTRANSLATED, x, y, s,
			DTA_VirtualWidth, 320, DTA_VirtualHeight, 200,
			DTA_ScaleX, scale, DTA_ScaleY, scale);
	}

	private void OverlayRect(double x, double y, double w, double h,
		int color, double alpha = 1.0)
	{
		// 和 screen.DrawText 的 DTA_VirtualWidth/Height 用同一套 4:3
		// 适配：按高度缩放并水平居中。之前用整屏拉伸，面板和文字会错位。
		double sw = double(screen.GetWidth());
		double sh = double(screen.GetHeight());
		double s = sw / 320.0;
		double s2 = sh / 200.0;
		if (s2 < s) s = s2;
		double ox = (sw - 320.0 * s) / 2.0;
		double oy = (sh - 200.0 * s) / 2.0;
		screen.Dim(color, alpha, ox + x * s, oy + y * s, w * s, h * s);
	}

	private bool OverlayImage(String name, double x, double y, double w, double h)
	{
		TextureID t = TexMan.CheckForTexture(name, TexMan.Type_Any);
		if (!t.IsValid()) return false;
		double sw = double(screen.GetWidth());
		double sh = double(screen.GetHeight());
		double s = sw / 320.0;
		double s2 = sh / 200.0;
		if (s2 < s) s = s2;
		double ox = (sw - 320.0 * s) / 2.0;
		double oy = (sh - 200.0 * s) / 2.0;
		screen.DrawTexture(t, false, ox + x * s, oy + y * s,
			DTA_DestWidth, int(w * s), DTA_DestHeight, int(h * s));
		return true;
	}

	private void DrawRadio()
	{
		let h = FZRadioHandler(EventHandler.Find('FZRadioHandler'));
		if (h == null || !h.Visible()) return;
		int id = h.Current();
		String text = FZRadioData.Text(id);
		if (text == "") return;

		Font gold = "fzfont_gold";
		Font white = "fzfont";
		Font gray = "fzfont_gray";

		// 先按正文宽度换行；超过两行就缩字号重排，最坏允许三行。
		// 这样既不会横向溢出，也不会把第三行裁掉。
		let lines = white.BreakLines(text, 240);
		double sc = 1.0;
		if (lines.Count() > 2)
		{
			sc = 0.8;
			lines = white.BreakLines(text, 280);
		}
		if (lines.Count() > 2)
		{
			sc = 0.7;
			lines = white.BreakLines(text, 300);
		}
		int n = min(lines.Count(), 3);
		int lineH = int(16.0 * sc);

		// 面板下移 4px，给准星和上半屏多一点空间；仍保持 3 行可读。
		OverlayRect(10, 94, 300, 58, 0xff060a11, 0.55);
		OverlayRect(10, 94, 300, 1, 0xff00c8a0, 0.8);
		OverlayRect(10, 151, 300, 1, 0xff005a50, 0.8);
		OverlayRect(10, 94, 1, 58, 0xff0096be, 0.8);
		OverlayRect(14, 100, 36, 36, 0xff0a1420, 0.7);
		OverlayRect(14, 100, 36, 1, 0xff0096be, 0.7);
		OverlayRect(14, 135, 36, 1, 0xff0096be, 0.7);
		OverlayRect(14, 100, 1, 36, 0xff0096be, 0.7);
		OverlayRect(49, 100, 1, 36, 0xff0096be, 0.7);
		if (!OverlayImage("FZPORT", 15, 101, 34, 34))
		{
			OverlayRect(22, 106, 10, 10, 0xffc69e7c, 1.0);
			OverlayRect(22, 104, 10, 3, 0xff222024, 1.0);
			OverlayRect(18, 118, 20, 7, 0xff162638, 1.0);
		}

		OverlayText(gold, 54, 96, "周队");
		OverlayText(gray, 286, 96, "[R]");
		if ((level.time / 9) % 2 == 0)
			OverlayRect(297, 97, 4, 4, 0xff33ffcc, 0.9);

		double y = 113;
		for (int i = 0; i < n; i++)
		{
			OverlayText(white, 54, y, lines.StringAt(i), sc);
			y += lineH;
		}
	}

	// Top-centre boss bar. FZPlayEvents keeps the numbers; this is only UI.
	// Kept at y=2..18 so the achievement popup (top-right) and the radio
	// (bottom) never overlap it.
	// Current ready-weapon ammo for the compact HUD counter.
	private int CurrentAmmo(Actor mo)
	{
		if (mo == null) return 0;
		Actor w = CPlayer == null ? null : CPlayer.ReadyWeapon;
		if (w == null) return 0;
		name cn = w.GetClassName();
		if (cn == 'FZPlasma' || cn == 'PlasmaRifle')
			return mo.CountInv("FZCell") + mo.CountInv("Cell");
		if (cn == 'FZShotgun' || cn == 'Shotgun')
			return mo.CountInv("FZShell") + mo.CountInv("Shell");
		if (cn == 'FZChaingun' || cn == 'Chaingun'
			|| cn == 'FZPistol' || cn == 'Pistol')
			return mo.CountInv("FZClip") + mo.CountInv("Clip");
		return 0;
	}

	private void DrawBossBar()
	{
		let g = FZPlayEvents(EventHandler.Find('FZPlayEvents'));
		if (g == null || !g.BossLive()) return;
		int mx = g.BossMax();
		int hp = g.BossHP();
		if (hp <= 0) return;
		// 向上取整：活着的 Boss 最低显示 1%，不能把 1 HP 截成“0% 还没死”。
		// 真死时 StBossLive 会变 false，整条隐藏，不靠 0% 暗示死亡。
		int pct = mx > 0 && hp > 0 ? (100 * hp + mx - 1) / mx : 0;
		if (pct < 0) pct = 0;
		if (pct > 100) pct = 100;
		bool isSealed = g.BossSealed();
		int stun = g.BossStunTics();
		// 答对时玩家通常站在塔边，Boss 盾可能根本不在视野里。除了世界内
		// 的盾壳碎裂，再在准星周围叠半秒同一套碎片，保证低头拆塔的人也
		// 能看到“刚才那一下真的破了”。stun 从 105 开始倒计时，每 5 tic
		// 换一帧，使用与 FZSH 破盾帧相同的 H–M 图。
		if (!isSealed && stun > 0)
		{
			int burstAge = 105 - stun;
			if (burstAge >= 0 && burstAge < 30)
			{
				int burstFrame = burstAge / 5;
				double burstAlpha = 0.96 - burstFrame * 0.09;
				OverlayTexture(String.Format("FZBRK%d", burstFrame),
					100, 34, 120, 120, burstAlpha);
			}
		}
		if (!isSealed && stun >= 100)
			screen.Dim(0xff9cecf2, 0.10, 0, 0, screen.GetWidth(), screen.GetHeight());
		OverlayRect(88, 2, 144, 18, 0xff080b10, 0.86);
		if (isSealed)
		{
			// 护盾阶段不把“血条不动”当反馈：整条变冷青的网护层。
			OverlayRect(90, 13, 140, 5, 0xff0b252c, 1.0);
			OverlayRect(90, 13, 140, 5, 0xff2c9eac, 1.0);
			// 细密的刻度，和普通红血条明显不同。
			for (int d = 0; d < 14; d++)
				OverlayRect(92 + d * 10, 14, 4, 3, 0xff8be9ed, 0.9);
		}
		else
		{
			OverlayRect(90, 13, 140, 5, 0xff381014, 1.0);
			// 破盾后的 3 秒硬直：血条在红/暖白之间慢闪，HUD 也在喊“现在能打”。
			int fillCol = 0xffe23a3a;
			if (stun > 0 && ((stun / 5) % 2 == 0)) fillCol = 0xffffb86a;
			OverlayRect(90, 13, 140 * pct / 100.0, 5, fillCol, 1.0);
		}
		// 三阶段刻度：70% / 35%，亮起的格子 = 当前阶段。
		OverlayRect(90 + 140 * 70 / 100, 12, 1, 7, 0xfff0c050, 0.9);
		OverlayRect(90 + 140 * 35 / 100, 12, 1, 7, 0xfff0c050, 0.9);
		int phase = g.BossPhase();
		if (phase > 0)
		{
			for (int i = 0; i < 3; i++)
				OverlayRect(92 + i * 7, 19, 5, 2,
					i < phase
						? (isSealed ? 0xff54cbd4 : 0xffe23a3a)
						: (isSealed ? 0xff1a3c42 : 0xff4a2020), 1.0);
		}
		Font f = "fzfont";
		Font fr = "fzfont_red";
		OverlayText(f, 94, 4, g.BossName());
		OverlayText(fr, 202, 4, String.Format("%d%%", pct));
		if (isSealed)
		{
			Font fc = "fzfont_cyan";
			OverlayText(fc, 148, 4, "护盾");
		}
		else if (stun > 0)
		{
			Font fy = "fzfont_yellow";
			OverlayText(fy, 148, 4, "破绽");
		}
		if (!isSealed && stun >= 30)
		{
			// 破盾瞬间的短促大字：HUD 的“破绽”是持续状态，这一下是
			// 玩家按下正确答案后紧接着看到的结果确认，不代替盾碎特效。
			Font fb = "fzfont_yellow";
			OverlayText(fb, 124, 27, "破盾！", 1.5);
		}
	}

	private void DrawAchievementPopup()
	{
		let mo = CPlayer == null ? null : CPlayer.mo;
		if (mo == null) return;

		int aid = -1;
		int bestLife = -1;
		for (let inv = mo.Inv; inv != null; inv = inv.Inv)
		{
			let p = FZAchPopupBase(inv);
			if (p != null && p.Life > bestLife)
			{
				bestLife = p.Life;
				aid = p.AchId;
			}
		}
		if (aid < 0) return;

		int total = 3 * TICRATE;
		int age = total - bestLife;
		double x = 170.0;
		double alpha = 1.0;
		if (age < 12)
		{
			double t = age / 12.0;
			t = 1.0 - (1.0 - t) * (1.0 - t);
			x = 320.0 - (320.0 - 170.0) * t;
			alpha = 0.35 + 0.65 * t;
		}
		else if (bestLife < 12)
		{
			double t = bestLife / 12.0;
			x = 170.0 + (320.0 - 170.0) * (1.0 - t);
			alpha = 0.35 + 0.65 * t;
		}

		OverlayRect(x, 6, 150, 44, 0xff080a0e, 0.95 * alpha);
		OverlayRect(x, 6, 4, 44, 0xffdaaa46, alpha);
		OverlayRect(x, 6, 150, 1, 0xff7a5a28, alpha);
		OverlayRect(x, 49, 150, 1, 0xff4a3618, alpha);
		// 抽象奖章：金框 + 深底 + 金点
		OverlayRect(x + 9, 14, 24, 24, 0xffdaaa46, alpha);
		OverlayRect(x + 13, 18, 16, 16, 0xff141210, alpha);
		OverlayRect(x + 19, 24, 4, 4, 0xfff8d678, alpha);

		Font gold = "fzfont_gold";
		Font white = "fzfont";
		OverlayText(gold, x + 42, 10, "成就解锁");
		OverlayText(white, x + 42, 24, FZAchData.Name(aid));
		// 3 秒进度条：滑入时从 0 长满
		double pw = 88.0 * min(1.0, age / 60.0);
		OverlayRect(x + 42, 37, 88, 2, 0xff3a2c16, alpha);
		OverlayRect(x + 42, 37, pw, 2, 0xfff8d678, alpha);
	}

	// -- main draw -----------------------------------------------------------

	override void Draw(int state, double TicFrac)
	{
		// The gate lock must be checked even while other menus are open —
		// otherwise the choice menu can never push itself.
		CheckGateMenu();
		CheckIntro();

		if (Menu.GetCurrentMenu() != null) return;

		Super.Draw(state, TicFrac);

		if (state == HUD_StatusBar)
		{
			// legacy status bar canvases are 4:3-centred: on widescreen the
			// side margins would show the world. Fill them with the panel
			// colour and carry the green rules across the full width.
			int sw = int(screen.GetWidth());
			int sh = int(screen.GetHeight());
			int top = int(GetTopOfStatusBar());
			screen.Dim(0xff0a0d12, 1.0, 0, top, sw, sh - top);
			screen.Dim(0xff00c878, 1.0, 0, top, sw, max(2, sh / 300));
			screen.Dim(0xff007a4d, 1.0, 0, sh - max(2, sh / 360), sw,
				max(2, sh / 360));
		}

		// force the 320x200 virtual space: without forceScaled, images are
		// drawn in screen pixels while strings use virtual units, which
		// leaves the panel narrower than the text row (world shows through).
		BeginStatusBar(true, 320, 200);

		DrawBossBar();
		DrawRadio();
		DrawAchievementPopup();

		let mo = CPlayer == null ? null : CPlayer.mo;
		if (mo == null) return;

		if (state == HUD_StatusBar)
		{
			DrawImage("FZPANEL", (0, 152), DI_ITEM_LEFT_TOP);

			DrawString(mGreen, String.Format("弹 %d", CurrentAmmo(mo)), (6, 155), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			DrawString(mRed, String.Format("警惕值 %d", CPlayer.health), (80, 155), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			DrawString(mBlue, String.Format("防骗盾 %d", GetArmorAmount()), (176, 155), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			int ev = mo.CountInv("FZEvidence");
			if (ev > 3) ev = 3;
			DrawString(mGold, String.Format("证据 %d/3", ev), (256, 155), DI_NOSHADOW, Font.CR_UNTRANSLATED);

			// 三道必经题，分母是 3；隐藏题不占分母。打主谋由右边目标文字
			// 表达，不冒充成第四题。
			DrawString(mWhite, String.Format("抉择 %d/3", ChoiceCount()), (6, 174), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			// 已获得的蓝/黄/红卡固定在抉择进度后亮起；未获得保留暗灰槽位。
			// 目标行从 146 开始，给三张卡留出 3×24 的空间，不再互相压字。
			bool hasBlue = mo.CountInv("BlueCard") > 0;
			bool hasYellow = mo.CountInv("YellowCard") > 0;
			bool hasRed = mo.CountInv("RedCard") > 0;
			DrawString(hasBlue ? mBlue : mGray, "蓝卡", (70, 174), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			DrawString(hasYellow ? mYellow : mGray, "黄卡", (94, 174), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			DrawString(hasRed ? mRed : mGray, "红卡", (118, 174), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			DrawString(mCyan, ObjectiveText(), (146, 174), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			DrawString(mYellow, "96110", (282, 174), DI_NOSHADOW, Font.CR_UNTRANSLATED);
		}
	}
}

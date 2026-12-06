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
	// 而每章只有 2 个抉择终端。于是玩家答完两题看到 2/3，以为还有一道题，
	// 满地图找不到第三个终端（真实反馈）。现在把两件事分开显示：
	//   抉择 x/2   —— 只有两道题，答完就是 2/2
	//   目标      —— 由 ObjectiveText() 说下一步做什么（答题 / 打 Boss / 去出口）
	private int ChoiceCount()
	{
		let mo = CPlayer == null ? null : CPlayer.mo;
		if (mo == null) return 0;
		int c = 0;
		if (mo.CountInv("FZStage1") > 0) c = 1;
		if (mo.CountInv("FZStage2") > 0) c = 2;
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
			if (c == 0) return "调查刷单群";
			if (c == 1) return "识破共享屏幕陷阱";
			if (!closed) return "击败群主闪电哥";
		}
		else if (level.mapname == "FZ02")
		{
			if (c == 0) return "潜入游戏黑市";
			if (c == 1) return "识破钓鱼链接";
			if (!closed) return "击败暗影商人";
		}
		else if (level.mapname == "FZ03")
		{
			if (c == 0) return "接听恐吓来电";
			if (c == 1) return "识破协查APP";
			if (!closed) return "擒获影子会长";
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
		if (level.mapname != "FZ01") return;
		if (mo.CountInv("FZIntroSeen") > 0) return;
		if (mo.CountInv("FZGateLock") > 0) return; // 终端抉择优先
		if (Menu.GetCurrentMenu() != null) return;
		CVar dbg = CVar.FindCVar("fz_bot");
		if (dbg != null && dbg.GetInt() == 1)
		{
			EventHandler.SendNetworkEvent('FZIntroDone', 0, 0);
			return;
		}
		FZIntroMenu.Open(false);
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

	// -- message banner -----------------------------------------------------

	private void DrawMessages()
	{
		let mo = CPlayer == null ? null : CPlayer.mo;
		if (mo == null) return;

		// message slots expire independently; show the freshest one
		// (largest remaining Life) rather than whichever slot comes first.
		int mid = 0;
		int bestLife = -1;
		for (let inv = mo.Inv; inv != null; inv = inv.Inv)
		{
			let msg = FZMsgItemBase(inv);
			if (msg != null && msg.Amount > 0 && msg.Life > bestLife)
			{
				bestLife = msg.Life;
				mid = msg.MsgId;
			}
		}
		if (mid == 0) return;

		String text = FZGateData.MsgText(mid);
		if (text == "") return;

		Font f = "fzfont";
		let lines = f.BreakLines(text, 300);
		int h = f.GetHeight() + 3;
		int boxh = lines.Count() * h + 10;
		int top = 152 - boxh - 3;

		DrawImage("FZBKPT", (8, top), DI_ITEM_LEFT_TOP, 0.72, (304, boxh));
		double y = top + 5;
		for (int i = 0; i < lines.Count(); i++)
		{
			int lw = lines.StringWidth(i);
			DrawString(mWhite, lines.StringAt(i), (160 - lw / 2.0, y), 0, Font.CR_UNTRANSLATED);
			y += h;
		}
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

		DrawMessages();

		let mo = CPlayer == null ? null : CPlayer.mo;
		if (mo == null) return;

		if (state == HUD_StatusBar)
		{
			DrawImage("FZPANEL", (0, 152), DI_ITEM_LEFT_TOP);

			DrawString(mGreen, "反诈战士", (6, 155), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			DrawString(mRed, String.Format("警惕值 %d", CPlayer.health), (80, 155), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			DrawString(mBlue, String.Format("防骗盾 %d", GetArmorAmount()), (176, 155), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			int ev = mo.CountInv("FZEvidence");
			if (ev > 3) ev = 3;
			DrawString(mGold, String.Format("证据 %d/3", ev), (256, 155), DI_NOSHADOW, Font.CR_UNTRANSLATED);

			// 只有两道题，所以分母是 2。第三件事（打死主谋）由右边这句
			// 目标文字表达，不再冒充成"第三题"。
			DrawString(mWhite, String.Format("抉择 %d/2", ChoiceCount()), (6, 174), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			DrawString(mCyan, ObjectiveText(), (80, 174), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			// key indicator: the trial-door key is granted silently, so
			// players kept asking "where is the key?"
			if (mo.CountInv("RedCard") > 0)
				DrawString(mRed, "红卡", (206, 174), DI_NOSHADOW, Font.CR_UNTRANSLATED);
			DrawString(mYellow, "96110", (282, 174), DI_NOSHADOW, Font.CR_UNTRANSLATED);
		}
	}
}

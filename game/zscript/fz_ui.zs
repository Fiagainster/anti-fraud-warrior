// 反诈战士 · UI 侧杂项
// 1) “一键防晕眩 / 恢复默认手感”不在脚本里：菜单命令用分号串联一组 cvar，
//    见 menudef.txt 的 FZSettings
// 2) FZIntroMenu —— 开场说明（4 页插画 + 逐字字幕），新游戏进第一章时弹一次，
//                  之后可从“设置 → 行动档案”回看
// 3) FZGlobal   —— 静态事件处理器：主菜单阶段也要能打开档案菜单
//
// 作用域：菜单和画字都在 ui。

// ---------------------------------------------------------- 开场说明 ------

class FZIntroMenu : Menu
{
	// 设计高度 200：16:9 上居中，超宽屏被夹到 200。
	bool mArchive;   // true = 从设置菜单回看，关掉时不发事件
	int mChapter;    // 1..4：每章一套开场引导
	int mPage;
	int mShown;      // 已亮出的字节数（逐字）
	bool mFull;      // 本页是否已全部亮出
	Font mFont;
	TextureID mPic;
	Array<String> mLines;

	const kDesignH = 200;

	private int VH()
	{
		int sw = int(screen.GetWidth());
		int sh = int(screen.GetHeight());
		if (sw <= 0 || sh <= 0) return 225;
		int vh = int(400 * double(sh) / double(sw));
		if (vh < kDesignH) vh = kDesignH;
		if (vh > 330) vh = 330;
		return vh;
	}

	static void Open(int chapter, bool archive)
	{
		// 自动播放一打开就记“看过”，*不等关闭*。HUD 每帧都在查令牌，
		// 关闭菜单到 FZIntroDone 被处理之间只要隔一帧，CheckIntro 就会
		// 把第 1 页重新弹出来——截图验收时实打实撞到了这个竞态。
		// 回看（archive=true）不重复发。
		if (!archive) EventHandler.SendNetworkEvent('FZIntroDone', 0, 0);
		let m = new("FZIntroMenu");
		m.mArchive = archive;
		m.mChapter = chapter < 1 ? 1 : (chapter > 4 ? 4 : chapter);
		m.Init(Menu.GetCurrentMenu());
		m.Setup();
		m.ActivateMenu();
	}

	// Menu.Init 是 native 非虚函数，不能 override；Open() 里 Init 完再调这里。
	private void Setup()
	{
		mFont = "fzfont";
		LoadPage(0);
	}

	private void LoadPage(int p)
	{
		mPage = p;
		mShown = 0;
		mFull = false;
		mLines.Clear();
		String text = PageText(p);
		int start = 0;
		int len = text.Length();
		for (int i = 0; i < len; i++)
		{
			if (text.ByteAt(i) == 10) // '\n'
			{
				mLines.Push(text.Mid(start, i - start));
				start = i + 1;
			}
		}
		if (start < len) mLines.Push(text.Mid(start, len - start));
		mPic = TexMan.CheckForTexture(PageImage(p), TexMan.Type_Any);
	}

	// 下面三个要在 play 上下文（无线电/事件）和 ui 上下文（HUD 菜单）里都调用，
	// 所以必须 clearscope；否则引擎报 "Can't call ui function from play context"。
	static clearscope int ChapterFor(String map)
	{
		if (map == "FZ02") return 2;
		if (map == "FZ03") return 3;
		if (map == "FZ04") return 4;
		return 1;
	}

	// 本章的"已看过"令牌。第一章沿用历史的 FZIntroSeen，后面三章各一份。
	static clearscope name TokenFor(String map)
	{
		switch (ChapterFor(map))
		{
			case 2: return 'FZIntroSeen2';
			case 3: return 'FZIntroSeen3';
			case 4: return 'FZIntroSeen4';
		}
		return 'FZIntroSeen';
	}

	// 本章说明看过没有。HUD 与无线电都走这一处，别再各写一套。
	static clearscope bool SeenFor(Actor mo, String map)
	{
		if (mo == null) return false;
		return mo.CountInv(TokenFor(map)) > 0;
	}

	// 每章几页。第一章 4 页（背景 + 操作与规则），后三章只讲故事。
	private int Pages()
	{
		if (mChapter == 1) return 4;
		if (mChapter == 4) return 4;
		return 3;
	}

	private String PageTitle(int p)
	{
		if (mChapter == 1)
		{
			switch (p)
			{
				case 0: return "案发";
				case 1: return "你是谁";
				case 2: return "先记住三件事";
				case 3: return "这一章的走法";
			}
			return "";
		}
		if (mChapter == 2)
		{
			switch (p)
			{
				case 0: return "同一条线索";
				case 1: return "他们怎么骗";
				case 2: return "这一战";
			}
			return "";
		}
		if (mChapter == 3)
		{
			switch (p)
			{
				case 0: return "电话打到了谁家";
				case 1: return "他们怎么骗";
				case 2: return "这一战";
			}
			return "";
		}
		switch (p)
		{
			case 0: return "三案同一个金主";
			case 1: return "织网人";
			case 2: return "怎么打";
			case 3: return "为什么打这一仗";
		}
		return "";
	}

	// 每页最多 4 行，每行 ≤ 24 个全角字（画布 400 宽，字宽 12）。
	private String PageText(int p)
	{
		if (mChapter == 1)
		{
			switch (p)
			{
				case 0:
					return "最近，市里接连有人被骗。\n学生小陈垫付刷单，钱有去无回；\n室友买低价皮肤，账号被盗；\n连父母都接到了“假警察”的恐吓电话。";
				case 1:
					return "你是净网特勤队的新兵，代号“反诈战士”。\n今晚，你将潜入骗子的网络巢穴，\n收集证据，拆穿每一种骗局，\n把躲在幕后的主谋揪出来。";
				case 2:
					return "WASD 移动，鼠标转向，左键开火。\n看到发光终端，走近做三选一；\n答错会掉警惕值并招来伏击，但不会锁关；\n退开再来，选对为止。";
				case 3:
					return "答对三处终端：得蓝卡 → 黄卡 → 红卡。\n顺路收齐 3 件证据，红卡 + 3 证据开审判门。\n门后是群主“闪电哥”，打倒他，\n从出口离开；H 键可随时看操作。";
			}
			return "";
		}
		if (mChapter == 2)
		{
			switch (p)
			{
				case 0:
					return "黑市的流水指向一批被封的账号。\n顺着账号，你摸到了城郊的夜市——\n小陈室友那笔 3 折皮肤的订单，\n就是从这里发出去的。";
				case 1:
					return "摊主只肯加微信：平台抽成 15%，\n私下转账再便宜 50，钱一出平台就拉黑。\n还有 3 折皮肤链接，要你的账号密码\n“验证资格”——那就是钓鱼。";
				case 2:
					return "三道必经抉择，各给一张卡；\n收 3 件证据，击倒主谋“暗影”。\n他会瞬移换位、双管连射，\n别站定对枪，记得先清小怪。";
			}
			return "";
		}
		if (mChapter == 3)
		{
			switch (p)
			{
				case 0:
					return "暗影的账本上有一串名字，\n第一个是小陈——他父母接到的那通\n“涉嫌洗钱”的电话，\n是从三楼的假警局打出去的。";
				case 1:
					return "安全账户、协查 APP、通缉令，\n三件事凑齐就是一场假办案。\n他们最怕你挂电话，\n更怕你把这事告诉家人。";
				case 2:
					return "假警局里有三道抉择、三件证据。\n击倒影子会长，拿走他的印章账本。\n记住：真警察不会电话办案，\n也不会让你把钱转到任何账户。";
			}
			return "";
		}
		switch (p)
		{
			case 0:
				return "刷单、黑市、假警局，\n三笔钱最后都流进同一个账户。\n它不是一个人，\n是一张会自己生长的网。";
			case 1:
				return "盘总不打电话、不见面、不留名。\n他只管分钱——\n所以这一路你抓到的人，\n都只是这张网伸出来的线头。";
			case 2:
				return "织网人有三道护盾，对应三座塔。\n打到七成、三成五血，他会停火缩盾。\n随从不会消失；去亮塔，答对才破盾；\n答错会掉警惕、召伏兵，但他不回血。";
			case 3:
				return "打赢他不能把钱要回来，\n但能让这条链路断在这里。\n案子会结，卷宗会留下——\n下一个人就不会再接到那通电话。";
		}
		return "";
	}

	private String PageImage(int p)
	{
		if (mChapter == 1)
		{
			switch (p)
			{
				case 0: return "FZINTRO1";
				case 1: return "FZINTRO2";
				case 2: return "FZINTRO3";
				case 3: return "FZINTRO4";
			}
			return "";
		}
		// 后三章一章一张插画，四页共用（文字才是重点）。
		if (mChapter == 2)
		{
			switch (p)
			{
				case 0: return "FZIN21";
				case 1: return "FZIN22";
				case 2: return "FZIN23";
			}
			return "FZIN21";
		}
		if (mChapter == 3)
		{
			switch (p)
			{
				case 0: return "FZIN31";
				case 1: return "FZIN32";
				case 2: return "FZIN33";
			}
			return "FZIN31";
		}
		return "FZIN41";
	}

	// 截到某个字的开头：UTF-8 续字节（10xxxxxx）不是字头，多带一拍免得亮出半个字。
	private static int CutAt(String s, int budget)
	{
		int len = s.Length();
		int used = 0;
		for (int i = 0; i < len; i++)
		{
			int b = s.ByteAt(i);
			if ((b & 0xC0) != 0x80)
			{
				if (used >= budget) return i;
				used++;
			}
		}
		return len;
	}

	private void VT(Font f, double x, double y, String s, double scale = 1.0)
	{
		int vh = VH();
		screen.DrawText(f, Font.CR_UNTRANSLATED, x, y, s,
			DTA_VirtualWidth, 400, DTA_VirtualHeight, vh,
			DTA_ScaleX, scale, DTA_ScaleY, scale);
	}

	override void Drawer()
	{
		int vh = VH();
		double oy = (vh - kDesignH) / 2.0;

		// 插画铺满后压暗，文字才看得清；没有图就是纯暗底
		screen.Dim(0, 0.93, 0, 0, screen.GetWidth(), screen.GetHeight());
		if (mPic.IsValid())
		{
			// 满屏铺图。用 VirtualWidth/DestWidth 那套会按纹理原尺寸
			// 留黑边；FullscreenEx + ScaleToFill 才是真正的全屏。
			screen.DrawTexture(mPic, false, 0, 0,
				DTA_FullscreenEx, FSMode_ScaleToFill);
			screen.Dim(0, 0.62, 0, 0, screen.GetWidth(), screen.GetHeight());
		}

		int fh = mFont.GetHeight();
		Font title = "fzfont_gold";
		String tt = PageTitle(mPage);
		VT(title, 24, oy + 8, tt, 2.0);

		String pg = String.Format("第%d章  %d / %d", mChapter, mPage + 1, Pages());
		int pw = mFont.StringWidth(pg);
		VT(mFont, 376 - pw, oy + 14, pg);

		// 字幕条：从底往上 4 行 + 提示
		double sx = double(screen.GetWidth()) / 400.0;
		double sy = double(screen.GetHeight()) / double(vh);
		double panelTop = oy + kDesignH - 104;
		double panelH = 104 + (vh - kDesignH) / 2.0;
		screen.Dim(0xff050a0f, 0.78, 0, panelTop * sy, 400 * sx, panelH * sy);
		double y = panelTop + 4;
		int budget = mShown;
		int n = mLines.Size();
		for (int i = 0; i < n; i++)
		{
			String line = mLines[i];
			int cut = CutAt(line, budget);
			if (cut > 0) VT(mFont, 24, y, line.Left(cut));
			budget -= CutCount(line);
			y += fh + 2;
		}

		String hint = mArchive
			? "[←/→] 切换章节   [回车 / 鼠标左键] 继续   [ESC] 关闭"
			: "[回车 / 鼠标左键] 继续    [ESC] 跳过";
		int hw = mFont.StringWidth(hint);
		VT(mFont, 200 - hw / 2.0, oy + kDesignH - fh - 2, hint);
	}

	private static int CutCount(String s)
	{
		int n = 0;
		int len = s.Length();
		for (int i = 0; i < len; i++)
		{
			if ((s.ByteAt(i) & 0xC0) != 0x80) n++;
		}
		return n;
	}

	override void Ticker()
	{
		Super.Ticker();
		if (mFull) return;
		mShown += 3;
		if (mShown >= CutCount(PageText(mPage))) mFull = true;
	}

	private void Advance()
	{
		if (!mFull)
		{
			mFull = true;
			mShown = 999;
			MenuSound("menu/cursor");
			return;
		}
		if (mPage + 1 < Pages())
		{
			LoadPage(mPage + 1);
			MenuSound("menu/cursor");
			return;
		}
		Commit();
	}

	// 只在回看模式生效：四章开场说明轮着看，默认从第一章（操作指引）开始。
	private void SwitchChapter(int delta)
	{
		mChapter = ((mChapter - 1 + delta + 4) % 4) + 1;
		LoadPage(0);
		MenuSound("menu/cursor");
	}

	private void Commit()
	{
		// FZIntroDone 在 Open() 里就已经发过（防止 CheckIntro 反复弹），
		// 这里发的是"说明真的关掉了"——周队的开场两句由它来触发，
		// 否则配音会和说明抢屏（见 fz_radio.zs PlayChapterIntro 的注释）。
		if (!mArchive)
		{
			EventHandler.SendNetworkEvent('FZIntroDone', 0, 0);
			EventHandler.SendNetworkEvent('FZIntroClosed', 0, 0);
		}
		MenuSound("menu/choose");
		Close();
	}

	override bool MenuEvent(int mkey, bool fromcontroller)
	{
		switch (mkey)
		{
			case MKEY_Enter:
				Advance();
				return true;
			case MKEY_Back:
				Commit();
				return true;
			case MKEY_Left:
				if (mArchive)
				{
					SwitchChapter(-1);
					return true;
				}
				break;
			case MKEY_Right:
				if (mArchive)
				{
					SwitchChapter(1);
					return true;
				}
				break;
		}
		return Super.MenuEvent(mkey, fromcontroller);
	}

	// 鼠标左键 = 回车
	override bool MouseEvent(int type, int x, int y)
	{
		if (type == MOUSE_Click)
		{
			Advance();
			return true;
		}
		return true;
	}
}


// ------------------------------------------------------------ 选关 ------
// 通关第 N 章就解锁第 N+1 章；标题页即可进入已解锁章节，不必每次从第一章重打。
class FZChapterMenu : Menu
{
	int mSel;

	static void Open()
	{
		let m = new("FZChapterMenu");
		m.Init(Menu.GetCurrentMenu());
		m.mSel = 0;
		m.ActivateMenu();
	}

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
		screen.DrawText(f, Font.CR_UNTRANSLATED, x, y, s,
			DTA_VirtualWidth, 400, DTA_VirtualHeight, VH(),
			DTA_ScaleX, scale, DTA_ScaleY, scale);
	}

	private static String ChapterName(int i)
	{
		switch (i)
		{
			case 0: return "第一章  刷单深渊";
			case 1: return "第二章  装备黑市";
			case 2: return "第三章  警服幻影";
			case 3: return "第四章  终局：织网人";
		}
		return "";
	}

	private static int Progress()
	{
		CVar c = CVar.FindCVar("fz_progress");
		return c == null ? 0 : c.GetInt();
	}

	private static bool Unlocked(int i)
	{
		if (i <= 0) return true;
		return (Progress() & (1 << (i - 1))) != 0;
	}

	override void Drawer()
	{
		screen.Dim(0, 0.88, 0, 0, screen.GetWidth(), screen.GetHeight());
		int vh = VH();
		double y = (vh - 200) / 2.0;
		VT("fzfont_gold", 24, y + 8, "选关", 2.0);
		VT("fzfont_gray", 24, y + 34, "通关上一章解锁下一章；基础装备进入。");
		for (int i = 0; i < 4; i++)
		{
			bool open = Unlocked(i);
			Font f = "fzfont";
			if (!open) f = "fzfont_gray";
			if (i == mSel)
			{
				if (open) f = "fzfont_gold";
				else f = "fzfont_red";
			}
			String p = (i == mSel) ? "> " : "  ";
			String row = String.Format("%s%s", p, ChapterName(i));
			if (!open) row = String.Format("%s  [未解锁]", row);
			VT(f, 24, y + 62 + i * 24, row);
		}
		VT("fzfont_gray", 24, y + 176, "[↑↓] 选择    [回车] 进入    [ESC] 返回");
	}

	override bool MenuEvent(int mkey, bool fromcontroller)
	{
		switch (mkey)
		{
			case MKEY_Up:
				mSel = (mSel + 3) % 4;
				MenuSound("menu/cursor");
				return true;
			case MKEY_Down:
				mSel = (mSel + 1) % 4;
				MenuSound("menu/cursor");
				return true;
			case MKEY_Enter:
				if (Unlocked(mSel))
				{
					// 标题页没有 Level，SendNetworkEvent 到 play 事件处理器
					// 不会生效。StartGameDirect 会按 episode 直接开新局，
					// 第一章标题页、游戏内选关都能用。
					CVar sk = CVar.FindCVar("skill");
					int skill = sk == null ? 2 : sk.GetInt();
					CVar pend = CVar.FindCVar("fz_pending_chapter");
					if (pend != null) pend.SetInt(mSel + 1);
					Menu.StartGameDirect(false, false, null, mSel, skill);
					MenuSound("menu/choose");
					Close();
				}
				else MenuSound("menu/backup");
				return true;
			case MKEY_Back:
				Close();
				return true;
		}
		return Super.MenuEvent(mkey, fromcontroller);
	}
}

// ------------------------------------------------------ 静态事件处理器 ----
//
// 主菜单守卫：ESC 的绑定会先执行 menu_main，随后同一次按键可能又被
// M_Responder 当成 MKEY_Back 送到刚打开的主菜单，表现为“闪一下即关”。
// FZMainMenu 在打开后的前 20 tic 吃掉 Back，只吃掉“开门那一下”，
// 之后 ESC 仍能正常关闭菜单。
class FZMainMenu : ListMenu
{
	int mBackGuard;

	override void Init(Menu parent, ListMenuDescriptor desc)
	{
		Super.Init(parent, desc);
		mBackGuard = 20;
	}

	override void Ticker()
	{
		Super.Ticker();
		if (mBackGuard > 0) mBackGuard--;
	}

	override bool MenuEvent(int mkey, bool fromcontroller)
	{
		if (mkey == MKEY_Back && mBackGuard > 0)
		{
			mBackGuard = 0;
			return true;
		}
		return Super.MenuEvent(mkey, fromcontroller);
	}
}

class FZGlobal : StaticEventHandler
{
	// 菜单里的 Command 项不会派给脚本（引擎只认 netevent/interfaceevent），
	// 所以“行动档案”那条写的是 interfaceevent fz_intro，在这里接住。
	// 回看入口在设置菜单里，不向玩家发“看过”令牌（开场那次由 HUD 检测令牌）。
	override void InterfaceProcess(ConsoleEvent e)
	{
		if (e.Name == 'fz_intro')
		{
			let cur = FZIntroMenu(Menu.GetCurrentMenu());
			// 回看固定从第一章开始：打完终章回标题后 level.mapname 还停在 FZ04，
			// 之前照着它开就成了“终章前引导”，没有操作指引。四章可在里面用 ←/→ 切换。
			if (cur == null) FZIntroMenu.Open(1, true);
		}
		else if (e.Name == 'fz_gallery')
		{
			FZGalleryMenu.Open();
		}
		else if (e.Name == 'fz_chapters')
		{
			FZChapterMenu.Open();
		}
		else if (e.Name == 'fz_achievements')
		{
			FZAchMenu.Open();
		}
		else if (e.Name == 'fz_cases')
		{
			FZCaseMenu.Open();
		}
	}

	// W/S 在抉择菜单里等价于 ↑/↓：左手不用离开 WASD。
	// 返回 true 表示吃掉这次按键，避免同时触发前进/后退。
	override bool InputProcess(InputEvent e)
	{
		if (e.type == InputEvent.Type_KeyDown && e.KeyScan == 0x13)
		{
			if (Menu.GetCurrentMenu() == null)
			{
				EventHandler.SendNetworkEvent('FZRadioReplay', 0, 0);
				return true;
			}
		}
		return false;
	}
}

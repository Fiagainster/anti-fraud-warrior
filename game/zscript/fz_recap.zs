// 反诈战士 · 章末卷宗结算
//
// 替换引擎自带的 DOOM 评分页（击杀/物品/秘密三行百分比）：结案时按本章表现
// 出一份“卷宗”——反诈知识分 + 评级 + 战斗/取证明细 + 答错题目的复盘。
//
// 作用域：StatusScreen 跑在 play（引擎要求），所以这里全是 play 作用域。
// 画字不走引擎的 BigFont（英文），而是和菜单一样用 fzfont 叠字，400×vh 画布。
//
// 计数由 FZPlayEvents 负责（实例字段，按抉择编号索引），它在答题、阵亡、
// 换图、按出口四处更新；FZRecapScreen 只在出图那一刻通过
// EventHandler.Find 读一次同一个处理器。

// ------------------------------------------------------------ 计分数据 --
//
// 计数的存储不在本文件：UZDoom 5.0.3 不允许 class 静态变量，所以数据放在
// FZPlayEvents 的实例字段里（fz_gates.zs）。它注册在 gameinfo 的
// eventhandlers 中，整局持久、跨图不重建，卷宗页通过 EventHandler.Find
// 取到同一个实例来读。这里只保留“把 FZ02 认成第 2 章”这种纯函数。

// ---------------------------------------------------------- 结算页面 ----

class FZRecapScreen : StatusScreen
{
	// 逐行揭示的条目：位置、字体、文字都先算好，画的时候只看 mReveal
	Array<int> mItemX;
	Array<int> mItemY;
	Array<double> mItemS;
	Array<Font> mItemF;
	Array<String> mItemT;

	Font mWhite;
	Font mGray;
	Font mGold;
	Font mGreen;
	Font mRed;
	Font mAccent;
	TextureID mBG;
	const kHintContinue = "[回车] 继续";

	// 同一个整局事件处理器：答题记录、阵亡数、出口快照都在上面
	FZPlayEvents mEv;
	int mCh;
	int mReveal;
	int mScore;
	String mRating;
	String mTime;

	override void initStats()
	{
		CurState = StatCount;
		acceleratestage = 0;
		cnt = 0;
		mReveal = 0;

		mEv = FZPlayEvents(EventHandler.Find('FZPlayEvents'));
		// During the statscreen wbs.current can already point at the NEXT map
		// (FZ03 exit -> FZ04), which made the FZ03 recap look up 41/42/43 and
		// report all three choices as “未完成”. Prefer the chapter just played.
		mCh = 0;
		if (mEv != null) mCh = ChapterOf(mEv.LastMap());
		if (mCh == 0) mCh = ChapterOf(wbs.current);
		mWhite = "fzfont";
		mGray = "fzfont_gray";
		mGold = "fzfont_gold";
		mGreen = "fzfont_green";
		mRed = "fzfont_red";
		switch (mCh)
		{
			case 2:  mAccent = "fzfont_yellow"; break;
			case 3:  mAccent = "fzfont_red"; break;
			default: mAccent = "fzfont_cyan"; break;
		}
		mBG = TexMan.CheckForTexture(String.Format("FZBKGRD%d", mCh), TexMan.Type_Any);

		mItemX.Clear();
		mItemY.Clear();
		mItemS.Clear();
		mItemF.Clear();
		mItemT.Clear();
		Build();
	}

	// "FZ02" -> 2；认不出来返回 0
	private static int ChapterOf(String mapname)
	{
		if (mapname.Length() < 4) return 0;
		if (mapname.ByteAt(0) != 70 || mapname.ByteAt(1) != 90) return 0; // 'F','Z'
		int ch = mapname.ByteAt(3) - 48;
		if (ch < 1 || ch > 9) return 0;
		return ch;
	}

	private int FirstTryOf(int gid)
	{
		return mEv == null ? 0 : mEv.FirstOf(gid);
	}

	private int WrongOf(int gid)
	{
		return mEv == null ? 0 : mEv.WrongOf(gid);
	}

	private int WrongChoiceOf(int gid)
	{
		return mEv == null ? 0 : mEv.WrongChoiceOf(gid);
	}

	private bool SolvedOf(int gid)
	{
		return mEv != null && mEv.SolvedOf(gid);
	}

	private static String GateName(int gid)
	{
		if (gid >= 45) return "护盾题";
		String base;
		if (gid % 10 == 2) base = "抉择二";
		else if (gid % 10 == 3) base = "抉择三";
		else if (gid % 10 == 4) base = "隐藏题";
		else base = "抉择一";
		return String.Format("%s·%s", FZGateData.Kind(gid), base);
	}

	private void Build()
	{
		int g1 = mCh * 10 + 1;
		int g2 = mCh * 10 + 2;
		int g3 = mCh * 10 + 3;
		int g4 = mCh * 10 + 4;
		int first = (FirstTryOf(g1) == 1 ? 1 : 0)
			+ (FirstTryOf(g2) == 1 ? 1 : 0)
			+ (FirstTryOf(g3) == 1 ? 1 : 0);
		int hidden = FirstTryOf(g4) == 1 ? 1 : 0;
		int retried = (SolvedOf(g1) && FirstTryOf(g1) != 1 ? 1 : 0)
			+ (SolvedOf(g2) && FirstTryOf(g2) != 1 ? 1 : 0)
			+ (SolvedOf(g3) && FirstTryOf(g3) != 1 ? 1 : 0);
		int wrong = WrongOf(g1) + WrongOf(g2) + WrongOf(g3) + WrongOf(g4);
		int shieldFirst = 0;
		int shieldWrong = 0;
		if (mCh == 4)
		{
			shieldFirst = (FirstTryOf(45) == 1 ? 1 : 0)
				+ (FirstTryOf(46) == 1 ? 1 : 0)
				+ (FirstTryOf(47) == 1 ? 1 : 0);
			shieldWrong = WrongOf(45) + WrongOf(46) + WrongOf(47);
		}
		int ev = min(mEv == null ? 0 : mEv.EvAtExit(), 3);
		bool boss = mEv != null && mEv.BossDown();
		int deaths = mEv == null ? 0 : mEv.Deaths();
		int kills = Plrs[me].skills;
		int killTotal = wbs.totalkills;
		int secs = Plrs[me].stime / GameTicRate;

		// 知识分（0..100），口径见 docs/改造计划-v1.0.md §3.5：
		//   抉择首答正确 每题 20（三题共 60）
		//   错过后答对   每题 10（三题共 30）
		//   证据回收     每件 5，最多 3 件（全收 15）
		//   净化率       击杀 / 本章总数 × 15
		//   隐藏题       答对 +10，总分封顶 100
		//   每答错一次 -3，每阵亡一次 -5
		int killScore = 0;
		if (killTotal > 0)
			killScore = clamp((15 * kills) / killTotal, 0, 15);
		// “错过后答对”给一半分：学习路径（错了—看解释—再答对）也要被奖励，
		// 否则只有“事先就会”的人能拿分。
		int score = 20 * first + 10 * retried + 5 * ev + killScore
			+ (hidden ? 10 : 0) - 3 * wrong - 5 * deaths;
		mScore = clamp(score, 0, 100);
		if (mScore >= 90) mRating = "反诈大师";
		else if (mScore >= 75) mRating = "反诈精英";
		else if (mScore >= 55) mRating = "反诈中坚";
		else if (mScore >= 35) mRating = "反诈学员";
		else mRating = "反诈小白";

		mTime = String.Format("%02d:%02d", secs / 60, secs % 60);

		// ---- 逐行揭示的条目（自上而下） ----
		// 分数
		Push(mGold, 24, 52, 2, String.Format("%d", mScore));
		Push(mGray, 24 + mGold.StringWidth(String.Format("%d", mScore)) * 2 + 8, 60, 1, "/ 100 反诈知识分");
		// 评级
		Push(mGray, 212, 46, 1, "评级");
		Push(mAccent, 212, 58, 2, mRating);
		// 左列
		Push(mGray, 24, 92, 1, "抉择首答");
		Push(mWhite, 124, 92, 1, String.Format("%d/3", first));
		Push(mGray, 24, 108, 1, "证据回收");
		Push(mWhite, 124, 108, 1, String.Format("%d/3", ev));
		Push(mGray, 24, 124, 1, "幕后主谋");
		if (boss) Push(mGreen, 124, 124, 1, "已伏法");
		else Push(mRed, 124, 124, 1, "在逃");
		// 右列
		String killText = "—";
		if (killTotal > 0) killText = String.Format("%d/%d", kills, killTotal);
		Push(mGray, 212, 92, 1, "清剿骗徒");
		Push(mWhite, 312, 92, 1, killText);
		Push(mGray, 212, 108, 1, "答错次数");
		if (wrong > 0) Push(mRed, 312, 108, 1, String.Format("%d 次", wrong));
		else Push(mWhite, 312, 108, 1, String.Format("%d 次", wrong));
		Push(mGray, 212, 124, 1, "阵亡次数");
		if (deaths > 0) Push(mRed, 312, 124, 1, String.Format("%d 次", deaths));
		else Push(mWhite, 312, 124, 1, String.Format("%d 次", deaths));
		// 终章护盾题单独一行：先只展示，不改 100 分公式（避免分数膨胀）。
		if (mCh == 4)
		{
			Push(mGray, 24, 140, 1, "护盾首答");
			Push(mWhite, 124, 140, 1, String.Format("%d/3", shieldFirst));
			Push(mGray, 212, 140, 1, "护盾答错");
			if (shieldWrong > 0) Push(mRed, 312, 140, 1, String.Format("%d 次", shieldWrong));
			else Push(mWhite, 312, 140, 1, "0 次");
		}
		// 复盘：第一次没答对的题，写出“你选了什么 → 应选什么”。
		// 终章要留出护盾题统计行，复盘从 156 开始（最多放两条）。
		int ry = (mCh == 4 ? 156 : 138);
		bool firstReview = true;
		if (FirstTryOf(g1) != 1)
		{
			ry = PushReview(g1, ry);
			if (firstReview && ry + 9 < 200)
			{
				Push(mGray, 24, ry, 0.56, String.Format("原理：%s", FZGateData.Principle(g1)));
				ry += 9;
				Push(mGray, 24, ry, 0.54, String.Format("你错在：%s", FZGateData.Why(g1, WrongChoiceOf(g1))));
				ry += 9;
			}
			firstReview = false;
		}
		if (FirstTryOf(g2) != 1 && ry + 18 < 200)
		{
			ry = PushReview(g2, ry);
			if (firstReview && ry + 9 < 200) { Push(mGray, 24, ry, 0.56, String.Format("原理：%s", FZGateData.Principle(g2))); ry += 9; }
			firstReview = false;
		}
		if (FirstTryOf(g3) != 1 && ry + 18 < 200)
		{
			ry = PushReview(g3, ry);
			if (firstReview && ry + 9 < 200) { Push(mGray, 24, ry, 0.56, String.Format("原理：%s", FZGateData.Principle(g3))); ry += 9; }
			firstReview = false;
		}
		if (FirstTryOf(g4) == 2 && ry + 18 < 200) ry = PushReview(g4, ry);
		if (mCh == 4)
		{
			if (FirstTryOf(45) != 1 && ry + 18 < 200) ry = PushReview(45, ry);
			if (FirstTryOf(46) != 1 && ry + 18 < 200) ry = PushReview(46, ry);
			if (FirstTryOf(47) != 1 && ry + 18 < 200) ry = PushReview(47, ry);
		}
	}

	private void Push(Font f, int x, int y, double s, String t)
	{
		mItemF.Push(f);
		mItemX.Push(x);
		mItemY.Push(y);
		mItemS.Push(s);
		mItemT.Push(t);
	}

	private int PushReview(int gid, int y)
	{
		let d = FZGateData.Get(gid);
		int chosen = mEv == null ? 0 : mEv.WrongChoiceOf(gid);
		String yours = (chosen == 1 || chosen == 2) ? d.OptText(chosen) : "—";
		String state = SolvedOf(gid) ? "错过后答对" : "未完成";
		Push(mGray, 24, y, 0.6,
			String.Format("复盘「%s」(%s) 你选：%s", GateName(gid), state, yours));
		Push(mGreen, 24, y + 9, 0.6, String.Format("应选：%s", d.optA));
		return y + 18;
	}

	override void updateStats()
	{
		// 任意键：先把剩下的行全部亮出；再按一次才进下一章
		if (acceleratestage)
		{
			acceleratestage = 0;
			if (mReveal < mItemT.Size())
			{
				mReveal = mItemT.Size();
				return;
			}
			initShowNextLoc();
			return;
		}
		cnt++;
		if (cnt % 5 == 0 && mReveal < mItemT.Size()) mReveal++;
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
		int vh = VH();
		screen.DrawText(f, Font.CR_UNTRANSLATED, x, y, s,
			DTA_VirtualWidth, 400, DTA_VirtualHeight, vh,
			DTA_ScaleX, scale, DTA_ScaleY, scale);
	}

	private void Rule(int x, int y, int w, int accent)
	{
		int vh = VH();
		double sx = double(screen.GetWidth()) / 400.0;
		double sy = double(screen.GetHeight()) / double(vh);
		screen.Dim(0xff000000 | accent, 0.75, x * sx, y * sy, w * sx, max(1, int(sy)));
	}

	private void DrawBG()
	{
		int sw = int(screen.GetWidth());
		int sh = int(screen.GetHeight());
		screen.Dim(0, 1.0, 0, 0, sw, sh);
		if (mBG.IsValid())
			screen.DrawTexture(mBG, false, 0, 0, DTA_FullscreenEx, FSMode_ScaleToFill);
		screen.Dim(0, 0.45, 0, 0, sw, sh);
	}

	private int AccentRGB()
	{
		// RRGGBB，与 tools/gen_intermission.py 的各章强调色一致
		switch (mCh)
		{
			case 2: return 0xE0A850;   // 琥珀
			case 3: return 0xC478D0;   // 品红
			case 4: return 0xE04848;   // 终章红
		}
		return 0x50A8E0;             // 青蓝
	}

	private void DrawHeader()
	{
		VT(mGold, 24, 6, "卷宗结算", 2.0);
		String ch = lnametexts[0];
		int cw = mWhite.StringWidth(ch);
		VT(mWhite, 376 - cw, 10, ch);
		String t = "本章用时 " .. mTime;
		int tw = mGray.StringWidth(t);
		VT(mGray, 376 - tw, 26, t);
		Rule(24, 40, 352, AccentRGB());
	}

	override void drawStats()
	{
		DrawBG();
		DrawHeader();

		int n = mItemT.Size();
		for (int i = 0; i < n; i++)
		{
			if (i >= mReveal) break;
			VT(mItemF[i], mItemX[i], mItemY[i], mItemT[i], mItemS[i]);
		}

		int fh = mWhite.GetHeight();
		int hintW = mGray.StringWidth(kHintContinue);
		VT(mGray, 200 - hintW / 2.0, VH() - fh - 6, kHintContinue);
	}

	// “进入下一关”那一屏也换成中文：底图照旧，中间写下一章的名字。
	override void drawShowNextLoc()
	{
		DrawBG();
		int vh = VH();
		double oy = (vh - 200) / 2.0;

		String go = "结案，下一章";
		int gw = mGray.StringWidth(go);
		VT(mGray, 200 - gw / 2.0, oy + 62, go);
		String nx = lnametexts[1];
		int nw = mGold.StringWidth(nx) * 2;
		VT(mGold, 200 - nw / 2.0, oy + 84, nx, 2.0);
		Rule(120, oy + 116, 160, AccentRGB());
		String hint = "[回车] 立即出发";
		int hw = mGray.StringWidth(hint);
		VT(mGray, 200 - hw / 2.0, vh - mWhite.GetHeight() - 6, hint);
	}
}

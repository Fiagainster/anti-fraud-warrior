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
	int mExtraPage;   // 第一/二章：0=总览，1=行动谱，2/3=钩子卡上下页
	int mScore;
	String mRating;
	String mTime;

	override void initStats()
	{
		CurState = StatCount;
		acceleratestage = 0;
		cnt = 0;
		mReveal = 0;
		mExtraPage = 0;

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

		// 知识分（0..100）口径：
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
		// 前三章钩子卡：只加一句可带走的行动口诀，不改任何计分字段。
		if (mCh == 1 && ry + 13 < 200)
			Push(mAccent, 24, ry + 2, 0.65, "钩子卡：先停手 · 先核实 · 先留证");
		if (mCh == 2 && ry + 13 < 200)
			Push(mAccent, 24, ry + 2, 0.65, "钩子卡：走担保 · 不点陌生链接 · 先告诉家长");
		if (mCh == 3 && ry + 13 < 200)
			Push(mAccent, 24, ry + 2, 0.65, "钩子卡：挂断 · 告诉家人 · 拨 96110 核实");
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
			if (mCh == 1 || mCh == 2 || mCh == 3)
			{
				if (mExtraPage > 0)
				{
					if (mExtraPage < 3)
					{
						mExtraPage++;
						return;
					}
					mExtraPage = 0;
					initShowNextLoc();
					return;
				}
				if (mReveal < mItemT.Size())
				{
					mReveal = mItemT.Size();
					return;
				}
				mExtraPage = 1;
				return;
			}
			if (mReveal < mItemT.Size())
			{
				mReveal = mItemT.Size();
				return;
			}
			initShowNextLoc();
			return;
		}
		if ((mCh == 1 || mCh == 2 || mCh == 3) && mExtraPage > 0) return;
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

	// ---- 前三章 P1：行动谱与钩子卡（不改分，只陈述首答记录） --------
	private int CatIndex(int gid)
	{
		// Chapter 3 follows the existing FZGateData.Category mapping:
		// 31/32 = 行动, 33 = 识别, 34 = 处置.
		if (mCh == 3)
		{
			if (gid % 10 == 1 || gid % 10 == 2) return 0;
			if (gid % 10 == 3) return 1;
			return 2;
		}
		if (gid % 10 == 1) return 0; // 行动：11/21
		if (gid % 10 == 3) return 2; // 处置：13/23
		return 1;                    // 识别：12、14、22、24
	}

	private String CatName(int gid)
	{
		switch (CatIndex(gid))
		{
			case 0: return "行动";
			case 2: return "处置";
		}
		return "识别";
	}

	private String HookTitle(int gid)
	{
		switch (gid)
		{
			case 11: return "先返小利，是为了让你相信下一笔大的。";
			case 12: return "共享屏幕时，短信验证码会直接跳到他眼前。";
			case 13: return "提现失败还要再交钱，是第二次收割。";
			case 14: return "群里晒收益的，多半是写好的剧本。";
			case 21: return "加微信更便宜，是把你从平台担保里骗出去。";
			case 22: return "短链接 + 要账号密码，两个凑在一起就是钓鱼。";
			case 23: return "“起诉你父母”是吓唬未成年人的话术。";
			case 24: return "出借收款码/银行卡走流水，可能涉嫌帮信罪。";
			case 31: return "公检法没有安全账户，也不会电话办案。";
			case 32: return "“不许告诉家人”是怕你被劝醒。";
			case 33: return "能报出身份证号，不等于他是警察。";
			case 34: return "现金一旦寄出，就很难再追回。";
		}
		return "先停一下，再核实。";
	}

	private String DoText(int gid)
	{
		switch (gid)
		{
			case 11: return "所有要求先垫付的刷单，都是诈骗。";
			case 12: return "让你开共享屏幕“核验”的，先挂断。";
			case 13: return "已转账就立刻停手、留证、拨 96110。";
			case 14: return "别信群里截图，先看小陈手机的原始记录。";
			case 21: return "只走官方担保交易，脱离平台不转账。";
			case 22: return "不点陌生短链，不在站外输入账号密码。";
			case 23: return "退出，先告诉家长，再举报。";
			case 24: return "不出租、不出借、不出售自己的卡和收款码。";
			case 31: return "挂断，拨 96110 核实；不向任何安全账户转账。";
			case 32: return "不下载、不共享屏幕，先把这事告诉家人。";
			case 33: return "别信视频里的警服和通缉令，挂断后独立核实。";
			case 34: return "取消快递订单，拨 110 报案，别让司机先送走。";
		}
		return "先挂断，再通过官方渠道核实。";
	}

	private String DecisionLine(int gid)
	{
		String head = String.Format("%d %s｜", gid, CatName(gid));
		let d = FZGateData.Get(gid);
		if (FirstTryOf(gid) == 1) return head .. "首答正确｜一次通过";
		if (WrongOf(gid) > 0)
		{
			String msg = "首答错选“" .. d.OptText(WrongChoiceOf(gid)) .. "”";
			if (SolvedOf(gid)) msg = msg .. "｜重答成功";
			else msg = msg .. "｜未解决";
			return head .. msg;
		}
		if (SolvedOf(gid)) return head .. "首答记录缺失｜已解决";
		return head .. "未作答";
	}

	private void DrawExtraFrame(String title, String sub, String hint)
	{
		DrawBG();
		// Appendix pages carry more text than the summary: knock the busy
		// desk photo back one more step so small type stays readable.
		screen.Dim(0, 0.22, 0, 0, int(screen.GetWidth()), int(screen.GetHeight()));
		VT(mAccent, 24, 4, title, 1.7);
		Rule(24, 32, 352, AccentRGB());
		if (sub != "") VT(mGray, 24, 38, sub, 0.68);
		int fh = mWhite.GetHeight();
		int w = mGray.StringWidth(hint);
		VT(mGray, 200 - w / 2.0, VH() - fh - 6, hint);
	}

	private void DrawActionPage()
	{
		String cn = mCh == 1 ? "第一章" : (mCh == 2 ? "第二章" : "第三章");
		int g1 = mCh * 10 + 1;
		DrawExtraFrame(cn .. " · 行动谱",
			String.Format("我的决定：按题 %d → %d → %d → %d（首答不回改 · 不计分）",
				g1, g1 + 1, g1 + 2, g1 + 3),
			"[回车] 翻到钩子卡");
		for (int i = 0; i < 4; i++)
			VT(mWhite, 24, 55 + i * 15, DecisionLine(g1 + i), 0.64);

		int nA = 0;
		int nR = 0;
		int nH = 0;
		int a = 0;
		int rec = 0;
		int res = 0;
		for (int i = 0; i < 4; i++)
		{
			int cat = CatIndex(g1 + i);
			int ok = FirstTryOf(g1 + i) == 1 ? 1 : 0;
			if (cat == 0) { nA++; a += ok; }
			else if (cat == 1) { nR++; rec += ok; }
			else { nH++; res += ok; }
		}

		VT(mAccent, 24, 117, "行动谱 · 首答正确率（不是分数）", 0.76);
		VT(mWhite, 24, 131, String.Format("行动  %d 题：首答 %d/%d 对", nA, a, nA), 0.72);
		VT(mWhite, 24, 145, String.Format("识别  %d 题：首答 %d/%d 对", nR, rec, nR), 0.72);
		VT(mWhite, 24, 159, String.Format("处置  %d 题：首答 %d/%d 对", nH, res, nH), 0.72);

		String tip;
		int missA = nA - a;
		int missR = nR - rec;
		int missH = nH - res;
		if (missA == 0 && missR == 0 && missH == 0)
		{
			if (mCh == 1) tip = "四题首答全对：把“先核实，再转钱”带出这一章。";
			else if (mCh == 2) tip = "四题首答全对：走担保、不点陌生链接，把动作带走。";
			else tip = "四题首答全对：挂断、告诉家人、拨 96110，别怕假权威。";
		}
		else if (missA >= missR && missA >= missH)
		{
			if (mCh == 1) tip = "再练行动：看到“先垫小额”，题 11 的动作是停手。";
			else if (mCh == 2) tip = "再练行动：看到“加微信便宜”，题 21 的动作是只走官方担保。";
			else tip = "再练行动：听到“安全账户/协查 APP”，题 31、32 的动作是挂断、告诉家人。";
		}
		else if (missH >= missR)
		{
			if (mCh == 1) tip = "再练处置：已转账或交了保证金，题 13 的动作是停手留证。";
			else if (mCh == 2) tip = "再练处置：被拿“起诉父母”吓住，题 23 的动作是退出、先告诉家长。";
			else tip = "再练处置：现金已装车，题 34 的动作是取消订单、拨 110 报案。";
		}
		else
		{
			if (mCh == 1) tip = "再练识别：陌生链接、共享屏幕、晒单群，先练题 12、14。";
			else if (mCh == 2) tip = "再练识别：陌生短链、3 折皮肤、跑分，先练题 22、24。";
			else tip = "再练识别：视频里的警服和通缉令都能伪造，先练题 33。";
		}
		VT(mGold, 24, 176, tip, 0.63);
	}

	private void DrawHookCard(int gid, int y)
	{
		bool clean = FirstTryOf(gid) == 1;
		bool unseen = FirstTryOf(gid) == 0 && WrongOf(gid) == 0;
		String title;
		if (clean)
			title = String.Format("%d %s｜首答正确 · 本局没有在这题被带节奏", gid, CatName(gid));
		else if (unseen)
			title = String.Format("%d %s｜未作答 · 这张钩子卡留给下次", gid, CatName(gid));
		else
			title = String.Format("%d %s｜钩子卡 · 首答被带节奏", gid, CatName(gid));
		VT(clean ? mGreen : mRed, 24, y, title, 0.77);
		VT(mWhite, 24, y + 13, "钩子：" .. HookTitle(gid), 0.67);
		if (!clean && WrongOf(gid) > 0)
			VT(mGray, 24, y + 25,
				"错选：“" .. FZGateData.Get(gid).OptText(WrongChoiceOf(gid)) .. "”", 0.62);
		else if (clean)
			VT(mGray, 24, y + 25, "把动作带走：下次先停一下，再核实。", 0.62);
		else
			VT(mGray, 24, y + 25, "本局未作答；下次遇到这组信号，先把钩子认出来。", 0.62);
		VT(mGreen, 24, y + 37, "该做：" .. DoText(gid), 0.64);
	}

	private void DrawHooksPage(int page)
	{
		String cn = mCh == 1 ? "第一章" : (mCh == 2 ? "第二章" : "第三章");
		int first = mCh * 10 + 1 + (page - 2) * 2;
		String head = String.Format("%s · 钩子卡 %d/2", cn, page == 2 ? 1 : 2);
		String hint = page == 2 ? "[回车] 下一页钩子卡" : "[回车] 进入下一章";
		DrawExtraFrame(head, "所有首答错题都回看；答对题也给一句可带走的动作。", hint);
		DrawHookCard(first, 53);
		DrawHookCard(first + 1, 111);
		if (page == 3)
			VT(mGray, 24, 169,
				"来源/口径：教学情景改编，非个案原文；首答正确率不参与 0–100 分。", 0.52);
	}

	override void drawStats()
	{
		if ((mCh == 1 || mCh == 2 || mCh == 3) && mExtraPage > 0)
		{
			if (mExtraPage == 1) DrawActionPage();
			else DrawHooksPage(mExtraPage);
			return;
		}
		DrawBG();
		DrawHeader();

		int n = mItemT.Size();
		for (int i = 0; i < n; i++)
		{
			if (i >= mReveal) break;
			VT(mItemF[i], mItemX[i], mItemY[i], mItemT[i], mItemS[i]);
		}

		int fh = mWhite.GetHeight();
		String hint = (mCh == 1 || mCh == 2 || mCh == 3) ? "[回车] 查看行动谱" : kHintContinue;
		int hintW = mGray.StringWidth(hint);
		VT(mGray, 200 - hintW / 2.0, VH() - fh - 6, hint);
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

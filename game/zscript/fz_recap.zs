// 反诈战士 · 章末一页点评 / 全案结案
//
// 四章统一为一张“结案点评”。根据首答结果从固定模板里选一段人话，
// 不再显示行动谱和两页钩子卡；知识分仍在，但缩成角落里的档案数字。
//
// 作用域：StatusScreen 跑在 play（引擎要求）。终章复用引擎原生结算页：
// 同一页状态机先显示第四章，再翻到四章累计的“全案结案”，然后进 FZ_END。
// 所有数据都通过 FZPlayEvents 的 clearscope 只读接口取，本文件不声明
// static 变量（UZDoom 5.0.3 的 ZScript 不支持）。

// ---------------------------------------------------------- 文案模型 ----

class FZReview : Object
{
	String chapterLabel;
	String headline;
	String body;
	String evidence;
	String takeaway;
	String metaLine;
	// 章节页的结算三栏：独立字段而不是塞进 metaLine 小字里。
	bool hasResultDetails;
	String scoreValue;
	String ratingValue;
	String timeValue;
	String bgName;
	int accent;

	private static String TakeawayFor(int ch)
	{
		if (ch == 1) return "先停手，核实清楚，再决定要不要掏钱。";
		if (ch == 2) return "只走官方担保，陌生链接和站外转账都不碰。";
		if (ch == 3) return "先挂断，告诉家人；自己拨 96110 核实。";
		if (ch == 4) return "无论换成什么身份，先停手、自己核实。";
		return "先停手，再核实，别按对方给的渠道走。";
	}

	private static void FillChapter(FZReview r, int ch, int kind)
	{
		if (ch == 1)
		{
			switch (kind)
			{
				case 0:
					r.headline = "先停手，再核实——这章你守住了";
					r.body = "刷单的甜头、共享屏幕和解冻金，都没让你照着做。\n换到别的群聊，也记住：让你先垫钱的“任务”，不是工作。";
					break;
				case 2:
					r.headline = "不是不会处置，是没认出钩子";
					r.body = "该怎么做你会，只是没认出钩子。\n能报出订单和姓名不等于客服，退款也不需要共享屏幕。\n先看对方在催你做什么。";
					break;
				case 3:
					r.headline = "知道不对，就别再留“小单”余地";
					r.body = "你认得出刷单话术，\n却在“先垫一点点试试”和“再交一笔解冻”上慢了半拍。\n小额也是垫钱，解冻金是第二次收割。";
					break;
				case 4:
					r.headline = "重答能补上，下次让第一反应慢一点";
					r.body = "第一次没选对不丢人，你后来已经改对。\n最该带走的是那句：\n先返小利，是为了让你相信下一笔大的。";
					break;
				default:
					r.headline = "刷单这章，把这句话带走";
					r.body = "返利截图可以伪造，提现失败还能再交钱，都是同一套剧本。\n遇到让你先垫付的任务，先停手、先核实、先留证。";
					break;
			}
		}
		else if (ch == 2)
		{
			switch (kind)
			{
				case 0:
					r.headline = "不脱离担保，这章你没被便宜带走";
					r.body = "私转便宜、三折皮肤、家长实名，都没把你带出平台。\n换一场交易也记住：脱离平台担保，卖家随时可以不认账。";
					break;
				case 2:
					r.headline = "你认得出危险，只是晚一步认出钓鱼";
					r.body = "处置你会，只是没认出钓鱼。\n页面像官方不算数，陌生短链又要账号密码，才是该立刻退出的信号。";
					break;
				case 3:
					r.headline = "看穿了，就别再给对方留“定金”";
					r.body = "你看出有风险，却还想“先转一半定金”或“只做几天跑分”。\n离开平台担保、借出收款码，风险不看金额大小。";
					break;
				case 4:
					r.headline = "重答能补上，别让低价替你做决定";
					r.body = "第一次被低价牵走不丢人，你后来改对了。\n下次先问一句：为什么要绕开平台？答案往往就是陷阱。";
					break;
				default:
					r.headline = "黑市这章，把这句话带走";
					r.body = "脱离担保的便宜、要账号密码的链接、吓唬未成年人的客服，\n都在把你带离安全渠道。先问一句：为什么不能走官方？";
					break;
			}
		}
		else if (ch == 3)
		{
			switch (kind)
			{
				case 0:
					r.headline = "假警服和通缉令，没把你吓住";
					r.body = "电话里的“警官”和视频里的通缉令都没吓住你。\n换个人报出你的身份证号也一样：先挂断，再自己打 96110 核实。";
					break;
				case 2:
					r.headline = "能报出身份，不等于真警察";
					r.body = "该挂断你会，只是把“知道我的身份”当成了警官证。\n能报出身份证号、给你看通缉令，都不等于对方是真警察。";
					break;
				case 3:
					r.headline = "认出是假权威，就别再转“一小笔”";
					r.body = "你认出这是假权威，却还想“转一小笔证明清白”。\n公检法没有安全账户，转一分也是给骗子；先挂断，再告诉家人。";
					break;
				case 4:
					r.headline = "重答能补上，下次先挂断再想";
					r.body = "第一次被吓住不丢人，你后来改对了。\n记住：真警察不怕你挂断，更不会拦着你和家人商量。";
					break;
				default:
					r.headline = "假警局这章，把这句话带走";
					r.body = "公检法不会电话办案，也没有安全账户。\n“不许告诉家人”是怕你被劝醒。先挂断，再通过自己的渠道核实。";
					break;
			}
		}
		else
		{
			switch (kind)
			{
				case 0:
					r.headline = "三案换了壳，你这次没被带走";
					r.body = "推流任务、借卡跑分、视频办案，你认出了前面的套路；\n被护盾追问时也没顺着“再投一点”走。";
					break;
				case 1:
					r.headline = "题会做，换到新壳怎么犹豫了";
					r.body = "三道主线都过了，卡在护盾题。\n不是你背得少，而是“再投就回本”“只共享一分钟”太像退路；\n下次先停手。";
					break;
				case 2:
					r.headline = "换个说法，别漏掉同一个钩子";
					r.body = "你大体能处置，但换个新题就漏了细节。\n别找最像“拒绝”的选项，先看对方到底想让你掏钱、借卡，还是开屏幕。";
					break;
				case 3:
					r.headline = "认出了戏，就别再试“一小笔”";
					r.body = "你认得出终章的戏，却还想“先投一半”“只借一张卡”。\n骗局不会嫌金额小，也不会因为你只做一天就收手。";
					break;
				case 4:
					r.headline = "补回来了，下次别等提示才停手";
					r.body = "终章靠重答补齐了。\n真正要练的是第一反应：对方越催你回本、证明清白，越要先停手。";
					break;
				default:
					r.headline = "终章这页，把这句话带走";
					r.body = "推流返利、出借银行卡、视频办案，\n外壳再新也还是让你转钱、借卡或共享屏幕。先停手，再自己核实。";
					break;
			}
		}
		r.takeaway = TakeawayFor(ch);
	}

	static FZReview BuildChapter(FZPlayEvents ev, int ch)
	{
		FZReview r = new("FZReview");
		if (ch < 1) ch = 1;
		if (ch > 4) ch = 4;
		r.chapterLabel = ch == 1 ? "第一章 · 刷单深渊"
			: ch == 2 ? "第二章 · 装备黑市"
			: ch == 3 ? "第三章 · 警服幻影" : "第四章 · 终局织网人";
		r.bgName = String.Format("FZBKGRD%d", ch);
		if (ch == 1) r.accent = 0x50A8E0;
		else if (ch == 2) r.accent = 0xE0A850;
		else if (ch == 3) r.accent = 0xC478D0;
		else r.accent = 0xE0A850;

		if (ev == null)
		{
			FillChapter(r, ch, 5);
			r.evidence = "首答记录暂不可用";
			r.metaLine = "这一页不推断你的答题结果";
			return r;
		}

		int first = (ev.FirstOf(ch * 10 + 1) == 1 ? 1 : 0)
			+ (ev.FirstOf(ch * 10 + 2) == 1 ? 1 : 0)
			+ (ev.FirstOf(ch * 10 + 3) == 1 ? 1 : 0);
		int wrongRecog = 0;
		int wrongAction = 0;
		for (int k = 0; k < 3; k++)
		{
			int gid = ch * 10 + 1 + k;
			if (ev.FirstOf(gid) == 2)
			{
				if (FZGateData.Kind(gid) == "识别") wrongRecog++;
				else wrongAction++;
			}
		}
		int shieldFirst = 0;
		if (ch == 4)
		{
			for (int gid = 45; gid <= 47; gid++)
				if (ev.FirstOf(gid) == 1) shieldFirst++;
		}

		int kind = 5;
		if (ch == 4 && first == 3 && shieldFirst <= 1) kind = 1;
		else if (first == 3) kind = 0;
		else if (first == 2) kind = wrongRecog > wrongAction ? 2 : 3;
		else if (first <= 1) kind = 4;
		FillChapter(r, ch, kind);

		int g4 = ch * 10 + 4;
		String hidden = "未遇到";
		if (ev.FirstOf(g4) == 1) hidden = "首答对";
		else if (ev.FirstOf(g4) == 2 || ev.SolvedOf(g4)) hidden = "看过并纠正";
		if (ch == 4)
			r.evidence = String.Format("主线首答 %d/3 · 护盾首答 %d/3 · 隐藏题 %s",
				first, shieldFirst, hidden);
		else
			r.evidence = String.Format("主线首答 %d/3 · 隐藏题 %s", first, hidden);
		int secs = ev.TimeSecs();
		r.hasResultDetails = true;
		r.scoreValue = String.Format("%d", ev.Score());
		r.ratingValue = ev.Rating();
		r.timeValue = String.Format("%02d:%02d", secs / 60, secs % 60);
		r.metaLine = String.Format("档案分 %d · %s · 用时 %02d:%02d",
			ev.Score(), ev.Rating(), secs / 60, secs % 60);
		return r;
	}

	static FZReview BuildOverall(FZPlayEvents ev)
	{
		FZReview r = new("FZReview");
		r.chapterLabel = "全案结案";
		r.accent = 0xE0A850;
		r.bgName = "FZBKGRD4";
		if (ev == null)
		{
			r.headline = "这一局已经收进档案";
			r.body = "案卷还在，只是这次没读到完整记录。\n先停手，自己核实，别按对方给的渠道走。";
			r.evidence = "全案首答记录暂不可用";
			r.takeaway = TakeawayFor(0);
			r.metaLine = "重答不覆盖首答 · 0–100 分公式不变";
			return r;
		}
		int first = ev.RunMainFirst();
		int shield = ev.RunShieldFirst();
		int recog = ev.RunWrongRecog();
		int actionWrong = ev.RunWrongAction();
		int seen = ev.RunHiddenSeen();
		int hidden = ev.RunHiddenFirst();
		int runMask = ev.RunDoneMask();
		CVar dbgOverall = CVar.FindCVar("fz_bot");
		if (dbgOverall != null && dbgOverall.GetInt() == 1)
			Console.Printf("FZDBG: overall read main=%d shield=%d hidden=%d seen=%d",
				first, shield, hidden, seen);

		if (runMask != 15)
		{
			// 从选关进入后段 = 新开一局，未游玩章节没有记录。不要拿只走完
			// 一章的数字去套“全案十二题”的评语；只对真实走过的章节负责。
			r.headline = "这一局只走了后段，未游玩章节不算对错";
			r.body = "从选关进入会开始新的一局，前面没走过的章节没有本周目记录。\n想看到四章完整的结案评语，请从第一章连续通关到终章。";
		}
		else if (first >= 11 && shield >= 2)
		{
			r.headline = "骗术换了壳，你的判断没跟着跑";
			r.body = "十二道主线里，你首答守住至少十一题；最后三轮也没被带偏。\n骗术换了壳，你靠的还是同一条原则：停一下，自己核实。";
		}
		else if (first >= 10 && shield <= 1)
		{
			r.headline = "道理都会，最后三题暴露了犹豫";
			r.body = "前面的大题你基本都拿下了，却在最后的护盾题犹豫。\n不是你记性差；是对方一催，你容易给“折中选项”找理由。";
		}
		else if (first <= 7)
		{
			r.headline = "重答帮你过关，第一反应还要再练";
			r.body = "这局不少题靠重答才过。能改对就是收获；\n但下次别靠提示和反复试错，先记住让你第一次犹豫的那句话。";
		}
		else if (recog > actionWrong)
		{
			r.headline = "你最该补的，是认出钩子的那一下";
			r.body = "你大多知道该怎么做，失手主要在不认识钩子。\n下次别只问“这像官方吗”，先问“他想让我掏钱、借卡，还是共享屏幕？”";
		}
		else if (actionWrong > 0)
		{
			r.headline = "你最该练的，是停下来不转那一步";
			r.body = "你认得出不少套路，却在最后一步给“先小额、先一半、先试一天”放了行。\n记住：骗局不嫌金额小，停手要一次到位。";
		}
		else
		{
			r.headline = "有基础，但防线还没形成条件反射";
			r.body = "你已经认得出不少套路，但面对新说法还会摇摆。\n别急着背答案，先把“先停手、自己核实”练成第一反应。";
		}
		r.evidence = String.Format("主线首答 %d/12 · 护盾首答 %d/3 · 隐藏题首答对 %d/4（遇到 %d/4）",
			first, shield, hidden, seen);
		r.takeaway = TakeawayFor(0);
		if (runMask == 15)
		{
			r.metaLine = "根据本周目四章首答记录 · 重答不覆盖首答";
		}
		else
		{
			int doneN = 0;
			for (int c = 1; c <= 4; c++)
			{
				if ((runMask & (1 << (c - 1))) != 0)
					doneN++;
			}
			if (doneN == 0) r.metaLine = "本周目尚无已完成章节 · 选关会开新的一局";
			else r.metaLine = String.Format("本周目只统计已完成 %d/4 章 · 未游玩章节不计", doneN);
		}
		return r;
	}
}

// ---------------------------------------------------------- 共用画法 ----

class FZReviewPainter
{
	static int VH()
	{
		int sw = int(screen.GetWidth());
		int sh = int(screen.GetHeight());
		if (sw <= 0 || sh <= 0) return 225;
		int vh = int(400 * double(sh) / double(sw));
		// 点评底部现在有一条独立结算带+一行操作提示；给最扁的窗口保留210
		// 虚拟单位的最小高度，避免两者再次叠在一起。
		if (vh < 210) vh = 210;
		if (vh > 330) vh = 330;
		return vh;
	}

	private static void VT(Font f, double x, double y, String s, double scale = 1.0)
	{
		int vh = VH();
		screen.DrawText(f, Font.CR_UNTRANSLATED, x, y, s,
			DTA_VirtualWidth, 400, DTA_VirtualHeight, vh,
			DTA_ScaleX, scale, DTA_ScaleY, scale);
	}

	private static void Rect(int color, double alpha, double x, double y,
		double w, double h)
	{
		int vh = VH();
		double sx = double(screen.GetWidth()) / 400.0;
		double sy = double(screen.GetHeight()) / double(vh);
		screen.Dim(0xff000000 | color, alpha, x * sx, y * sy, w * sx, h * sy);
	}

	static void Draw(FZReview r, int reveal, String hint)
	{
		int sw = int(screen.GetWidth());
		int sh = int(screen.GetHeight());
		int vh = VH();

		// 卷宗桌面的底稿仍要看得见（gen_recap_bg.py 提亮过），但先用一层
		// 偏暖黑的薄罩压住台灯高光，让背景只做氛围、不跟正文抢视线。
		// 排版改成单张安静的大底卡 + 一条短章色书签：不再用铺满整边的高
		// 饱和色条、右侧双竖线、蓝/绿/金同时争抢注意力。正文、统计、带走
		// 一句靠字号、留白和细线分层；只有金句标题保留暖金色。
		screen.Dim(0xff080d14, 1.0, 0, 0, sw, sh);
		TextureID bg = TexMan.CheckForTexture(r.bgName, TexMan.Type_Any);
		if (bg.IsValid())
		{
			screen.DrawTexture(bg, false, 0, 0, DTA_FullscreenEx, FSMode_ScaleToFill);
			screen.Dim(0xff070b12, 0.30, 0, 0, sw, sh);
			screen.Dim(0xff000000 | r.accent, 0.025, 0, 0, sw, sh);
		}
		else
		{
			// Missing texture should still give a deliberate chapter-tinted
			// fallback, not a bare black screen.
			screen.Dim(0xff000000 | r.accent, 0.22, 0, 0, sw, sh);
		}

		// 一张居中、下缘收窄的雾蓝黑底卡，给长文稳定对比；四周仍露出桌面。
		Rect(0x08121c, 0.77, 25, 34, 350, vh - 40);
		// 顶部只用一段短章色书签 + 很淡的延伸细线，不再画整圈霓虹边框。
		Rect(r.accent, 0.90, 25, 34, 42, 2);
		Rect(0x8aa0b0, 0.30, 67, 35, 308, 1);

		VT("fzfont", 26, 5, "结案点评", 1.78);
		String ch = r.chapterLabel;
		Font grayFont = "fzfont_gray";
		int cw = grayFont.StringWidth(ch);
		double tagX = 376 - cw * 0.72;
		Rect(0x07111c, 0.62, tagX - 11, 8, cw * 0.72 + 19, 19);
		VT("fzfont_gray", tagX, 11, ch, 0.70);

		if (reveal >= 1)
			VT("fzfont_gold", 30, 43, r.headline, 1.0);
		if (reveal >= 2)
		{
			Font bodyFont = "fzfont";
			// 400 虚拟宽画布：字面宽 475 再整体缩到 0.74，渲染后仍留足
			// 左右边距；每行约 29 个全角字，整段最多三行。
			let lines = bodyFont.BreakLines(r.body, 475);
			double by = 70;
			for (int i = 0; i < lines.Count(); i++)
			{
				VT("fzfont", 30, by, lines.StringAt(i), 0.74);
				by += 12.8;
			}
		}
		if (reveal >= 3)
		{
			// 统计单独一行、只用低饱和灰蓝与一段章色标记，不再铺亮蓝底。
			Rect(0x111c26, 0.74, 30, 101, 340, 18);
			Rect(r.accent, 0.82, 30, 101, 2, 18);
			VT("fzfont_gray", 38, 106, r.evidence, 0.62);
		}
		if (reveal >= 4)
		{
			// “带走一句”是全文的收束：用白字与留白抬高优先级，青绿只留
			// 一小段细书签，不再用整条高亮绿底和荧光绿字。
			Rect(0x0d1921, 0.58, 30, 121, 340, 18);
			Rect(0x86c8b3, 0.72, 30, 121, 2, 18);
			VT("fzfont", 38, 125, r.takeaway, 0.79);

			// 底部独立结算带，贴底但不和操作提示抢位置。章节页三栏大号
			// 展示档案分/反诈称号/用时，不再把三项压成灰色小字脚注。
			// 全案页没有三项分数，就只放本周目统计范围说明。
			double sy = vh - 66.0;
			if (sy < 144.0) sy = 144.0;
			if (r.hasResultDetails)
			{
				Rect(0x0d1a24, 0.74, 30, sy, 340, 31);
				Rect(r.accent, 0.78, 30, sy, 2, 31);
				Rect(0x8aa0b0, 0.22, 112, sy + 6, 1, 19);
				Rect(0x8aa0b0, 0.22, 252, sy + 6, 1, 19);
				VT("fzfont_gray", 40, sy + 3, "档案分", 0.62);
				VT("fzfont_gold", 40, sy + 12, r.scoreValue, 1.30);
				VT("fzfont_gray", 126, sy + 3, "反诈称号", 0.62);
				VT("fzfont", 126, sy + 12, r.ratingValue, 1.08);
				VT("fzfont_gray", 266, sy + 3, "用时", 0.62);
				VT("fzfont", 266, sy + 12, r.timeValue, 1.15);
			}
			else
			{
				Rect(0x0d1a24, 0.60, 30, sy + 3, 340, 23);
				Rect(r.accent, 0.70, 30, sy + 3, 2, 23);
				VT("fzfont_gray", 38, sy + 10, r.metaLine, 0.66);
			}
		}

		int hw = grayFont.StringWidth(hint);
		double hx = 200 - hw * 0.39;
		// 提示条比旧的裸字上移 9 个单位，避免 1518×817 窗口下缘裁掉半行。
		double hy = vh - 27;
		Rect(0x06101a, 0.80, hx - 11, hy - 5, hw * 0.78 + 22, 18);
		Rect(0x86c8b3, 0.62, hx - 11, hy - 5, 2, 18);
		VT("fzfont_gray", hx, hy, hint, 0.78);
	}
}

// ------------------------------------------------------- 章末状态页 -----

class FZRecapScreen : StatusScreen
{
	FZPlayEvents mEv;
	FZReview mReview;
	int mCh;
	int mReveal;
	int mPage;
	int mHold;

	override void initStats()
	{
		CurState = StatCount;
		acceleratestage = 0;
		cnt = 0;
		mReveal = 0;
		mPage = 0;
		mHold = 40;
		mEv = FZPlayEvents(EventHandler.Find('FZPlayEvents'));
		mCh = 0;
		if (mEv != null) mCh = ChapterOf(mEv.LastMap());
		if (mCh == 0) mCh = ChapterOf(wbs.current);
		mReview = FZReview.BuildChapter(mEv, mCh);
		CVar dbg = CVar.FindCVar("fz_bot");
		if (dbg != null && dbg.GetInt() == 1 && mCh == 4)
			Console.Printf("FZDBG: finale recap chapter page");
	}

	private static int ChapterOf(String mapname)
	{
		if (mapname.Length() < 4) return 0;
		if (mapname.ByteAt(0) != 70 || mapname.ByteAt(1) != 90) return 0; // 'F','Z'
		int ch = mapname.ByteAt(3) - 48;
		if (ch < 1 || ch > 9) return 0;
		return ch;
	}

	override void updateStats()
	{
		// 刚显示时先让内容完整展开；按出出口开关的那一下 E 或连按不能
		// 直接把终章点评翻过去。40 tic ≈ 1.1 秒后才接受翻页按键。
		if (mHold > 0)
		{
			mHold--;
			acceleratestage = 0;
		}
		if (acceleratestage)
		{
			acceleratestage = 0;
			if (mReveal < 4)
			{
				mReveal = 4;
				return;
			}
			if (mCh == 4 && mPage == 0)
			{
				mPage = 1;
				mReview = FZReview.BuildOverall(mEv);
				mReveal = 0;
				cnt = 0;
				mHold = 40;
				CVar dbg = CVar.FindCVar("fz_bot");
				if (dbg != null && dbg.GetInt() == 1)
					Console.Printf("FZDBG: finale recap overall page");
				return;
			}
			initShowNextLoc();
			return;
		}
		cnt++;
		if (cnt % 6 == 0 && mReveal < 4) mReveal++;
	}

	override void drawStats()
	{
		String hint = (mCh == 4 && mPage == 0)
			? "[回车] 看全案点评" : "[回车] 收进档案";
		FZReviewPainter.Draw(mReview, mReveal, hint);
	}

	override void drawShowNextLoc()
	{
		int vh = FZReviewPainter.VH();
		int sw = int(screen.GetWidth());
		int sh = int(screen.GetHeight());
		screen.Dim(0xff080d14, 1.0, 0, 0, sw, sh);
		double oy = (vh - 200) / 2.0;
		if (mCh == 4)
		{
			VT("fzfont_gray", 136, oy + 58, "全案收进档案");
			VT("fzfont_gold", 132, oy + 82, "结案，进入片尾", 1.5);
			String endHint = "[回车] 继续";
			Font ehFont = "fzfont_gray";
			int ehw = ehFont.StringWidth(endHint);
			VT("fzfont_gray", 200 - ehw / 2.0, vh - 18, endHint, 0.78);
			return;
		}
		VT("fzfont_gray", 132, oy + 58, "结案，下一章");
		String nx = lnametexts[1];
		Font goldFont = "fzfont_gold";
		Font grayFont = "fzfont_gray";
		int nw = goldFont.StringWidth(nx) * 2;
		VT("fzfont_gold", 200 - nw / 2.0, oy + 80, nx, 2.0);
		String hint = "[回车] 立即出发";
		int hw = grayFont.StringWidth(hint);
		VT("fzfont_gray", 200 - hw / 2.0, vh - 18, hint, 0.78);
	}

	private void VT(Font f, double x, double y, String s, double scale = 1.0)
	{
		int vh = FZReviewPainter.VH();
		screen.DrawText(f, Font.CR_UNTRANSLATED, x, y, s,
			DTA_VirtualWidth, 400, DTA_VirtualHeight, vh,
			DTA_ScaleX, scale, DTA_ScaleY, scale);
	}
}

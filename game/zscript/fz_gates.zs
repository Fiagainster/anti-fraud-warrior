// 反诈战士 · choice gates
// Gate data (ui), the choice menu (ui), and play-side outcomes.
// Scope map: play (gate pickup) -> HUD notices lock (ui) -> FZChoiceMenu
// -> SendNetworkEvent (clearscope) -> FZPlayEvents.NetworkProcess (play).

// ------------------------------------------------------------ gate data --

// 默认（play）作用域：章末的卷宗结算页（StatusScreen 也跑在 play）要读这里，
// ui 作用域的类 play 读不到。菜单（ui）读 play 的数据没问题。
class FZGateDef : Object
{
	String title;
	String scenario;
	// 语义编号：optA 永远是正确答案（0），optB / optC 是两个错误项（1、2）。
	// 菜单把三项随机排序后再显示，所以“正确答案”不会固定在第一项。
	String optA;
	String optB;
	String optC;
	int correct; // 语义编号，六道题都是 0

	String OptText(int semantic)
	{
		if (semantic == 1) return optB;
		if (semantic == 2) return optC;
		return optA;
	}
}

class FZGateData
{
	// All fzfont-drawn text lives here; keep lines short enough to wrap well.
	static FZGateDef Get(int id)
	{
		let d = new("FZGateDef");
		switch (id)
		{
			case 11:
				d.title = "刷单深渊 · 抉择一";
				d.scenario = "群主“闪电哥”发来消息：\n新手单 29 元立返 35，已到账。\n现在有个大单：垫付 299，\n十分钟后返 380。\n“兄弟，错过这村没这店。”";
				d.optA = "拒绝垫付，举报该群";
				d.optB = "垫付 299 元，抢下大单";
				d.optC = "只做小额单，大单先观望";
				d.correct = 0;
				break;
			case 12:
				d.title = "刷单深渊 · 抉择二";
				d.scenario = "“客服”来电称系统卡单，\n要求下载某会议 APP，\n并打开屏幕共享，\n“由专员指导你完成返款”。";
				d.optA = "挂断电话，拉黑举报";
				d.optB = "下载 APP，共享屏幕";
				d.optC = "先下载 APP，等专员指导";
				d.correct = 0;
				break;
			case 21:
				d.title = "装备黑市 · 抉择一";
				d.scenario = "卖家报价：传说皮肤 80 元。\n“平台要抽成 15%，\n加我微信直接转，\n再便宜你 50，秒发货。”";
				d.optA = "只走官方担保交易";
				d.optB = "加微信，直接转账";
				d.optC = "先转一半定金，收货再补";
				d.correct = 0;
				break;
			case 22:
				d.title = "装备黑市 · 抉择二";
				d.scenario = "群里弹出链接：\n“周年庆 3 折皮肤礼包”，\n点击后要求输入游戏\n账号和密码“验证资格”。";
				d.optA = "识破钓鱼，直接退出";
				d.optB = "输入账号密码";
				d.optC = "只填账号，不填密码";
				d.correct = 0;
				break;
			case 31:
				d.title = "警服幻影 · 抉择一";
				d.scenario = "“王警官”来电：你涉嫌洗钱，\n案件代号 0927，\n“把生活费转入安全账户，\n配合资金清查，\n否则立刻网上追逃”。";
				d.optA = "挂断，拨打 96110 核实";
				d.optB = "转账到安全账户";
				d.optC = "先转一半，表示配合";
				d.correct = 0;
				break;
			case 32:
				d.title = "警服幻影 · 抉择二";
				d.scenario = "对方发来“公安协查 APP”，\n要求下载并共享屏幕取证，\n“案件涉密，禁止告诉\n任何人，包括家人。”";
				d.optA = "识破话术，告诉家人";
				d.optB = "下载 APP，配合取证";
				d.optC = "下载 APP，但不共享屏幕";
				d.correct = 0;
				break;
			case 13:
				d.title = "刷单深渊 · 解冻金";
				d.scenario = "平台显示盈利 3000，\n提现时客服说账户冻结，\n先交 500 元“解冻金”，\n“解冻后连本带利一起退”，\n群里还有人晒到账截图。";
				d.optA = "停止转账，保留证据报警";
				d.optB = "交 500 元解冻，把本金拿回来";
				d.optC = "先交 200 元试试能不能解冻";
				d.correct = 0;
				break;
			case 14:
				d.title = "隐藏 · 收益截图";
				d.scenario = "刷单群里不断有人晒收益截图：\n“今天又提现 800”“跟着群主稳赚”。\n群主私聊你：“名额有限，先到先得。”";
				d.optA = "截图是托儿，退出并举报";
				d.optB = "跟着群主再投一笔";
				d.optC = "先观察几天，看别人是否真到账";
				d.correct = 0;
				break;
			case 23:
				d.title = "装备黑市 · 家长实名";
				d.scenario = "领“免费皮肤”时客服说：\n“你是未成年人，要用家长实名，\n否则平台起诉你父母。”";
				d.optA = "退出，告诉家长并举报";
				d.optB = "按客服要求做家长实名";
				d.optC = "只填家长姓名，不填身份证";
				d.correct = 0;
				break;
			case 24:
				d.title = "隐藏 · 代收款";
				d.scenario = "网上兼职：“只借你的收款码\n代收几笔货款，日结 500，\n不用你垫钱。”";
				d.optA = "拒绝，这是跑分，涉嫌帮信罪";
				d.optB = "只做几天，赚点零花";
				d.optC = "只收小额，应该没事";
				d.correct = 0;
				break;
			case 33:
				d.title = "警服幻影 · 通缉令";
				d.scenario = "“警官”发来带公章的“通缉令”，\n准确报出你的姓名和身份证号，\n要求配合“资金清查”，\n否则立即逮捕。";
				d.optA = "挂断，拨 96110 核实";
				d.optB = "按对方要求转账清查";
				d.optC = "先转一小部分证明清白";
				d.correct = 0;
				break;
			case 34:
				d.title = "隐藏 · 现金快递";
				d.scenario = "对方说你涉嫌洗钱，\n要求把现金或黄金装进箱子，\n叫网约车或快递送到“安全地点”，\n“验资后原路退回”。";
				d.optA = "拒绝，这是诈骗，立即报警";
				d.optB = "按对方说的做，反正会退回";
				d.optC = "先送一小部分试试";
				d.correct = 0;
				break;
			default:
				d.title = "未知抉择";
				d.scenario = "";
				d.optA = "确认";
			d.optB = "取消";
			d.optC = "返回";
				d.correct = 0;
				break;
		}
		return d;
	}

	// Banner texts shown by the HUD. ids are global.
	static String MsgText(int id)
	{
		switch (id)
		{
			case 101: return "【简报】小陈被拉进刷单群，
动动手指日赚三百是骗局？
潜入网络空间，收集证据！";
			case 102: return "【提示】走近闪烁的数据终端
触发抉择；选错会掉警惕值，
走开再回来可以重新作答。";
			case 103: return "【提示】三道必经抉择各给一张钥匙卡，
红卡开启审判门；3 件证据
用于卷宗评分；击败主谋才能结案。";
			case 201: return "【简报】室友想买 3 折皮肤，
进了黑市交易群。
潜入黑市，揪出暗影商人！";
			case 202: return "【提示】黑市诱惑更多，
远离一切脱离平台的交易。
答错可走开再回来重答。";
			case 203: return "【提示】钓鱼链接最爱伪装
“官方活动”，任何索要账号
密码的活动都是假的。";
			case 301: return "【简报】“王警官”来电恐吓小陈：\n涉案要判刑！潜入幻影空间，\n拆穿假警察的真面目！";
			case 302: return "【提示】记住：公检法不会
电话办案，更没有安全账户。
答错可走开再回来重答。";
			case 303: return "【提示】“案件保密，不许告诉家人”\n是骗子的心虚——告诉家人就是反诈！";
			case 901: return "获得一件证据碎片！
证据链影响卷宗评分；
红卡由第三道终端发放。";
			case 902: return "幕后主谋已倒下！拾取掉落的\n【主谋证据】，前往出口结案。";
			case 903: return "结案！主谋已伏法，\n走进东侧出口小间。";
			case 904: return "【红卡到手】审判门已解锁，\n走到红锁门前按 E 进入。";
			case 905: return "【提示】还有必经抉择没答对——
回终端重新作答才能拿到钥匙卡。";
			case 906: return "【提示】案子还没结：
幕后主谋还活着。
撂倒他、取下主谋证据。";
			case 111: return "【识破】先垫资的刷单
都是诈骗——先给甜头
后宰客，钱有去无回！";
			case 121: return "【识破】陌生会议APP别下，
共享屏幕=把密码送人！
卡单、解冻全是话术。";
			case 211: return "【识破】脱离平台私下
交易=放弃一切保障，
转账瞬间就被拉黑。";
			case 221: return "【识破】低价皮肤是诱饵，
账号、密码一个都不填，
填了就被盗号！";
			case 311: return "【识破】公检法不设“安全账户”，\n凡是要求转账的都是诈骗！";
			case 321: return "【识破】真警察不会电话办案，
更不会让你下载APP！
“保密”是怕你告诉家人。";
			case 112: return "【正确】拒绝垫付！刷单返利是骗局，\n防骗盾+1，进度已记下。";
			case 122: return "【正确】拉黑举报！
不给骗子共享屏幕，
防骗盾+1，进度已记下。";
			case 212: return "【正确】坚持官方平台！
担保交易才安全，
防骗盾+1，进度已记下。";
			case 222: return "【正确】不输密码！
钓鱼链接无处遁形，
防骗盾+1，进度已记下。";
			case 312: return "【正确】拨 96110 核实！
假警察当场露馅，
防骗盾+1，进度已记下。";
			case 322: return "【正确】告诉家人！
反诈第一步就是别保密，
防骗盾+1，进度已记下。";
		}
		return "";
	}
}

// ------------------------------------------------------------- menu -----

class FZChoiceMenu : Menu
{
	int mGateId;
	int mSelection;   // 屏幕上的第几行（0..2）
	int mOrder[3];    // 屏幕第 i 行显示的是第几个语义选项
	bool mCommitted;
	FZGateDef mDef;
	BrokenLines mScenario;
	Font mFont;

	// The canvas cannot be the classic 320x200 here. The CJK atlas is 16 px
	// tall, so title(32) + scenario lines + 3 options + hint need ~210 units,
	// while a 320-wide canvas only yields ~172 on a 16:9 window. Widening the
	// canvas to 400 shrinks the glyphs relative to the frame, with the height
	// derived from the real aspect ratio.
	private int MenuW() { return 400; }

	void Setup(int gid)
	{
		Init(Menu.GetCurrentMenu());
		mGateId = gid;
		mCommitted = false;
		mFont = "fzfont";
		mDef = FZGateData.Get(gid);
		mScenario = mFont.BreakLines(mDef.scenario, MenuW() - 40);

		// 三选项随机排序 + 随机起始光标：正确答案不再固定在第一项，
		// 起手光标也不总停在正确项上（否则一路回车就通关）。
		mOrder[0] = 0; mOrder[1] = 1; mOrder[2] = 2;
		for (int i = 2; i > 0; i--)
		{
			int j = random(0, i);
			int t = mOrder[i]; mOrder[i] = mOrder[j]; mOrder[j] = t;
		}
		mSelection = random(0, 2);
	}

	// 语义选项现在落在屏幕第几行。测试机器人（fzbot）按语义选，不按行号。
	int SlotFor(int semantic)
	{
		for (int i = 0; i < 3; i++)
			if (mOrder[i] == semantic) return i;
		return 0;
	}

	private int VirtualHeight()
	{
		int sw = int(screen.GetWidth());
		int sh = int(screen.GetHeight());
		if (sw <= 0 || sh <= 0) return 250;
		int vh = int(MenuW() * double(sh) / double(sw));
		if (vh < 160) vh = 160;
		if (vh > 330) vh = 330;
		return vh;
	}

	private void DrawVText(Font f, int color, double x, double y, String s,
		double scale = 1.0, int vh = 250)
	{
		// No DTA_KeepRatio: it would force the canvas back to a fixed 4:3
		// ratio and let the bottom overflow again. 400 x vh already
		// matches the window aspect, so the mapping stays 1:1.
		screen.DrawText(f, color, x, y, s,
			DTA_VirtualWidth, MenuW(), DTA_VirtualHeight, vh,
			DTA_ScaleX, scale, DTA_ScaleY, scale);
	}

	override void Drawer()
	{
		screen.Dim(0, 0.78, 0, 0, screen.GetWidth(), screen.GetHeight());

		int vh = VirtualHeight();
		int fh = mFont.GetHeight();
		double cx = MenuW() / 2.0;

		// Bottom-up: the hint owns the last row with a safe margin, the three
		// options sit directly above it, and the scenario gets what is left.
		double hintY = vh - fh - 8;
		double optBlock = (fh + 5) * 3;
		double y = 6;

		int tw = mFont.StringWidth(mDef.title);
		DrawVText(mFont, Font.CR_UNTRANSLATED, cx - tw, y, mDef.title, 2.0, vh);
		y += fh * 2 + 6;

		int c = mScenario.Count();
		double bodyAvail = hintY - optBlock - 6 - y;
		double lineh = fh + 2;
		// 超宽屏上正文挤不下：先压行距，还不够就整体缩小（最小 0.7 倍）
		double sc = 1.0;
		if (c > 0 && c * lineh > bodyAvail)
		{
			lineh = max(fh - 2, int(bodyAvail / c));
			if (c * lineh > bodyAvail) sc = max(0.7, bodyAvail / (c * lineh));
		}
		for (int i = 0; i < c; i++)
		{
			int lw = mScenario.StringWidth(i);
			DrawVText(mFont, Font.CR_UNTRANSLATED, cx - lw * sc / 2.0, y,
				mScenario.StringAt(i), sc, vh);
			y += lineh * sc;
		}

		y = hintY - optBlock;
		for (int i = 0; i < 3; i++)
		{
			bool sel = (mSelection == i);
			String num = String.Format("[%d]", i + 1);
			String opt = mDef.OptText(mOrder[i]);
			Font f;
			if (sel) f = "fzfont_green";
			else f = "fzfont_gray";
			int nw = mFont.StringWidth(num);
			int cw = nw + mFont.StringWidth(opt);
			double ox = cx - cw / 2.0 - 20;
			DrawVText(f, Font.CR_UNTRANSLATED, ox, y, num, 1.0, vh);
			DrawVText(f, Font.CR_UNTRANSLATED, ox + nw, y, opt, 1.0, vh);
			if (sel && (Menu.MenuTime() % 8) < 6)
			{
				DrawVText(mFont, Font.CR_UNTRANSLATED, ox - 16, y, ">", 1.0, vh);
			}
			y += fh + 5;
		}

		String hint = "[↑/↓] 选择   [回车] 确认   [ESC] 走开";
		int hw = mFont.StringWidth(hint);
		DrawVText(mFont, Font.CR_UNTRANSLATED, cx - hw / 2.0, hintY, hint, 1.0, vh);
	}

	private void Commit(int choice)
	{
		if (mCommitted) return;
		mCommitted = true;
		if (choice < 0)
		{
			EventHandler.SendNetworkEvent('FZGateChoice', mGateId, -1);
		}
		else
		{
			// 发出去的是语义编号（0 = 正确项），不是屏幕行号
			EventHandler.SendNetworkEvent('FZGateChoice', mGateId, mOrder[choice]);
		}
		Close();
	}

	override bool MenuEvent(int mkey, bool fromcontroller)
	{
		switch (mkey)
		{
			case MKEY_Up:
			case MKEY_Left:
				mSelection = (mSelection + 2) % 3;
				MenuSound("menu/cursor");
				return true;
			case MKEY_Down:
			case MKEY_Right:
				mSelection = (mSelection + 1) % 3;
				MenuSound("menu/cursor");
				return true;
			case MKEY_Enter:
				MenuSound("menu/choose");
				Commit(mSelection);
				return true;
			case MKEY_Back:
				MenuSound("menu/backup");
				Commit(-1);
				return true;
		}
		return Super.MenuEvent(mkey, fromcontroller);
	}

	override bool MouseEvent(int type, int x, int y)
	{
		return Super.MouseEvent(type, x, y);
	}
}

// ------------------------------------------------------ play outcomes --

class FZPlayEvents : EventHandler
{
	// ---- 章末卷宗计数 -------------------------------------------------
	// UZDoom 5.0.3 的 ZScript 只允许静态函数，class 里的 static 变量会
	// 在编译期直接报 "static not allowed"（第一版卷宗页就是栽在这里）。
	// 计数因此放在事件处理器实例上：它注册在 gameinfo 的 eventhandlers
	// 里，整局持久、跨图不重建，卷宗页通过 EventHandler.Find 来读。
	// FirstTry[gid]：0 = 还没碰过，1 = 第一次就答对，2 = 第一次答错
	int StFirstTry[64];
	int StWrongN[64];
	// 后来有没有答对（错过后重答也算）；卷宗复盘用
	bool StSolved[64];
	int StDeaths;
	// 按下出口那一刻的快照（结算页里玩家的物品栏已经不可用）
	int StEvAtExit;
	bool StBossDown;
	String StLastMap;
	int mScanTicks;
	// 成就弹窗队列：每 3 秒放一个，避免章节结案时一次弹三四个互相覆盖。
	int AchQ[16];
	int AchN;
	int AchDelay;

	// 每次进图调用。同一张图重开（阵亡后重来）只清快照，保留答题记录
	// 和阵亡数：死了重来分数不该回到满分，错题也该留在复盘里。换图才
	// 全部清零；新游戏由 NewGame 全清，免得连着开两局时上一局的数据
	// 从同一张图漏进来。
	void StatsReset(String mapname)
	{
		StEvAtExit = 0;
		StBossDown = false;
		if (StLastMap.CompareNoCase(mapname) == 0) return;
		for (int i = 0; i < 64; i++)
		{
			StFirstTry[i] = 0;
			StWrongN[i] = 0;
			StSolved[i] = false;
		}
		StDeaths = 0;
		StLastMap = mapname;
	}

	override void NewGame()
	{
		StEvAtExit = 0;
		StBossDown = false;
		for (int i = 0; i < 64; i++)
		{
			StFirstTry[i] = 0;
			StWrongN[i] = 0;
			StSolved[i] = false;
		}
		StDeaths = 0;
		StLastMap = "";
	}

	// 卷宗页（StatusScreen）是 ui 作用域，而本类在 play。ui 不能直接调用
	// play 函数或读 play 字段，所以对外只暴露 clearscope 只读接口。
	clearscope int FirstOf(int gid)
	{
		if (gid < 0 || gid >= 64) return 0;
		return StFirstTry[gid];
	}

	clearscope int WrongOf(int gid)
	{
		if (gid < 0 || gid >= 64) return 0;
		return StWrongN[gid];
	}

	clearscope bool SolvedOf(int gid)
	{
		if (gid < 0 || gid >= 64) return false;
		return StSolved[gid];
	}

	clearscope int EvAtExit() { return StEvAtExit; }
	clearscope bool BossDown() { return StBossDown; }
	clearscope int Deaths() { return StDeaths; }
	clearscope String LastMap() { return StLastMap; }

	// choice 是语义编号：0 = 正确项
	void NoteAnswer(int gid, int choice)
	{
		if (gid < 0 || gid >= 64) return;
		if (choice == 0) StSolved[gid] = true;
		if (choice == 0)
		{
			if (StFirstTry[gid] == 0) StFirstTry[gid] = 1;
		}
		else
		{
			if (StFirstTry[gid] == 0) StFirstTry[gid] = 2;
			StWrongN[gid]++;
		}
	}

	// 出口放行时调一次
	void Snapshot(Actor mo, int bossTotal, int bossAlive)
	{
		if (mo == null) return;
		StEvAtExit = mo.CountInv("FZEvidence");
		StBossDown = mo.CountInv("FZStage3") > 0 || (bossTotal > 0 && bossAlive == 0);
	}

	// gate outcome config as primitive-returning helpers (struct assignment
	// is not implemented in the current ZScript compiler)
	private int GateCorrect(int gid)
	{
		// semantic option 0 (optA) is the correct answer for every gate; see
		// FZGateData.Get. The two must stay in sync.
		switch (gid)
		{
			case 11: case 12: case 13: case 14:
			case 21: case 22: case 23: case 24:
			case 31: case 32: case 33: case 34: return 0;
		}
		return 0;
	}

	private int GateDmg(int gid)
	{
		switch (gid)
		{
			// chapter 3's fake police come down harder on a wrong answer
			case 31: case 32: case 33: case 34: return 30;
			case 11: case 12: case 13: case 14:
			case 21: case 22: case 23: case 24: return 25;
		}
		return 25;
	}

	private name GateAmb(int gid)
	{
		// Must be our own classes, not the IWAD names: Ambush() spawns with
		// NO_REPLACE (we do not want the map's corpse/replacement bookkeeping),
		// and a raw 'DoomImp' would then appear with the original Freedoom look.
		switch (gid)
		{
			case 11: return 'FZShill';
			case 12: return 'FZRunner';
			case 21: return 'FZScalper';
			case 22: return 'FZScalper';
			case 31: return 'FZRunner';
			case 32: return 'FZFakeCop';
			case 13: case 23: return 'FZRunner';
			case 33: case 34: return 'FZFakeCop';
			case 14: return 'FZShill';
			case 24: return 'FZScalper';
		}
		return 'FZShill';
	}

	private int GateAmbCount(int gid)
	{
		switch (gid)
		{
			case 11: return 3;
			case 12: return 2;
			case 21: return 3;
			case 22: return 4;
			case 31: return 3;
			case 32: return 2;
			case 13: return 3;
			case 23: return 2;
			case 33: return 3;
			case 34: return 2;
			case 14: return 2;
			case 24: return 3;
		}
		return 3;
	}

	private int GateMsgWrong(int gid)
	{
		switch (gid)
		{
			case 11: return 111;
			case 12: return 121;
			case 21: return 211;
			case 22: return 221;
			case 31: return 311;
			case 32: return 321;
		}
		return 0;
	}

	private int GateMsgRight(int gid)
	{
		switch (gid)
		{
			case 11: return 112;
			case 12: return 122;
			case 21: return 212;
			case 22: return 222;
			case 31: return 312;
			case 32: return 322;
		}
		return 0;
	}

	private name GateStage(int gid)
	{
		switch (gid)
		{
			case 11: case 21: case 31: return 'FZStage1';
			case 12: case 22: case 32: return 'FZStage2';
			case 13: case 23: case 33: return 'FZStageC';
			case 14: case 24: case 34: return 'FZHidden';
		}
		return 'FZStage1';
	}

	// ----------------------------------------------------------- chapter --

	// Per-chapter state reset.
	//
	// A player keeps its whole inventory when travelling to the next map
	// (that is how Doom hands weapons and keys down), and our tokens ride
	// along with it. Chapter 2 therefore used to start holding chapter 1's
	// FZStage1/FZStage2, its 3 evidence pieces and its RedCard, which broke
	// the flow both ways:
	//   * FZGateTerminal saw "this gate's stage token is already carried"
	//     and closed itself without ever showing a menu -> no evidence,
	//   * the trial door was already unlocked (or, once the evidence count
	//     was stale at 3 while the card was gone, stayed locked forever
	//     because the crates refuse to hand out a 4th piece).
	// Everything chapter-scoped is cleared here, so each map starts from
	// zero and the door has to be earned again.
	//
	// Safe for savegames: the engine skips WorldLoaded for non-static
	// handlers when restoring a save (src/events.cpp), so a mid-chapter load
	// keeps the inventory the save was made with.
	private static void ClearChapterState(Actor mo)
	{
		mo.TakeInventory("FZEvidence", 3);
		mo.TakeInventory("BlueCard", 1);
		mo.TakeInventory("YellowCard", 1);
		mo.TakeInventory("RedCard", 1);
		mo.TakeInventory("FZStage1", 1);
		mo.TakeInventory("FZStage2", 1);
		mo.TakeInventory("FZStageC", 1);
		mo.TakeInventory("FZHidden", 1);
		mo.TakeInventory("FZStage3", 1);
		mo.TakeInventory("FZGateLock", 1);
		mo.TakeInventory("FZGateCool", 1);
		// stale banners must not survive the chapter change either
		mo.TakeInventory("FZMsg1", 1);
		mo.TakeInventory("FZMsg2", 1);
		mo.TakeInventory("FZMsg3", 1);
		// 语音限频的冷却：不清的话进第二章头几秒一句话都不会有
		mo.TakeInventory("FZVoiceSightCool", 1);
		mo.TakeInventory("FZVoicePainCool", 1);
		mo.TakeInventory("FZVoiceDeathCool", 1);
	}

	override void WorldLoaded(WorldEvent e)
	{
		// 章末卷宗的计数：换图清零，同图重开（阵亡）保留答题记录
		StatsReset(level.mapname);
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i] || players[i].mo == null) continue;
			let mo = players[i].mo;
			ClearChapterState(mo);
			CVar dbg = CVar.FindCVar("fz_bot");
			if (dbg != null && dbg.GetInt() == 1)
				Console.Printf("FZDBG: chapter reset %s ev=%d red=%d st1=%d st2=%d st3=%d",
					level.mapname, mo.CountInv("FZEvidence"),
					mo.CountInv("RedCard"), mo.CountInv("FZStage1"),
					mo.CountInv("FZStage2"), mo.CountInv("FZStage3"));
		}
	}

	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name == 'FZGateChoice') GateChoice(e.Player, e.Args[0], e.Args[1]);
		else if (e.Name == 'FZIntroDone') IntroDone(e.Player);
	}

	private void IntroDone(int pnum)
	{
		if (pnum < 0 || pnum >= MAXPLAYERS) return;
		let pl = players[pnum].mo;
		if (pl == null) return;
		pl.GiveInventory("FZIntroSeen", 1);
		FZAch.OnIntroDone(pl);
	}

	private void GateChoice(int pnum, int gid, int choice)
	{
		if (pnum < 0 || pnum >= MAXPLAYERS) return;
		let pl = players[pnum].mo;
		if (pl == null) return;

		// always release the lock so other gates can trigger, and cool the
		// terminal down so standing inside it doesn't instantly re-open
		pl.TakeInventory("FZGateLock", 1);
		pl.GiveInventory("FZGateCool", 1);

		// test seam: only prints when the automation cvar exists
		CVar dbg = CVar.FindCVar("fz_bot");
		if (dbg != null && dbg.GetInt() == 1)
			Console.Printf("FZDBG: gate %d choice %d ev=%d", gid, choice,
				pl.CountInv("FZEvidence"));

		if (choice < 0) return; // walked away, may retry (cool clears on next touch)

		NoteAnswer(gid, choice); // 卷宗结算：记首答结果

		if (choice == GateCorrect(gid))
		{
			FZAch.OnCorrect(pl);
			FZGallery.UnlockQuestion(pl, gid);
			FZRadioHandler.SayGlobal(FZRadioData.Correct(gid), 1);
			pl.A_StartSound("fz/gate_close", CHAN_AUTO);
			pl.GiveInventory(GateStage(gid), 1);
			pl.GiveInventory("ArmorBonus", 10); // 防骗盾 +10
			int kind = gid % 10;
			if (kind == 1) pl.GiveInventory("BlueCard", 1);
			else if (kind == 2) pl.GiveInventory("YellowCard", 1);
			else if (kind == 3) pl.GiveInventory("RedCard", 1);
			else pl.GiveInventory("ArmorBonus", 20); // hidden bonus
			if (dbg != null && dbg.GetInt() == 1)
				Console.Printf("FZDBG: cards blue=%d yellow=%d red=%d",
					pl.CountInv("BlueCard"), pl.CountInv("YellowCard"),
					pl.CountInv("RedCard"));
			FZEvidenceChain.Recheck(pl);
		}
		else
		{
			FZAch.OnWrong(pl);
			FZRadioHandler.SayGlobal(FZRadioData.Wrong(gid), 2);
			pl.A_StartSound("fz/alarm", CHAN_AUTO);
			pl.DamageMobj(null, null, GateDmg(gid), 'FZFraud');
			Ambush(pl, gid);
		}

		// Per-terminal bookkeeping, both branches: a correct answer retires
		// the terminal (done), and every answer puts it on cooldown so a
		// player standing inside it is not force-fed the menu again a tic
		// later (that used to chain-damage players to death and restart the
		// chapter). Walk out and back in to retry after mCool ticks.
		// Terminals share tid 3942; tid 0 is an empty iterator - never use it.
		let it = level.CreateActorIterator(3942);
		for (let a = it.Next(); a != null; a = it.Next())
		{
			let g = FZGateTerminal(a);
			if (g == null || g.GateId() != gid) continue;
			if (choice == GateCorrect(gid)) g.done = true;
			g.StartCool(FZGateTerminal.CoolTics());
		}
	}

	private void Ambush(Actor pl, int gid)
	{
		name t = GateAmb(gid);
		int count = GateAmbCount(gid);
		int baseang = random(0, 255);
		for (int i = 0; i < count; i++)
		{
			double dist = 128 + random(0, 48);
			double ang = baseang * 1.40625 + i * (360.0 / count);
			Vector3 pos = pl.Vec3Angle(dist, ang, 8.0);
			Actor.Spawn(t, pos, NO_REPLACE);
		}
	}

	override void WorldThingDied(WorldEvent e)
	{
		if (e.Thing == null) return;
		// 章节 Boss 被打倒：掉主谋证据。
		// 怪物已换成自制类（fz_actors.zs 里 FZChairman replaces BaronOfHell），
		// 类名不再叫 BaronOfHell，所以两个名字都要认；只删掉旧的判断会让
		// 结局永远不触发。
		if (e.Thing.bIsMonster && e.Thing.player == null)
		{
			Actor p = players[0].mo;
			if (p != null)
			{
				FZAch.OnKill(p);
				FZGallery.UnlockMonster(p, e.Thing.GetClassName());
			}
		}
		name cls = e.Thing.GetClassName();
		if (cls != 'BaronOfHell' && cls != 'FZChairman') return;
		// chapter boss downed: drop the master proof
		Actor.Spawn("FZMasterProof", e.Thing.Pos, NO_REPLACE);
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (playeringame[i] && players[i].mo != null) FZMsgItemBase.Push(players[i].mo, 902, 280);
		}
	}

	// ------------------------------------------------------- 出口把关 -----
	//
	// 出口开关原来谁按都能走：一路跑到最里面按下 SW1EXIT 就直接换关/结案，
	// 幕后主谋还活得好好的也没人拦（玩家实测："不需要打赢最终 boss 直接走
	// 到底好像也能通关"）。三章地图的出口都是 SW1EXIT 开关，所以在这里按一
	// 条线拦一道就够了，不用改地图。
	//
	// 判断用的是 Exit_Normal / Exit_Secret 而不是 UDMF 里写的 11：
	// 地图是 namespace = "ZDoomTranslated"，装载时走 xlat 翻译表，
	// wadsrc/static/xlat/base.txt 里 `11 = USE, Exit_Normal (0)` 会把
	// Line.special 改写成引擎内部编号（Exit_Normal = 243，Exit_Secret = 244）。
	// 照 UDMF 的 11 去比对，这个钩子一次都不会命中——这正是 tools/fz_ctl.py
	// 早就记过的那个坑（"matching special 52 from ZScript never fires"）。
	//
	// WorldLinePreActivated 是引擎里唯一能在"special 真正执行之前"否决激
	// 活的地方（src/playsim/p_spec.cpp：shouldactivate=false 直接 return
	// false，连 P_ExecuteSpecial 都不会调）。WorldLineActivated 只能旁观。
	//
	// 四种放行情形：
	//   1) 玩家已拿到 FZStage3（主谋证据）——正常通关路径；
	//   2) 本章地图里根本没有 Boss——bot 场景用 -nomonsters 起图，不认这条
	//      的话所有自动化都会永久卡在出口前；
	//   3) Boss 已经倒下（尸体还在，health <= 0）——证据掉在地上没捡也照样
	//      算打赢，不至于因为道具被怪尸顶飞就永久卡死；
	//   4) 不是出口线——其它开关线一概不干预。
	//
	// 统计是"按下那一刻"实时的，不在 WorldLoaded 里存快照。存快照看着便宜，
	// 但装载期和"东西已经生成完"之间的先后顺序、以及运行中再刷出来的 Boss
	// （summon、复活）都会让它立刻失真，而这处代码一帧最多跑一次，不值得省。
	private void CountBosses(out int total, out int alive)
	{
		total = 0;
		alive = 0;
		// FZChairman replaces BaronOfHell，所以按父类名字迭代能把自制
		// Boss 一并捞到（ThinkerIterator 认子类）。
		let it = ThinkerIterator.Create("BaronOfHell");
		for (let t = it.Next(); t != null; t = it.Next())
		{
			let b = BaronOfHell(t);
			if (b == null) continue;
			total++;
			if (b.health > 0) alive++;
		}
	}

	override void WorldLinePreActivated(WorldEvent e)
	{
		let mo = e.Thing;
		if (mo == null || mo.player == null) return;
		let ln = e.ActivatedLine;
		if (ln == null) return;
		if (ln.special != Exit_Normal && ln.special != Exit_Secret) return;
		if (mo.CountInv("FZStage3") > 0)
		{
			Snapshot(mo, 0, 0);   // 已结案，放行
			FinishChapter(mo);
			return;
		}
		int total, alive;
		CountBosses(total, alive);
		if (total == 0 || alive == 0)
		{
			// 放行（本章没有 Boss / Boss 已倒）：先把结算页要用的数字定格下来，
			// 换图之后玩家的物品栏就查不到了。
			Snapshot(mo, total, alive);
			FinishChapter(mo);
			return;
		}
		e.ShouldActivate = false;
		FZRadioHandler.SayGlobal(1403, 1);
		FZMsgItemBase.Push(mo, 906, 220);
		mo.A_StartSound("fz/alarm", CHAN_AUTO);
		// test seam: 只有自动化开了 fz_bot 才打印，正常游玩不刷日志。
		CVar dbg = CVar.FindCVar("fz_bot");
		if (dbg != null && dbg.GetInt() == 1)
			Console.Printf("FZDBG: exit blocked map=%s st3=%d boss=%d/%d",
				level.mapname, mo.CountInv("FZStage3"), alive, total);
	}

	// 出口放行一次就把本章的成就结算掉；重复触发由 FZAch 的位掩码去重。
	private void FinishChapter(Actor mo)
	{
		int ch = 0;
		if (level.mapname == "FZ01") ch = 1;
		else if (level.mapname == "FZ02") ch = 2;
		else if (level.mapname == "FZ03") ch = 3;
		if (ch > 0)
		{
			FZAch.OnChapterExit(mo, ch);
			FZGallery.UnlockChar(ch);
			FZRadioHandler.SayGlobal(1421, 0);
		}
	}

	void QueueAch(int id)
	{
		if (AchN >= 16) return;
		AchQ[AchN++] = id;
	}

	private void TickAchQueue()
	{
		if (AchDelay > 0)
		{
			AchDelay--;
			return;
		}
		if (AchN <= 0) return;
		int id = AchQ[0];
		for (int i = 0; i < AchN - 1; i++) AchQ[i] = AchQ[i + 1];
		AchN--;
		AchDelay = 3 * TICRATE + 10;
		for (int i = 0; i < MAXPLAYERS; i++)
			if (playeringame[i] && players[i].mo != null)
				FZAchPopupBase.Push(players[i].mo, id);
	}

	override void WorldTick()
	{
		TickAchQueue();
		// 背包扫描不用每 tic 做；一秒一次足够把持有的武器/道具点亮。
		mScanTicks++;
		if (mScanTicks % 35 != 0) return;
		for (int i = 0; i < MAXPLAYERS; i++)
			if (playeringame[i] && players[i].mo != null)
				FZGallery.Scan(players[i].mo);
	}

	override void PlayerDied(PlayerEvent e)
	{
		// make sure a stuck lock can't wedge the gate system after respawn
		if (players[e.PlayerNumber].mo != null) players[e.PlayerNumber].mo.TakeInventory("FZGateLock", 1);
		// 卷宗结算：阵亡记一次（同图重开不清零，换图才清）
		StDeaths++;
	}
}

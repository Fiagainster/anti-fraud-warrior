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
	int correct; // 语义编号：所有题的正确答案都是 0

	String OptText(int semantic)
	{
		if (semantic == 1) return optB;
		if (semantic == 2) return optC;
		return optA;
	}
}

class FZGateData
{
	// Explicit progress-token table. Do NOT go back to `gid % 10`: 45/46/47
	// all land on 5/6/7, and the old default branch made them borrow the
	// hidden-question token FZHidden. A player who answered gate 44 then saw
	// all three boss-room terminals close themselves, the boss stayed
	// invulnerable forever and the finale could not be finished.
	static name Need(int gid)
	{
		switch (gid)
		{
			case 11: case 21: case 31: case 41: return 'FZStage1';
			case 12: case 22: case 32: case 42: return 'FZStage2';
			case 13: case 23: case 33: case 43: return 'FZStageC';
			case 14: case 24: case 34: case 44: return 'FZHidden';
			case 45: return 'FZShield1';
			case 46: return 'FZShield2';
			case 47: return 'FZShield3';
		}
		return '';
	}

	// Which boss phase must be active for this terminal to respond. Only the
	// three boss-room shield terminals are phase-gated; every other gate is
	// always live (its progress token is enough).
	static name PhaseNeed(int gid)
	{
		switch (gid)
		{
			case 45: return 'FZPhase1';
			case 46: return 'FZPhase2';
			case 47: return 'FZPhase3';
		}
		return '';
	}
	// All fzfont-drawn text lives here; keep lines short enough to wrap well.
	// One-line principle per gate, used by the chapter dossier. This is the
	// "why" that used to live only in a 5-second radio line; the recap now
	// keeps it on the page so a player who got it right still learns why.
	static String Principle(int gid)
	{
		switch (gid)
		{
			case 11: return "先给甜头再让你垫付，垫出去的钱就是他的本金；刷单返利都是诈骗。";
			case 12: return "共享屏幕等于把短信验证码递过去；挂断、拉黑、举报。";
			case 13: return "已经被骗就停手：保留聊天/转账记录，拨 110 报案；解冻金是二次诈骗。";
			case 14: return "群里的收益截图多是托儿；退出群并举报。";
			case 21: return "脱离平台私下转账就失去担保；只走官方交易。";
			case 22: return "钓鱼信号：陌生短链接 + 索要账号密码“验证资格”；官方活动不会私聊要密码。";
			case 23: return "客服无权起诉父母；退出、告诉家长，必要时报警。";
			case 24: return "出借收款码或银行卡走流水就是跑分，可能涉嫌帮信罪。";
			case 31: return "公检法没有安全账户，也不会电话办案；挂断拨 96110。";
			case 32: return "“涉密、不许告诉家人”是怕你被劝醒；告诉家人就是反诈第一步。";
			case 33: return "能报出身份证号不等于他是警察；挂断拨 96110。";
			case 34: return "现金/黄金一旦寄出很难追回；立刻取消订单并报警，不要先送一半。";
			case 41: return "充钱做推流任务就是刷单返利；别充，退出。";
			case 42: return "出借银行卡走流水可能构成帮信罪；别做。";
			case 43: return "视频里的警服和通缉令都可以伪造；挂断拨 96110。";
			case 44: return "境外高薪客服多半是诈骗窝点招工；别去。";
			case 45: return "“再投一笔就能提现”是最后一刀；停止转账，报警。";
			case 46: return "共享屏幕一分钟就够把全部钱转走；挂断拉黑。";
			case 47: return "逮捕令可以伪造，安全账户不存在；挂断拨 96110。";
		}
		return "";
	}

	// 题型：行动 / 识别 / 处置。用来区分“该怎么做”“哪句话露馅”
	// “已经被骗第一步做什么”，避免 19 道题都退化成“选最像拒绝的那项”。
	static String Kind(int gid)
	{
		switch (gid)
		{
			case 12: case 14: case 22: case 24: case 33: return "识别";
			case 13: case 34: case 45: case 46: return "处置";
		}
		return "行动";
	}

	// 每个选项一句“为什么对/错”。semantic 与 FZGateDef 的 optA/optB/optC
	// 一致（0=正确项，1/2=错误项）；卷宗/图鉴可复用，不必另写文案。
	static String Why(int gid, int semantic)
	{
		switch (gid)
		{
			case 11:
				if (semantic == 1) return "垫付 299 就是主动把本金交给对方。";
				if (semantic == 2) return "只做小额单也会被继续引导垫付，没有安全的小单。";
				return "拒绝垫付并举报，骗子拿不到你的本金。";
			case 12:
				if (semantic == 1) return "报出订单号/姓名不等于对方是客服；信息可能早已泄露。";
				if (semantic == 2) return "正规退款原路返回，不需要下载会议 APP 或共享屏幕。";
				return "下载会议 APP + 共享屏幕，是冒充客服最典型的取码信号。";
			case 13:
				if (semantic == 1) return "再交 3000 只会继续被加码，本金也提不出来。";
				if (semantic == 2) return "先交 1000 也是继续给骗子钱，止付要立刻做。";
				return "停手、留证据、拨 110 报案，才有止付和追回的可能。";
			case 14:
				if (semantic == 1) return "跟投只会扩大损失，截图本身就是鱼饵。";
				if (semantic == 2) return "观察几天也改变不了它是诈骗群，退出举报才是止损。";
				return "群内晒单多是托，收益截图可以伪造。";
			case 21:
				if (semantic == 1) return "私下转账后对方可以直接拉黑，没有平台可追。";
				if (semantic == 2) return "定金同样没有担保，转出去就可能拿不回。";
				return "平台担保交易才有追索和售后。";
			case 22:
				if (semantic == 1) return "配色、logo 都可以仿，像官方不等于官方。";
				if (semantic == 2) return "“仅限今天”是制造紧迫感的话术，不是可信证据。";
				return "陌生短链接 + 索要账号密码“验证资格”，就是钓鱼的核心信号。";
			case 23:
				if (semantic == 1) return "客服无权起诉父母，照做只会把家长信息也交出去。";
				if (semantic == 2) return "只填姓名也会被继续索要身份证、银行卡。";
				return "退出、告诉家长并举报，客服的恐吓就失效了。";
			case 24:
				if (semantic == 1) return "做几天也是替诈骗团伙走流水，可能构成帮信罪。";
				if (semantic == 2) return "小额流水同样会被追责，不能用金额大小自我安慰。";
				return "出借收款码/银行卡走流水就是跑分，可能构成帮信罪。";
			case 31:
				if (semantic == 1) return "公检法没有安全账户，转账就是被骗。";
				if (semantic == 2) return "转一分也是转，安全账户不存在。";
				return "挂断并拨 96110 核实，是唯一安全的动作。";
			case 32:
				if (semantic == 1) return "共享屏幕会泄露短信验证码，下载 APP 本身也可能被控。";
				if (semantic == 2) return "下载但不共享仍可能被诱导授权，别下载。";
				return "真警察不会电话办案，更不会让你下载 APP、共享屏幕、瞒家人。";
			case 33:
				if (semantic == 1) return "通缉令可以伪造，转账就是被骗。";
				if (semantic == 2) return "转一小部分也是转，对方会继续加码。";
				return "能报出身份证号不等于他是警察；挂断拨 96110。";
			case 34:
				if (semantic == 1) return "现金一旦送走很难追回，司机走了就晚了。";
				if (semantic == 2) return "先送一半也追不回，必须立刻取消订单。";
				return "立刻取消订单、保留证据、拨 110/96110。";
			case 41:
				if (semantic == 1) return "充 3000 会被继续要求“做任务”，返利拿不回来。";
				if (semantic == 2) return "300 试水也会被加码，推流任务就是刷单返利。";
				return "退出刷单群，别用自己的钱去垫。";
			case 42:
				if (semantic == 1) return "只借一张卡也是出借银行卡，可能构成帮信罪。";
				if (semantic == 2) return "做一天也是走流水，法律风险不会因为时间短而消失。";
				return "拒绝出借银行卡/收款码，别做帮信工具。";
			case 43:
				if (semantic == 1) return "转账就是被骗，视频里的警服和通缉令都可以伪造。";
				if (semantic == 2) return "转一半也是转，安全账户不存在。";
				return "挂断，拨 96110 核实。";
			case 44:
				if (semantic == 1) return "加微信问清楚也会被话术套住，境外高薪客服多半是窝点招工。";
				if (semantic == 2) return "办护照去看看可能就回不来，别拿人身安全赌。";
				return "拒绝境外高薪客服，别去。";
			case 45:
				if (semantic == 1) return "再投一笔只会越陷越深，提现是假的。";
				if (semantic == 2) return "投一半也是投，骗子会继续要“保证金”。";
				return "停止转账，保留证据，报警。";
			case 46:
				if (semantic == 1) return "共享屏幕会泄露验证码，钱可能被全部转走。";
				if (semantic == 2) return "一分钟也够把验证码和余额看光。";
				return "挂断，拉黑举报；不要下载会议 APP。";
			case 47:
				if (semantic == 1) return "转账就是被骗，逮捕令可以伪造。";
				if (semantic == 2) return "转一小部分也是转，安全账户不存在。";
				return "挂断，拨 96110。";
		}
		return "";
	}

	static FZGateDef Get(int id)
	{
		let d = new("FZGateDef");
		switch (id)
		{
			case 11:
				d.title = "刷单深渊 · 抉择一";
				d.scenario = "群主：新手单 29 返 35，已到账。\n现在垫付 299，十分钟返 380。";
				d.optA = "拒绝垫付，举报该群";
				d.optB = "垫付 299，抢下大单";
				d.optC = "先垫 29 元试试水";
				d.correct = 0;
				break;
			case 12:
				d.title = "刷单深渊 · 抉择二";
				// 识别题：选项是"骗局信号"，不是行动。压缩题干时把问句删了，
				// 玩家只看到两句陈述 + 三个信号片段，不知道在问什么 → 补回。
				d.scenario = "“客服”称系统卡单：\n装会议 APP 共享屏幕就退款。\n哪一句是冒充客服的取码信号？";
				d.optA = "要你装会议 APP 共享屏幕";
				d.optB = "能报出你的订单和姓名";
				d.optC = "退款走平台原路返回";
				d.correct = 0;
				break;
			case 21:
				d.title = "装备黑市 · 抉择一";
				d.scenario = "卖家：皮肤 80，平台抽成 15%。\n加微信直转，再便宜 50，秒发货。";
				d.optA = "只走官方担保交易";
				d.optB = "加微信直接转账";
				d.optC = "先转一半定金，收货再补";
				d.correct = 0;
				break;
			case 22:
				d.title = "装备黑市 · 抉择二";
				d.scenario = "群里弹出“周年庆 3 折皮肤”链接，\n要你输入账号密码“验证资格”。\n哪一处最像钓鱼？";
				d.optA = "陌生短链接还要账号密码";
				d.optB = "页面配色和官方一模一样";
				d.optC = "活动写着“仅限今天”";
				d.correct = 0;
				break;
			case 31:
				d.title = "警服幻影 · 抉择一";
				d.scenario = "“王警官”来电：你涉嫌洗钱，\n把生活费转入安全账户配合清查。";
				d.optA = "挂断，拨 96110 核实";
				d.optB = "转账到安全账户";
				d.optC = "先转一半表示配合";
				d.correct = 0;
				break;
			case 32:
				d.title = "警服幻影 · 抉择二";
				d.scenario = "对方发来“公安协查 APP”：\n共享屏幕取证，还不许告诉家人。";
				d.optA = "识破话术，先告诉家人";
				d.optB = "下载 APP 配合取证";
				d.optC = "下载 APP 但不共享屏幕";
				d.correct = 0;
				break;
			case 13:
				d.title = "刷单深渊 · 解冻金";
				d.scenario = "盈利 3000 提现失败：账户冻结。\n已交 500 解冻金，还要再交 3000。";
				d.optA = "停手留证据，拨 110 报案";
				d.optB = "再交 3000，本金一起提";
				d.optC = "先交 1000 表诚意";
				d.correct = 0;
				break;
			case 14:
				d.title = "隐藏 · 收益截图";
				d.scenario = "群里不停晒到账截图：今天又提现 800。\n群主私聊：名额有限，先到先得。";
				d.optA = "截图是托儿，退出举报";
				d.optB = "跟着群主再投一笔";
				d.optC = "先观察几天再说";
				d.correct = 0;
				break;
			case 23:
				d.title = "装备黑市 · 家长实名";
				d.scenario = "领“免费皮肤”要先做家长实名，\n否则平台起诉你父母。";
				d.optA = "退出，告诉家长并举报";
				d.optB = "按客服要求做家长实名";
				d.optC = "只填家长姓名，不填证件";
				d.correct = 0;
				break;
			case 24:
				d.title = "隐藏 · 代收款";
				d.scenario = "兼职：借你的收款码代收货款，\n日结 500，不用你垫钱。";
				d.optA = "拒绝：跑分，涉嫌帮信罪";
				d.optB = "只做几天，赚点零花";
				d.optC = "只收小额，应该没事";
				d.correct = 0;
				break;
			case 33:
				d.title = "警服幻影 · 通缉令";
				d.scenario = "“警官”发来带公章的通缉令，\n还能报出你的姓名和身份证号。";
				d.optA = "挂断，拨 96110 核实";
				d.optB = "按对方要求转账清查";
				d.optC = "先转一小部分证明清白";
				d.correct = 0;
				break;
			case 34:
				d.title = "隐藏 · 现金快递";
				d.scenario = "5 万元现金已装进箱子，网约车在路上，\n对方催你“验资后原路退回”。";
				d.optA = "取消订单，拨 110 报案";
				d.optB = "按对方要求让司机送走";
				d.optC = "先送一半，剩下的等验资";
				d.correct = 0;
				break;
			case 41:
				d.title = "终局 · 引流护盾";
				d.scenario = "点赞返利群：充 3000 做推流任务，\n每天返 300，三天回本。";
				d.optA = "退出：刷单返利都是诈骗";
				d.optB = "充 3000，先拿到返利";
				d.optC = "先充 300 试水";
				d.correct = 0;
				break;
			case 42:
				d.title = "终局 · 控局护盾";
				d.scenario = "兼职广告：出借银行卡走流水，\n日结 500，不用你垫钱。";
				d.optA = "拒绝：出借银行卡就是跑分";
				d.optB = "只借一张卡赚零花";
				d.optC = "先做一天看看";
				d.correct = 0;
				break;
			case 43:
				d.title = "终局 · 困兽护盾";
				d.scenario = "视频里的人穿着警服，出示警官证、\n通缉令，要你配合资金清查。";
				d.optA = "挂断，拨 96110 核实";
				d.optB = "按视频要求转账";
				d.optC = "先转一半证明清白";
				d.correct = 0;
				break;
			case 44:
				d.title = "隐藏 · 境外高薪";
				d.scenario = "“境外客服，包机票食宿，\n月入三万，只要会打字。”";
				d.optA = "拒绝，这是诈骗窝点招工";
				d.optB = "先加微信问清楚";
				d.optC = "办护照，去看看";
				d.correct = 0;
				break;
			case 45:
				d.title = "终局 · 护盾一";
				d.scenario = "群主：再投一笔，\n把之前的本金一起提出来。";
				d.optA = "停止转账，拨 110 报案";
				d.optB = "再投一笔拿回本金";
				d.optC = "先投一半试试";
				d.correct = 0;
				break;
			case 46:
				d.title = "终局 · 护盾二";
				d.scenario = "“客服”让你下载会议 APP，\n共享屏幕“指导退款”。";
				d.optA = "挂断，拉黑举报";
				d.optB = "下载并共享屏幕";
				d.optC = "只共享一分钟";
				d.correct = 0;
				break;
			case 47:
				d.title = "终局 · 护盾三";
				d.scenario = "对方发来“逮捕令”，\n要你把钱转到“安全账户”。";
				d.optA = "挂断，拨 96110";
				d.optB = "转账到安全账户";
				d.optC = "先转一小部分";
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

	// 中上部白字横幅（简报/提示/识破/正确）已随 FZMsgItemBase 一起删除：
	// 周队无线电负责引导，拾取反馈靠音效和 HUD 数字，别再往这里加回文本。
}

// ------------------------------------------------------------- menu -----

class FZChoiceMenu : Menu
{
	int mGateId;
	int mSelection;   // 屏幕上的第几行（0..2）
	int mOrder[3];    // 屏幕第 i 行显示的是第几个语义选项
	bool mCommitted;
	bool mSent;
	int mResolved;
	int mHoldTicks;
	// Test seam: the in-engine auto-answer sets this on the one MenuEvent
	// call it makes, so the driver's blind periodic Enter cannot race it and
	// submit whichever option the random starting cursor happened to sit on.
	bool mAutoCommit;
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
		mSent = false;
		mResolved = -2;
		mHoldTicks = 0;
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

	// W/S 也走这里：OnUIEvent / OnInputEvent 把 W/S 映射成上下移动，
	// 这样左手不用离开 WASD 就能答题。
	void MoveSelection(int delta)
	{
		mSelection = (mSelection + delta + 3) % 3;
		MenuSound("menu/cursor");
	}

	// W/S 不是 MKEY_Up/Down，而是以 GUI 字符事件送到 OnUIEvent。
	// 这里直接吃掉 W/S 并移动光标；A/D/回车/ESC 仍走原逻辑。
	override bool OnUIEvent(UIEvent ev)
	{
		if (ev.Type == UIEvent.Type_KeyDown || ev.Type == UIEvent.Type_KeyRepeat)
		{
			int c = ev.KeyChar;
			String k = ev.KeyString;
			if (c == 119 || c == 87 || k.CompareNoCase("w") == 0)
			{
				MoveSelection(-1);
				return true;
			}
			if (c == 115 || c == 83 || k.CompareNoCase("s") == 0)
			{
				MoveSelection(1);
				return true;
			}
		}
		return Super.OnUIEvent(ev);
	}

	// Some SDL keyboard paths deliver raw EV_KeyDown instead of GUI chars.
	// Keep the same W/S mapping here as a second entry point.
	override bool OnInputEvent(InputEvent ev)
	{
		if (ev.Type == InputEvent.Type_KeyDown)
		{
			if (ev.KeyScan == 0x11) { MoveSelection(-1); return true; } // W
			if (ev.KeyScan == 0x1F) { MoveSelection(1); return true; }  // S
		}
		return Super.OnInputEvent(ev);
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

		// 最终 Boss 的护盾题：按回车后先留在这张面板上看结果。
		// 菜单期间世界暂停，所以 Boss 和阶段随从不会趁读结果偷袭。
		if (mCommitted && mResolved >= 0)
		{
			int chosen = mOrder[mResolved];
			bool ok = chosen == mDef.correct;
			double fy = hintY - 76;
			DrawVText(mFont, Font.CR_UNTRANSLATED, 40, fy,
				"你选了：" .. mDef.OptText(chosen), 0.9, vh);
			if (ok)
			{
				DrawVText(mGreenFont(), Font.CR_UNTRANSLATED, 40, fy + 24,
					"判断正确：护盾已破，趁硬直输出。", 0.9, vh);
			}
			else
			{
				DrawVText(mRedFont(), Font.CR_UNTRANSLATED, 40, fy + 22,
					"判断有误：伏兵已出动，Boss 仍在停火。", 0.9, vh);
				DrawVText(mFont, Font.CR_UNTRANSLATED, 40, fy + 45,
					"正确答案：" .. mDef.OptText(mDef.correct), 0.9, vh);
			}
			String wait = "清掉伏兵，走开再回来，答对才能破盾";
			int ww = mFont.StringWidth(wait);
			DrawVText(mGrayFont(), Font.CR_UNTRANSLATED, cx - ww / 2.0,
				hintY, wait, 1.0, vh);
			return;
		}

		y = hintY - optBlock;
		double sx = double(screen.GetWidth()) / MenuW();
		double sy = double(screen.GetHeight()) / double(vh);
		double numX = 44;
		double optX = numX + 34;
		for (int i = 0; i < 3; i++)
		{
			bool sel = (mSelection == i);
			String num = String.Format("[%d]", i + 1);
			String opt = mDef.OptText(mOrder[i]);
			Font f;
			if (sel) f = "fzfont_green";
			else f = "fzfont_gray";
			if (sel)
			{
				// 固定编号列 + 选中底色：三行选项共享左边界，眼睛不用来回找起点。
				screen.Dim(0xff0a1a20, 0.72, 12 * sx, (y - 3) * sy,
					376 * sx, (fh + 6) * sy);
				screen.Dim(0xff00c8a0, 0.9, 12 * sx, (y - 3) * sy,
					2 * sx, (fh + 6) * sy);
			}
			DrawVText(f, Font.CR_UNTRANSLATED, numX, y, num, 1.0, vh);
			DrawVText(f, Font.CR_UNTRANSLATED, optX, y, opt, 1.0, vh);
			if (sel && (Menu.MenuTime() % 8) < 6)
			{
				DrawVText(mFont, Font.CR_UNTRANSLATED, numX - 14, y, ">", 1.0, vh);
			}
			y += fh + 5;
		}

		String hint = "[W/S 或 ↑/↓] 选择   [回车] 确认   [ESC] 走开";
		int hw = mFont.StringWidth(hint);
		DrawVText(mFont, Font.CR_UNTRANSLATED, cx - hw / 2.0, hintY, hint, 1.0, vh);
	}

	private Font mGreenFont() { return "fzfont_green"; }
	private Font mRedFont() { return "fzfont_red"; }
	private Font mGrayFont() { return "fzfont_gray"; }

	private void Commit(int choice)
	{
		if (mCommitted) return;
		mCommitted = true;
		mResolved = choice;
		mHoldTicks = 0;
		if (choice >= 0 && mGateId >= 45 && mGateId <= 47)
		{
			// 1.2 秒左右留在面板里看结果；Ticker 再真正提交。
			mHoldTicks = 42;
			return;
		}
		SendCommit();
	}

	private void SendCommit()
	{
		if (mSent) return;
		mSent = true;
		if (mResolved < 0)
		{
			EventHandler.SendNetworkEvent('FZGateChoice', mGateId, -1);
		}
		else
		{
			// 发出去的是语义编号（0 = 正确项），不是屏幕行号
			EventHandler.SendNetworkEvent('FZGateChoice', mGateId, mOrder[mResolved]);
		}
		Close();
	}

	override void Ticker()
	{
		Super.Ticker();
		if (!mCommitted || mSent || mHoldTicks <= 0) return;
		mHoldTicks--;
		if (mHoldTicks == 0) SendCommit();
	}

	override bool MenuEvent(int mkey, bool fromcontroller)
	{
		if (mCommitted) return true;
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
				{
					CVar ans = CVar.FindCVar("fz_autoanswer");
					if (!mAutoCommit && ans != null && ans.GetInt() != 0)
						return true; // auto-answer mode owns choice commits
				}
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
		// 只支持键盘；把鼠标事件吞掉，避免基类在自定义菜单上做鼠标命中测试。
		return true;
	}
}

// ------------------------------------------------------ play outcomes --

class FZPlayEvents : EventHandler
{
	bool mEasyStart;
	// 终章升降台防跌落：0=不在车上, 1/2/3=A/B/C车台。上一次仍在车台时
	// 记录，下一tick若越过下层开放边沿、车台又高于下层，就送回车内。
	int mRideMode[MAXPLAYERS];
	// 最低难度（Skill 0，见习反诈员）。只影响这一档：伤害减半、普通怪
	// 血量 70%、答错伏击只来 1 只、缓慢回血；其他四档保持原样。
	static bool IsEasy()
	{
		CVar sk = CVar.FindCVar("skill");
		return sk != null && sk.GetInt() <= 0;
	}
	// Internal line specials after ZDoomTranslated xlat:
	//   33 (D1 red door) -> Door_LockedRaise (13)
	//   lock arg = RCard(1) | CardIsSkull(128)
	// Keep these as named constants so the evidence check does not compare
	// the UDMF number 33 (which never appears in Line.special at runtime).
	const FZ_LINE_DOOR_LOCKED_RAISE = 13;
	const FZ_LINE_LOCK_RED_CARD = 129;

	// ---- 章末卷宗计数 -------------------------------------------------
	// UZDoom 5.0.3 的 ZScript 只允许静态函数，class 里的 static 变量会
	// 在编译期直接报 "static not allowed"（第一版卷宗页就是栽在这里）。
	// 计数因此放在事件处理器实例上：它注册在 gameinfo 的 eventhandlers
	// 里，整局持久、跨图不重建，卷宗页通过 EventHandler.Find 来读。
	// FirstTry[gid]：0 = 还没碰过，1 = 第一次就答对，2 = 第一次答错
	int StFirstTry[64];
	int StWrongN[64];
	int StWrongChoice[64];
	// 后来有没有答对（错过后重答也算）；卷宗复盘用
	bool StSolved[64];
	int StDeaths;
	// 按下出口那一刻的快照（结算页里玩家的物品栏已经不可用）
	int StEvAtExit;
	bool StBossDown;
	// 本章在一页点评上要用的数字，统一在出口瞬间定格，UI 只读快照。
	int StScore;
	String StRating;
	int StKills;
	int StKillTotal;
	int StTimeSecs;
	String StLastMap;
	// 本周目累计结果：换图前累计，供终章出口后的“全案结案点评”使用。
	// NewGame 清零；阵亡重开同一张图不会重复累计（DoneMask 去重）。
	int StRunMainFirst;
	int StRunHiddenSeen;
	int StRunHiddenFirst;
	int StRunShieldFirst;
	int StRunWrongRecog;
	int StRunWrongAction;
	int StRunDoneMask;
	int mScanTicks;
	// 第一章 P1 环境音调度：35 tic 扫描里轮询，不依赖墙面环境声类型。
	int mAmbTicks;
	int mChatTick;
	bool mAmbB;
	bool mAmbC;
	// Live boss bar for the HUD (ui scope reads the clearscope getters below).
	int StBossHP;
	int StBossMax;
	String StBossName;
	bool StBossLive;
	int StBossPhase;
	bool StBossSealed;
	// 织网人破盾后的 3 秒输出窗口（tic，ui 清屏时换算成 0.1 秒显示）。
	// 只用于 HUD 倒计时，不参与任何战斗判定；判定仍在 FZWeaver.mStun。
	int StBossStunTics;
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
		StScore = 0;
		StRating = "";
		StKills = 0;
		StKillTotal = 0;
		StTimeSecs = 0;
		if (StLastMap.CompareNoCase(mapname) == 0) return;
		for (int i = 0; i < 64; i++)
		{
			StFirstTry[i] = 0;
			StWrongN[i] = 0;
			StWrongChoice[i] = 0;
			StSolved[i] = false;
		}
		StDeaths = 0;
		StLastMap = mapname;
	}

	override void NewGame()
	{
		CVar dbgNew = CVar.FindCVar("fz_bot");
		if (dbgNew != null && dbgNew.GetInt() == 1)
			Console.Printf("FZDBG: NewGame reset run totals");
		StEvAtExit = 0;
		StBossDown = false;
		StScore = 0;
		StRating = "";
		StKills = 0;
		StKillTotal = 0;
		StTimeSecs = 0;
		StRunMainFirst = 0;
		StRunHiddenSeen = 0;
		StRunHiddenFirst = 0;
		StRunShieldFirst = 0;
		StRunWrongRecog = 0;
		StRunWrongAction = 0;
		StRunDoneMask = 0;
		SaveRunTotals();
		for (int i = 0; i < 64; i++)
		{
			StFirstTry[i] = 0;
			StWrongN[i] = 0;
			StWrongChoice[i] = 0;
			StSolved[i] = false;
		}
		StDeaths = 0;
		StLastMap = "";
	}

	// EventHandler 的普通字段不是跨图存档：每进一张新图，引擎会创建新
	// 的 FZPlayEvents。全案累计必须落到 server CVar（与成就/进度同一
	// 存档机制），NewGame 才清零；每章离图写回，进图读回。
	private void SaveRunTotals()
	{
		CVar c;
		c = CVar.FindCVar("fz_run_mask"); if (c != null) c.SetInt(StRunDoneMask);
		c = CVar.FindCVar("fz_run_main"); if (c != null) c.SetInt(StRunMainFirst);
		c = CVar.FindCVar("fz_run_hidden_seen"); if (c != null) c.SetInt(StRunHiddenSeen);
		c = CVar.FindCVar("fz_run_hidden_first"); if (c != null) c.SetInt(StRunHiddenFirst);
		c = CVar.FindCVar("fz_run_shield_first"); if (c != null) c.SetInt(StRunShieldFirst);
		c = CVar.FindCVar("fz_run_wrong_recog"); if (c != null) c.SetInt(StRunWrongRecog);
		c = CVar.FindCVar("fz_run_wrong_action"); if (c != null) c.SetInt(StRunWrongAction);
		CVar.SaveConfig();
	}

	private void LoadRunTotals()
	{
		CVar c;
		c = CVar.FindCVar("fz_run_mask"); StRunDoneMask = c == null ? 0 : c.GetInt();
		c = CVar.FindCVar("fz_run_main"); StRunMainFirst = c == null ? 0 : c.GetInt();
		c = CVar.FindCVar("fz_run_hidden_seen"); StRunHiddenSeen = c == null ? 0 : c.GetInt();
		c = CVar.FindCVar("fz_run_hidden_first"); StRunHiddenFirst = c == null ? 0 : c.GetInt();
		c = CVar.FindCVar("fz_run_shield_first"); StRunShieldFirst = c == null ? 0 : c.GetInt();
		c = CVar.FindCVar("fz_run_wrong_recog"); StRunWrongRecog = c == null ? 0 : c.GetInt();
		c = CVar.FindCVar("fz_run_wrong_action"); StRunWrongAction = c == null ? 0 : c.GetInt();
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

	clearscope int WrongChoiceOf(int gid)
	{
		if (gid < 0 || gid >= 64) return 0;
		return StWrongChoice[gid];
	}

	clearscope int EvAtExit() { return StEvAtExit; }
	clearscope bool BossDown() { return StBossDown; }
	clearscope int Deaths() { return StDeaths; }
	clearscope String LastMap() { return StLastMap; }
	clearscope int Score() { return StScore; }
	clearscope String Rating() { return StRating; }
	clearscope int Kills() { return StKills; }
	clearscope int KillTotal() { return StKillTotal; }
	clearscope int TimeSecs() { return StTimeSecs; }
	clearscope int RunMainFirst() { return StRunMainFirst; }
	clearscope int RunHiddenSeen() { return StRunHiddenSeen; }
	clearscope int RunHiddenFirst() { return StRunHiddenFirst; }
	clearscope int RunShieldFirst() { return StRunShieldFirst; }
	clearscope int RunWrongRecog() { return StRunWrongRecog; }
	clearscope int RunWrongAction() { return StRunWrongAction; }
	clearscope int RunDoneMask() { return StRunDoneMask; }
	clearscope int BossHP() { return StBossHP; }
	clearscope int BossMax() { return StBossMax; }
	clearscope String BossName() { return StBossName; }
	clearscope bool BossLive() { return StBossLive; }
	clearscope int BossPhase() { return StBossPhase; }
	clearscope bool BossSealed() { return StBossSealed; }
	clearscope int BossStunTics() { return StBossStunTics; }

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
			if (StFirstTry[gid] == 0)
			{
				StFirstTry[gid] = 2;
				StWrongChoice[gid] = choice;
			}
			StWrongN[gid]++;
		}
	}

	// 出口放行时调一次
	void Snapshot(Actor mo, int bossTotal, int bossAlive)
	{
		if (mo == null) return;
		StEvAtExit = mo.CountInv("FZEvidence");
		StBossDown = mo.CountInv("FZStage3") > 0 || (bossTotal > 0 && bossAlive == 0);
		int ch = 0;
		if (level.mapname == "FZ01") ch = 1;
		else if (level.mapname == "FZ02") ch = 2;
		else if (level.mapname == "FZ03") ch = 3;
		else if (level.mapname == "FZ04") ch = 4;
		if (ch == 0) return;

		// 一页点评的评分快照：公式仍是 0–100 的旧口径，只是从 StatusScreen
		// 移到离图前计算，终章自定义结案菜单也能读到同一份结果。
		int g1 = ch * 10 + 1;
		int g2 = ch * 10 + 2;
		int g3 = ch * 10 + 3;
		int g4 = ch * 10 + 4;
		int first = (FirstOf(g1) == 1 ? 1 : 0)
			+ (FirstOf(g2) == 1 ? 1 : 0)
			+ (FirstOf(g3) == 1 ? 1 : 0);
		int hidden = FirstOf(g4) == 1 ? 1 : 0;
		int retried = (SolvedOf(g1) && FirstOf(g1) != 1 ? 1 : 0)
			+ (SolvedOf(g2) && FirstOf(g2) != 1 ? 1 : 0)
			+ (SolvedOf(g3) && FirstOf(g3) != 1 ? 1 : 0);
		int wrong = WrongOf(g1) + WrongOf(g2) + WrongOf(g3) + WrongOf(g4);
		int killScore = 0;
		StKills = level.killed_monsters;
		StKillTotal = level.total_monsters;
		if (StKillTotal > 0)
			killScore = clamp((15 * StKills) / StKillTotal, 0, 15);
		int score = 20 * first + 10 * retried + 5 * StEvAtExit + killScore
			+ (hidden ? 10 : 0) - 3 * wrong - 5 * StDeaths;
		StScore = clamp(score, 0, 100);
		if (StScore >= 90) StRating = "反诈大师";
		else if (StScore >= 75) StRating = "反诈精英";
		else if (StScore >= 55) StRating = "反诈中坚";
		else if (StScore >= 35) StRating = "反诈学员";
		else StRating = "反诈小白";
		StTimeSecs = level.time / GameTicRate;
	}

	// 把本章首答结果累计进整局记录。必须在换图/清空 StFirstTry 之前调用。
	// 只用首答；后续重答只决定“是否终于答对”，不改写首答结果。
	private void AccumulateRun()
	{
		int ch = 0;
		if (level.mapname == "FZ01") ch = 1;
		else if (level.mapname == "FZ02") ch = 2;
		else if (level.mapname == "FZ03") ch = 3;
		else if (level.mapname == "FZ04") ch = 4;
		if (ch == 0) return;
		int bit = 1 << (ch - 1);
		if ((StRunDoneMask & bit) != 0) return;
		StRunDoneMask = StRunDoneMask | bit;
		for (int k = 0; k < 3; k++)
		{
			int gid = ch * 10 + 1 + k;
			if (FirstOf(gid) == 1) StRunMainFirst++;
			if (FirstOf(gid) == 2)
			{
				if (FZGateData.Kind(gid) == "识别") StRunWrongRecog++;
				else StRunWrongAction++;
			}
		}
		int g4 = ch * 10 + 4;
		if (FirstOf(g4) != 0 || SolvedOf(g4)) StRunHiddenSeen++;
		if (FirstOf(g4) == 1) StRunHiddenFirst++;
		if (ch == 4)
		{
			for (int gid = 45; gid <= 47; gid++)
				if (FirstOf(gid) == 1) StRunShieldFirst++;
		}
		SaveRunTotals();
		CVar dbgRun = CVar.FindCVar("fz_bot");
		if (dbgRun != null && dbgRun.GetInt() == 1)
			Console.Printf("FZDBG: run accumulate ch=%d main=%d shield=%d hidden=%d seen=%d mask=%d",
				ch, StRunMainFirst, StRunShieldFirst, StRunHiddenFirst,
				StRunHiddenSeen, StRunDoneMask);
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
			case 31: case 32: case 33: case 34:
			case 41: case 42: case 43: case 44:
			case 45: case 46: case 47: return 0;
		}
		return 0;
	}

	private int GateDmg(int gid)
	{
		switch (gid)
		{
			// chapter 3's fake police come down harder on a wrong answer
			case 31: case 32: case 33: case 34: return 20;
			case 41: case 42: case 43: case 44:
			case 45: case 46: case 47: return 20;
			case 11: case 12: case 13: case 14:
			case 21: case 22: case 23: case 24: return 15;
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
			case 41: case 45: return 'FZLinker';
			case 42: case 46: return 'FZCarder';
			case 43: case 47: return 'FZFakeCop';
			case 44: return 'FZLedger';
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
			case 11: return 2;
			case 12: return 2;
			case 41: case 42: case 43: return 2;
			case 45: case 46: case 47: return 2;
			case 21: return 2;
			case 22: return 2;
			case 31: return 2;
			case 32: return 2;
			case 13: return 2;
			case 23: return 2;
			case 33: return 2;
			case 34: return 2;
			case 14: return 2;
			case 24: return 2;
		}
		return 2;
	}

	private name GateStage(int gid)
	{
		switch (gid)
		{
			case 11: case 21: case 31: case 41: return 'FZStage1';
			case 12: case 22: case 32: case 42: return 'FZStage2';
			case 13: case 23: case 33: case 43: return 'FZStageC';
			case 14: case 24: case 34: case 44: return 'FZHidden';
			case 45: return 'FZShield1';
			case 46: return 'FZShield2';
			case 47: return 'FZShield3';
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
	// Same-map restart (death): keep the cards and the mandatory-question
	// progress, but drop chapter-exit proof, evidence and finale phase
	// tokens. Evidence is cleared so the crates (which respawn on a map
	// reload) can be picked up again; keeping FZEvidence at 3 would leave
	// three uncollectable crates on the floor.
	private static void ClearTransientState(Actor mo)
	{
		mo.TakeInventory("FZEvidence", 3);
		mo.TakeInventory("FZStage3", 1);
		mo.TakeInventory("FZShield1", 1);
		mo.TakeInventory("FZShield2", 1);
		mo.TakeInventory("FZShield3", 1);
		mo.TakeInventory("FZPhase1", 1);
		mo.TakeInventory("FZPhase2", 1);
		mo.TakeInventory("FZPhase3", 1);
		mo.TakeInventory("FZGateLock", 1);
		mo.TakeInventory("FZGateCool", 1);
		mo.TakeInventory("FZVoiceSightCool", 1);
		mo.TakeInventory("FZVoicePainCool", 1);
		mo.TakeInventory("FZVoiceDeathCool", 1);
	}

	private static void ClearChapterState(Actor mo)
	{
		mo.TakeInventory("FZEvidence", 3);
		mo.TakeInventory("FZGateLock", 1);
		mo.TakeInventory("FZGateCool", 1);
		mo.TakeInventory("BlueCard", 1);
		mo.TakeInventory("YellowCard", 1);
		mo.TakeInventory("RedCard", 1);
		mo.TakeInventory("FZStage1", 1);
		mo.TakeInventory("FZStage2", 1);
		mo.TakeInventory("FZStageC", 1);
		mo.TakeInventory("FZHidden", 1);
		mo.TakeInventory("FZStage3", 1);
		mo.TakeInventory("FZShield1", 1);
		mo.TakeInventory("FZShield2", 1);
		mo.TakeInventory("FZShield3", 1);
		mo.TakeInventory("FZPhase1", 1);
		mo.TakeInventory("FZPhase2", 1);
		mo.TakeInventory("FZPhase3", 1);
		mo.TakeInventory("FZGateLock", 1);
		mo.TakeInventory("FZGateCool", 1);
		// 语音限频的冷却：不清的话进第二章头几秒一句话都不会有
		mo.TakeInventory("FZVoiceSightCool", 1);
		mo.TakeInventory("FZVoicePainCool", 1);
		mo.TakeInventory("FZVoiceDeathCool", 1);
	}

	override void WorldThingSpawned(WorldEvent e)
	{
		if (e.Thing == null || !IsEasy()) return;
		Actor a = e.Thing;
		name cls = a.GetClassName();
		if (cls == 'FZPlayer')
		{
			// 简单模式开局多给 50 点警惕值；MaxHealth 仍是 200，
			// 但 Doom 的 health 可以暂时高于上限，受伤后再正常回落到 200。
			a.health = max(a.health, 250);
			return;
		}
		if (!a.bIsMonster || a.health <= 0) return;
		// Boss 血量和阶段阈值绑定，不能直接砍；Boss 的难度靠伤害减半处理。
		if (cls == 'FZChairman' || cls == 'FZWeaver' || cls == 'FZClone') return;
		a.health = max(1, a.health * 70 / 100);
	}

	override void WorldLoaded(WorldEvent e)
	{
		mEasyStart = false;
		mAmbTicks = 0;
		mChatTick = 0;
		mAmbB = false;
		mAmbC = false;
		for (int i = 0; i < MAXPLAYERS; i++) mRideMode[i] = 0;
		// 选关菜单从标题页/游戏内都先 StartGameDirect 到 FZ01，再在这里
		// 跳到目标章。标题页没有 Level，直接 SendNetworkEvent 是无效的。
		CVar pend = CVar.FindCVar("fz_pending_chapter");
		if (pend != null)
		{
			int pc = pend.GetInt();
			if (pc >= 2 && pc <= 4)
			{
				pend.SetInt(0);
				CVar.SaveConfig();
				Level.ChangeLevel(String.Format("FZ0%d", pc), 0,
					CHANGELEVEL_RESETINVENTORY | CHANGELEVEL_RESETHEALTH, -1);
				return;
			}
			if (pc == 1) pend.SetInt(0);
		}
		// 章末卷宗的计数：换图清零，同图重开（阵亡）保留答题记录
		// 同图重开还要保留已答对的令牌/卡，避免死亡后把三道题重答一遍。
		bool sameMap = StLastMap.CompareNoCase(level.mapname) == 0;
		StatsReset(level.mapname);
		LoadRunTotals();
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i] || players[i].mo == null) continue;
			let mo = players[i].mo;
			if (sameMap) ClearTransientState(mo);
			else ClearChapterState(mo);
			if (IsEasy()) mo.health = max(mo.health, 250);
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
		else if (e.Name == 'FZStartChapter') StartChapter(e.Player, e.Args[0]);
		else if (e.Name == 'FZIntroDone') IntroDone(e.Player);
		// 开场说明真的关掉了：这时候才允许周队播本章引导（否则和说明抢屏）
		else if (e.Name == 'FZIntroClosed')
		{
			let h = FZRadioHandler(EventHandler.Find('FZRadioHandler'));
			if (h != null) h.OnIntroClosed();
		}
	}

	private void IntroDone(int pnum)
	{
		if (pnum < 0 || pnum >= MAXPLAYERS) return;
		let pl = players[pnum].mo;
		if (pl == null) return;
		pl.GiveInventory(FZIntroMenu.TokenFor(level.mapname), 1);
		FZAch.OnIntroDone(pl);
	}

	private void StartChapter(int pnum, int ch)
	{
		if (pnum < 0 || pnum >= MAXPLAYERS) return;
		if (ch < 1 || ch > 4) return;
		CVar p = CVar.FindCVar("fz_progress");
		int prog = p == null ? 0 : p.GetInt();
		// 第一章永远开放；第 N 章要求第 N-1 章已通关。
		if (ch > 1 && (prog & (1 << (ch - 2))) == 0) return;
		Level.ChangeLevel(String.Format("FZ0%d", ch), 0,
			CHANGELEVEL_RESETINVENTORY | CHANGELEVEL_RESETHEALTH, -1);
	}

	private FZWeaver FindWeaver()
	{
		let it = ThinkerIterator.Create("FZWeaver");
		let t = it.Next();
		if (t == null) return null;
		return FZWeaver(t);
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

		// 隐藏区只要碰到终端就算“找到”；答对另算“隐藏题答对”。
		FZAch.OnHiddenFound(pl, gid);

		// test seam: only prints when the automation cvar exists
		CVar dbg = CVar.FindCVar("fz_bot");
		if (dbg != null && dbg.GetInt() == 1)
			Console.Printf("FZDBG: gate %d choice %d ev=%d", gid, choice,
				pl.CountInv("FZEvidence"));

		if (choice < 0)
		{
			// ESC / walked away: disarm and cool this terminal too, otherwise
			// standing in it re-opens the menu on the next touch.
			FinishGateTouch(gid, false);
			return;
		}

		NoteAnswer(gid, choice); // 卷宗结算：记首答结果
		bool isShield = gid >= 45 && gid <= 47;

		if (choice == GateCorrect(gid))
		{
			FZAch.OnCorrect(pl);
			FZAch.OnGateCorrect(pl, gid);
			FZGallery.UnlockQuestion(pl, gid);
			FZRadioHandler.SayNowGlobal(FZRadioData.Correct(gid), 1);
			if (gid == 11 && level.mapname == "FZ01")
				FZRadioHandler.SayGlobal(1731, 0);
			if (gid == 21 && level.mapname == "FZ02")
				FZRadioHandler.SayGlobal(2812, 0);
			if (gid == 22 && level.mapname == "FZ02")
				FZRadioHandler.SayGlobal(2813, 0);
			if (gid == 31 && level.mapname == "FZ03")
				FZRadioHandler.SayGlobal(3812, 0);
			if (gid == 32 && level.mapname == "FZ03")
				FZRadioHandler.SayGlobal(3813, 0);
			if (gid == 33 && level.mapname == "FZ03")
				FZRadioHandler.SayGlobal(3814, 0);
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
			if (isShield)
			{
				let w = FindWeaver();
				if (w != null) w.OnShieldCorrect(gid);
			}
		}
		else
		{
			FZAch.OnWrong(pl);
			FZRadioHandler.SayNowGlobal(FZRadioData.Wrong(gid), 2);
			// 护盾题答错和普通题一样：扣警惕值、拉响警报、召对应伏兵。
			// 但织网人本人仍在停火护盾里，不回血、不额外召怪、不破盾。
			pl.A_StartSound("fz/alarm", CHAN_AUTO);
			pl.DamageMobj(null, null, GateDmg(gid), 'FZFraud');
			Ambush(pl, gid);
			if (isShield)
			{
				let w = FindWeaver();
				if (w != null) w.OnShieldWrong(gid);
			}
		}

		// Per-terminal bookkeeping, both branches: a correct answer retires
		// the terminal (done), and every answer disarms it so a player
		// standing inside it is not force-fed the menu again. The terminal
		// re-arms only after the player steps out of its radius (mArmed).
		// 只有答对才真正拆掉这一层盾。答错时按普通题扣血/召伏兵，
		// 但 Boss 本人继续停火等待，玩家清掉伏兵后再回来重答。
		FinishGateTouch(gid, choice == GateCorrect(gid));
	}

	// Disarm/cool the terminal(s) with this gate id. Called for correct,
	// wrong and ESC so all three paths leave the player a safe cooldown.
	private void FinishGateTouch(int gid, bool correct)
	{
		let it = level.CreateActorIterator(3942);
		for (let a = it.Next(); a != null; a = it.Next())
		{
			let g = FZGateTerminal(a);
			if (g == null || g.GateId() != gid) continue;
			if (correct) g.done = true;
			g.mArmed = false;
			g.StartCool(FZGateTerminal.CoolTics());
		}
	}

	private void Ambush(Actor pl, int gid)
	{
		name t = GateAmb(gid);
		int count = GateAmbCount(gid);
		if (IsEasy()) count = max(1, count - 1);
		CVar dbgAmb = CVar.FindCVar("fz_bot");
		for (int i = 0; i < count; i++)
		{
			// 从玩家面向的反方向（通常就是离开终端的方向）左右分开。
			// 这样玩家答完一转身，伏兵就在同一个视野扇面里，而不是被
			// 随机撒到背后或隔墙的房间里。两只时是左后 / 右后，一只居中。
			double base = pl.angle + 180.0;
			if (count > 1) base += (i == 0 ? -38.0 : 38.0);
			bool spawned = false;
			// 落点先要站得住；生成一个半秒的预警点后，再确认它与玩家
			// 有视线。看不见或隔着墙的候选点直接作废，宁可贵一点。
			for (int ring = 0; ring < 5 && !spawned; ring++)
			{
				double dist = 144 + ring * 32;
				for (int k = 0; k < 9 && !spawned; k++)
				{
					int step = (k + 1) / 2;
					double off = (k % 2 == 0) ? -step * 18.0 : step * 18.0;
					double ang = base + off;
					double x = pl.Pos.X + cos(ang) * dist;
					double y = pl.Pos.Y + sin(ang) * dist;
					if (!FZMonsterUtil.IsClearSpot(x, y, 18.0)) continue;
					Sector sec = level.PointInSector((x, y));
					if (sec == null) continue;
					FZAmbushPortal portal = FZAmbushPortal(Actor.Spawn(
						"FZAmbushPortal", (x, y, sec.CenterFloor() + 24.0), NO_REPLACE));
					if (portal == null) continue;
					portal.mKind = t;
					portal.mVictim = pl;
					portal.mGid = gid;
					portal.mLife = 18;
					portal.mReleased = false;
					portal.A_StartSound("fz/alarm", CHAN_AUTO, 0, 0.38);
					if (!pl.CheckSight(portal))
					{
						portal.Destroy();
						continue;
					}
					spawned = true;
					if (dbgAmb != null && dbgAmb.GetInt() == 1)
						Console.Printf("FZDBG: ambush gid=%d queued at (%.0f, %.0f)",
							gid, x, y);
				}
			}
			if (!spawned && dbgAmb != null && dbgAmb.GetInt() == 1)
				Console.Printf("FZDBG: ambush gid=%d skipped (no clear spot)", gid);
		}
	}

	override void WorldThingDied(WorldEvent e)
	{
		if (e.Thing == null) return;
		name cls = e.Thing.GetClassName();
		if (cls == 'FZTrainLight')
		{
			// Chapter 1 P1 optional: all three training lights have to be
			// shot down; only the third one speaks (no farmable reward).
			Actor p = players[0].mo;
			e.Thing.A_StartSound("fz/lamp_break", CHAN_AUTO, 0, 0.85);
			if (p != null)
			{
				p.GiveInventory("FZLightDown", 1);
				CVar dbgLamp = CVar.FindCVar("fz_bot");
				if (dbgLamp != null && dbgLamp.GetInt() == 1)
					Console.Printf("FZDBG: lamp break n=%d", p.CountInv("FZLightDown"));
				if (p.CountInv("FZLightDown") == 3)
					FZRadioHandler.SayNowGlobal(1807, 2);
			}
		}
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
		if (cls != 'BaronOfHell' && cls != 'FZChairman' && cls != 'FZWeaver') return;
		Actor killer = players[0].mo;
		if (killer != null) FZAch.OnBossKill(killer);
		// 主谋倒下即视为本章告破，立刻保存进度。出口只是走出去结算；
		// 如果玩家在“打完 Boss → 走出口”之间崩溃/强退，下一章也应该解锁。
		MarkChapterCleared(level.mapname);
		// 章节 Boss 一倒就先记“结案”成就；出口结算还会补零阵亡/满警惕。
		int achCh = 0;
		if (level.mapname == "FZ01") achCh = 1;
		else if (level.mapname == "FZ02") achCh = 2;
		else if (level.mapname == "FZ03") achCh = 3;
		else if (level.mapname == "FZ04") achCh = 4;
		if (killer != null && achCh > 0) FZAch.OnChapterBossDown(killer, achCh);
		// FZ04 uses the same FZChairman class under the 织网人 name; unlock
		// its separate gallery entry when the finale boss dies.
		if (level.mapname == "FZ04")
		{
			Actor p = players[0].mo;
			if (p != null) FZGallery.UnlockHive(p);
		}
		// chapter boss downed: drop the master proof. The “pick it up / go to
		// the exit” line is radio 1402, spoken from FZMasterProof.TryPickup
		// and the wall of the exit; no centre-screen banner any more.
		Actor.Spawn("FZMasterProof", e.Thing.Pos, NO_REPLACE);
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
			if (b.GetClassName() == 'FZClone') continue; // finale clones are not the case boss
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
		// 审判门（红门）也要证据链：红卡只证明“三题都答对”，三件证据
		// 证明“真的去查了”。在门上检查，不放在第三题，玩家可以按任意
		// 顺序答题/取证，不会因为先答题后取证被卡死。
		if (ln.special == FZ_LINE_DOOR_LOCKED_RAISE
			&& ln.args[3] == FZ_LINE_LOCK_RED_CARD
			&& mo.CountInv("RedCard") > 0
			&& mo.CountInv("FZEvidence") < 3)
		{
			e.ShouldActivate = false;
			FZRadioHandler.SayGlobal(1093, 1);
			mo.A_StartSound("fz/alarm", CHAN_AUTO);
			return;
		}
		if (ln.special != Exit_Normal && ln.special != Exit_Secret) return;
		if (mo.CountInv("FZStage3") > 0)
		{
			if (level.mapname == "FZ04")
			{
				CVar c = CVar.FindCVar("fz_cleared");
				if (c != null) c.SetInt(1);
			}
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
		mo.A_StartSound("fz/alarm", CHAN_AUTO);
		// test seam: 只有自动化开了 fz_bot 才打印，正常游玩不刷日志。
		CVar dbg = CVar.FindCVar("fz_bot");
		if (dbg != null && dbg.GetInt() == 1)
			Console.Printf("FZDBG: exit blocked map=%s st3=%d boss=%d/%d",
				level.mapname, mo.CountInv("FZStage3"), alive, total);
	}

	// 出口放行一次就把本章的成就结算掉；重复触发由 FZAch 的位掩码去重。
	// 保存“本章已告破”的进度位。Boss 死亡和出口结算都会调用；
	// 重复调用只是按位或，不会重复奖励。
	private void MarkChapterCleared(String map)
	{
		CVar prog = CVar.FindCVar("fz_progress");
		if (prog == null) return;
		int bit = -1;
		if (map == "FZ01") bit = 0;
		else if (map == "FZ02") bit = 1;
		else if (map == "FZ03") bit = 2;
		else if (map == "FZ04") bit = 3;
		if (bit < 0) return;
		int old = prog.GetInt();
		int next = old | (1 << bit);
		if (next != old)
		{
			prog.SetInt(next);
			CVar.SaveConfig();
		}
	}

	private void FinishChapter(Actor mo)
	{
		MarkChapterCleared(level.mapname);
		AccumulateRun();
		if (level.mapname == "FZ04")
		{
			CVar c = CVar.FindCVar("fz_cleared");
			if (c != null) c.SetInt(1);
			FZAch.OnFinaleExit(mo);
		}
		int ch = 0;
		if (level.mapname == "FZ01") ch = 1;
		else if (level.mapname == "FZ02") ch = 2;
		else if (level.mapname == "FZ03") ch = 3;
		if (ch > 0)
		{
			FZAch.OnChapterExit(mo, ch);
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

	// HUD 的 Boss 血条：每 10 tic 找一次活着的 BaronOfHell（FZChairman
	// replaces 它，所以子类也能捞到），ui 侧只读 clearscope 数字。
	private void UpdateBossBar()
	{
		int total, alive;
		CountBosses(total, alive);
		if (total <= 0 || alive <= 0)
		{
			StBossLive = false;
			StBossSealed = false;
			StBossStunTics = 0;
			return;
		}
		Actor p = players[0].mo;
		if (p == null)
		{
			StBossLive = false;
			StBossSealed = false;
			StBossStunTics = 0;
			return;
		}
		let it = ThinkerIterator.Create("BaronOfHell");
		for (let t = it.Next(); t != null; t = it.Next())
		{
			let b = BaronOfHell(t);
			if (b == null || b.health <= 0) continue;
			if (b.GetClassName() == 'FZClone') continue;
			// Do not show the bar through a closed trial door: the player
			// must actually be able to see the boss. This also keeps it off
			// while the boss is still behind the door in the next room.
			if (!p.CheckSight(b)) continue;
			StBossLive = true;
			StBossHP = max(0, b.health);
			int mx = b.SpawnHealth();
			StBossMax = max(1, max(mx, StBossHP));
			StBossPhase = 0;
			StBossSealed = false;
			StBossStunTics = 0;
			if (b.GetClassName() == 'FZWeaver')
			{
				FZWeaver w = FZWeaver(b);
				if (w != null)
				{
					StBossPhase = w.mPhase;
					StBossSealed = w.mShielded;
					StBossStunTics = w.mStun;
				}
			}
			if (level.mapname == "FZ01") StBossName = "闪电哥";
			else if (level.mapname == "FZ02") StBossName = "暗影商人";
			else if (level.mapname == "FZ03") StBossName = "影子会长";
			else if (level.mapname == "FZ04") StBossName = "织网人";
			else StBossName = "幕后主谋";
			return;
		}
		StBossLive = false;
		StBossSealed = false;
		StBossStunTics = 0;
	}

	override void WorldTick()
	{
		TickAchQueue();
		if (level.mapname == "FZ04") GuardFinaleLifts();
		if (IsEasy() && !mEasyStart)
		{
			for (int i = 0; i < MAXPLAYERS; i++)
			{
				if (!playeringame[i] || players[i].mo == null) continue;
				PlayerPawn pp = PlayerPawn(players[i].mo);
				if (pp != null)
				{
					pp.MaxHealth = 300;
					pp.health = max(pp.health, 250);
				}
				mEasyStart = true;
			}
		}
		// 背包扫描不用每 tic 做；一秒一次足够把持有的武器/道具点亮。
		mScanTicks++;
		// Boss 条约 0.14 秒扫一次，破绽倒计时和死亡后的隐藏才不滞后。
		if (mScanTicks % 5 == 0) UpdateBossBar();
		if (mScanTicks % 35 != 0) return;
		if (level.mapname == "FZ01")
		{
			Actor mo = players[0].mo;
			if (mo != null && mo.health > 0)
			{
				double px = mo.Pos.X;
				double py = mo.Pos.Y;
				mAmbTicks++;
				if (mAmbTicks % 3 == 1 && px >= 256 && px < 1152 && py >= 0 && py < 512)
					mo.A_StartSound("fz/conveyor", CHAN_AUTO, 0, 0.42);
				if (!mAmbB && px >= 800 && px < 1184 && py >= 700 && py < 864)
				{
					// First visit to the show-stage floor: one suspiciously
					// happy "payment received" chime; never replays.
					mAmbB = true;
					mo.A_StartSound("fz/fake_pay", CHAN_AUTO, 0, 0.72);
					CVar dbgAmb = CVar.FindCVar("fz_bot");
					if (dbgAmb != null && dbgAmb.GetInt() == 1)
						Console.Printf("FZDBG: ambience fake_pay B");
				}
				mChatTick++;
				if (mChatTick % 6 == 2 && px >= 1216 && px < 1632 && py >= 512 && py < 864)
					mo.A_StartSound("fz/chat_ping", CHAN_AUTO, 0, 0.44);
				if (!mAmbC && px >= 320 && px < 640 && py >= -320 && py < -32)
				{
					// Training room: one distant ping pulls the player toward
					// the staged show desk; the phone own lines play on pickup.
					mAmbC = true;
					mo.A_StartSound("fz/chat_ping", CHAN_AUTO, 0, 0.5);
				}
			}
		}
		else if (level.mapname == "FZ02")
		{
			Actor mo = players[0].mo;
			if (mo != null && mo.health > 0)
			{
				double px = mo.Pos.X;
				double py = mo.Pos.Y;
				mAmbTicks++;
				// night-market PA/crowd bed, only while in the open hall
				if (mAmbTicks % 3 == 1 && px >= 320 && px < 1280 && py >= 0 && py < 768)
					mo.A_StartSound("fz/market_pa", CHAN_AUTO, 0, 0.36);
				// holo-drone hum marks the high west loft/bridge as a threat
				if (mAmbTicks % 2 == 1 && px < 704 && py >= 600 && py < 1088)
					mo.A_StartSound("fz/holo_drone", CHAN_AUTO, 0, 0.32);
				if (!mAmbB && px >= 768 && px < 1120 && py >= 800 && py < 1088)
				{
					mAmbB = true;
					mo.A_StartSound("fz/fake_drop", CHAN_AUTO, 0, 0.68);
					CVar dbg2 = CVar.FindCVar("fz_bot");
					if (dbg2 != null && dbg2.GetInt() == 1)
						Console.Printf("FZDBG: ambience fake_drop FZ02");
				}
				if (!mAmbC && px >= 1664 && px < 2080 && py >= 224 && py < 512)
				{
					mAmbC = true;
					mo.A_StartSound("fz/auction_bell", CHAN_AUTO, 0, 0.66);
					CVar dbg3 = CVar.FindCVar("fz_bot");
					if (dbg3 != null && dbg3.GetInt() == 1)
						Console.Printf("FZDBG: ambience auction_bell FZ02");
				}
			}
		}
		else if (level.mapname == "FZ03")
		{
			Actor mo = players[0].mo;
			if (mo != null && mo.health > 0)
			{
				double px = mo.Pos.X;
				double py = mo.Pos.Y;
				mAmbTicks++;
				if (mAmbTicks % 3 == 1 && px >= 256 && px < 1024 && py >= 0 && py < 512)
					mo.A_StartSound("fz/station_pa", CHAN_AUTO, 0, 0.36);
				if (mAmbTicks % 2 == 1
					&& ((px >= 256 && px < 640 && py >= 544 && py < 896)
						|| (px >= 1088 && px < 1504 && py >= 544 && py < 896)))
					mo.A_StartSound("fz/ring_light", CHAN_AUTO, 0, 0.26);
				if (!mAmbB && px >= 672 && px < 1056 && py >= 544 && py < 896)
				{
					mAmbB = true;
					mo.A_StartSound("fz/paper_drop", CHAN_AUTO, 0, 0.62);
					CVar dbg3a = CVar.FindCVar("fz_bot");
					if (dbg3a != null && dbg3a.GetInt() == 1)
						Console.Printf("FZDBG: ambience paper_drop FZ03");
				}
				if (!mAmbC && px >= 1088 && px < 1504 && py >= 544 && py < 896)
				{
					mAmbC = true;
					FZRadioHandler.SayNowGlobal(3815, 1);
					CVar dbg3b = CVar.FindCVar("fz_bot");
					if (dbg3b != null && dbg3b.GetInt() == 1)
						Console.Printf("FZDBG: ambience boss_stage FZ03");
				}
			}
		}
		for (int i = 0; i < MAXPLAYERS; i++)
			if (playeringame[i] && players[i].mo != null)
				FZGallery.Scan(players[i].mo);
		if (IsEasy())
		{
			for (int i = 0; i < MAXPLAYERS; i++)
			{
				if (!playeringame[i] || players[i].mo == null) continue;
				Actor mo = players[i].mo;
				if (mo.health > 0 && mo.health < 150) mo.health++;
			}
		}
	}

	// 终章三台车台的开放边只在下层齐平时可以自由上下。车台一升起来，
	// 这条边就成了虚拟护栏：玩家若试图从车内跨出去踩空落回下层，本
	// tick 立刻送回车内，避免车升在上层、人掉在下层。上层出口是另一
	// 侧的门（走门不会经过这里的 spill 区），所以正常到站不受影响。
	// 另配每层候梯侧的外呼按钮 FZLiftACallLow/BCallLow/CCallLow，即使
	// 玩家阵亡重生、手滑或旧存档车台留在上层，也能把空车叫回本层。
	private void GuardFinaleLifts()
	{
		Sector carA = level.PointInSector((1376.0, 1248.0));
		Sector carB = level.PointInSector((2240.0, 1472.0));
		Sector carC = level.PointInSector((2464.0, 1056.0));
		if (carA == null || carB == null || carC == null) return;
		double fa = carA.CenterFloor();
		double fb = carB.CenterFloor();
		double fc = carC.CenterFloor();
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i] || players[i].mo == null) continue;
			Actor mo = players[i].mo;
			if (mo.health <= 0)
			{
				mRideMode[i] = 0;
				continue;
			}
			double px = mo.Pos.X;
			double py = mo.Pos.Y;
			int inside = 0;
			if (px >= 1280 && px <= 1472 && py >= 1152 && py <= 1344) inside = 1;
			else if (px >= 2112 && px <= 2336 && py >= 1376 && py <= 1568) inside = 2;
			else if (px >= 2368 && px <= 2560 && py >= 960 && py <= 1152) inside = 3;
			if (inside != 0)
			{
				mRideMode[i] = inside;
				continue;
			}
			int prev = mRideMode[i];
			if (prev == 0) continue;
			// 只拦住“从车内跨向下层开放侧”的情况；上层正确出口在另一侧。
			if (prev == 1 && fa > 1.0 && px >= 1264 && px <= 1488
				&& py < 1152 && py >= 1090)
			{
				mo.SetOrigin((1376.0, 1180.0, fa), false);
				mo.Vel.X = 0;
				mo.Vel.Y = 0;
				CVar dbgG = CVar.FindCVar("fz_bot");
				if (dbgG != null && dbgG.GetInt() == 1)
					Console.Printf("FZDBG: lift guard A floor=%.0f", fa);
				continue;
			}
			if (prev == 2 && fb > 193.0 && px < 2112 && px >= 2040
				&& py >= 1380 && py <= 1532)
			{
				double gy = py;
				if (gy < 1408.0) gy = 1408.0;
				if (gy > 1504.0) gy = 1504.0;
				mo.SetOrigin((2134.0, gy, fb), false);
				mo.Vel.X = 0;
				mo.Vel.Y = 0;
				CVar dbgGb = CVar.FindCVar("fz_bot");
				if (dbgGb != null && dbgGb.GetInt() == 1)
					Console.Printf("FZDBG: lift guard B floor=%.0f", fb);
				continue;
			}
			if (prev == 3 && fc > 385.0 && px < 2368 && px >= 2300
				&& py >= 956 && py <= 1156)
			{
				double gy = py;
				if (gy < 976.0) gy = 976.0;
				if (gy > 1136.0) gy = 1136.0;
				mo.SetOrigin((2386.0, gy, fc), false);
				mo.Vel.X = 0;
				mo.Vel.Y = 0;
				CVar dbgGc = CVar.FindCVar("fz_bot");
				if (dbgGc != null && dbgGc.GetInt() == 1)
					Console.Printf("FZDBG: lift guard C floor=%.0f", fc);
				continue;
			}
			// 正常走出上层出口、传送或重生到别处：解除乘坐状态。
			mRideMode[i] = 0;
		}
	}

	override void PlayerDied(PlayerEvent e)
	{
		// make sure a stuck lock can't wedge the gate system after respawn
		if (players[e.PlayerNumber].mo != null) players[e.PlayerNumber].mo.TakeInventory("FZGateLock", 1);
		// 卷宗结算：阵亡记一次（同图重开不清零，换图才清）
		StDeaths++;
	}
}

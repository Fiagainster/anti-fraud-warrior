// 反诈战士 · 案例档案
//
// 主菜单「行动档案 → 案例档案」。做法和 FZGalleryMenu 一样：数据在静态
// switch 表里，菜单只负责翻页/绘制。文案来自计划 §3.10 的警方公开通报，
// 上线前仍需由单位/法制部门逐条复核。
//
// 这一个页签是“教育性”的地基：玩家打完一局，能在这里把骗术链条从
// 引流 → 刷单/黑市 → 假警察 → 跑分/技术 → 金主逐条对上真实案例。

class FZCaseData
{
	static int Count() { return 10; }

	static String Name(int i)
	{
		switch (i)
		{
			case 0: return "邓女士 · 刷单返利";
			case 1: return "刘某 · 听歌点赞返利";
			case 2: return "夏女士 · 线下交现金";
			case 3: return "临泉 11 岁学生 · 免费账号";
			case 4: return "如东 10 岁学生 · 免费皮肤";
			case 5: return "王某 · 假民警查洗钱";
			case 6: return "留学生陈某 · 视频办案";
			case 7: return "晋宁刘某 · 现金快递";
			case 8: return "合肥团伙 · 网约车洗钱";
			case 9: return "梁某集团 · 境外金主";
		}
		return "";
	}

	static String Kind(int i)
	{
		switch (i)
		{
			case 0: return "刷单返利";
			case 1: return "刷单返利 / 推流任务";
			case 2: return "线下现金交付";
			case 3: return "免费游戏账号";
			case 4: return "免费皮肤 / 冒充警察";
			case 5: return "冒充公检法";
			case 6: return "冒充公检法 / 保密话术";
			case 7: return "冒充公检法 / 现金快递";
			case 8: return "跑分 / 洗钱";
			case 9: return "诈骗集团金主";
		}
		return "";
	}

	static String Loss(int i)
	{
		switch (i)
		{
			case 0: return "损失 12.44 万元";
			case 1: return "损失 74,565 元";
			case 2: return "线下交付 3 万元，警方追回";
			case 3: return "损失 4 万余元";
			case 4: return "损失 13,999 元，警方追回";
			case 5: return "损失 12.7 万元，96110 叫停";
			case 6: return "损失 30 余万元，警方追回";
			case 7: return "取现 24 万元寄出";
			case 8: return "现金/黄金换虚拟币转境外";
			case 9: return "首要分子被判无期徒刑";
		}
		return "";
	}

	static String Tip(int i)
	{
		switch (i)
		{
			case 0: return "刷单返利都是诈骗，没有“安全的小单”；先垫付再返利，就是拿你的本金。被骗不是你的错，及时报警。";
			case 1: return "听歌、点赞、做任务返利都是引流话术；让你充值做“推流任务”时，钱已经回不来了。";
			case 2: return "凡是要求线下交现金、买黄金、叫网约车送走的，都是诈骗；真警察不会让你送钱。";
			case 3: return "“免费领账号”要你先扫码/转账/给验证码，都是套取账号或直接骗钱。";
			case 4: return "未成年人被“免费皮肤”诱导后，常被假警察恐吓；家长要管好支付密码，孩子要敢告诉家人。";
			case 5: return "公检法不会电话办案，更没有“安全账户”；96110 是反诈预警劝阻专线，紧急情况拨 110。";
			case 6: return "“案件涉密、不许告诉家人、视频办案”三件事凑齐，就是诈骗；挂断，拨 96110。";
			case 7: return "让你取现、买黄金、用快递/网约车送走的“资金清查”，一定是诈骗。";
			case 8: return "出借银行卡、收款码、帮人取现走流水，可能构成帮信罪；不要做“兼职跑分”。";
			case 9: return "金主从不直接打电话；链条越往上越隐蔽。发现被骗，保留证据、立即报警。";
		}
		return "";
	}

	static String Source(int i)
	{
		switch (i)
		{
			case 0: return "来源：公安部网站《年关反诈不松懈》";
			case 1: return "来源：兰州公安反诈中心 2026-12-04";
			case 2: return "来源：央视法治在线 2026-12-04";
			case 3: return "来源：安徽警方 / 临泉警方";
			case 4: return "来源：光明网 2026-11-25";
			case 5: return "来源：兰州公安反诈中心";
			case 6: return "来源：常州长安网";
			case 7: return "来源：晋宁分局反诈中心";
			case 8: return "来源：合肥经开公安";
			case 9: return "来源：新华社 2024-12-04";
		}
		return "";
	}
}

class FZCaseMenu : Menu
{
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
		let m = new("FZCaseMenu");
		m.Init(Menu.GetCurrentMenu());
		m.Setup();
		m.ActivateMenu();
	}

	private void Setup()
	{
		mSel = 0;
		mFont = "fzfont";
		mGold = "fzfont_gold";
		mGray = "fzfont_gray";
		mGreen = "fzfont_green";
		mRed = "fzfont_red";
	}

	override void Drawer()
	{
		int vh = VH();
		int n = FZCaseData.Count();
		screen.Dim(0, 0.9, 0, 0, screen.GetWidth(), screen.GetHeight());
		VT(mGold, 24, 4, "案例档案", 2.0);
		VT(mGray, 24, 30, "真实案例 · 上线前需按警方公开通报复核", 0.85);

		// left list
		int first = max(0, mSel - 6);
		int y = 58;
		for (int i = first; i < n && i < first + 8; i++)
		{
			Font f = (i == mSel) ? mGreen : mFont;
			VT(f, 24, y, FZCaseData.Name(i), 0.9);
			y += 16;
		}
		VT(mGray, 24, 190, String.Format("%d / %d", mSel + 1, n), 0.9);

		// right detail
		double dx = 196;
		VT(mGold, dx, 58, FZCaseData.Name(mSel), 1.1);
		VT(mRed, dx, 78, FZCaseData.Kind(mSel), 0.9);
		VT(mGray, dx, 96, FZCaseData.Loss(mSel), 0.9);

		VT(mGold, dx, 118, "警方提示", 0.9);
		let lines = mFont.BreakLines(FZCaseData.Tip(mSel), 190);
		double yy = 134;
		for (int i = 0; i < min(lines.Count(), 4); i++)
		{
			VT(mFont, dx, yy, lines.StringAt(i), 0.95);
			yy += 15;
		}
		let src = mFont.BreakLines(FZCaseData.Source(mSel), 190);
		yy += 4;
		for (int i = 0; i < min(src.Count(), 2); i++)
		{
			VT(mGray, dx, yy, src.StringAt(i), 0.8);
			yy += 13;
		}

		VT(mGray, 24, 210, "↑↓ 选择 · ESC 返回", 0.8);
	}

	override bool MenuEvent(int mkey, bool fromcontroller)
	{
		switch (mkey)
		{
			case MKEY_Up:
				if (mSel > 0) mSel--;
				MenuSound("menu/cursor");
				return true;
			case MKEY_Down:
				if (mSel + 1 < FZCaseData.Count()) mSel++;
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

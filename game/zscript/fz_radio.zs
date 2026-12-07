// 反诈战士 · 无线电（周队）
//
// 一条线只播一条：状态放在 FZRadioHandler（整局静态事件处理器）里，
// HUD 只读 clearscope 接口。优先级用于“答错”打断提示；排队只有一个位置，
// 后来的低优先级会覆盖排队项，保证永远不会叠音。
//
// 台词集中在本文件的 FZRadioData（tools/gen_radio_voice.py 会解析它生成
// TTS 占位 WAV 和 SNDINFO 段）。R 键重播上一条由 FZGlobal.InputProcess
// 发网络事件，play 侧再播。

class FZRadioData
{
	static String Speaker(int id) { return "周队"; }

	static String Text(int id)
	{
		switch (id)
		{
			// ---- 章节开场 ----
			case 1001: return "小陈的案子从刷单广告开始。先看清话术。";
			case 1002: return "走近终端会弹出三选一；答错可走开重来。";
			case 1011: return "黑市只认转账。脱离平台，一律当诈骗。";
			case 1012: return "低价皮肤是饵；官方活动不会私聊要密码。";
			case 1021: return "假警察最怕挂电话。公检法不电话办案。";
			case 1022: return "说“涉密、不许告诉家人”的，就是骗子。";
			// ---- 通用 ----
			case 1090: return "记住 96110。真警察不会让你转账，更不会让你保密。";
			case 1091: return "每件证据都要自己捡。答题只决定门开不开，不替你取证。";
			case 1092: return "红卡不是捡来的，是第三道必经终端发给你的。";
			case 1093: return "别只盯着红卡。三道抉择、三件证据、主谋，三件事缺一不可。";
			case 1094: return "答错不丢人，丢的是警惕值。走开四秒再回来。";
			// ---- 靠近终端 ----
			case 1101: return "刷单群主在催单。先想清楚：他为什么急着让你垫钱？";
			case 1102: return "对方要你共享屏幕。屏幕那头能看见的，比你想的多。";
			case 1103: return "卖家让你加微信。平台外转账，出了事没人管。";
			case 1104: return "这个链接要你输账号密码。先看域名，再看它凭什么要。";
			case 1105: return "安全账户是话术。公检法没有这种账户。";
			case 1106: return "协查 APP、共享屏幕、不许告诉家人——三件事凑齐就是诈骗。";
			// ---- 答对 ----
			case 1201: return "对。刷单本身违法，没有安全的小单。";
			case 1202: return "对。共享屏幕等于把验证码递过去。";
			case 1203: return "对。担保交易才是平台内的事。";
			case 1204: return "对。任何账号密码都不给。";
			case 1205: return "对。挂断，拨 96110 核实。";
			case 1206: return "对。告诉家人，就是拆掉他的保密话术。";
			// ---- 答错（优先级最高）----
			case 1301: return "错了。他先给你甜头，是为了让你相信下一笔大的。";
			case 1302: return "错了。共享屏幕时，短信验证码会直接跳到他眼前。";
			case 1303: return "错了。脱离平台，转账瞬间就能拉黑你。";
			case 1304: return "错了。填了账号，下一步就是密码。";
			case 1305: return "错了。转一分也是转，安全账户不存在。";
			case 1306: return "错了。一分钟的共享，够他把钱转走。";
			// ---- 钥匙 / Boss / 出口 ----
			case 1401: return "证据链齐了。去审判门，按 E 开门。";
			case 1402: return "主谋倒了。捡起他掉的主谋证据，再去出口。";
			case 1403: return "出口开关在绿色墙前。主谋还活着，按了也没用。";
			case 1404: return "本章的出口只认主谋证据。没拿到就回去。";
			case 1411: return "门开了。里面就是这案子出钱的人。";
			case 1412: return "Boss 房没有退路。先把弹匣压满。";
			case 1421: return "结案。卷宗会告诉你，这一章哪一步答错了。";
			case 1422: return "下一章见。别把这一章的话术忘了。";
			// ---- 警惕值 / 战斗 ----
			case 1501: return "警惕值在掉。停下来，先想清楚再按。";
			case 1502: return "别硬冲。答错会掉警惕值，也会引来伏击。";
			case 1503: return "警惕值低于三十。找个角落，先回血。";
			case 1511: return "半透明的那个是卡农——收卡的二道贩子。看不见，不等于不存在。";
			case 1512: return "发链接的是引流客。先打掉他，再管他发的广告。";
			case 1513: return "账房在水房操盘，导弹会追人。找掩体。";
			case 1514: return "解封匠会给周围的小怪上强度。优先解决他。";
			case 1515: return "假警察穿着制服，不代表他有执法权。";
			case 1516: return "会长只在最后出现。他的每一句话都是话术。";
			case 1517: return "怪会说话，但话术不会因为换个人就变真。";
			case 1521: return "捡到霰弹了。近距离一枪能放倒一片，别浪费在远处。";
			case 1522: return "手枪弹药多，适合点射。别拿它跟 Boss 拼血。";
			case 1523: return "防骗盾能挡话术伤害，但挡不住你主动转账。";
			// ---- 隐藏区 / 后续章节 ----
			case 1601: return "这面墙后面有东西。密道不会自己开。";
			case 1602: return "隐藏区里通常有国家反诈中心 APP，警惕值上限 +50。";
			case 1611: return "第四章的护盾要靠答题破。知识就是武器。";
			case 1612: return "金主从不直接打电话。找到他，链条才算断。";
		}
		return "";
	}

	// 用文字长度估一个显示时长；TTS 短句一般也在此区间内。
	static int LineTics(int id)
	{
		String t = Text(id);
		int n = t.Length() / 3; // UTF-8 中文约 3 字节/字
		return clamp(3 * TICRATE + n * 4, 120, 8 * TICRATE);
	}

	static sound Voice(int id)
	{
		return String.Format("fz/radio/%d", id);
	}

	static int Approach(int gid)
	{
		switch (gid)
		{
			case 11: return 1101;
			case 12: return 1102;
			case 21: return 1103;
			case 22: return 1104;
			case 31: return 1105;
			case 32: return 1106;
		}
		return 0;
	}

	static int Correct(int gid)
	{
		switch (gid)
		{
			case 11: return 1201;
			case 12: return 1202;
			case 21: return 1203;
			case 22: return 1204;
			case 31: return 1205;
			case 32: return 1206;
		}
		return 0;
	}

	static int Wrong(int gid)
	{
		switch (gid)
		{
			case 11: return 1301;
			case 12: return 1302;
			case 21: return 1303;
			case 22: return 1304;
			case 31: return 1305;
			case 32: return 1306;
		}
		return 0;
	}
}

class FZRadioHandler : EventHandler
{
	int mCur;
	int mTicks;
	int mLast;
	int mPri;
	int mPend;
	int mPendPri;
	int mLowCool;

	// ---- 对外（HUD / 触发器）------------------------------------------
	clearscope int Current() { return mCur; }
	clearscope bool Visible() { return mCur > 0; }
	clearscope int Last() { return mLast; }

	static void SayGlobal(int id, int pri = 0)
	{
		let h = FZRadioHandler(EventHandler.Find('FZRadioHandler'));
		if (h != null) h.Say(id, pri);
	}

	static void ReplayGlobal()
	{
		let h = FZRadioHandler(EventHandler.Find('FZRadioHandler'));
		if (h != null) h.Replay();
	}

	// ---- 生命周期 ------------------------------------------------------
	override void WorldLoaded(WorldEvent e)
	{
		mCur = 0;
		mTicks = 0;
		mLast = 0;
		mPri = 0;
		mPend = 0;
		mPendPri = 0;
		mLowCool = 0;
		if (e.IsSaveGame) return;

		if (level.mapname == "FZ01")
		{
			Say(1001, 0);
			Say(1002, 0);
		}
		else if (level.mapname == "FZ02")
		{
			Say(1011, 0);
			Say(1012, 0);
		}
		else if (level.mapname == "FZ03")
		{
			Say(1021, 0);
			Say(1022, 0);
		}
	}

	override void WorldTick()
	{
		if (mCur > 0)
		{
			mTicks--;
			if (mTicks <= 0)
			{
				mCur = 0;
				mPri = 0;
			}
		}
		if (mCur == 0 && mPend > 0)
		{
			int id = mPend;
			int pri = mPendPri;
			mPend = 0;
			mPendPri = 0;
			Start(id, pri);
		}
		if (mLowCool > 0) mLowCool--;
		if (mLowCool == 0)
		{
			let pl = players[consoleplayer].mo;
			if (pl != null && pl.health < 30)
			{
				Say(1501, 1);
				mLowCool = 6 * TICRATE;
			}
		}
	}

	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name == 'FZRadioReplay') Replay();
	}

	// ---- 核心 ----------------------------------------------------------
	void Say(int id, int pri)
	{
		if (id <= 0) return;
		if (mCur == 0)
		{
			Start(id, pri);
			return;
		}
		if (pri > mPri)
		{
			// 打断当前提示；被打断的那条排到后面（只留一个排队位）
			mPend = mCur;
			mPendPri = mPri;
			Start(id, pri);
		}
		else
		{
			mPend = id;
			mPendPri = pri;
		}
	}

	void Replay()
	{
		if (mLast > 0) Start(mLast, 0);
	}

	private void Start(int id, int pri)
	{
		mCur = id;
		mTicks = FZRadioData.LineTics(id);
		mLast = id;
		mPri = pri;
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i] || players[i].mo == null) continue;
			players[i].mo.A_StartSound("fz/radio_static", CHAN_AUTO,
				CHANF_UI | CHANF_NORUMBLE, 0.4);
			players[i].mo.A_StartSound(FZRadioData.Voice(id), CHAN_VOICE,
				CHANF_UI | CHANF_NORUMBLE);
		}
		CVar dbg = CVar.FindCVar("fz_bot");
		if (dbg != null && dbg.GetInt() == 1)
			Console.Printf("FZRADIO: %d", id);
	}
}

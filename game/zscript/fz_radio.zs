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
			case 1002: return "走近数据终端，它会给出三条判断；选错可以退开再想。";
			// 第一章垂直化重制新增（文本已定，WAV 是静音占位，等周队补录）。
			case 1801: return "看这条流水线：前面给甜头，后面催加码。换的是单，不是套路。";
			case 1802: return "真正的受害者不会在群里晒收益。培训室里的小陈手机，才值得你停下来看一眼。";
			case 1803: return "提现失败还要你交钱？这不是解冻，是第二次收割。";
			case 1731: return "蓝卡拿到了。大厅南边的培训室，讲的就是这套晒单戏怎么演。";
			case 1804: return "这是小陈的手机。群里那些收益截图，全是反复彩排出来的。";
			case 1805: return "她说要先垫付时犹豫过。对方用“最后一单”把她推了下去。";
			case 1806: return "把手机留在证物袋里。这个故事不是她贪，是骗子够懂她。";
			case 1807: return "灯一灭，台上就只剩证据。截图里的“爆单”，原来是一盏灯加一叠道具拍出来的。";
			// 第二章垂直化重制新增（静音占位 WAV，等周队补录）。
			case 2811: return "先别急着打。抬头看上层，引流客会不断叫人来。";
			case 2812: return "只走官方担保。加微信便宜，是把你从担保里骗出去。";
			case 2813: return "短链接、要账号密码，两个凑在一起就是钓鱼。";
			case 2814: return "暗影会换位。他会出现在四个亮着的落点，别追着背影跑。";
			// 第三章假警局主题新增（静音占位 WAV，等周队补录）。
			case 3811: return "别被这身皮唬住。先看它后面是不是布景。";
			case 3812: return "公检法没有安全账户。挂断，拨 96110。";
			case 3813: return "不让你告诉家人，就是怕有人把你劝醒。";
			case 3814: return "能报出身份证号、会发通缉令，都不等于他是警察。";
			case 3815: return "视频里的警服和通缉令都是搭出来的。绕开柱子，别让追踪咬住。";
			// 第四章终章升降台（静音占位 WAV，等周队补录）。
			case 4810: return "楼层权限不足：先拿到对应的门卡。";
			case 4811: return "三条线，三个壳。顺着发光的线往上找。";
			case 4812: return "这一层是账本和卡。每一笔流水都在往同一个地方走。";
			case 4813: return "视频里的权威是戏，可钱和卡的流向不会演。";
			case 4814: return "三条线都到了同一处。推门，上面就是织网人。";
			case 1011: return "黑市只认转账。脱离平台，一律当诈骗。";
			case 1012: return "低价皮肤是饵；官方活动不会私聊要密码。";
			case 1021: return "假警察最怕挂电话。公检法不电话办案。";
			case 1022: return "说“涉密、不许告诉家人”的，就是骗子。";
			// ---- 通用 ----
			case 1090: return "记住 96110。真警察不会让你转账，更不会让你保密。";
			case 1091: return "每件证据都要自己取回。终端只决定门禁，不替你取证。";
			case 1092: return "红卡不是捡来的，是最后一道门禁终端核验后发给你的。";
			case 1093: return "别只盯着红卡。核验、证据、主谋，三件事缺一不可。";
			case 1094: return "判断错了不丢人，丢的是警惕值。退开，等系统冷却后再来。";
			// ---- 靠近终端 ----
			case 1101: return "刷单群主在催单。先想清楚：他为什么急着让你垫钱？";
			case 1102: return "对方要你共享屏幕。屏幕那头能看见的，比你想的多。";
			case 1103: return "卖家让你加微信。平台外转账，出了事没人管。";
			case 1104: return "先看链接和它要什么：陌生短链接、还要账号密码，就是钓鱼。";
			case 1105: return "安全账户是话术。公检法没有这种账户。";
			case 1106: return "协查 APP、共享屏幕、不许告诉家人——三件事凑齐就是诈骗。";
			// ---- 答对 ----
			case 1201: return "对。刷单返利都是诈骗，别用自己的钱去垫；没有安全的小单。";
			case 1202: return "对。共享屏幕等于把验证码递过去。";
			case 1203: return "对。担保交易才是平台内的事。";
			case 1204: return "对。陌生短链接 + 索要密码，这两条凑齐就是钓鱼。";
			case 1205: return "对。挂断，拨 96110 核实。";
			case 1206: return "对。告诉家人，就是拆掉他的保密话术。";
			// ---- 答错（优先级最高）----
			case 1301: return "错了。他先给你甜头，是为了让你相信下一笔大的。";
			case 1302: return "错了。共享屏幕时，短信验证码会直接跳到他眼前。";
			case 1303: return "错了。脱离平台，转账瞬间就能拉黑你。";
			case 1304: return "错。页面再像官方，也不该在站外输入账号密码。";
			case 1305: return "错了。转一分也是转，安全账户不存在。";
			case 1306: return "错了。一分钟的共享，够他把钱转走。";
			// ---- 钥匙 / Boss / 出口 ----
			case 1401: return "证据链齐了。去审判门，用门边的开关开门。";
			case 1402: return "主谋倒了。捡起他掉的主谋证据，再去出口。";
			case 1403: return "出口开关在绿色墙前。主谋还活着，按了也没用。";
			case 1404: return "本章的出口只认主谋证据。没拿到就回去。";
			case 1411: return "门开了。里面就是这案子出钱的人。";
			case 1412: return "主谋房没有退路。先把弹匣压满。";
			case 1421: return "结案。卷宗会告诉你，这一案哪一步判断错了。";
			case 1422: return "继续往前。别把这一案的话术忘了。";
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
			case 1701: return "蓝门锁着。先去找蓝卡：答对本章第一道必经抉择。";
			case 1702: return "黄门锁着。先去找黄卡：答对本章第二道必经抉择。";
			case 1703: return "红门锁着。先去找红卡：答对本章第三道必经抉择。";
			case 1720: return "解封匠在复活小怪！先打解封匠，别让小兵无限续命。";
			case 1710: return "这座护盾塔还没通电。等织网人换阶段，塔才会亮。";
			case 1601: return "这面墙后面有东西。密道不会自己开。";
			case 1602: return "隐藏区里通常有国家反诈中心 APP，能把警惕值上限再抬高。";
			case 1611: return "最后一层的护盾要靠判断破。知识就是武器。";
			case 1612: return "金主从不直接打电话。找到他，链条才算断。";
			case 1107: return "已经交了 500？别再交 3000。先停手，保留证据。";
			case 1108: return "群里晒收益的，多半是托。";
			case 1109: return "免费皮肤要家长实名？先退出告诉家长。";
			case 1110: return "代收款走流水，是跑分，别碰。";
			case 1111: return "通缉令能报出身份证号，也不代表他是警察。";
			case 1112: return "已经装车了？先取消订单，再报警。现金寄出很难追回。";
			case 1113: return "充钱做推流任务？先停手，刷单返利都是诈骗。";
			case 1114: return "出借银行卡走流水，可能构成帮信罪。";
			case 1115: return "视频里的警服和通缉令，都可以伪造。";
			case 1116: return "境外高薪客服，多半是诈骗窝点招工。";
			case 1117: return "他说再投一笔就能提现？这是话术。";
			case 1118: return "共享屏幕，等于把验证码递给他。";
			case 1119: return "安全账户不存在，挂断拨 96110。";
			case 1207: return "对。停手、留证据、拨 96110，比把钱要回来更重要。";
			case 1208: return "对，截图是托，退出举报。";
			case 1209: return "对，退出并告诉家长。";
			case 1210: return "对，拒绝跑分，别做帮信工具。";
			case 1211: return "对，挂断，拨 96110 核实。";
			case 1212: return "对。取消订单、保留证据、拨 110/96110。";
			case 1213: return "对，退出刷单群，别充推流费。";
			case 1214: return "对，不出借银行卡或收款码。";
			case 1215: return "对，挂断，拨 96110。";
			case 1216: return "对，拒绝境外高薪，别去。";
			case 1217: return "对，别再投，止损报警。";
			case 1218: return "对，挂断，不共享屏幕。";
			case 1219: return "对，没有安全账户。";
			case 1307: return "错。再交 3000 也提不出来，骗子只会继续加码。";
			case 1308: return "错，收益截图是托儿的鱼饵。";
			case 1309: return "错，家长实名会被拿去骗更多。";
			case 1310: return "错，跑分流水会把你变成帮凶。";
			case 1311: return "错，信息泄露不等于对方是警察。";
			case 1312: return "错。送一半也追不回，别再给骗子加码。";
			case 1313: return "错，推流任务就是刷单返利。";
			case 1314: return "错，借卡走流水可能构成帮信罪。";
			case 1315: return "错，视频办案加保密就是诈骗。";
			case 1316: return "错，境外高薪是窝点招工。";
			case 1317: return "错，再投只会越陷越深。";
			case 1318: return "错，共享屏幕会泄露验证码。";
			case 1319: return "错，公检法没有安全账户。";
		}
		return "";
	}

	// 字幕显示时长。必须**兜住真实音频**：原来只按字数估（3s + 4 tics/字，封顶 8s），
	// 而周队真人录音中位 6.4 秒、最长 9.2 秒，计时一到就播下一句，CHAN_VOICE 把还
	// 在响的那句顶掉——玩家听到的就是"话说一半断了"。所以取
	// max(字数估算, 音频真实时长 + 0.35s 余量)，时长表由 tools/gen_radio_dur.py
	// 从 game/sounds/radio 的 WAV 生成，build.py 每次打包都会刷新。
	static int LineTics(int id)
	{
		String t = Text(id);
		int n = t.Length() / 3; // UTF-8 中文约 3 字节/字
		int est = clamp(3 * TICRATE + n * 4, 120, 8 * TICRATE);
		int real = FZRadioDur.Tics(id);
		if (real > 0) return max(real + 12, est);
		return est;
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
			case 13: return 1803;
			case 14: return 1802;
			case 23: return 2814;
			case 24: return 1110;
			case 33: return 1111;
			case 34: return 1112;
			case 41: return 1113;
			case 42: return 1114;
			case 43: return 1115;
			case 44: return 1116;
			case 45: return 1117;
			case 46: return 1118;
			case 47: return 1119;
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
			case 13: return 1207;
			case 14: return 1208;
			case 23: return 1209;
			case 24: return 1210;
			case 33: return 1211;
			case 34: return 1212;
			case 41: return 1213;
			case 42: return 1214;
			case 43: return 1215;
			case 44: return 1216;
			case 45: return 1217;
			case 46: return 1218;
			case 47: return 1219;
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
			case 13: return 1307;
			case 14: return 1308;
			case 23: return 1309;
			case 24: return 1310;
			case 33: return 1311;
			case 34: return 1312;
			case 41: return 1313;
			case 42: return 1314;
			case 43: return 1315;
			case 44: return 1316;
			case 45: return 1317;
			case 46: return 1318;
			case 47: return 1319;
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
	int mIntroPending;   // 开场说明还开着：本章引导先挂起（见 OnIntroClosed）

	// ---- 对外（HUD / 触发器）------------------------------------------
	clearscope int Current() { return mCur; }
	clearscope bool Visible() { return mCur > 0; }
	clearscope int Last() { return mLast; }

	static void SayGlobal(int id, int pri = 0)
	{
		let h = FZRadioHandler(EventHandler.Find('FZRadioHandler'));
		if (h != null) h.Say(id, pri);
	}

	// 终端提示 / 答题反馈：必须"此刻就说"，顶掉正在播的那句并清空排队。
	// 终端挨得近、玩家答得快时，按普通优先级排队只会让上一题的话晚到，
	// 所以这三类（靠近 / 答对 / 答错）不走 Say() 的排队。
	static void SayNowGlobal(int id, int pri = 0)
	{
		let h = FZRadioHandler(EventHandler.Find('FZRadioHandler'));
		if (h != null) h.SayNow(id, pri);
	}

	static void ReplayGlobal()
	{
		let h = FZRadioHandler(EventHandler.Find('FZRadioHandler'));
		if (h != null) h.Replay();
	}

	// ---- 生命周期 ------------------------------------------------------
	// 每章进图时的两句引导。**不能**在 WorldLoaded 里直接播：第一章进关会先弹
	// 4 页开场说明（FZIntroMenu），说明还没翻完，周队已经在底下说话了——玩家
	// 一边读说明一边被配音打断。所以这里只登记"等说明关掉再播"，
	// 由 FZIntroMenu.Commit() 发的 FZIntroClosed 事件来触发。
	static void PlayChapterIntro()
	{
		if (level.mapname == "FZ01")
		{
			SayGlobal(1001, 0);
			SayGlobal(1002, 0);
			SayGlobal(1801, 0);
		}
		else if (level.mapname == "FZ02")
		{
			SayGlobal(1011, 0);
			SayGlobal(1012, 0);
			SayGlobal(2811, 0);
		}
		else if (level.mapname == "FZ03")
		{
			SayGlobal(1021, 0);
			SayGlobal(1022, 0);
			SayGlobal(3811, 0);
		}
		else if (level.mapname == "FZ04")
		{
			SayGlobal(4811, 0);
		}
	}

	// 说明关掉了（或本来就不用弹）：把挂起的两句放出来。
	void OnIntroClosed()
	{
		if (mIntroPending == 0) return;
		mIntroPending = 0;
		PlayChapterIntro();
	}

	override void WorldLoaded(WorldEvent e)
	{
		mCur = 0;
		mTicks = 0;
		mLast = 0;
		mPri = 0;
		mPend = 0;
		mPendPri = 0;
		mLowCool = 0;
		mIntroPending = 0;
		if (e.IsSaveGame) return;

		let pl = players[consoleplayer].mo;
		// 本章说明看过了（选关/重进/重开）：直接播；否则等说明关掉。
		if (FZIntroMenu.SeenFor(pl, level.mapname))
			PlayChapterIntro();
		else
			mIntroPending = 1;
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

	// 立即开口：不排到当前那句后面，也不把被打断的旧话留进排队位。
	void SayNow(int id, int pri)
	{
		if (id <= 0) return;
		mPend = 0;
		mPendPri = 0;
		Start(id, pri);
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
			CVar voice = CVar.FindCVar("fz_radio_voice");
			if (voice != null && voice.GetInt() != 0)
			{
				players[i].mo.A_StartSound(FZRadioData.Voice(id), CHAN_VOICE,
					CHANF_UI | CHANF_NORUMBLE);
			}
		}
		CVar dbg = CVar.FindCVar("fz_bot");
		if (dbg != null && dbg.GetInt() == 1)
			Console.Printf("FZRADIO: %d", id);
	}
}

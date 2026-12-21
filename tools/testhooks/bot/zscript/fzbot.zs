// fzbot.zs - automation robot hook (test-only, ships in fz-bot.pk3)
//
// Drives the player along the full chapter route with real physics, so
// walls, gaps, pickups and terminals are exercised exactly as a player
// would hit them. Controlled from OUTSIDE via user cvars (+set fz_bot 1):
//   fz_bot          1 = route bot on
//   fz_bot_stop     N = halt once waypoint index >= N (-1/0 = full route)
//   fz_bot_timeout  seconds until the bot gives up (default 150)
//   fz_bot_combat   1 = auto-aim at the nearest living monster
// Waypoint arrival, stuck spots and route completion are printed to the
// log ("FZBOT: ..." lines) and captured as engine screenshots. The world
// pauses whenever a menu is up, so the bot naturally waits while the
// outside driver (tools/winbot.py) answers gate menus / intermissions.

class FZBotEvents : EventHandler
{
	int wticks;
	int wp;
	int stuckTicks;
	double lastX;
	double lastY;
	bool armed;
	bool routeDone;
	bool bossKilled;
	// sidestep burst: a monster standing in a 64-unit doorway blocks the
	// straight line for ever (the bot has no path finder), so after a stuck
	// report it walks diagonally for a moment and slips past.
	int sideTicks;
	double sideDir;
	int stuckSameWp;
	int stuckWpIdx;
	int liftGoal;
	int liftWait;
	// Per-waypoint watchdog: if a leg cannot finish within 5 s the bot does
	// an alternating strafe; at 12 s it exits with STUCK-EXIT so the outer
	// driver cannot sit on a closed door until the full timeout.
	int wpTicks;
	double backDir;
	bool finaleShortcut;
	bool breakHoldSeen;
	int breakHoldTicks;

	// ---- route waypoints -----------------------------------------------
	// The coordinates live in fzbot_routes.zs, generated from the same
	// model that emits the map geometry. Hand-editing them here is how the
	// robot ended up walking the previous floor plan after a layout change.
	// Semantic indices the driver relies on (see WpWait / the USE latch):
	// 22 trial door face (waits for outside USE), 23 boss room,
	// 24 boss center, 25 exit nook, 26 exit switch face. Gate A's own
	// index comes from the generated table too - the retry seam rewinds
	// there, and a hard-coded index pointed at an evidence crate the last
	// time the layout changed.
	bool LoopMode()
	{
		CVar lp = CVar.FindCVar("fz_bot_loop");
		return lp != null && lp.GetInt() == 1
			&& FZBotRoutes.LoopCount(level.mapname) > 0;
	}
	double Wpx(int i)
	{
		if (LoopMode()) return FZBotRoutes.LoopX(level.mapname, i);
		return FZBotRoutes.X(level.mapname, i);
	}
	double Wpy(int i)
	{
		if (LoopMode()) return FZBotRoutes.LoopY(level.mapname, i);
		return FZBotRoutes.Y(level.mapname, i);
	}
	int WpCount()
	{
		if (LoopMode()) return FZBotRoutes.LoopCount(level.mapname);
		return FZBotRoutes.Count(level.mapname);
	}

	override void WorldLoaded(WorldEvent e)
	{
		wticks = 0;
		wp = 0;
		stuckTicks = 0;
		armed = true;
		bossKilled = false;
		stuckSameWp = 0;
		stuckWpIdx = -1;
		sideTicks = 0;
		wpTicks = 0;
		backDir = 0.0;
		liftGoal = -1;
		liftWait = 0;
		retries = 0;
		// a level restart (death without a save) re-arms the route, so the
		// one-shot markers must be cleared or later chapters stay silent
		routeDone = false;
		finaleShortcut = false;
		lastX = -1e9;
		lastY = -1e9;
		Console.Printf("FZBOT: route armed on %s", level.mapname);
		SpawnProbe();
	}

	// counts the custom gameplay things this chapter must have spawned.
	// NOTE: CreateActorIterator(0) is EMPTY in UZDoom (FActorIterator
	// returns null for id 0) - always iterate a real TID.
	int CountTid(int tid)
	{
		int n = 0;
		ActorIterator it = level.CreateActorIterator(tid);
		for (let a = it.Next(); a != null; a = it.Next()) n++;
		return n;
	}

	void SpawnProbe()
	{
		int gates, evidence, brief;
		ThinkerIterator it = ThinkerIterator.Create('Actor');
		for (let a = Actor(it.Next()); a != null; a = Actor(it.Next()))
		{
			name cn = a.GetClassName();
			if (cn == 'FZGate11' || cn == 'FZGate12' || cn == 'FZGate13'
				|| cn == 'FZGate14' || cn == 'FZGate21' || cn == 'FZGate22'
				|| cn == 'FZGate23' || cn == 'FZGate24' || cn == 'FZGate31'
				|| cn == 'FZGate32' || cn == 'FZGate33' || cn == 'FZGate34'
				|| cn == 'FZGate41' || cn == 'FZGate42' || cn == 'FZGate43'
				|| cn == 'FZGate44' || cn == 'FZGate45' || cn == 'FZGate46'
				|| cn == 'FZGate47') gates++;
			else if (cn == 'FZEvidencePickup') evidence++;
			else if (cn == 'FZBriefingActor') brief++;
		}
		Console.Printf("FZBOT: spawns gates=%d evidence=%d brief=%d",
			gates, evidence, brief);
	}

	// names every custom actor within 160 units (stuck diagnosis)
	void NearbyProbe(Actor pl)
	{
		for (int tid = 3942; tid <= 3944; tid++)
		{
			ActorIterator it = level.CreateActorIterator(tid);
			for (let a = it.Next(); a != null; a = it.Next())
			{
				double dx = a.Pos.X - pl.Pos.X;
				double dy = a.Pos.Y - pl.Pos.Y;
				if (dx * dx + dy * dy > 160 * 160) continue;
				Console.Printf("FZBOT: nearby %s at (%.0f, %.0f) z %.0f",
					a.GetClassName(), a.Pos.X, a.Pos.Y, a.Pos.Z);
			}
		}
	}

	// every non-player thing inside `r` units, monsters included. The
	// NearbyProbe above only walks three fixed tids, which is enough to spot
	// a stuck gate but blind to whether a monster is actually there - and
	// "screenshot shows nothing" has to be told apart from "nothing spawned".
	void DumpAround(Actor pl, int r)
	{
		// BlockThingsIterator.Next() returns bool and parks the actor in
		// `thing`; it is not an enumerator like ActorIterator.
		BlockThingsIterator it = BlockThingsIterator.Create(pl, r);
		int n = 0;
		while (it.Next())
		{
			Actor a = it.thing;
			if (a != pl)
			{
				Console.Printf("FZBOT: dump %s at (%.0f, %.0f) z %.0f hp %d",
					a.GetClassName(), a.Pos.X, a.Pos.Y, a.Pos.Z, a.health);
				n++;
			}
		}
		Console.Printf("FZBOT: dump count %d within %d", n, r);
	}

	// An unanswered terminal within reach. Route waypoints pass *near* the
	// gates rather than through them; a monster shove can push the bot just
	// outside the 32-unit pickup radius, it walks on, and the chapter then
	// soft-locks at the trial door (the FZ03 full-run failure: the bot was
	// 46 units from FZGate31 when it passed). Steer onto any live gate in
	// range instead of relying on the waypoint line to graze it.
	Actor SeekGate(Actor pl)
	{
		Actor best = null;
		double bestD = 128.0 * 128.0;
		ActorIterator it = level.CreateActorIterator(3942);
		for (let a = it.Next(); a != null; a = it.Next())
		{
			let g = FZGateTerminal(a);
			if (g == null || g.done || g.mCool > 0) continue;
			double dx = a.Pos.X - pl.Pos.X;
			double dy = a.Pos.Y - pl.Pos.Y;
			double d2 = dx * dx + dy * dy;
			if (d2 < bestD) { bestD = d2; best = a; }
		}
		return best;
	}

	// Once the chapter boss drops the master proof, walk to it before the
	// exit.  In FZ02 the boss teleports, so the proof can lie at any of the
	// four auction-floor anchors rather than on the fixed route.
	Actor SeekProof(Actor pl)
	{
		if (pl.CountInv("FZStage3") > 0) return null;
		ThinkerIterator it = ThinkerIterator.Create('Actor');
		for (let a = Actor(it.Next()); a != null; a = Actor(it.Next()))
		{
			if (a.GetClassName() != 'FZMasterProof') continue;
			double dx = a.Pos.X - pl.Pos.X;
			double dy = a.Pos.Y - pl.Pos.Y;
			if (dx * dx + dy * dy < 600.0 * 600.0) return a;
		}
		return null;
	}

	override void WorldTick()
	{
		if (!armed) return;
		wticks++;

		CVar b = CVar.FindCVar("fz_bot");
		if (b == null || b.GetInt() == 0) return;

		let pl = players[consoleplayer].mo;
		if (pl == null) return;

		// 美术展示：由引擎内部发齐四件道具和弹药再打印库存，避免命令行
		// give 对替换后的净网脉冲/净网能量处理不一致造成少一把。
		CVar arm = CVar.FindCVar("fz_bot_arm_showcase");
		if (arm != null && arm.GetInt() == 1 && wticks == 5)
		{
			pl.GiveInventory("FZShotgun", 1);
			pl.GiveInventory("FZChaingun", 1);
			pl.GiveInventory("FZPlasma", 1);
			pl.GiveInventory("Clip", 100);
			pl.GiveInventory("Shell", 40);
			pl.GiveInventory("Cell", 120);
			Console.Printf("FZBOT: showcase inv shotgun=%d chain=%d plasma=%d clip=%d shell=%d cell=%d",
				pl.CountInv("FZShotgun"), pl.CountInv("FZChaingun"),
				pl.CountInv("FZPlasma"), pl.CountInv("Clip") + pl.CountInv("FZClip"),
				pl.CountInv("Shell") + pl.CountInv("FZShell"),
				pl.CountInv("Cell") + pl.CountInv("FZCell"));
		}

		// 美术定点取证（只在显式开 fz_bot_breakhold=1 时）：首次破盾后
		// 停在原地约 3.3 秒，不转身、不赶路，让外层驱动能截到“刚碎 →
		// 硬直 → 回正”。默认路线测试仍立即移动，不影响通关时序。
		CVar bh = CVar.FindCVar("fz_bot_breakhold");
		if (bh != null && bh.GetInt() == 1 && level.mapname == "FZ04"
			&& !breakHoldSeen && pl.CountInv("FZShield1") > 0)
		{
			breakHoldSeen = true;
			breakHoldTicks = 115;
			Console.Printf("FZBOT: break fx hold start");
		}
		if (breakHoldTicks > 0)
		{
			breakHoldTicks--;
			if (breakHoldTicks == 0) Console.Printf("FZBOT: break fx hold end");
			return;
		}

		// 终章结案页的定点验证：正常路线在护盾阶段不能硬打无敌 Boss，
		// 这里不代替 Boss 战测试，只把玩家送到出口前并带上“主谋证据”，
		// 用来单独验证出口拦截 -> 终章点评 -> 全案点评 -> FZ_END。
		CVar ft = CVar.FindCVar("fz_bot_finale_test");
		if (ft != null && ft.GetInt() == 1 && level.mapname == "FZ04"
			&& !finaleShortcut && wticks > 2)
		{
			finaleShortcut = true;
			pl.GiveInventory("FZStage3", 1);
			Sector sx = level.PointInSector((3290.0, 1040.0));
			if (sx != null) pl.SetOrigin((3290.0, 1040.0, sx.CenterFloor() + 1.0), false);
			pl.angle = 0.0;
			pl.vel = (0.0, 0.0, 0.0);
			wp = WpCount() - 1;
			Console.Printf("FZBOT: finale test shortcut wp=%d st3=%d",
				wp, pl.CountInv("FZStage3"));
			return;
		}

		// test seam: the bot must not die mid-route (real players dodge)
		if (pl.health < 100) pl.health = 100;

		// test seam: real invulnerability for the chapters that run WITH
		// monsters. Clamping health only survives chip damage - a point
		// blank shotgun blast (7 pellets) or a baron swipe still takes the
		// bot from 100 to dead in one tic, which restarts the chapter and
		// throws the waypoint bookkeeping away. Refreshed every second so
		// the 30 s powerup can never lapse.
		CVar god = CVar.FindCVar("fz_bot_god");
		if (god != null && god.GetInt() == 1 && (wticks % 35) == 0)
			pl.GiveInventory("PowerInvulnerable", 1);

		// test seam: keep the guns fed. The map economy is two shell boxes
		// for the whole chapter; firing non-stop at every blocker empties it
		// half way and the bot then welds itself to a monster standing in a
		// 64 unit doorway (it cannot kill what it cannot shoot, and it has
		// no path finder to walk around). Topped up once a second.
		CVar am = CVar.FindCVar("fz_bot_ammo");
		if (am != null && am.GetInt() == 1 && (wticks % 35) == 0)
		{
			pl.GiveInventory("Shell", 24);
			pl.GiveInventory("Clip", 40);
		}

		CVar combat = CVar.FindCVar("fz_bot_combat");
		if (combat != null && combat.GetInt() == 1) BotCombat(pl);

		// Finale has THREE separate cars. Find the real button actor by its
		// registered class name and invoke its virtual Used() with the real
		// card in inventory; each car has its own tagged sector/floor.
		if (level.mapname == "FZ04")
		{
			Sector ca = level.PointInSector((1376.0, 1248.0));
			Sector cb = level.PointInSector((2240.0, 1472.0));
			Sector cc = level.PointInSector((2464.0, 1056.0));
			double cfa = ca == null ? 0.0 : ca.CenterFloor();
			double cfb = cb == null ? 0.0 : cb.CenterFloor();
			double cfc = cc == null ? 0.0 : cc.CenterFloor();
			if (liftGoal >= 0)
			{
				bool arrived = (liftGoal == 192 && cfa >= 191.0)
					|| (liftGoal == 384 && cfb >= 383.0)
					|| (liftGoal == 576 && cfc >= 575.0);
				if (arrived || liftWait <= 0) liftGoal = -1;
				else liftWait--;
			}
			if (liftGoal < 0)
			{
				name btnName = '';
				int goal = 0;
				if (cfa < 1.0 && pl.CountInv("BlueCard") > 0)
				{
					btnName = 'FZFloorBtn2';
					goal = 192;
				}
				else if (cfb >= 191.0 && cfb < 193.0 && pl.CountInv("YellowCard") > 0)
				{
					btnName = 'FZLiftBUp';
					goal = 384;
				}
				else if (cfc >= 383.0 && cfc < 385.0 && pl.CountInv("RedCard") > 0)
				{
					btnName = 'FZLiftCUp';
					goal = 576;
				}
				if (btnName != '')
				{
					ThinkerIterator bi = ThinkerIterator.Create(btnName);
					Actor nearBtn = null;
					double bestD = 90.0;
					for (Actor a = Actor(bi.Next()); a != null; a = Actor(bi.Next()))
					{
						double dxb = a.Pos.X - pl.Pos.X;
						double dyb = a.Pos.Y - pl.Pos.Y;
						double db = sqrt(dxb * dxb + dyb * dyb);
						if (db < bestD) { bestD = db; nearBtn = a; }
					}
					if (nearBtn != null && nearBtn.Used(pl))
					{
						liftGoal = goal;
						liftWait = 420;
						double cfNow = goal == 192 ? cfa : (goal == 384 ? cfb : cfc);
						Console.Printf("FZBOT: lift press %s floor=%.0f goal=%d", btnName, cfNow, liftGoal);
					}
				}
			}
		}

		// test seam: drop the chapter boss as soon as the bot is inside the
		// boss room, so WorldThingDied -> FZMasterProof -> FZStage3 gets
		// exercised deterministically. This is the same damage path a player
		// shotgun would take (no console command, no aim dependence).
		CVar kb = CVar.FindCVar("fz_bot_killboss");
		// Wait for wp24, not wp23: the finale's wp23 is the shield-terminal
		// cluster, and killing the boss there would hit an invulnerable boss
		// and set bossKilled before the three shield menus are answered.
		// Finale: Weaver is shield-locked. The bot MUST collect the three
		// shield tokens through towers 45 -> 46 -> 47 first; only then is the
		// seam allowed to finish the boss. Do not try to bypass the lock.
		bool shieldReady = (level.mapname != "FZ04" || pl.CountInv("FZShield3") > 0);
		if (kb != null && kb.GetInt() == 1 && !bossKilled && wp >= 24 && shieldReady)
		{
			ThinkerIterator bi = ThinkerIterator.Create('BaronOfHell');
			for (let b = Actor(bi.Next()); b != null; b = Actor(bi.Next()))
			{
				if (b.health <= 0) continue;
				b.DamageMobj(b, pl, 100000, 'Normal');
				// Only latch on a real death: the finale refuses damage
				// until its third shield token, and latching on the attempt
				// would leave the run stuck at an unkillable boss.
				if (b.health <= 0)
				{
					bossKilled = true;
					Console.Printf("FZBOT: boss downed at (%.0f, %.0f)", b.Pos.X, b.Pos.Y);
				}
			}
		}

		int stopWp = -1;
		CVar sc = CVar.FindCVar("fz_bot_stop");
		if (sc != null && sc.GetInt() > 0) stopWp = sc.GetInt();
		// `wp` is the waypoint we are walking TOWARDS, so `wp >= stopWp` stops
		// one leg short of the requested index. Stopping at the node itself
		// needs `wp > stopWp`: the index only advances once the node is reached.
		if (stopWp >= 0 && wp > stopWp)
		{
			if (!routeDone)
			{
				routeDone = true;
				Console.Printf("FZBOT: stop at wp %d pos (%.0f, %.0f)", wp, pl.Pos.X, pl.Pos.Y);
				DumpAround(pl, 512);
				// 停下就冻住全场：怪物会一路追着玩家贴脸，截图里只剩一
				// 块色块。冻结后它们保持停下那一刻的位置，转一圈能拍到
				// 全身。只在 fz_bot_freeze=1 时生效，别的场景照常跑。
				CVar fz = CVar.FindCVar("fz_bot_freeze");
				if (fz != null && fz.GetInt() == 1) level.frozen = true;
				LevelLocals.MakeScreenShot();
			}
			return;
		}

		if (wp >= WpCount())
		{
			if (!routeDone)
			{
				routeDone = true;
				Console.Printf("FZBOT: ROUTE DONE at (%.0f, %.0f)", pl.Pos.X, pl.Pos.Y);
				LevelLocals.MakeScreenShot();
			}
			return;
		}

		CVar t = CVar.FindCVar("fz_bot_timeout");
		int lim = (t != null && t.GetInt() > 0) ? t.GetInt() * 35 : 150 * 35;
		if (wticks > lim)
		{
			// one shot only: this branch is reached on every following tic,
			// and MakeScreenShot() per tic produced hundreds of truncated
			// (unreadable) PNGs.
			if (!routeDone)
			{
				routeDone = true;
				Console.Printf("FZBOT: TIMEOUT at (%.0f, %.0f) wp=%d", pl.Pos.X, pl.Pos.Y, wp);
				LevelLocals.MakeScreenShot();
			}
			return;
		}

		wpTicks++;
		if ((wpTicks == 5 * 35 || wpTicks == 8 * 35) && sideTicks == 0)
		{
			backDir = (backDir < 0.0) ? 1.0 : -1.0;
			sideDir = backDir;
			sideTicks = 24;
			Console.Printf("FZBOT: evade at wp %d (%.0f, %.0f)",
				wp, pl.Pos.X, pl.Pos.Y);
		}
		if (wpTicks >= 12 * 35)
		{
			if (!routeDone)
			{
				routeDone = true;
				Console.Printf("FZBOT: STUCK-EXIT at wp %d (%.0f, %.0f) st1=%d red=%d",
					wp, pl.Pos.X, pl.Pos.Y, pl.CountInv("FZStage1"),
					pl.CountInv("RedCard"));
				LevelLocals.MakeScreenShot();
			}
			return;
		}

		double dx = Wpx(wp) - pl.Pos.X;
		double dy = Wpy(wp) - pl.Pos.Y;
		double dist = sqrt(dx * dx + dy * dy);
		// FZ01 door approaches are narrow: accept a tighter radius so an
		// off-centre arrival cannot count as "reached" and then send the bot
		// diagonally into the wall beside a 64-wide doorway.
		double reach = (level.mapname == "FZ01") ? 10.0 : 20.0;
		// FZ04 has the stationary shielded Weaver at the center waypoint.
		// Its radius is 30, so a 20-unit arrival circle is unreachable. For
		// automation only, treat "near the core" as reaching wp24; the three
		// towers are still walked to physically and answer the real menus.
		if (level.mapname == "FZ04"
			&& (wp == 24 || wp == 26 || wp == 28 || wp == 30))
			reach = 58.0;
		if (dist < reach)
		{
			Console.Printf("FZBOT: reached wp %d (%.0f, %.0f) ev=%d red=%d st1=%d st2=%d st3=%d",
				wp, pl.Pos.X, pl.Pos.Y, pl.CountInv("FZEvidence"),
				pl.CountInv("RedCard"), pl.CountInv("FZStage1"),
				pl.CountInv("FZStage2"), pl.CountInv("FZStage3"));
			LevelLocals.MakeScreenShot();
			wp++;
			wpTicks = 0;
			sideTicks = 0;
			stuckTicks = 0;
			lastX = pl.Pos.X;
			lastY = pl.Pos.Y;
			// test seam: skip the three evidence alcoves (negative test -
			// with no evidence at all the trial door must stay locked)
			CVar sk = CVar.FindCVar("fz_bot_skip_evidence");
			if (sk != null && sk.GetInt() == 1 && wp == 7) wp = 16;
			return;
		}
		// test seam: a wrong answer must not soft-lock the chapter. Walk back
		// to gate A's terminal and touch it again - the menu re-arms once the
		// 4 s per-terminal cooldown is out - paired with fz_autoanswer 3
		// (wrong on the first visit, correct on the return visit).
		CVar rt = CVar.FindCVar("fz_bot_retry");
		if (rt != null && rt.GetInt() == 1 && retries < 6
			&& wp > FZBotRoutes.GateA(level.mapname)
			&& pl.CountInv("FZStage1") < 1)
		{
			retries++;
			// One waypoint back is the door mouth inside the zone; two
			// across the new keychain layout cuts a diagonal through the
			// zone's south wall (the "stuck in the wall" retry). Walking
			// to the mouth and back is still a real second visit.
			wp = FZBotRoutes.GateA(level.mapname) - 1;
			if (wp < 0) wp = 0;
			wpTicks = 0;
			sideTicks = 0;
			Console.Printf("FZBOT: retry gate A (#%d)", retries);
			return;
		}
		let gate = SeekGate(pl);
		if (gate != null)
		{
			double gdx = gate.Pos.X - pl.Pos.X;
			double gdy = gate.Pos.Y - pl.Pos.Y;
			double gd = sqrt(gdx * gdx + gdy * gdy);
			if (gd > 0.1)
			{
				pl.angle = atan2(gdy, gdx);
				pl.vel = (gdx / gd * 5.0, gdy / gd * 5.0, pl.vel.z);
			}
			return;
		}
		let proof = SeekProof(pl);
		if (proof != null)
		{
			double pdx = proof.Pos.X - pl.Pos.X;
			double pdy = proof.Pos.Y - pl.Pos.Y;
			double pd = sqrt(pdx * pdx + pdy * pdy);
			if (pd > 0.1)
			{
				pl.angle = atan2(pdy, pdx);
				pl.vel = (pdx / pd * 5.0, pdy / pd * 5.0, pl.vel.z);
			}
			return;
		}
		// Face the waypoint: E/use traces need the player to look at the
		// key door. The old bot only set velocity and kept its initial
		// east-facing angle, so south/north key doors never opened.
		pl.angle = atan2(dy, dx);
		double sp = 5.0;
		double vx = dx / dist * sp;
		double vy = dy / dist * sp;
		if (sideTicks > 0)
		{
			sideTicks--;
			vx += -dy / dist * sp * sideDir;
			vy += dx / dist * sp * sideDir;
		}
		pl.vel = (vx, vy, pl.vel.z);

		stuckTicks++;
		if (stuckTicks >= 35)
		{
			if (abs(pl.Pos.X - lastX) < 4 && abs(pl.Pos.Y - lastY) < 4)
			{
				Console.Printf("FZBOT: stuck at (%.0f, %.0f) -> wp %d", pl.Pos.X, pl.Pos.Y, wp);
				// test-only seam: a monster wedged point-blank in a narrow
				// corridor can survive the real fire input (the driver's
				// held Ctrl does not always survive a chapter transition).
				// `full` sets fz_bot_clear 1 so the marathon can still
				// exercise the map flow; normal runs never set it.
				CVar clr = CVar.FindCVar("fz_bot_clear");
				if (clr != null && clr.GetInt() == 1)
				{
					ThinkerIterator ci = ThinkerIterator.Create('Actor');
					for (let e = Actor(ci.Next()); e != null; e = Actor(ci.Next()))
					{
						if (!e.bIsMonster || e.health <= 0) continue;
						double ex = e.Pos.X - pl.Pos.X;
						double ey = e.Pos.Y - pl.Pos.Y;
						if (ex * ex + ey * ey > 160 * 160) continue;
						e.DamageMobj(pl, pl, 100000, 'Normal');
					}
				}
				if (stuckTicks == 35) NearbyProbe(pl);
				sideTicks = 28;
				sideDir = (random(0, 1) == 0) ? -1.0 : 1.0;
				// Three strikes on the same waypoint: the bot was shoved off
				// the approach line. The evidence alcove mouths are offset 32
				// units west of the alcove centre (mouth 1216..1280, crate at
				// 1280), so once a monster pushes the bot back into the
				// corridor the straight line to the crate runs into the wall
				// and no amount of sidestepping fixes it. Step back to the
				// previous waypoint - always the mouth - and re-enter.
				if (stuckWpIdx == wp) stuckSameWp++;
				else { stuckWpIdx = wp; stuckSameWp = 1; }
				if (stuckSameWp >= 3 && wp > 0)
				{
					wp--;
					wpTicks = 0;
					sideTicks = 0;
					stuckSameWp = 0;
					Console.Printf("FZBOT: backtrack to wp %d", wp);
				}
			}
			lastX = pl.Pos.X;
			lastY = pl.Pos.Y;
			stuckTicks = 0;
		}
	}

	void BotCombat(Actor pl)
	{
		Actor best = null;
		double bd = 1e12;
		// ThinkerIterator is the only all-actor walk in this engine
		ThinkerIterator it = ThinkerIterator.Create('Actor');
		for (let a = Actor(it.Next()); a != null; a = Actor(it.Next()))
		{
			if (!a.bIsMonster || a.health <= 0) continue;
			double dx = a.Pos.X - pl.Pos.X;
			double dy = a.Pos.Y - pl.Pos.Y;
			double d = dx * dx + dy * dy;
			if (d < bd) { bd = d; best = a; }
		}
		if (best != null && bd < 512 * 512)
		{
			pl.angle = atan2(best.Pos.Y - pl.Pos.Y, best.Pos.X - pl.Pos.X);
		}
	}
	// The choice menu pauses the world before the next WorldTick, so menu
	// state is observed from the UI side. One "menu open" log per instance
	// (for screenshots), and an optional in-engine answer that works no
	// matter which window owns the OS keyboard focus.
	ui bool mMenuLogged;
	ui int mAnswerTicks;
	ui int mWrongOnceId;
	int retries;

	override void UiTick()
	{
		Menu m = Menu.GetCurrentMenu();
		if (m == null)
		{
			mMenuLogged = false;
			mAnswerTicks = 0;
			return;
		}
		let cm = FZChoiceMenu(m);
		if (cm == null) return;

		if (!mMenuLogged)
		{
			mMenuLogged = true;
			Console.Printf("FZ: gate menu open");
		}

		CVar a = CVar.FindCVar("fz_autoanswer");
		if (a == null || a.GetInt() == 0) return;
		mAnswerTicks++;
		if (mAnswerTicks == 15)
		{
			// fz_autoanswer 1 = the correct option (semantic 0, wherever it sits
		// on screen after the shuffle)
			// fz_autoanswer 2 = a wrong option on purpose: the negative test that
			// the choice gates really veto the trial door
			// fz_autoanswer 3 = wrong the first time this gate is touched,
			// correct on the return visit. Pairs with fz_bot_retry to prove a
			// wrong answer costs time, not the chapter.
			int mode = a.GetInt();
			CVar ws = CVar.FindCVar("fz_bot_wrongshield");
			if (ws != null && ws.GetInt() == 1
				&& cm.mGateId >= 45 && cm.mGateId <= 47)
				mode = 2;
			if (mode == 3)
			{
				// gate A (id ends in 1) is answered wrong on its first visit
				// and correct on the return visit; gate B is answered
				// correctly straight away, so the chapter can still be
				// finished once gate A is retried.
				if (cm.mGateId % 10 == 1 && cm.mGateId != mWrongOnceId)
				{
					mWrongOnceId = cm.mGateId;
					mode = 2;
				}
				else mode = 1;
			}
			// 选项在屏幕上是打乱的：按语义找行（0 = 正确项，1 = 第一个错误项）
			cm.mSelection = cm.SlotFor(mode == 2 ? 1 : 0);
			cm.mAutoCommit = true;
			m.MenuEvent(Menu.MKEY_Enter, false);
		}
	}


}

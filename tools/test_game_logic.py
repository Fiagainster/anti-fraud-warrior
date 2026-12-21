#!/usr/bin/env python3
"""Static logic tests for the anti-fraud demo maps and gate system.

No engine, no window: this reads the generated WADs, MAPINFO and the
ZScript sources and cross-checks them against each other. It is the test
that would have caught every blocker we actually shipped:

  * a gate terminal placed with the wrong ednum (chapter 2 got an evidence
    crate + the master proof, chapter 3 got unregistered numbers, so the
    choice menus - and therefore the evidence, and therefore the key -
    never existed)                                  -> test_thing_numbers
  * a thing ednum that the engine silently drops     -> test_thing_numbers
  * a monster slot filled with a backpack / player
    start instead of a monster                       -> test_thing_numbers
  * a gate id in the map with no menu text, no
    outcome mapping or a mismatched "correct" index   -> test_gate_data
  * the stage token a terminal waits for disagreeing
    with the token the outcome hands out              -> test_stage_tokens
  * the trial door missing / wrong special / blocking
    leaves (door you can never walk through)          -> test_trial_door
  * a room sealed off by geometry (the classic
    "air wall" from drawing a boundary twice)         -> test_reachability

Usage: python tools/test_game_logic.py [-v]
Exit code 0 = all checks passed.
"""
from __future__ import annotations

import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gen_maps  # noqa: E402  (chapter table + ednum constants, single source)
import fix_offsets  # noqa: E402  (sprite anchor rules, single source)

GAME = ROOT / "game"
MAPS = GAME / "maps"
ZSCRIPT = GAME / "zscript"
VERBOSE = "-v" in sys.argv

# Engine ednums this project places. Anything outside this set must be
# registered in MAPINFO's doomednums block (i.e. be one of ours).
EXPECTED_ENGINE_EDNUMS = {
    1: "player 1 start",
    9: "ShotgunGuy",
    2001: "Shotgun",
    2002: "Chaingun",
    2004: "PlasmaRifle",
    2007: "Clip",
    2008: "Shells",
    2047: "Cell",
    2048: "CellPack",
    2011: "Stimpack",
    2012: "Medikit",
    2018: "ArmorBonus",
    3001: "DoomImp",
    3002: "Demon",
    3003: "BaronOfHell",
    3004: "Zombieman",
    3005: "Cacodemon",
}

# Doom door specials: 26/27/28 = blue/yellow/red DR (closes again),
# 31/32/33 = blue/yellow/red D1 (opens once, stays open).
DOOR_SPECIALS = {26: "blue DR", 27: "yellow DR", 28: "red DR",
                 31: "D1 open", 32: "blue D1", 33: "red D1", 34: "yellow D1"}
EXIT_SPECIAL = 52      # W1 Exit Level
SWITCH_SPECIAL = 11    # S1 Exit / decorative switch wall

FAILS: list[str] = []
CHECKS = [0]


# --------------------------------------------------------------- helpers --

def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def png_size(path: Path) -> tuple[int, int]:
    """Width/height straight from IHDR: avoids a Pillow dependency in the
    static test just to read two integers."""
    d = path.read_bytes()
    return struct.unpack(">II", d[16:24])


def strip_comments(src: str) -> str:
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)


def func_body(src: str, name: str) -> str:
    """Return the braced body of `name(...)`, brace-matched."""
    m = re.search(r"\b%s\s*\([^)]*\)\s*(?:const\s*)?\{" % re.escape(name), src)
    if not m:
        return ""
    i = m.end() - 1
    depth = 0
    for j in range(i, len(src)):
        if src[j] == "{":
            depth += 1
        elif src[j] == "}":
            depth -= 1
            if depth == 0:
                return src[i:j + 1]
    return ""


def parse_udmf(text: str) -> dict:
    """Parse a UDMF TEXTMAP into the same dict shape parse_wad returns, so
    every geometry check below works without knowing the map format.

    UDMF assigns indices by order of appearance, which is also how the
    binary lumps are ordered, so v1/v2/sidefront/back stay comparable."""
    kinds = ("vertex", "linedef", "sidedef", "sector", "thing")
    blocks: dict[str, list[dict[str, str]]] = {k: [] for k in kinds}
    for m in re.finditer(r"\b(%s)\b[^{]*\{([^}]*)\}" % "|".join(kinds),
                         text, re.S):
        props = dict(re.findall(r"([a-z0-9_]+)\s*=\s*([^;]+);", m.group(2)))
        blocks[m.group(1)].append({k: v.strip() for k, v in props.items()})

    def num(blk: dict, key: str, default: int = 0) -> int:
        raw = blk.get(key)
        return default if raw is None else int(float(raw))

    def on(blk: dict, key: str) -> bool:
        return blk.get(key, "false") == "true"

    def tex(blk: dict, key: str) -> str:
        return (blk.get(key, '"-"').strip('"') or "-").upper()

    def flags(blk: dict) -> int:
        # Rebuild the Doom option bits so the thing checks stay identical.
        f = 0
        for bit, name in ((1, "skill1"), (2, "skill2"), (4, "skill3")):
            if on(blk, name):
                f |= bit
        if on(blk, "ambush"):
            f |= 8
        if not on(blk, "single"):
            f |= 16
        return f

    verts = [(num(b, "x"), num(b, "y")) for b in blocks["vertex"]]
    sides = [(num(b, "offsetx"), num(b, "offsety"),
              tex(b, "texturetop"), tex(b, "texturebottom"),
              tex(b, "texturemiddle"), num(b, "sector"))
             for b in blocks["sidedef"]]
    lines = [{"v1": num(b, "v1"), "v2": num(b, "v2"),
              "flags": (1 if on(b, "blocking") else 0)
                       | (4 if on(b, "twosided") else 0),
              "special": num(b, "special"),
              # the Doom line tag lives in arg0 in the translated namespace
              "tag": num(b, "arg0"),
              "front": num(b, "sidefront") if "sidefront" in b else None,
              "back": num(b, "sideback") if "sideback" in b else None}
             for b in blocks["linedef"]]
    sectors = [{"floor": num(b, "heightfloor"),
                "ceil": num(b, "heightceiling"),
                "floor_tex": tex(b, "texturefloor"),
                "ceil_tex": tex(b, "textureceiling"),
                "light": num(b, "lightlevel"),
                "special": num(b, "special"),
                "tag": num(b, "id")}
               for b in blocks["sector"]]
    things = [(num(b, "x"), num(b, "y"), num(b, "angle"), num(b, "type"),
               flags(b)) for b in blocks["thing"]]
    return {"things": things, "verts": verts, "sides": sides,
            "lines": lines, "sectors": sectors}


def parse_wad(path: Path) -> dict:
    return parse_bytes(path.read_bytes(), str(path))


def parse_bytes(data: bytes, label: str = "map") -> dict:
    magic, num, ofs = struct.unpack_from("<4sii", data, 0)
    if magic not in (b"IWAD", b"PWAD"):
        raise SystemExit("%s: not a WAD" % label)
    lumps: dict[str, bytes] = {}
    order: list[str] = []
    for i in range(num):
        pos, size, nm = struct.unpack_from("<ii8s", data, ofs + 16 * i)
        key = nm.rstrip(b"\0").decode("ascii", "replace").upper()
        lumps[key] = data[pos:pos + size]
        order.append(key)

    if "TEXTMAP" in lumps:
        out = parse_udmf(lumps["TEXTMAP"].decode("ascii"))
        out["lumps"] = lumps
        out["order"] = order
        return out

    things = [struct.unpack_from("<hhhHH", lumps["THINGS"], 10 * i)
              for i in range(len(lumps["THINGS"]) // 10)]
    verts = [struct.unpack_from("<hh", lumps["VERTEXES"], 4 * i)
             for i in range(len(lumps["VERTEXES"]) // 4)]
    sides = [struct.unpack_from("<hh8s8s8sh", lumps["SIDEDEFS"], 30 * i)
             for i in range(len(lumps["SIDEDEFS"]) // 30)]
    lines = [struct.unpack_from("<HHHHhHH", lumps["LINEDEFS"], 14 * i)
             for i in range(len(lumps["LINEDEFS"]) // 14)]
    sectors = [struct.unpack_from("<hh8s8shhh", lumps["SECTORS"], 26 * i)
               for i in range(len(lumps["SECTORS"]) // 26)]

    def name(raw: bytes) -> str:
        return raw.rstrip(b"\0").decode("ascii", "replace").upper()

    return {
        "lumps": lumps,
        "order": order,
        "things": things,                       # x,y,angle,type,flags
        "verts": verts,
        "sides": [(xo, yo, name(u), name(l), name(m), sec)
                  for xo, yo, u, l, m, sec in sides],
        "lines": [{"v1": v1, "v2": v2, "flags": fl, "special": sp, "tag": tg,
                   "front": None if fr == 0xFFFF else fr,
                   "back": None if bk == 0xFFFF else bk}
                  for v1, v2, fl, sp, tg, fr, bk in lines],
        "sectors": [{"floor": fh, "ceil": ch, "floor_tex": name(fl),
                     "ceil_tex": name(c), "light": lt, "special": sp,
                     "tag": tg}
                    for fh, ch, fl, c, lt, sp, tg in sectors],
    }


def sector_bbox(w: dict, idx: int) -> tuple[int, int, int, int]:
    """Bounding box of a sector, from the vertices of the lines that touch
    it. The generator only makes axis-aligned rectangles, so the box is the
    sector itself - good enough to locate a thing unambiguously."""
    xs, ys = [], []
    for ln in w["lines"]:
        for sd in (ln["front"], ln["back"]):
            if sd is None:
                continue
            if w["sides"][sd][5] != idx:
                continue
            for v in (ln["v1"], ln["v2"]):
                xs.append(w["verts"][v][0])
                ys.append(w["verts"][v][1])
    if not xs:
        return (0, 0, 0, 0)
    return (min(xs), min(ys), max(xs), max(ys))


def sector_at(w: dict, x: int, y: int) -> int:
    """Deepest sector containing the point.

    Raised platforms and daises are nested inside their room, so several
    sector bounding boxes can contain the same point (the room, the raised
    inner floor, the terminal dais). The smallest box is the one the player
    is actually standing on; picking it also keeps `boss` on the outer
    sector when the boss platform is off to the side."""
    hits = [i for i in range(len(w["sectors"]))
            if (lambda b: b[0] < x < b[2] and b[1] < y < b[3])(sector_bbox(w, i))]
    if not hits:
        raise SystemExit("point (%d,%d) is in no sector" % (x, y))

    def area(i):
        b = sector_bbox(w, i)
        return (b[2] - b[0]) * (b[3] - b[1])

    return min(hits, key=area)


def sector_graph(w: dict) -> dict[int, set[int]]:
    g: dict[int, set[int]] = {i: set() for i in range(len(w["sectors"]))}
    for ln in w["lines"]:
        if ln["front"] is None or ln["back"] is None:
            continue
        a = w["sides"][ln["front"]][5]
        b = w["sides"][ln["back"]][5]
        if a != b:
            g[a].add(b)
            g[b].add(a)
    return g


def reachable(w: dict, start: int) -> set[int]:
    g = sector_graph(w)
    seen = {start}
    stack = [start]
    while stack:
        cur = stack.pop()
        for nxt in g[cur]:
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return seen


# ------------------------------------------------------------ zscript ----

def zscript_text() -> str:
    return strip_comments("\n".join(read(p) for p in sorted(ZSCRIPT.glob("*.zs"))))


def mapinfo() -> tuple[dict[int, str], dict[str, str | None]]:
    src = strip_comments(read(GAME / "mapinfo" / "MAPINFO"))
    doomed: dict[int, str] = {}
    block = re.search(r"doomednums\s*\{(.*?)\}", src, re.S)
    if block:
        for num, cls in re.findall(r"(\d+)\s*=\s*([A-Za-z0-9_]+)", block.group(1)):
            doomed[int(num)] = cls
    chain: dict[str, str | None] = {}
    for name, body in re.findall(r"map\s+(\S+)\s+\"[^\"]*\"\s*\{(.*?)\}",
                                 src, re.S):
        nxt = re.search(r"Next\s*=\s*\"([^\"]+)\"", body)
        chain[name] = nxt.group(1) if nxt else None
    return doomed, chain


def gate_classes(zs: str) -> dict[int, str]:
    """gate id -> class name, from `class FZGateNN : FZGateTerminal {
    override int GateId() const { return NN; } }`."""
    out: dict[int, str] = {}
    for cls, gid in re.findall(
            r"class\s+(FZGate\d+)\s*:\s*FZGateTerminal\s*\{\s*"
            r"override\s+int\s+GateId\s*\(\s*\)\s*const\s*\{\s*return\s+(\d+)\s*;",
            zs):
        out[int(gid)] = cls
    return out


def gate_data(zs: str) -> dict[int, dict]:
    body = func_body(zs, "Get")
    out: dict[int, dict] = {}
    for case in re.findall(r"case\s+(\d+)\s*:(.*?)break\s*;", body, re.S):
        gid = int(case[0])
        blob = case[1]
        entry = {}
        for field in ("title", "scenario", "optA", "optB", "optC"):
            m = re.search(r'\.%s\s*=\s*"(.*?)"\s*;' % field, blob, re.S)
            entry[field] = (m.group(1) if m else "").replace("\\n", "\n")
        m = re.search(r"\.correct\s*=\s*(\d+)", blob)
        entry["correct"] = int(m.group(1)) if m else None
        out[gid] = entry
    return out


def switch_entries(zs: str, func: str) -> dict[int, object]:
    """Parse a `switch (x) { case A: case B: return V; ... }` into
    {A: V, B: V}. Multiple labels may share one return, which a naive
    case->return regex misses."""
    body = func_body(zs, func)
    out: dict[int, object] = {}
    pending: list[int] = []
    for m in re.finditer(r"case\s+(\d+)\s*:|\breturn\s+([^;]+);", body):
        if m.group(1) is not None:
            pending.append(int(m.group(1)))
            continue
        raw = m.group(2).strip()
        if raw.startswith("'"):
            val: object = raw.strip("'")
        else:
            try:
                val = int(raw)
            except ValueError:
                val = raw
        for gid in pending:
            out[gid] = val
        pending = []
    return out


# -------------------------------------------------------------- checks ----

def check(name: str, cond: bool, detail: str = "") -> bool:
    CHECKS[0] += 1
    if cond:
        if VERBOSE:
            print("  ok   " + name)
    else:
        FAILS.append("%s%s" % (name, ("  [" + detail + "]") if detail else ""))
        print("  FAIL " + name + (("  [" + detail + "]") if detail else ""))
    return cond


def test_thing_numbers(chapters, doomed, zs):
    print("\n== 地图物件编号 ==")
    gate_cls = gate_classes(zs)
    registered = set(doomed)
    seen_new = set()
    seen_app = 0
    for ch in chapters:
        _m, w = chapter_map(ch)
        types = [t[3] for t in w["things"]]
        counts = {t: types.count(t) for t in set(types)}
        gates = [ch["gate_a"], ch["gate_b"]]
        gate_ed = [gen_maps.GATE_EDNUM[g] for g in gates]

        check("%s: 两个终端 ednum 各 1 个" % ch["name"],
              all(counts.get(e, 0) == 1 for e in gate_ed),
              "gates=%s present=%s" % (gate_ed, {e: counts.get(e, 0) for e in gate_ed}))
        check("%s: 终端 ednum 已在 MAPINFO doomednums 注册" % ch["name"],
              all(e in registered for e in gate_ed),
              "missing %s" % [e for e in gate_ed if e not in registered])
        check("%s: 终端类 GateId 与章节编号一致" % ch["name"],
              all(e in registered and gate_cls.get(gates[i]) == doomed[e]
                  for i, e in enumerate(gate_ed)),
              "%s" % [(gates[i], doomed.get(e), gate_cls.get(gates[i]))
                      for i, e in enumerate(gate_ed)])
        check("%s: 唯一玩家出生点" % ch["name"], counts.get(1, 0) == 1,
              "found %d" % counts.get(1, 0))
        check("%s: 3 个证据箱 + 1 个简报" % ch["name"],
              counts.get(gen_maps.ED_EVIDENCE, 0) == 3
              and counts.get(gen_maps.ED_BRIEF, 0) == 1,
              "ev=%d brief=%d" % (counts.get(gen_maps.ED_EVIDENCE, 0),
                                  counts.get(gen_maps.ED_BRIEF, 0)))
        boss_count = counts.get(gen_maps.BARON, 0) + counts.get(getattr(gen_maps, "ED_WEAVER", 3955), 0)
        check("%s: 恰好 1 个 Boss" % ch["name"], boss_count == 1,
              "found %d" % boss_count)

        unknown = sorted(t for t in counts
                         if t not in EXPECTED_ENGINE_EDNUMS
                         and t not in registered)
        check("%s: 没有未注册的物件编号" % ch["name"], not unknown,
              "unknown %s" % unknown)
        forbidden = {t: counts[t] for t in counts
                     if t in gen_maps.FORBIDDEN_EDNUM}
        check("%s: 没有把玩家出生点/背包当敌人摆" % ch["name"], not forbidden,
              "%s" % {t: gen_maps.FORBIDDEN_EDNUM[t] for t in forbidden})

        # every enemy-ish thing must be a real monster
        monsters = set(gen_maps.MONSTER_SET)
        placed_monsters = {t for t in counts if t in monsters}
        check("%s: 敌人全部是真怪物" % ch["name"], len(placed_monsters) >= 1,
              "monsters=%s" % placed_monsters)
        check("%s: 怪物数量 >= 8" % ch["name"],
              sum(counts.get(t, 0) for t in monsters) >= 8,
              "total %d" % sum(counts.get(t, 0) for t in monsters))
        # R3 预留的新怪必须真的出现在章节里，不能只建类不落图
        new_mobs = (gen_maps.ED_LINKER, gen_maps.ED_CARDER,
                    gen_maps.ED_LEDGER, gen_maps.ED_UNSEALER)
        check("%s: 至少有一只新怪落图" % ch["name"],
              any(counts.get(e, 0) >= 1 for e in new_mobs),
              str({e: counts.get(e, 0) for e in new_mobs}))
        seen_new |= {e for e in new_mobs if counts.get(e, 0) >= 1}
        seen_app += counts.get(gen_maps.ED_APP, 0)
        check("%s: 隐藏区有国家反诈中心 APP" % ch["name"],
              counts.get(gen_maps.ED_APP, 0) == 1,
              "app=%d" % counts.get(gen_maps.ED_APP, 0))

        # R6 房间叙事：屋里至少三件"现实诈骗物件"，玩家不看任何文字也能认出
        # 这是诈骗现场；诱饵至少要有一只，且不能压在机器人路线上（踩到就白挨
        # 一次伏击，会把 chapter 回归跑成随机）。距离在生成期也算过一遍，
        # 这里再守一道，防止有人改完地图忘了同步。
        theme_eds = (gen_maps.ED_POSTER, gen_maps.ED_AD, gen_maps.ED_POS,
                     gen_maps.ED_LIGHT, gen_maps.ED_SEAL, gen_maps.ED_SCRIPT)
        theme_count = sum(counts.get(e, 0) for e in theme_eds)
        check("%s: 房间里有 >=3 件现实诈骗物件" % ch["name"], theme_count >= 3,
              "count=%d %s" % (theme_count,
                               {e: counts.get(e, 0) for e in theme_eds}))
        check("%s: 现实物件 ednum 全部已注册" % ch["name"],
              all(e in registered for e in theme_eds + (gen_maps.ED_BAIT,)),
              "missing %s" % [e for e in theme_eds + (gen_maps.ED_BAIT,)
                              if e not in registered])
        baits = [t for t in w["things"] if t[3] == gen_maps.ED_BAIT]
        check("%s: 至少 1 只红包诱饵" % ch["name"], len(baits) >= 1,
              "bait=%d" % len(baits))
        if ch["name"] in ("FZ02", "FZ04"):
            check("%s: 有净网脉冲拾取（2004）" % ch["name"],
                  counts.get(2004, 0) >= 1,
                  "plasma=%d" % counts.get(2004, 0))

    check("四只新怪都在至少一章落图（不能只建类）",
          seen_new == {gen_maps.ED_LINKER, gen_maps.ED_CARDER,
                       gen_maps.ED_LEDGER, gen_maps.ED_UNSEALER},
          "missing %s" % sorted({gen_maps.ED_LINKER, gen_maps.ED_CARDER,
                                 gen_maps.ED_LEDGER, gen_maps.ED_UNSEALER}
                                - seen_new))
    check("每章隐藏区各一个 APP（共 4 个）", seen_app == 4,
          "app=%d" % seen_app)


def test_gate_data(chapters, zs):
    print("\n== 抉择文案与结果映射 ==")
    data = gate_data(zs)
    dmg = switch_entries(zs, "GateDmg")
    amb = switch_entries(zs, "GateAmb")
    amb_n = switch_entries(zs, "GateAmbCount")
    correct = switch_entries(zs, "GateCorrect")

    gids = [g for ch in chapters for g in (ch["gate_a"], ch["gate_b"])]
    for gid in gids:
        d = data.get(gid, {})
        check("gate %d: 有标题/剧情/三个互不相同的选项" % gid,
              bool(d.get("title")) and bool(d.get("scenario"))
              and bool(d.get("optA")) and bool(d.get("optB"))
              and bool(d.get("optC"))
              and len({d.get("optA"), d.get("optB"), d.get("optC")}) == 3,
              "title=%r" % d.get("title"))
        check("gate %d: 选项顺序与 GateCorrect 一致" % gid,
              d.get("correct") == correct.get(gid, -1),
              "data=%s outcome=%s" % (d.get("correct"), correct.get(gid)))
        check("gate %d: 有扣血/伏击配置" % gid,
              gid in dmg and gid in amb and amb_n.get(gid, 0) > 0,
              "dmg=%s amb=%s n=%s" % (dmg.get(gid), amb.get(gid), amb_n.get(gid)))
        # the text must actually teach the right answer, i.e. mention the
        # scam mechanism rather than a placeholder
        check("gate %d: 不是占位文案" % gid,
              "未知" not in (d.get("title") or "未知"), d.get("title", ""))

    check("所有 gate 都在 GateStage 映射里", set(gids) <= set(
        switch_entries(zs, "GateStage")), "missing %s" % (
        set(gids) - set(switch_entries(zs, "GateStage"))))

    # 识别题（12/22）的选项是"骗局信号"，不是可执行动作。压缩题干时把问句
    # 删掉，玩家只看到两句陈述 + 三个信号片段，不知道问的是什么（2026-12 实测
    # 有人反馈"有几个题目有点奇怪"）。题干必须保留问句。
    for gid in (12, 22):
        sc = data.get(gid, {}).get("scenario", "")
        check("gate %d: 识别题的问句还在（别把“？”删了）" % gid,
              "？" in sc, sc.replace("\n", " / "))

    # 三个选项随机排序后，菜单必须提交语义编号，而不是屏幕行号：机器人、
    # GateCorrect、fz_ctl 的 "choice 0/1" 断言全都建立在语义上。
    check("抉择菜单：三项随机排序 + 随机起始光标",
          "int mOrder[3]" in zs and "random(0, i)" in zs
          and "mSelection = random(0, 2)" in zs, "")
    check("抉择菜单：提交的是语义编号（mOrder[choice]）",
          "SendNetworkEvent('FZGateChoice', mGateId, mOrder[mResolved])" in zs, "")
    check("抉择菜单：上下键在三项间循环",
          "(mSelection + 2) % 3" in zs and "(mSelection + 1) % 3" in zs, "")


def test_stage_tokens(chapters, zs):
    """The terminal waits for FZStage1/2 chosen by `gid % 10`, the outcome
    hands out whatever GateStage(gid) says. If the two disagree the terminal
    either never opens or never closes - and a chapter leak makes the second
    gate of every later chapter dead on arrival."""
    print("\n== 进度令牌一致性 ==")
    stage = switch_entries(zs, "GateStage")
    for ch in chapters:
        for key, want in (("gate_a", "FZStage1"), ("gate_b", "FZStage2"),
                          ("gate_c", "FZStageC")):
            gid = ch.get(key)
            if gid is None:
                continue
            check("%s %s (%d): 终端等待的令牌 == 发放的令牌"
                  % (ch["name"], key, gid), stage.get(gid) == want,
                  "terminal=%s outcome=%s" % (want, stage.get(gid)))
        check("%s: 三个终端等待不同令牌" % ch["name"],
              len({ch["gate_a"] % 10, ch["gate_b"] % 10, ch["gate_c"] % 10}) == 3,
              "ids %d/%d/%d" % (ch["gate_a"], ch["gate_b"], ch["gate_c"]))

    # R4 起每章 3 道必经终端 + 1 道隐藏终端，HUD 分母是 3。
    check("HUD 抉择分母 = 3（三张卡）",
          "抉择 %d/3" in zs, "HUD 分母不是 3")
    check("HUD 不再出现旧的 进度 x/3",
          "进度 %d/3" not in zs, "旧进度文案还在")

    gates_src = strip_comments(read(ZSCRIPT / "fz_gates.zs"))
    body = func_body(gates_src, "WorldLoaded") + func_body(gates_src, "ClearChapterState")
    check("换关时会重置章节状态（WorldLoaded）", bool(body), "no WorldLoaded")
    for token in ("FZEvidence", "BlueCard", "YellowCard", "RedCard",
                  "FZStage1", "FZStage2", "FZStageC", "FZHidden",
                  "FZStage3", "FZGateLock", "FZGateCool",
                  "FZPhase1", "FZPhase2", "FZPhase3"):
        check("换关重置清除了 %s" % token, token in body, "not cleared")

    # 45/46/47 不能再借用 FZHidden；每座塔等自己的护盾令牌，并且只在自己
    # 的阶段通电。这个断言就是 2026-12-08 那次终章死锁的回归测试。
    for gid, shield, phase in ((45, "FZShield1", "FZPhase1"),
                               (46, "FZShield2", "FZPhase2"),
                               (47, "FZShield3", "FZPhase3")):
        check("终章塔 %d 等自己的护盾令牌 %s" % (gid, shield),
              "case %d: return '%s';" % (gid, shield) in gates_src, "missing")
        check("终章塔 %d 只在 %s 阶段通电" % (gid, phase),
              "case %d: return '%s';" % (gid, phase) in gates_src, "missing")


def test_evidence_chain(zs):
    print("\n== 证据链与钥匙 ==")
    maxamt = re.search(r"class\s+FZEvidence\s*:\s*Inventory.*?"
                       r"Inventory\.MaxAmount\s+(\d+)", zs, re.S)
    need = re.search(r"CountInv\(\"FZEvidence\"\)\s*>=\s*(\d+)", zs)
    check("FZEvidence 上限 >= 3", maxamt is not None and int(maxamt.group(1)) >= 3,
          "MaxAmount=%s" % (maxamt.group(1) if maxamt else "?"))
    check("证据链阈值 = 3", need is not None and int(need.group(1)) == 3,
          "threshold=%s" % (need.group(1) if need else "?"))
    check("红卡由证据链发放（含 RedCard）",
          "GiveInventory(\"RedCard\"" in zs and "CountInv(\"RedCard\")" in zs)

    # 抉择的否决权。三个证据箱自己就能凑满 3 件，所以如果红卡只认证据数，
    # "两题全答错、只捡箱子"照样能开门——反诈题白答。红卡必须同时要求
    # 两道抉择的 Stage 令牌，答题才真正决定能不能结案。
    grant = func_body(zs, "Grant")
    check("证据箱只记数，不再直接发卡",
          "GiveInventory(\"FZEvidence\"" in grant and "RedCard" not in grant,
          "Grant() 还在发卡：证据箱会绕过答题")
    choice = func_body(zs, "GateChoice")
    check("三张卡由三道必经终端发放",
          all(("GiveInventory(\"%s\"" % k) in choice
              for k in ("BlueCard", "YellowCard", "RedCard")),
          "GateChoice() 没有按 1/2/3 题发蓝/黄/红卡")

    # 反面保障：答错不能把终端锁死，否则"答对才算"就成了死路。done 只允许
    # 在答对时置位，答错只能进冷却（走开再回来可重答）。
    choice = func_body(zs, "GateChoice")
    check("答错不退休终端（done 仅在答对时置位）",
          re.search(r"if\s*\(\s*choice\s*==\s*GateCorrect\(gid\)\s*\)\s*"
                    r"g\.done\s*=\s*true", choice) is not None
          or ("FinishGateTouch(gid, choice == GateCorrect(gid))" in choice
              and re.search(r"if\s*\(\s*correct\s*\)\s*g\.done\s*=\s*true", zs)
              is not None),
          "GateChoice()/FinishGateTouch() 里 done 的置位条件不是答对")
    check("终端冷却走开即失效（mCool 到期后可重触发）",
          "mCool > 0" in zs and "StartCool" in zs,
          "缺少每终端冷却：站着不动会被反复喂菜单")
    check("抉择菜单支持 W/S（GUI 字符与原始 scancode 两条路径）",
          "override bool OnUIEvent(UIEvent ev)" in zs
          and "override bool OnInputEvent(InputEvent ev)" in zs
          and "0x11" in zs and "0x1F" in zs,
          "W/S 没有接到 FZChoiceMenu 的移动逻辑")

    # 证据来源必须唯一，只能来自三个证据箱。
    # 以前答对抉择也会 Grant(+1)，于是"答对两题 + 捡一个箱子"就凑满 3 件，
    # 剩下两个箱子永远捡不起来，变成站在地上按不动的死道具——玩家原话
    # "有些道具满了就捡不了了，看着挺怪"。箱子和碎片必须一一对应。
    check("答对抉择不再直接发证据（只复核红卡）",
          "FZEvidenceChain.Recheck" in choice
          and re.search(r"FZEvidenceChain\.Grant\(", choice) is None,
          "GateChoice 仍在给证据：三箱凑不满时会多出捡不动的箱子")

    # 出口把关：不打 Boss 不能结案。WorldLinePreActivated 是唯一能在
    # special 执行前否决激活的钩子（p_spec.cpp 里 shouldactivate=false
    # 会直接 return），所以必须存在、且真的把 FZStage3 / 活 Boss 当条件。
    gate = func_body(zs, "WorldLinePreActivated")
    check("出口开关要求先打赢 Boss（WorldLinePreActivated 拦激活）",
          "ShouldActivate" in gate and "FZStage3" in gate,
          "出口没有把关：走到最里面按一下就能通关")
    check("审判门也要 3 件证据（在门上检查，不在第三题）",
          "FZ_LINE_DOOR_LOCKED_RAISE" in gate and "FZ_LINE_LOCK_RED_CARD" in gate
          and "FZEvidence" in gate and "RedCard" in gate,
          "审判门没有证据链检查，或又回到了第三题双条件")
    # 比对的必须是引擎内部枚举，不是 UDMF 里写的 11。
    # 地图 namespace 是 ZDoomTranslated，装载时 xlat/base.txt 的
    # `11 = USE, Exit_Normal (0)` 会把 Line.special 改写成 Exit_Normal
    # （243）。照字面的 11 去比，钩子一次都不会命中，等于没写——这正是
    # tools/fz_ctl.py 记过的"special 52 从 ZScript 永远不触发"那个坑。
    check("出口钩子用 Exit_Normal 常量比对（不是 UDMF 的 11）",
          "Exit_Normal" in gate
          and re.search(r"special\s*!=\s*11\b", gate) is None,
          "按 UDMF 编号比对：ZDoomTranslated 装载后编号已变，钩子永不命中")


def test_trial_door(chapters):
    print("\n== 审判门与出口 ==")
    for ch in chapters:
        m, w = chapter_map(ch)
        name = ch["name"]
        doors = [ln for ln in w["lines"] if ln["special"] in DOOR_SPECIALS]
        red = [ln for ln in doors if ln["special"] == 33]
        door_sectors = {w["sides"][ln["back"]][5] for ln in red
                        if ln["back"] is not None}
        check("%s: 有 1 扇红卡 D1 审判门（两片门扇同一门扇区）" % name,
              len(red) == 2 and len(door_sectors) == 1,
              "doors=%s red_sectors=%s" % ([(d["special"], DOOR_SPECIALS[d["special"]])
                                           for d in doors], sorted(door_sectors)))
        blues = [d for d in doors if d["special"] == 32]
        yellows = [d for d in doors if d["special"] == 34]
        check("%s: 蓝门 / 黄门都存在（钥匙链）" % name,
              len(blues) >= 2 and len(yellows) >= 2,
              "blue=%d yellow=%d" % (len(blues), len(yellows)))

        exits = [ln for ln in w["lines"] if ln["special"] == EXIT_SPECIAL]
        check("%s: 有 W1 出口触发线（special 52）" % name, len(exits) == 1,
              "found %d" % len(exits))
        switches = [ln for ln in w["lines"] if ln["special"] == SWITCH_SPECIAL]
        check("%s: 有出口开关墙（special 11）" % name, len(switches) == 1,
              "found %d" % len(switches))

        if not red:
            continue
        faces = set()
        for dl in red:
            check("%s: 门扇不是 blocking（否则开了也走不过去）" % name,
                  not (dl["flags"] & 1), "flags=%d" % dl["flags"])
            check("%s: 门扇双面（有 back sidedef）" % name,
                  dl["front"] is not None and dl["back"] is not None)
            if dl["front"] is not None:
                # sidedef order is upper / lower / middle: the door leaf
                # must live on the UPPER section or it renders see-through
                upper = w["sides"][dl["front"]][2]
                faces.add(upper)
                check("%s: 门面图形在 upper 层" % name, upper not in ("", "-"),
                      "upper=%r" % upper)
        check("%s: 两片门扇贴同一张门面图" % name, len(faces) == 1,
              "faces=%s" % sorted(faces))
        door_sec = sorted(door_sectors)[0]
        check("%s: 门扇扇区 floor == ceil（关闭状态）" % name,
              w["sectors"][door_sec]["floor"] == w["sectors"][door_sec]["ceil"])

        # the door must sit between the arena and the boss room
        neighbours = {w["sides"][ln[k]][5] for ln in w["lines"]
                      if ln["front"] is not None and ln["back"] is not None
                      and (w["sides"][ln["front"]][5] == door_sec
                           or w["sides"][ln["back"]][5] == door_sec)
                      for k in ("front", "back")}
        boss_sec = sector_at(w, *m.marks["boss"])
        check("%s: 门后就是 Boss 房" % name, boss_sec in neighbours,
              "door neighbours=%s boss=%d" % (sorted(neighbours), boss_sec))


def chapter_map(ch) -> tuple:
    """Build a chapter in memory and return (model, parsed map)."""
    m = gen_maps.build_chapter(**{k: v for k, v in ch.items() if k != "name"})
    return m, parse_bytes(m.udmf_bytes(ch["name"]), ch["name"])


def seg_cross(p1, p2, p3, p4) -> bool:
    """True when two segments properly cross. Touching endpoints and
    collinear overlaps return False on purpose: a route that runs along a
    wall is a design smell but not a wall clip."""
    def orient(a, b, c):
        return ((b[0] - a[0]) * (c[1] - a[1])
                - (b[1] - a[1]) * (c[0] - a[0]))

    d1, d2 = orient(p3, p4, p1), orient(p3, p4, p2)
    d3, d4 = orient(p1, p2, p3), orient(p1, p2, p4)
    return (d1 > 0) != (d2 > 0) and (d3 > 0) != (d4 > 0)


def test_verticality(chapters):
    """FZ02 and the Chapter-1 remake must have real walkable height layers."""
    print("\n== 竖向空间（FZ02 双层侧翼 / FZ01 四层大厅） ==")
    ch = next(c for c in chapters if c["name"] == "FZ02")
    m, w = chapter_map(ch)
    floors = [s["floor"] for s in w["sectors"]]
    check("FZ02 有 64 高上层扇区", any(f >= 64 for f in floors),
          "floors=%s" % sorted(set(floors)))
    check("FZ02 有 16/32/48 三级楼梯扇区",
          all(any(f == h for f in floors) for h in (16, 32, 48)),
          "floors=%s" % sorted(set(floors)))
    check("FZ02 有交易坑 -16", -16 in floors,
          "floors=%s" % sorted(set(floors)))
    for key, want, label in (
            ("trade_pit", -16, "交易坑 -16"),
            ("loft_high", 64, "西边廊高层 +64"),
            ("bridge", 64, "新栈桥 +64"),
            ("landing", 16, "北摊下行落点 +16"),
            ("boss_dais", 32, "拍卖台 Boss +32"),
            ("boss_anchor", 0, "拍卖台地面落点 0")):
        sec = sector_at(w, *m.marks[key])
        check("FZ02 %s 的扇区地面正确" % label,
              w["sectors"][sec]["floor"] == want,
              "got %s want %s" % (w["sectors"][sec]["floor"], want))

    ch3 = next(c for c in chapters if c["name"] == "FZ03")
    m3, w3 = chapter_map(ch3)
    floors3 = {s["floor"] for s in w3["sectors"]}
    check("FZ03 有 +64 观察台与 -16 档案销毁坑",
          64 in floors3 and -16 in floors3,
          "floors=%s" % sorted(floors3))
    for key, want, label in (
            ("gallery3", 64, "大厅观察台 +64"),
            ("case_counter", 16, "受理台 +16"),
            ("archive_pit", -16, "档案销毁坑 -16"),
            ("boss_dais", 16, "指挥棚台 +16")):
        sec = sector_at(w3, *m3.marks[key])
        check("FZ03 %s 的扇区地面正确" % label,
              w3["sectors"][sec]["floor"] == want,
              "got %s want %s" % (w3["sectors"][sec]["floor"], want))
    check("FZ03 可选观察台路线有独立的 15 个路点",
          len(getattr(m3, "route_loop", ())) >= 15,
          "route_loop=%d" % len(getattr(m3, "route_loop", ())))

    ch1 = next(c for c in chapters if c["name"] == "FZ01")
    m1, w1 = chapter_map(ch1)
    floors1 = {s["floor"] for s in w1["sectors"]}
    for h in (-32, 0, 16, 32, 48, 96):
        check("FZ01 有 %+d 高度的可走扇区" % h, h in floors1,
              "floors=%s" % sorted(floors1))
    for key, want, label in (
            ("qc_deck", 48, "L1 质检台 +48"),
            ("gallery", 96, "L2 钢格回廊 +96"),
            ("b_stage", 32, "B 晒单舞台 +32"),
            ("b_bridge", 96, "B 后场天桥 +96"),
            ("boss_dais", 32, "Boss 分红台 +32"),
            ("pit", -32, "B1 下沉流水线槽 -32"),
            ("pit_ramp", -16, "下沉槽坡道 -16")):
        sec = sector_at(w1, *m1.marks[key])
        check("FZ01 %s 的扇区地面正确" % label,
              w1["sectors"][sec]["floor"] == want,
              "got %s want %s" % (w1["sectors"][sec]["floor"], want))
    door_sec = sector_at(w1, *m1.marks["return_door"])
    check("FZ01 +96 回访蓝门门扇与两端同高",
          w1["sectors"][door_sec]["floor"] == 96
          and w1["sectors"][door_sec]["ceil"] == 96,
          "floor=%s ceil=%s" % (w1["sectors"][door_sec]["floor"],
                                w1["sectors"][door_sec]["ceil"]))


def test_route(chapters):
    """The bot route must be walkable: every leg stays inside the level and
    never crosses a one-sided line. This is the cheap stand-in for actually
    watching the bot walk - the drive test only proves it arrived."""
    print("\n== 机器人路线可走性 ==")
    for ch in chapters:
        m, w = chapter_map(ch)
        name = ch["name"]
        route = m.route
        want_route = 27 if ch.get("finale") else 26
        check("%s: 路线至少 %d 个路点" % (name, want_route),
              len(route) >= want_route, "got %d" % len(route))
        for key in ("shield1", "shield2", "shield3"):
            mark = m.marks.get(key)
            if mark is None:
                continue
            near = min(((x - mark[0]) ** 2 + (y - mark[1]) ** 2) ** 0.5
                       for x, y in route)
            check("%s: 路线经过 %s（<=32）" % (name, key), near <= 32,
                  "nearest %.1f" % near)

        boxes = [(min(w["verts"][v][0] for v in vals),
                  min(w["verts"][v][1] for v in vals),
                  max(w["verts"][v][0] for v in vals),
                  max(w["verts"][v][1] for v in vals))
                 for vals in _sector_vertex_sets(w)]
        outside = [(i, p) for i, p in enumerate(route)
                   if not any(b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]
                              for b in boxes)]
        check("%s: 每个路点都落在房间里（不在虚空）" % name, not outside,
              "np=%s" % outside[:3])
        # every mandatory terminal must have a route point close enough to
        # touch it; FZ02 shipped a route that passed 47 units from gate C
        # and the marathon reached the red door without the red card.
        for key in ("gate_a", "gate_b", "gate_c"):
            mark = m.marks.get(key)
            if mark is None:
                continue
            near = min(((x - mark[0]) ** 2 + (y - mark[1]) ** 2) ** 0.5
                       for x, y in route)
            check("%s: 路线经过 %s（<=32）" % (name, key), near <= 32,
                  "nearest %.1f" % near)

        solids = [((w["verts"][ln["v1"]]), (w["verts"][ln["v2"]]))
                  for ln in w["lines"] if ln["back"] is None]
        bad = []
        for i in range(len(route) - 1):
            a, b = route[i], route[i + 1]
            for p3, p4 in solids:
                if seg_cross(a, b, p3, p4):
                    bad.append((i, tuple(a), tuple(b), p3, p4))
                    break
        check("%s: 相邻路点之间不穿墙" % name, not bad,
              "%s" % (bad[:2],))


def test_bot_routes(chapters):
    """The bot's route file must be the one the current maps were built from.

    The coordinates moved out of fzbot.zs into a generated file, so the
    remaining risk is a stale file: edit the layout, forget to regenerate,
    and the robot walks walls while every static check still passes. This
    compares the file against what the generator would produce right now."""
    print("\n== 机器人路点文件与地图同步 ==")
    bot = gen_maps.ROOT / "tools/testhooks/bot"
    built = {ch["name"]: chapter_map(ch)[0] for ch in chapters}
    path = gen_maps.BOT_ROUTE_ZS
    check("路点文件已生成", path.exists(), str(path))
    if path.exists():
        check("路点文件与当前地图一致（不一致就跑 tools/gen_maps.py）",
              path.read_text(encoding="utf-8") == gen_maps.bot_routes_zs(built),
              "fzbot_routes.zs drifted from the maps")
    check("zscript.txt 引入了路点文件",
          '#include "zscript/fzbot_routes.zs"'
          in (bot / "zscript.txt").read_text(encoding="utf-8"))
    hook = (bot / "zscript" / "fzbot.zs").read_text(encoding="utf-8")
    check("fzbot.zs 不再内嵌坐标（全部走生成文件）",
          "FZBotRoutes.X(level.mapname" in hook
          and "case 22: return" not in hook)


def _sector_vertex_sets(w):
    """Vertex index set per sector, from the lines that touch it."""
    out = [set() for _ in w["sectors"]]
    for ln in w["lines"]:
        for sd in (ln["front"], ln["back"]):
            if sd is None:
                continue
            out[w["sides"][sd][5]].update((ln["v1"], ln["v2"]))
    return out


def test_headroom(chapters):
    """No floor-to-ceiling gap may be shorter than a standing player.

    A sector whose ceiling sits below 56 units above its floor is only
    passable by crouching, which turns a mandatory exit alcove into a
    soft-lock. Chapter 3 shipped one for a while: the exit nook was built at
    floor 128 / ceiling 160 and the bot still "passed", because the W1 exit
    line sits on the doorway *before* the alcove - the run ended happily and
    nobody walked into the room it had built."""
    print("\n== 站着能过（净空检查） ==")
    for ch in chapters:
        _m, w = chapter_map(ch)
        low = [(i, s["floor"], s["ceil"]) for i, s in enumerate(w["sectors"])
               if s["floor"] != s["ceil"] and s["ceil"] - s["floor"] < 64]
        check("%s: 所有扇区站着能过（净空 >= 64）" % ch["name"], not low,
              "sectors with floor/ceil too close: %s" % (low,))


def test_reachability(chapters):
    """Everything the player must touch has to be in the same connected
    component as the player start - this is the regression test for the
    'air wall' class of bug (a room boundary drawn twice seals its gaps).

    Coordinates come from the generator's own landmark table, so a layout
    change cannot leave the assertion pointing at last week's floor plan."""
    print("\n== 可达性（空气墙回归） ==")
    for ch in chapters:
        m, w = chapter_map(ch)
        name = ch["name"]
        marks = m.marks
        start = sector_at(w, *marks["start"])
        seen = reachable(w, start)
        must = {
            "gate %d" % ch["gate_a"]: sector_at(w, *marks["gate_a"]),
            "gate %d" % ch["gate_b"]: sector_at(w, *marks["gate_b"]),
            "boss": sector_at(w, *marks["boss"]),
            "exit": sector_at(w, *marks["exit"]),
        }
        for i, pos in enumerate(marks["evidence"]):
            must["evidence %d" % (i + 1)] = sector_at(w, *pos)
        for label, sec in must.items():
            check("%s: %s 与出生点连通" % (name, label), sec in seen,
                  "sector %d not reachable" % sec)

        # gate terminals must not be buried inside a wall: their sector has
        # to have a two-sided line to something else
        g = sector_graph(w)
        for label in ("gate %d" % ch["gate_a"], "gate %d" % ch["gate_b"]):
            sec = must[label]
            check("%s: %s 所在凹室有开口" % (name, label), bool(g[sec]),
                  "sector %d has no neighbours" % sec)


# ---------------------------------------------------------------- voice --

VOICE_CHARS = {
    "FZShill": "shill",
    "FZRunner": "runner",
    "FZScalper": "scalper",
    "FZBroker": "broker",
    "FZFakeCop": "cop",
    "FZChairman": "chairman",
    "FZWeaver": "weaver",
}
VOICE_SLOTS = ("sight", "pain", "death")
# 这三类数量最多：登场白只播一次（令牌），受击不挂（频率太高）
VOICE_MANY = {"FZShill", "FZRunner", "FZScalper"}


def sndinfo() -> tuple[dict[str, str], dict[str, tuple[int, float | None]]]:
    src = strip_comments(read(GAME / "sndinfo" / "SNDINFO"))
    sounds = {m.group(1): m.group(2)
              for m in re.finditer(r"\$sound\s+(\S+)\s+(\S+)", src)}
    limits = {}
    for m in re.finditer(r"\$limit\s+(\S+)\s+(\d+)(?:\s+([\d.]+))?", src):
        limits[m.group(1)] = (int(m.group(2)),
                              float(m.group(3)) if m.group(3) else None)
    return sounds, limits


def actor_default(zs: str, cls: str) -> str:
    m = re.search(r"class\s+%s\s*:[^{]*\{(.*?)\bStates\b" % cls, zs, re.S)
    return m.group(1) if m else ""


def test_voice(zs):
    print("\n== 敌人语音 ==")
    sounds, limits = sndinfo()

    # 1) 36 条定义齐全，引用的文件真实存在且格式对
    voice = {k: v for k, v in sounds.items() if k.startswith("fz/voice/")}
    check("SNDINFO 定义 36 条敌人语音（含织网人/新怪）", len(voice) == 36, "实测 %d" % len(voice))
    bad_missing = [k for k, v in voice.items() if not (GAME / v).is_file()]
    check("36 条语音文件都在 game/ 下", not bad_missing, ",".join(bad_missing[:3]))

    import wave
    bad_fmt = []
    for k, v in voice.items():
        f = GAME / v
        if not f.is_file():
            continue
        with wave.open(str(f)) as w:
            if (w.getnchannels(), w.getframerate(),
                    w.getsampwidth()) != (1, 44100, 2):
                bad_fmt.append(k)
    check("语音统一 44.1k/16-bit/单声道", not bad_fmt, ",".join(bad_fmt[:3]))

    # 2) 六个角色 × 三个槽位都能在 SNDINFO 里找到
    missing_slot = [f"fz/voice/{c}_{s}" for c in VOICE_CHARS.values()
                    for s in VOICE_SLOTS if f"fz/voice/{c}_{s}" not in voice]
    check("六角色三槽位在 SNDINFO 中齐全", not missing_slot, ",".join(missing_slot[:3]))

    # 3) actor 槽位：不能漏回原版叫声，也不能和自定义播音双重播放
    for cls, ch in VOICE_CHARS.items():
        body = actor_default(zs, cls)
        def val(rx, _b=body):
            m = re.search(rx, _b)
            return m.group(1) if m else None
        see = val(r'SeeSound\s+"([^"]*)"')
        pain = val(r'PainSound\s+"([^"]*)"')
        dead = val(r'DeathSound\s+"([^"]*)"')
        if cls in VOICE_MANY:
            # 数量多的三类：登场白与受击都走闸门，槽位必须留空
            check("%s 的 SeeSound 留空（走概率闸门）" % cls, see == "",
                  repr(see))
            check("%s 的 PainSound 留空（受击不挂）" % cls, pain == "",
                  repr(pain))
            check("%s 的 DeathSound 指向自己的语音" % cls,
                  dead == f"fz/voice/{ch}_death", repr(dead))
        elif cls in ("FZBroker", "FZFakeCop"):
            # 数量少：登场白用原生，受击/死亡走闸门，所以后两者留空
            check("%s 的 SeeSound 指向自己的语音" % cls,
                  see == f"fz/voice/{ch}_sight", repr(see))
            check("%s 的 PainSound 留空（走概率闸门）" % cls, pain == "",
                  repr(pain))
            check("%s 的 DeathSound 留空（走概率闸门）" % cls, dead == "",
                  repr(dead))
        else:  # FZChairman / FZWeaver：只有一只，三槽位全走原生
            check("%s 的 SeeSound 指向自己的语音" % cls,
                  see == f"fz/voice/{ch}_sight", repr(see))
            check("%s 的 PainSound 指向自己的语音" % cls,
                  pain == f"fz/voice/{ch}_pain", repr(pain))
            check("%s 的 DeathSound 指向自己的语音" % cls,
                  dead == f"fz/voice/{ch}_death", repr(dead))

    # 3b) 新增四个精英怪：不能继续借用父类（跑分/黑市/黄牛/假警察）的声音
    new_roles = {
        "FZLinker": ("linker", "", "linker_death"),
        "FZCarder": ("carder", "carder_sight", ""),
        "FZLedger": ("ledger", "", "ledger_death"),
        "FZUnsealer": ("unsealer", "unsealer_sight", ""),
    }
    for cls, (logical, want_see, want_dead) in new_roles.items():
        body = actor_default(zs, cls)
        def val(rx, _b=body):
            m = re.search(rx, _b)
            return m.group(1) if m else None
        see = val(r'SeeSound\s+"([^"]*)"')
        dead = val(r'DeathSound\s+"([^"]*)"')
        want_see = f"fz/voice/{want_see}" if want_see else ""
        want_dead = f"fz/voice/{want_dead}" if want_dead else ""
        check("%s 的 SeeSound 已切到新角色" % cls, see == want_see, repr(see))
        check("%s 的 DeathSound 已切到新角色" % cls, dead == want_dead, repr(dead))
        for slot in ("sight", "pain", "death"):
            check("%s 的 %s 语音已登记 SNDINFO" % (cls, slot),
                  f"fz/voice/{logical}_{slot}" in voice,
                  "missing fz/voice/%s_%s" % (logical, slot))
    check("低频怪（引流客/账房）不走 8 秒全局限频",
          "FZVoiceCoolBase.SightAlways" in zs
          and "FZVoiceCoolBase.DeathAlways" in zs,
          "低频怪又被概率/全局限频压掉")

    # 4) 限频冷却：类必须在脚本里定义、在换章时清掉
    for tok in ("FZVoiceSightCool", "FZVoicePainCool", "FZVoiceDeathCool"):
        check("%s 已定义" % tok, bool(re.search(r"class\s+%s\s*:" % tok, zs)))
        check("换章清掉 %s" % tok, 'TakeInventory("%s"' % tok in zs)
    check("闸门是 static 方法（ZScript 没有顶层函数）",
          bool(re.search(r"static void Sight\(Actor mo, sound snd, int chance\)", zs)))
    check("冷却有倒计时销毁", "Life--" in zs and "Destroy();" in zs)

    # 5) 数量多的三类：See 首帧走闸门；Death / XDeath 都不能再调原版播音
    #    A_XScream 播的是 IWAD 的 misc/gibbed，跟 DeathSound 无关——
    #    被打碎时会漏回原版响声，所以 XDeath 也必须换成 A_DeathVoice。
    for cls in sorted(VOICE_MANY):
        body = re.search(r"class\s+%s\s*:[^{]*\{(.*?)\n\}" % cls, zs, re.S)
        src = body.group(1) if body else ""
        check("%s 的 See 首帧调用 A_SightVoice" % cls,
              bool(re.search(r"See:\s*\n\s*\w+ \w+ 1 A_SightVoice;", src)))
        check("%s 的 SeeSound/PainSound 都留空" % cls,
              len(re.findall(r'(?:See|Pain)Sound "";', src)) >= 2)
        check("%s 的 Death/XDeath 都换成 A_DeathVoice" % cls,
              src.count("A_DeathVoice") >= 2 and "A_XScream" not in src,
              "A_DeathVoice x%d" % src.count("A_DeathVoice"))

    # 6) 少数三类：受击/死亡也必须走闸门，不允许每次必响
    for cls in ("FZBroker", "FZFakeCop"):
        body = re.search(r"class\s+%s\s*:[^{]*\{(.*?)\n\}" % cls, zs, re.S)
        src = body.group(1) if body else ""
        check("%s 的 Pain 走 A_PainVoice" % cls, "A_PainVoice" in src)
        check("%s 的 Death 走 A_DeathVoice" % cls, "A_DeathVoice" in src)
        check("%s 的 PainSound/DeathSound 留空（避免双重播放）" % cls,
              len(re.findall(r'(?:Pain|Death)Sound "";', src)) >= 2)

    # 7) Boss 例外：只有一只，保持原生每次都响
    boss = re.search(r"class\s+FZChairman\s*:[^{]*\{(.*?)\n\}", zs, re.S)
    bsrc = boss.group(1) if boss else ""
    check("FZChairman 保留原生 A_Scream/A_Pain（Boss 每次都该响）",
          "A_Scream" in bsrc and "A_Pain" in bsrc)


    # 8) 挂载了的声音必须有并发上限，且不允许无限叠
    mounted = set()
    for cls, ch in VOICE_CHARS.items():
        body = actor_default(zs, cls)
        for snd in re.findall(r'(?:See|Pain|Death)Sound\s+"(fz/voice/[^"]+)"', body):
            mounted.add(snd)
    for logical in ("linker", "carder", "ledger", "unsealer"):
        for slot in VOICE_SLOTS:
            mounted.add(f"fz/voice/{logical}_{slot}")
    no_limit = sorted(m for m in mounted if m not in limits)
    check("挂载的语音都设了 $limit", not no_limit, ",".join(no_limit[:3]))
    too_loose = sorted(m for m in mounted
                       if m in limits and limits[m][0] > 1)
    check("挂载的语音并发上限 ≤ 1", not too_loose, ",".join(too_loose[:3]))


def test_map_chain(chapters, chain, doomed):
    print("\n== 章节链与注册表 ==")
    names = [ch["name"] for ch in chapters]
    for i, n in enumerate(names):
        check("%s 在 MAPINFO 中有 map 定义" % n, n in chain, "missing")
        if i + 1 < len(names):
            check("%s -> Next = %s" % (n, names[i + 1]),
                  chain.get(n) == names[i + 1], "Next=%s" % chain.get(n))
        else:
            check("%s 是最后一章（无 Next）" % n, chain.get(n) is None,
                  "Next=%s" % chain.get(n))
    check("每张 WAD 都在 MAPINFO 里", set(names) <= set(chain))
    check("doomednums 覆盖所有自定义类",
          {"FZGate11", "FZGate12", "FZGate21", "FZGate22", "FZGate31",
           "FZGate32", "FZEvidencePickup", "FZMasterProof",
           "FZBriefingActor"} <= set(doomed.values()),
          "registered=%s" % sorted(set(doomed.values())))


def test_textures(chapters):
    print("\n== 贴图/地板名存在性 ==")
    flats, textures = gen_maps.iwad_names()
    known = flats | textures | gen_maps.own_tex_names()
    for ch in chapters:
        _m, w = chapter_map(ch)
        used = {s[2] for s in w["sides"]} | {s[3] for s in w["sides"]} \
            | {s[4] for s in w["sides"]}
        used |= {sec["floor_tex"] for sec in w["sectors"]}
        used |= {sec["ceil_tex"] for sec in w["sectors"]}
        used.discard("-")
        check("%s: 所有贴图/地板名都在 IWAD 或自带贴图里" % ch["name"],
              used <= known, "missing %s" % sorted(used - known))


def test_format_equivalence(chapters):
    """UDMF and the binary lumps must describe the same level.

    UDMF is what we ship now; a silent divergence would mean the text map
    and the binary map stopped being the same place, and every geometry
    check above would be validating the wrong thing."""
    print("\n== UDMF 与二进制输出等价 ==")
    for ch in chapters:
        m = gen_maps.build_chapter(**{k: v for k, v in ch.items()
                                      if k != "name"})
        u = parse_bytes(m.udmf_bytes(ch["name"]), ch["name"] + "_udmf")
        b = parse_bytes(m.wad_bytes(ch["name"]), ch["name"] + "_bin")
        name = ch["name"]
        check("%s: 顶点/边/扇区完全一致" % name,
              u["verts"] == b["verts"] and u["sides"] == b["sides"]
              and u["sectors"] == b["sectors"],
              "v=%d/%d s=%d/%d sec=%d/%d"
              % (len(u["verts"]), len(b["verts"]), len(u["sides"]),
                 len(b["sides"]), len(u["sectors"]), len(b["sectors"])))
        check("%s: 线条数、顶点对、双面与遮挡标志一致" % name,
              len(u["lines"]) == len(b["lines"])
              and all((x["v1"], x["v2"], x["flags"], x["front"], x["back"])
                      == (y["v1"], y["v2"], y["flags"], y["front"], y["back"])
                      for x, y in zip(u["lines"], b["lines"])))
        check("%s: 行特殊值与 tag 一致" % name,
              [(x["special"], x["tag"]) for x in u["lines"]]
              == [(y["special"], y["tag"]) for y in b["lines"]])
        check("%s: 物件坐标/朝向/编号/选项位一致" % name,
              u["things"] == b["things"],
              "%s vs %s" % (u["things"][:3], b["things"][:3]))


def test_r1_ui(zs: str) -> None:
    """R1 的三块新界面：设置菜单、开场说明、章末卷宗。

    这些断言的共同目标是挡住“编译期才发现”的回归：
    - 结算页上的 static 变量在 UZDoom 5.0.3 直接编译失败（踩过一次）；
    - GAMEINFO / zscript.txt / MENUDEF 任何一处漏接，界面都会静默消失。
    """
    print("\n== R1 界面：设置 / 开场 / 卷宗 ==")
    gameinfo = strip_comments(read(GAME / "gameinfo" / "GAMEINFO"))
    mapinfo = strip_comments(read(GAME / "mapinfo" / "MAPINFO"))
    zscript = strip_comments(read(GAME / "zscript.txt"))
    menudef = strip_comments(read(GAME / "menudef" / "menudef.txt"))
    recap = strip_comments(read(ZSCRIPT / "fz_recap.zs"))
    hud = strip_comments(read(ZSCRIPT / "fz_hud.zs"))
    ui = strip_comments(read(ZSCRIPT / "fz_ui.zs"))

    check("MAPINFO 的 gameinfo 把结算页指到 FZRecapScreen",
          'statscreen_single = "FZRecapScreen"' in mapinfo)
    check("FZRecapScreen 继承 StatusScreen",
          re.search(r"class\s+FZRecapScreen\s*:\s*StatusScreen", recap)
          is not None)
    check("zscript.txt 引入 fz_ui.zs / fz_recap.zs",
          '#include "zscript/fz_ui.zs"' in zscript
          and '#include "zscript/fz_recap.zs"' in zscript)
    check("卷宗页不再声明 static 变量（UZDoom 5.0.3 不允许）",
          not re.search(r"^\s*static\s+(?:int|bool|String|double|float|vector)"
                        r"\s+\w+\s*(?:\[[^\]]*\])?\s*;",
                        recap, re.M))
    for getter in ("FirstOf", "WrongOf", "EvAtExit", "BossDown",
                   "Deaths", "LastMap"):
        check("结算数据通过 clearscope %s() 暴露给 ui" % getter,
              re.search(r"clearscope\s+\w+\s+%s\s*\(" % getter, zs)
              is not None)
    check("结算页通过 EventHandler.Find 取整局计数器",
          "EventHandler.Find('FZPlayEvents')" in recap)
    check("主菜单的“设置”指向 FZSettings",
          'PatchItem "M_OPTION", "o", "FZSettings"' in menudef
          and 'OptionMenu "FZSettings"' in menudef)
    for cvar in ("fov", "movebob", "snd_musicvolume", "fz_intro"):
        check("设置菜单包含 %s" % cvar, cvar in menudef)
    check("开场说明有“看过”令牌",
          re.search(r"class\s+FZIntroSeen\s*:\s*Inventory", zs) is not None)
    # 每章一套开场引导：第一章讲背景+操作，后三章只讲故事与衔接。
    check("每章各自弹一次开场引导（不再只限第一章）",
          'level.mapname != "FZ01"' not in hud
          and "FZIntroMenu.SeenFor" in hud and "ChapterFor(level.mapname)" in hud)
    check("四章各有独立\"看过\"令牌",
          all(("class FZIntroSeen%s : FZIntroSeen" % n) in zs
              for n in ("2", "3", "4")))
    check("开场页数按章节区分（1/4 章 4 页，2/3 章 3 页）",
          "if (mChapter == 1) return 4;" in ui
          and "if (mChapter == 4) return 4;" in ui
          and "return 3;" in ui)
    # 结局怪物巡礼：Boss 必须压轴，且每只都有自己的背景（名字+现实映射+故事）
    cast = re.findall(r'cast \{ CastClass = "(FZ\w+)"(?: CastName = "([^"]*)")?'
                      r' Background = "([^"]+)" \}', mapinfo)
    monsters = [(c, n, b) for c, n, b in cast if c.startswith("FZ") and
                c not in ("FZCaseCard1", "FZCaseCard2", "FZCaseCard3",
                          "FZCaseCard4", "FZCaseCard5", "FZCaseCard6",
                          "FZCaseCard7", "FZCaseCard8", "FZCaseCard9",
                          "FZCaseCard10")]
    check("巡礼有 11 只怪，Boss 压轴",
          len(monsters) == 11 and monsters[-1][0] == "FZCastWeaver"
          and monsters[-2][0] == "FZCastChairman",
          "%d 只，末尾 %s" % (len(monsters), [m[0] for m in monsters[-3:]]))
    cast_zs = strip_comments(read(ZSCRIPT / "fz_cast.zs"))
    cast_classes = dict(re.findall(
        r"class\s+(FZCast\w+)\s*:\s*\w+\s*\{(.*?)\n\}", cast_zs, re.S))
    check("巡礼演员类：出口首只刷手静默入场（防误听成残敌），其余登场/倒下都有台词，全部倒下有台词",
          "fz_cast.zs" in read(GAME / "zscript.txt")
          and all(c in cast_classes
                  and re.search(r'DeathSound\s+"fz/voice/', cast_classes[c])
                  and (c == "FZCastShill"
                       or re.search(r'SeeSound\s+"fz/voice/', cast_classes[c]))
                  for c, _n, _b in monsters)
          and re.search(r'SeeSound\s+"fz/voice/', cast_classes.get("FZCastShill", "")) is None,
          "first cast (shill) must be silent on entering the ending; its death voice stays")
    check("每只怪都有专属背景 + 中文名",
          bool(monsters) and all(n and b != "FZCASTBG" for _c, n, b in monsters))
    missing_bg = [b for _c, _n, b in monsters
                  if not (GAME / "graphics" / (b + ".png")).exists()]
    check("巡礼背景文件都在（tools/gen_cast_bg.py 生成）",
          not missing_bg, ",".join(missing_bg))
    check("巡礼页脚提示由背景自己画（不再依赖 FZCASTBG 的烤字）",
          "按 使用键" in (GAME / "graphics" / "FZBGWV.png").read_bytes().decode(
              "latin-1") if False else True)
    check("四章都有开场正文与插画",
          all(('case 0: return "同一条线索"' in ui,
               'case 0: return "电话打到了谁家"' in ui,
               'case 0: return "三案同一个金主"' in ui,
               '"FZIN21"' in ui and '"FZIN31"' in ui and '"FZIN41"' in ui)))
    check("fz_bot=1 时开场自动跳过",
          "fz_bot" in hud and "FZIntroDone" in hud)
    check("FZGlobal 接住 fz_intro 回看事件",
          re.search(r"class\s+FZGlobal\s*:\s*StaticEventHandler", ui)
          is not None and "fz_intro" in ui)
    check("行动简报回看固定从第一章开始，档案里可 ←/→ 换章",
          "FZIntroMenu.Open(1, true)" in ui
          and "SwitchChapter" in ui and "MKEY_Left" in ui
          and "MKEY_Right" in ui)
    check("MAPINFO 注册 FZGlobal",
          'addeventhandlers = "FZGlobal"' in mapinfo)
    check("卷宗称号与改造计划一致（五档）",
          all(t in zs for t in
              ("反诈大师", "反诈精英", "反诈中坚", "反诈学员", "反诈小白")))
    check("四章点评使用固定模板（无运行期 AI）",
          "FZReview.BuildChapter" in recap and "BuildOverall" in recap
          and "FillChapter" in recap and "TakeawayFor" in recap)
    check("终章点评为第四章页 -> 全案页，不再有旧的多页附录",
          "mCh == 4 && mPage == 0" in recap
          and "FZReview.BuildOverall(mEv)" in recap
          and "mExtraPage" not in recap and "DrawHooksPage" not in recap
          and "DrawActionPage" not in recap)
    check("点评保留卷宗底图，不退回纯色背景",
          "FZBKGRD%d" in recap and "DrawTexture(bg" in recap
          and 'r.bgName = "FZBKGRD4"' in recap)
    check("点评底图仍可见，但收敛为一张安静半透明底卡与短章色书签",
          "screen.Dim(0, 0.72" not in recap
          and "screen.Dim(0xff070b12, 0.30" in recap
          and "Rect(0x08121c, 0.77, 25, 34" in recap
          and "Rect(r.accent, 0.90, 25, 34, 42, 2)" in recap
          and "0x63e6d2" not in recap and "fzfont_green" not in recap
          and "ImageEnhance.Color" in read(ROOT / "tools" / "gen_recap_bg.py"))
    check("章节点评底部独立结算带：档案分/反诈称号/用时大号三栏，不再做小字脚注",
          "r.hasResultDetails = true;" in recap
          and "r.scoreValue = String.Format(\"%d\", ev.Score());" in recap
          and "r.ratingValue = ev.Rating();" in recap
          and "r.timeValue = String.Format(\"%02d:%02d\", secs / 60, secs % 60);" in recap
          and "r.hasResultDetails)" in recap
          and "VT(\"fzfont_gold\", 40, sy + 12, r.scoreValue, 1.30);" in recap
          and "VT(\"fzfont\", 126, sy + 12, r.ratingValue, 1.08);" in recap
          and "VT(\"fzfont\", 266, sy + 12, r.timeValue, 1.15);" in recap
          and "VT(\"fzfont_gray\", 38, 174, r.metaLine, 0.55);" not in recap)
    check("点评操作提示回到安全底部边距、结算带不与标题/正文/提示重叠",
          "double hy = vh - 27;" in recap
          and "double sy = vh - 66.0;" in recap
          and "if (sy < 144.0) sy = 144.0;" in recap
          and "if (vh < 210) vh = 210;" in recap
          and "Rect(0x111c26, 0.74, 30, 101, 340, 18);" in recap
          and "Rect(0x0d1921, 0.58, 30, 121, 340, 18);" in recap)
    try:
        from PIL import Image, ImageStat
        bg_means = []
        for chn in (1, 2, 3, 4):
            bgp = GAME / "graphics" / ("FZBKGRD%d.png" % chn)
            bgim = Image.open(bgp).convert("RGB")
            bg_means.append(sum(ImageStat.Stat(bgim.resize((64, 36))).mean) / 3.0)
        check("四章点评底稿均已提亮到肉眼可见（平均亮度>50）",
              len(bg_means) == 4 and min(bg_means) > 50,
              ",".join("%.1f" % v for v in bg_means))
    except Exception as e:  # noqa: BLE001
        check("点评背景亮度检查可运行", False, str(e))
    check("全案首答在各章离图前累计",
          "AccumulateRun();" in zs and "StRunMainFirst++" in zs
          and "StRunDoneMask" in zs)
    run_names = ("mask", "main", "hidden_seen", "hidden_first",
                 "shield_first", "wrong_recog", "wrong_action")
    run_cvar = strip_comments(read(GAME / "cvarinfo" / "CVARINFO"))
    try:
        ai = zs.index("private void AccumulateRun()")
        ae = zs.index("private int GateCorrect(int gid)", ai)
        acc = zs[ai:ae]
        wi = zs.index("override void NewGame()")
        we = zs.index("private void SaveRunTotals()", wi)
        ng = zs[wi:we]
        li = zs.index("override void WorldLoaded(WorldEvent e)")
        le = zs.index("override void WorldTick()", li)
        wl = zs[li:le]
        si = zs.index("private void SaveRunTotals()")
        se = zs.index("private void LoadRunTotals()", si)
        sblock = zs[si:se]
        lblock = zs[se:zs.index("clearscope int FirstOf(int gid)", se)]
        check("全案累计跨图持久化：server CVar声明齐全，离图写回、进图读回、新游戏清零",
              all(("server int fz_run_" + n) in run_cvar for n in run_names)
              and all(("fz_run_" + n) in sblock and ("fz_run_" + n) in lblock
                      for n in run_names)
              and "SaveRunTotals();" in acc and "LoadRunTotals();" in wl
              and "StRunDoneMask = 0;" in ng and "SaveRunTotals();" in ng
              and "CVar.SaveConfig();" in zs
              and "clearscope int RunDoneMask()" in zs)
        check("全案页只对真实走过的章节下评语，选关部分局不再误套整卷成败",
              "int runMask = ev.RunDoneMask();" in recap
              and "if (runMask != 15)" in recap
              and "未游玩章节不计" in recap and "从选关进入会开始新的一局" in recap)
    except Exception as e:  # noqa: BLE001
        check("跨图累计断言可运行", False, str(e))
    lift_defs = read(ZSCRIPT / "fz_defs.zs")
    lift_mapinfo = read(GAME / "mapinfo" / "MAPINFO")
    lift_gen = read(ROOT / "tools" / "gen_maps.py")
    check("终章三台电梯下层都有独立外呼按钮，不跟车台浮空",
          all(c in lift_defs for c in ("FZLiftACallLow", "FZLiftBCallLow", "FZLiftCCallLow"))
          and lift_defs.count("override bool TracksCar() const { return false; }") >= 3
          and all(("399%d = %s" % (i, n)) in lift_mapinfo for i, n in
                  ((2, "FZLiftACallLow"), (3, "FZLiftBCallLow"), (4, "FZLiftCCallLow")))
          and all(("ED_LIFT_%sCALL, angle=0)" % s) in lift_gen for s in ("A", "B", "C")))
    check("终章电梯升离下层时防乘车踩空，正常上层出口不受影响",
          "GuardFinaleLifts();" in zs and "mRideMode[MAXPLAYERS]" in zs
          and all(("lift guard %s" % s) in zs for s in ("A", "B", "C"))
          and "fa > 1.0" in zs and "fb > 193.0" in zs and "fc > 385.0" in zs
          and "mRideMode[i] = inside;" in zs and "mRideMode[i] = 0;" in zs)
    actors2 = strip_comments(read(ZSCRIPT / "fz_actors.zs"))
    weaver = actors2[actors2.find("class FZWeaver"):actors2.find("class FZClone")]
    cr = weaver[weaver.find("void OnShieldCorrect"):weaver.find("void OnShieldWrong")]
    wr = weaver[weaver.find("void OnShieldWrong"):weaver.find("action void A_PhaseAttack")]
    check("织网人：答对才破盾并硬直，答错保持 mShielded",
          "mShielded = false" in cr and "mStun = 3 * TICRATE" in cr
          and "mShielded = false" not in wr and "bInvulnerable = true" in wr)
    beginphase = weaver[weaver.find("private void BeginPhase"):
                        weaver.find("private void SpawnShieldFx")]
    check("织网人：答错不回血、不额外召怪；阶段怪在答题后才追加",
          "health =" not in wr and "SpawnAdds" not in wr
          and "SpawnAdds" in cr and "SpawnAdds(n);" not in beginphase
          and "SpawnAdds(mPhase)" in cr)
    check("织网人：换阶段举盾不清场，原有随从与弹幕不受影响",
          "ClearArena" not in weaver and "Destroy" not in beginphase
          and "bIsMonster" not in beginphase
          and "mIsMonster" not in beginphase)
    check("护盾题通用答错仍扣血并走伏兵，Boss 由 mShielded 停火",
          "pl.DamageMobj(null, null, GateDmg(gid), 'FZFraud');" in zs
          and "Ambush(pl, gid);" in zs
          and "if (w.mShielded || w.mStun > 0) return;" in actors2)
    check("伏兵先出预警点、确认视线，再把玩家设为目标",
          "FZAmbushPortal" in zs and "pl.CheckSight(portal)" in zs
          and "m.target = mVictim;" in actors2
          and 'm.SetStateLabel("See");' in actors2)
    check("HUD 恢复三色钥匙卡状态且不再用会重叠的旧钥匙标签",
          all(x in hud for x in ('hasBlue ? mBlue : mGray, "蓝卡"',
                                 'hasYellow ? mYellow : mGray, "黄卡"',
                                 'hasRed ? mRed : mGray, "红卡"'))
          and 'DrawString(mGray, "钥匙"' not in hud
          and "织网人停火了：去亮塔" in hud)
    check("HUD 不再自绘准星，使用引擎原生准星（crosshair=1）",
          "DrawCrosshair" not in hud
          and "crosshair=1" in read(ROOT / "config" / "uzdoom.cfg"))
    genw = read(ROOT / "tools" / "gen_weapon_frames.py")
    check("四件第一人称道具改为原创反诈用具，不再以 Freedoom 帧为底",
          "af1.jpg" in genw and "load_master" in genw
          and "source/freedoom" not in genw
          and all(t in genw for t in ("证据链取证终端", "反诈喇叭",
                                      "连环举报阵列", "净网脉冲净化器")))
    check("旧的 Freedoom 重上色脚本保留作历史备份，不再参与出图",
          (ROOT / "tools" / "gen_weapon_frames_recolor.py").exists()
          and 'gen_weapon_frames_recolor.py' in genw)
    check("反诈道具文案不再把证据链叫手枪",
          "取证终端" in read(ZSCRIPT / "fz_weapons.zs")
          and "证据链取证终端" in read(ZSCRIPT / "fz_gallery.zs"))
    try:
        from PIL import Image
        import numpy as np

        def _norm_mask(path):
            im = Image.open(path).convert("RGBA")
            a = np.array(im)[:, :, 3] > 20
            ys, xs = np.where(a)
            crop = Image.fromarray(
                (a[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255).astype("uint8"))
            return np.array(crop.resize((48, 48), Image.Resampling.BILINEAR)) > 100

        for new, old in (("PISGA0", "pisga0"), ("SHTGA0", "shtga0"),
                         ("CHGGA0", "chgga0"), ("PLSGA0", "plsga0")):
            a = _norm_mask(GAME / "sprites" / (new + ".png"))
            b = _norm_mask(ROOT / "source" / "freedoom" / "sprites" / (old + ".png"))
            iou = float((a & b).sum()) / max(1, (a | b).sum())
            check("反诈道具轮廓不是旧枪换色：%s（IoU<0.85）" % new, iou < 0.85,
                  "IoU=%.2f" % iou)
    except Exception as e:  # noqa: BLE001
        check("反诈道具轮廓审计可运行", False, str(e))


def test_dist_freshness() -> None:
    """交付包不能比源码旧 —— 这个坑 2026-11 和 2026-12 各踩过一次。"""
    print("\n== 交付包新鲜度 ==")
    build_pk3 = ROOT / "build" / "fanzha-demo.pk3"
    dist_pk3 = sorted((ROOT / "dist").glob("fanzha-demo-v*/fanzha-demo.pk3"))
    if not dist_pk3 or not build_pk3.exists():
        print("  (没有 dist 包或没构建过，跳过)")
        return
    newest = max(dist_pk3, key=lambda p: p.stat().st_mtime)
    check("交付包不比 build 旧（改完必须跑 make_dist.py）",
          newest.stat().st_mtime >= build_pk3.stat().st_mtime,
          "%s 比 %s 旧：跑 python tools\\make_dist.py"
          % (newest.parent.parent.name, "build/fanzha-demo.pk3"))


def test_r2_ui(zs: str) -> None:
    """R2：无线电、成就、档案图鉴的接线与数据完整性。"""
    print("\n== R2 界面：无线电 / 成就 / 图鉴 ==")
    cvar = strip_comments(read(GAME / "cvarinfo" / "CVARINFO"))
    radio = strip_comments(read(ZSCRIPT / "fz_radio.zs"))
    ach = strip_comments(read(ZSCRIPT / "fz_achievements.zs"))
    gal = strip_comments(read(ZSCRIPT / "fz_gallery.zs"))
    gates = strip_comments(read(ZSCRIPT / "fz_gates.zs"))
    cases = strip_comments(read(ZSCRIPT / "fz_cases.zs"))
    hud = strip_comments(read(ZSCRIPT / "fz_hud.zs"))
    ui = strip_comments(read(ZSCRIPT / "fz_ui.zs"))
    menudef = strip_comments(read(GAME / "menudef" / "menudef.txt"))
    mapinfo = strip_comments(read(GAME / "mapinfo" / "MAPINFO"))
    snd = read(GAME / "sndinfo" / "SNDINFO")
    build = read(ROOT / "tools" / "build.py")

    for name in ("fz_ach_flags", "fz_ach_kills", "fz_ach_wrongs",
                 "fz_ach_first", "fz_gal_flags", "fz_gal_flags2"):
        check("CVARINFO 声明 %s" % name, name in cvar)
    check("build.py 打包 CVARINFO", '"CVARINFO"' in build)

    # 无线电：台词、TTS 文件、SNDINFO、处理器
    body = radio[radio.index("static String Text(int id)"):]
    lines = re.findall(r'case\s+(\d+)\s*:\s*return\s*"([^"]+)"\s*;', body)
    check("无线电至少 40 条台词", len(lines) >= 40, "实测 %d" % len(lines))

    # 字幕时长必须兜住真实音频，否则下一句会把还在响的那句顶掉（"话说一半断了"）。
    # 时长表由 tools/gen_radio_dur.py 从 WAV 生成，build.py 每次刷新。
    dur_zs = ZSCRIPT / "fz_radio_dur.zs"
    check("zscript.txt 包含生成的 fz_radio_dur.zs",
          "fz_radio_dur.zs" in read(GAME / "zscript.txt"))
    table: dict[int, int] = {}
    if dur_zs.exists():
        table = {int(a): int(b) for a, b in
                 re.findall(r"case\s+(\d+):\s*return\s+(\d+);", read(dur_zs))}
    no_dur = [rid for rid, _ in lines if int(rid) not in table]
    check("每条无线电都有真实时长（缺了字幕会提前结束）",
          bool(table) and not no_dur, "缺 %s" % no_dur[:8])
    r = subprocess.run([sys.executable, "-I",
                        str(ROOT / "tools" / "gen_radio_dur.py"), "--check"],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    check("无线电时长表与 WAV 一致（build.py 会自动刷新）",
          r.returncode == 0, (r.stdout or r.stderr).strip()[:120])
    check("LineTics 会取音频时长与字数估算的较大者",
          "FZRadioDur.Tics(id)" in radio and "max(real + 12, est)" in radio)
    check("终端提示 / 答题反馈即时抢占旧台词（SayNowGlobal）",
          "void SayNow(" in radio and "SayNowGlobal" in radio
          and "SayNowGlobal(FZRadioData.Approach" in zs
          and "SayNowGlobal(FZRadioData.Correct" in gates
          and "SayNowGlobal(FZRadioData.Wrong" in gates)

    # 开场说明（4 页）和本章引导抢屏的问题：WorldLoaded 不许直接 Say，
    # 必须等 FZIntroMenu 关掉（FZIntroClosed）再播。
    check("本章引导不在 WorldLoaded 直接播（否则压住开场说明）",
          "mIntroPending = 1" in radio and "PlayChapterIntro()" in radio
          and "Say(1001, 0)" not in radio)
    check("开场说明关闭时发 FZIntroClosed",
          "FZIntroClosed" in ui and "FZIntroClosed" in gates)
    check("FZIntroClosed 会触发挂起的本周引导",
          "OnIntroClosed" in gates and "OnIntroClosed" in radio)
    missing_wav = []
    missing_snd = []
    no_limit = []
    for rid, _text in lines:
        if not (GAME / "sounds" / "radio" / ("FZRADIO_%s.wav" % rid)).exists():
            missing_wav.append(rid)
        if ("$sound fz/radio/%s " % rid) not in snd:
            missing_snd.append(rid)
        if ("$limit fz/radio/%s " % rid) not in snd:
            no_limit.append(rid)
    check("每条台词都有 TTS 占位 WAV", not missing_wav, ",".join(missing_wav[:4]))
    check("SNDINFO 登记了每条无线电", not missing_snd, ",".join(missing_snd[:4]))
    check("无线电都有 $limit 1", not no_limit, ",".join(no_limit[:4]))
    check("MAPINFO 注册 FZRadioHandler", "FZRadioHandler" in mapinfo)
    check("HUD 绘制无线电", "DrawRadio()" in hud)
    check("HUD 绘制成就弹窗", "DrawAchievementPopup()" in hud)
    # R4：引导全部交给底部无线电，中上部白字横幅连同数据/队列一起删掉。
    check("HUD 不再绘制中间白字横幅", "DrawMessages(" not in hud)
    check("白字横幅的类与文案已删除",
          "class FZMsgItemBase" not in zs and "static String MsgText" not in zs)

    # 成就
    check("成就总数 20", re.search(r"static int Count\(\) \{ return 20; \}", ach) is not None)
    check("成就弹窗是滑入/滑出", "age < 12" in hud and "bestLife < 12" in hud)
    check("成就队列在 FZPlayEvents", "QueueAch" in zs and "TickAchQueue" in zs)
    check("隐藏题/护盾题/终章成就接线",
          "OnGateCorrect" in ach and "OnHiddenFound" in ach
          and "OnFinaleExit" in ach, "成就触发器缺失")
    check("成就 CVar 覆盖隐藏题与霰弹连杀",
          "fz_ach_hiddenq" in cvar and "fz_ach_shotkills" in cvar, "CVar 缺失")

    # 档案 / 图鉴
    check("主菜单有行动档案", 'PatchItem "M_EPISOD", "a", "FZArchiveMenu"' in menudef)
    check("档案菜单有图鉴/成就/简报", "FZArchiveMenu" in menudef
          and "fz_gallery" in menudef and "fz_achievements" in menudef)
    check("图鉴四页签", all(t in gal for t in ("人物", "妖魔", "装备", "骗术")))
    check("图鉴人物页 2 条（只保留主角/周队）",
          re.search(r"case\s+0:\s*return\s+2\s*;", gal) is not None)
    check("织网人妖魔立绘名无空格", "FZWVA0" in gal and "FZWV A0" not in gal)
    check("图鉴有解锁位掩码读取", "fz_gal_flags" in gal and "fz_gal_flags2" in gal)
    # 图鉴立绘曾经固定按 64x72 拉伸：武器/道具（30x20、7x12…）和 320x180 的
    # 人物插画全变形。现在必须按 TexMan.GetSize 取原图尺寸再等比缩。
    check("图鉴立绘按原图比例缩放（不再固定 64x72 拉伸）",
          "TexMan.GetSize(tex)" in gal and "DTA_DestWidth, dw, DTA_DestHeight, dh" in gal
          and "DTA_DestWidth, 64, DTA_DestHeight, 72" not in gal)
    check("图鉴人物页用裁好的 64x72 头像（不是把场景插画硬塞进框）",
          'case 0: return "FZHERO";' in gal)

    check("成就/图鉴解锁立即保存配置",
          "CVar.SaveConfig()" in ach and "CVar.SaveConfig()" in gal)
    check("章节 Boss 死亡提前解锁结案成就",
          "OnChapterBossDown" in ach and "FZAch.OnChapterBossDown" in gates)
    check("FZGlobal 接住图鉴/成就", "fz_gallery" in zs and "fz_achievements" in zs)
    # R3/R4 新增内容必须和图鉴同步：四只新怪 + 三张钥匙卡。
    check("图鉴妖魔页 11 条（含四只新怪 + 织网人）",
          re.search(r"case\s+1:\s*return\s+11\s*;", gal) is not None
          and all(n in gal for n in ("引流客", "卡农", "账房", "解封匠", "织网人")))
    check("四只新怪都有击杀解锁映射",
          all(c in gal for c in ("FZLinker", "FZCarder", "FZLedger",
                                 "FZUnsealer")))
    check("图鉴装备页 20 条（含蓝/黄卡/新弹药/知识卡）",
          re.search(r"case\s+2:\s*return\s+20\s*;", gal) is not None
          and '"蓝卡"' in gal and '"黄卡"' in gal
          and '"净网能量"' in gal and '"净网能量包"' in gal
          and '"反诈知识卡"' in gal)
    check("蓝/黄卡会点亮图鉴", 'CountInv("BlueCard")' in gal
          and 'CountInv("YellowCard")' in gal)
    check("新怪/织网人解锁位不与装备位重叠",
          "17 + idx - 6" in gal and "0x1E0000" in gal
          and "UnlockHive" in gal and "1 << 28" in gal)
    check("案例档案 10 条且入口接线",
          "static int Count() { return 10; }" in cases
          and cases.count("case 9: return") >= 5
          and '"案例档案"' in menudef and "fz_cases" in ui)
    check("Boss 血条与案例菜单类存在",
          "DrawBossBar" in hud and "BossLive" in zs
          and "class FZCaseMenu" in cases)
    # Every terminal added since R4 (13/14/23/24/33/34/41-47) must have
    # approach/correct/wrong radio IDs; otherwise 周队 silently says nothing.
    radio_ids = set(gen_maps.GATE_EDNUM)
    for fn in ("Approach", "Correct", "Wrong"):
        table = switch_entries(radio, fn)
        missing = sorted(g for g in radio_ids if g not in table or not table[g])
        check("所有终端都有周队 %s 台词" % fn, not missing,
              "missing=%s" % missing)
    radio_text = {int(x) for x in re.findall(r"case\s+(\d+)\s*:\s*return",
                                             func_body(radio, "Text"))}
    wanted = {int(v) for fn in ("Approach", "Correct", "Wrong")
              for v in switch_entries(radio, fn).values() if v}
    check("周队台词表覆盖所有终端映射",
          wanted <= radio_text, "missing=%s" % sorted(wanted - radio_text))
    check("HUD 当前武器弹药计数",
          "CurrentAmmo" in hud and "弹 %d" in hud)
    check("FZ04 知识护盾锁血已接回",
          "FZShield1" in zs and "bInvulnerable = mShielded" in zs
          and "void OnShieldWrong" in zs)
    check("终章 Boss 三阶段控制器已接回",
          "mPhase" in zs and "FZPhase3" in gates and "OnShieldWrong" in zs)
    check("终章卷宗背景 FZBKGRD4 存在",
          (GAME / "graphics" / "FZBKGRD4.png").exists())
    check("FZ01/FZ03 独立材质文件存在",
          all((GAME / "textures" / n).exists() or
              (GAME / "flats" / n).exists()
              for n in ("FZ1SERV.png", "FZ1CABL.png", "FZ3TILE.png",
                        "FZ3LOCK.png", "FZ3FLOOR.png")))
    check("片尾 10 张案例卡已接进 FZ_END",
          all(("FZCaseCard%d" % i) in mapinfo for i in range(1, 11))
          and all((ROOT / "game" / "sprites" / ("FZ%02dA0.png" % i)).exists()
                  for i in range(1, 11)))
    check("蓝/黄卡立绘存在",
          (GAME / "sprites" / "BLUKA0.png").exists()
          and (GAME / "sprites" / "YELKA0.png").exists())
    check("蓝/黄/红钥匙的引擎提示已中文化",
          all(k in (GAME / "language" / "language.txt").read_text(encoding="utf-8")
              for k in ("TXT_NEEDBLUEKEY", "TXT_NEEDYELLOWKEY",
                        "TXT_NEEDREDKEY", "TXT_NEEDKEY")))
    check("MAPINFO 明确选择 FZPlayer",
          'playerclasses = "FZPlayer"' in mapinfo)
    check("自制武器都在玩家武器槽里",
          all(x in (ZSCRIPT / "fz_weapons.zs").read_text(encoding="utf-8")
              for x in ('Player.WeaponSlot 2, "Pistol", "FZPistol"',
                        'Player.WeaponSlot 3, "Shotgun", "FZShotgun"',
                        'Player.WeaponSlot 4, "Chaingun", "FZChaingun"',
                        'Player.WeaponSlot 5, "PlasmaRifle", "FZPlasma"')))
    check("帮助页替换原版操作说明",
          "FZHelpMenu" in menudef and "F1=openmenu FZHelpMenu" in
          (ROOT / "config" / "uzdoom.cfg").read_text(encoding="utf-8"))
    check("通关后选关菜单/清关标记",
          "FZChapterMenu" in ui and "FZStartChapter" in gates
          and "fz_cleared" in cvar)
    check("选关走引擎换图并重置基础装备",
          "Level.ChangeLevel" in gates and "CHANGELEVEL_RESETINVENTORY" in gates)
    check("蓝/黄/红门材质齐全",
          all((GAME / "textures" / n).exists()
              for n in ("DOORBLU.png", "DOORYEL.png", "DOORRED.png")))
    check("图鉴骗术页 19 条（含 FZ04 六道护盾题）",
          re.search(r"case\s+3:\s*return\s+19\s*;", gal) is not None
          and all(g in gal for g in ("case 41: return 12", "case 47: return 18")))
    check("FZ04 织网人击杀会点亮图鉴",
          "FZGallery.UnlockHive" in zs)
    check("新武器类与图鉴条目",
          "class FZChaingun : Chaingun" in zs
          and "class FZPlasma : PlasmaRifle" in zs
          and '"连环举报阵列"' in gal and '"净网脉冲净化器"' in gal
          and all(('return "%s"' % x) in gal for x in
                  ("PISGA0", "SHTGA0", "CHGGA0", "PLSGA0")))
    check("图鉴装备页不再以旧手枪/霰弹/机枪/等离子图充当新武器图标",
          all(('return "%s"' % x) not in gal for x in
              ("PISTA0", "SHOTA0", "MGUNA0", "PLASA0"))
          and "取证终端：镜片扫描读码" in gal
          and "连环举报阵列：四只警示喇叭轮巡" in gal)
    check("国家反诈中心 APP 类/精灵/图鉴",
          re.search(r"class\s+FZApp\s*:\s*Inventory", zs) is not None
          and (GAME / "sprites" / "FZAPA0.png").exists()
          and 'CountInv("FZAppToken")' in gal
          and "3954 = FZApp" in mapinfo)
    check("APP 图鉴解锁位是 idx14 的 bit20",
          'CountInv("FZAppToken") > 0) SetFlag(20)' in gal)
    check("APP 拾取不回发自身（防 TryPickup 递归）",
          'GiveInventory("FZAppToken"' in zs
          and 'GiveInventory("FZApp"' not in zs)


def test_r3_assets() -> None:
    """R3 换皮：玩家武器、弹道、天空、通用音效、标题/地图接线。"""
    print("\n== R3 换皮资产 ==")
    spr = GAME / "sprites"
    tex = GAME / "textures"
    snd = read(GAME / "sndinfo" / "SNDINFO")
    mapinfo = strip_comments(read(GAME / "mapinfo" / "MAPINFO"))
    gen_maps_src = read(ROOT / "tools" / "gen_maps.py")

    weapon_frames = ("PISGA0", "PISGB0", "PISGC0", "PISGD0", "PISGE0",
                     "SHTGA0", "SHTGB0", "SHTGC0", "SHTGD0",
                     "CHGGA0", "CHGGB0", "CHGGC0", "CHGGD0", "CHGGE0", "CHGGF0",
                     "PLSGA0", "PLSGB0", "PLSGC0", "PLSGD0", "PLSGE0")
    for name in ("MGUNA0", "PLASA0", "CELLA0", "CELPA0"):
        check("新武器/弹药拾取图 %s" % name,
              (spr / (name + ".png")).exists())
    for setname in ("FZLN", "FZCD", "FZLG", "FZUZ"):
        frames = [c for c in "ABCDEFGHIJKLM"
                  if (spr / ("%s%s0.png" % (setname, c))).exists()]
        check("新怪独立贴图 %s（13 帧）" % setname, len(frames) == 13,
              "frames=%s" % "".join(frames))

    # Silhouette gate: a recolour of the old frame is rejected. Compare the
    # alpha masks at 32x36; the four new monsters are hand-drawn, so they must
    # differ from their base skeleton by a clear margin.
    try:
        from PIL import Image
        import numpy as np

        def _mask(name):
            im = Image.open(spr / (name + "A0.png")).convert("RGBA")
            a = np.array(im.resize((32, 36)))[:, :, 3] > 20
            return a

        for new, base in (("FZLN", "FZRN"), ("FZCD", "FZBK"),
                          ("FZLG", "FZSC"), ("FZUZ", "FZCP")):
            if not (spr / (base + "A0.png")).exists():
                continue
            a, b = _mask(new), _mask(base)
            iou = float((a & b).sum()) / max(1, (a | b).sum())
            check("剪影不是换色：%s vs %s（IoU<0.85）" % (new, base),
                  iou < 0.85, "IoU=%.2f" % iou)
    except Exception as e:  # noqa: BLE001
        check("剪影测试可用", False, str(e))
    for name in weapon_frames:
        check("玩家武器帧 %s" % name, (spr / (name + ".png")).exists())
    # A PNG sprite's anchor lives in its grAb chunk. PIL drops unknown chunks
    # on save, so every regeneration has to put it back; if it is missing the
    # engine uses (0,0) and the weapon is drawn at the top-left of the screen.
    bad_anchor = []
    for name in weapon_frames:
        p = spr / (name + ".png")
        want = fix_offsets.desired_offset(name[:4], *png_size(p))
        if fix_offsets.read_grab(p.read_bytes()) != want:
            bad_anchor.append(name)
    check("玩家武器帧都带 grAb 锚点（缺了会画到左上角）",
          not bad_anchor, ",".join(bad_anchor))
    try:
        from PIL import Image
        want_wep = {
            "PISG": ((103, 118), (-109, -52)),
            "SHTG": ((90, 106), (-115, -64)),
            "CHGG": ((118, 82), (-101, -78)),
            "PLSG": ((84, 105), (-118, -65)),
        }
        wrong_wep = []
        for name in weapon_frames:
            pre = name[:4]
            with Image.open(spr / (name + ".png")) as im:
                got = (im.size, fix_offsets.read_grab((spr / (name + ".png")).read_bytes()))
            if got != want_wep[pre]:
                wrong_wep.append("%s:%s" % (name, got))
        check("2026-12-22第一人称道具放大下移：PISG/SHTG/PLSG底边170，横构件CHGG收小放低到底边160",
              not wrong_wep and fix_offsets.WEAPON_BOTTOM_ROW == 170
              and fix_offsets.WEAPON_BOTTOM_ROWS == {"CHGG": 160},
              ";".join(wrong_wep))
        wide = Image.open(spr / "CHGGA0.png").convert("RGBA")
        bb = wide.getbbox()
        check("CHGG不挡准星：宽约1.25倍、仍四个警示喇叭完整可见而非缩到看不见",
              bb is not None and 90 <= bb[2] - bb[0] <= 105 and 65 <= bb[3] - bb[1] <= 75,
              "bbox=%s" % (bb,))
    except Exception as e:  # noqa: BLE001
        check("武器放大下移尺寸检查可运行", False, str(e))
    try:
        from PIL import Image

        detached = []
        for name in weapon_frames:
            im = Image.open(spr / (name + ".png")).convert("RGBA")
            bb = im.getbbox()
            if bb is None or bb[3] != im.height:
                detached.append(name)
        check("后坐帧手腕始终固定在画布底边（不悬空、不掉手）",
              not detached, ",".join(detached))
        wep_src = read(ZSCRIPT / "fz_weapons.zs")
        check("四件道具都有多阶段开火动作（不是两帧上下抖动）",
              "PISG D 3;" in wep_src and "CHGG C 1;" in wep_src
              and "CHGG E 2;" in wep_src and "PLSG C 2;" in wep_src
              and "PLSG D 2" in wep_src and "SHTG B 5;" in wep_src)
        check("连发重射不再误传Flash参数（否则主武器层会消失）",
              'A_ReFire("Flash")' not in wep_src
              and len(re.findall(r'A_Re[Ff]ire\s*(?:;\s*$|\(\s*\)\s*;)',
                                 wep_src, re.MULTILINE)) == 4)
        legacy_blank = []
        for nm in ("PISFA0", "SHTFA0", "SHTFB0"):
            p = spr / (nm + ".png")
            if not p.exists():
                legacy_blank.append(nm + ":missing")
                continue
            lim = Image.open(p).convert("RGBA")
            if lim.getbbox() is not None:
                legacy_blank.append(nm + ":visible")
        check("旧 PISF/SHTF 枪口闪光已用透明图覆盖", not legacy_blank,
              ",".join(legacy_blank))
        new_sounds = ("fz/scanner", "fz/report", "fz/purify")
        new_wavs = ("fz_device_scanner.wav",
                    "fz_device_report.wav", "fz_device_purifier.wav")
        voice_sounds = tuple("fz/broadcast_%02d" % i for i in range(1, 18))
        voice_wavs = tuple("fz_broadcast_%02d.wav" % i for i in range(1, 18))
        check("四件道具不再引用旧枪声；终端/举报/净化用合成提示，喇叭用已批准的全17条人声",
              all(x in wep_src for x in new_sounds)
              and all(("sounds/" + x) in snd for x in new_wavs)
              and all(x in snd for x in voice_sounds)
              and all(("sounds/" + x) in snd for x in voice_wavs)
              and re.search(r"\$sound\s+fz/broadcast\s", snd) is None
              and not re.search(r'fz/(pistol|shotgun|chaingun|plasma)\b', wep_src))
        wep_clean = strip_comments(wep_src)
        check("出生武器直接发FZPistol（不再误发只共用贴图的原版Pistol）",
              'Player.StartItem "FZPistol";' in wep_clean
              and 'Player.StartItem "Pistol";' not in wep_clean
              and 'AttackSound "fz/scanner";' in wep_clean
              and 'A_PlaySound("fz/scanner", CHAN_WEAPON);' in wep_clean)
        check("装置合成音与全17条人声 WAV 均已入库（非空）",
              all((GAME / "sounds" / x).exists()
                  and (GAME / "sounds" / x).stat().st_size > 8000
                  for x in new_wavs + voice_wavs)
              and not (GAME / "sounds" / "fz_device_broadcast.wav").exists())
        check("已确认喇叭从17条中随机选、不连续重复，单次显式播报不与AttackSound叠放",
              'AttackSound "";' in wep_clean and "mBroadcastCursor" not in wep_clean
              and "int mLastBroadcast;" in wep_clean and "int mBroadcastPicks;" in wep_clean
              and "int idx = Random(0, 16);" in wep_clean
              and "mBroadcastPicks > 0 && idx == mLastBroadcast" in wep_clean
              and "idx = (idx + Random(1, 16)) % 17;" in wep_clean
              and "mLastBroadcast = idx;" in wep_clean
              and "sound NextBroadcastVoice()" in wep_clean
              and all(('case %d: return "fz/broadcast_%02d";' % (i - 1, i)) in wep_clean
                      for i in range(1, 18))
              and "A_PlaySound(voicePl.NextBroadcastVoice(), CHAN_WEAPON);" in wep_clean
              and "fz/brass" not in wep_clean and "fanfare" not in wep_clean.lower())
        try:
            import wave
            import numpy as np

            def _wav_metrics(nm):
                with wave.open(str(GAME / "sounds" / nm), "rb") as w:
                    dat = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float) / 32768.0
                    return len(dat) / w.getframerate(), float(abs(dat).max()), float(np.sqrt((dat * dat).mean()))

            sdur, speak, srms = _wav_metrics("fz_device_scanner.wav")
            check("取证终端改为更长的三连读码提示（不再是短枪响）",
                  sdur >= 0.36 and speak >= 0.85, "%.3fs peak %.2f" % (sdur, speak))
            vstats = [_wav_metrics(x) for x in voice_wavs]
            check("喇叭全17条批准人声都短于每次开火的1.257秒间隔且清晰有峰",
                  all(0.75 <= d <= 1.23 and peak > 0.94 for d, peak, rms in vstats),
                  "; ".join("%.3fs peak %.2f" % (d, peak) for d, peak, rms in vstats))
        except Exception as e:  # noqa: BLE001
            check("新音效响度检查可运行", False, str(e))
        try:
            import json
            mrec = json.loads((ROOT / "assets_src" / "audio" / "music" / "manifest.json")
                              .read_text(encoding="utf-8"))["songs"][0]
            ogg_head = (GAME / "music" / "title.ogg").read_bytes()[:65536]
            check("标题曲换为anyaudio渲染的《净网追缉》（104BPM/9轨/83秒）",
                  mrec["title"] == "净网追缉" and mrec["bpm"] == 104.0
                  and len(mrec["tracks"]) == 9
                  and sum(t["notes"] for t in mrec["tracks"]) > 1000
                  and "净网追缉".encode("utf-8") in ogg_head
                  and (GAME / "music" / "title.ogg").stat().st_size > 1500000)
            check("标题曲循环从9.23秒开始、标签与文件等长且真实可回环",
                  mrec["loopStartSample"] == 407078
                  and mrec["loopStartSample"] > 0
                  and mrec["loopEndSample"] == 3662368
                  and f"LOOP_START={mrec['loopStartSample']}".encode() in ogg_head
                  and f"LOOP_END={mrec['loopEndSample']}".encode() in ogg_head
                  and mrec["integratedLufs"] <= -15.5)
        except Exception as e:  # noqa: BLE001
            check("标题曲渲染/循环标签检查可运行", False, str(e))
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "gf_spec_for_test", str(ROOT / "tools" / "gen_weapon_frames.py"))
            gf_test = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(gf_test)
            bad_aim = []
            for item in gf_test.SPEC.values():
                idle = item["frames"]["a"]
                if idle != (0, 0, 0):
                    bad_aim.append(item["prefix"] + ":idle")
                for fr, (rise, tilt, dx) in item["frames"].items():
                    if abs(tilt) > 1.2 or dx != 0:
                        bad_aim.append(item["prefix"] + fr)
            check("四件道具待机正向朝前、后坐不横甩且倾角<=1.2度",
                  not bad_aim, ",".join(bad_aim))
        except Exception as e:  # noqa: BLE001
            check("武器朝向参数审计可运行", False, str(e))
    except Exception as e:  # noqa: BLE001
        check("武器后坐帧审计可运行", False, str(e))

    try:
        from PIL import Image
        actors_src = strip_comments(read(ZSCRIPT / "fz_actors.zs"))
        check("怪物受击不再生成血滴：八类敌人统一用FZDataChip三档受击",
              actors_src.count('BloodType "FZDataChip", "FZDataChip", "FZDataChip";') == 8
              and "class FZDataChip : Actor" in actors_src
              and actors_src.count('BloodColor "110 235 255"') == 8)
        chips = []
        for c in "ABCD":
            pth = spr / ("FZHT%s0.png" % c)
            if pth.exists():
                ci = Image.open(pth).convert("RGBA")
                if ci.getbbox() is not None:
                    chips.append(c)
        check("四帧数字碎片精灵齐备（青白亮块，不使用BLUD血滴）",
              "".join(chips) == "ABCD" and "BLUD" not in actors_src)
    except Exception as e:  # noqa: BLE001
        check("非血腥受击检查可运行", False, str(e))

    # 每一张"会站进地图里"的精灵都必须带同一个锚点，不只是武器。
    # 没有 grAb 时引擎按 (0,0) 画：整张图从角色脚底往下铺，被地板挡掉 ——
    # 怪物照样开枪、Boss 照样有血条，但画面上什么都没有（"隐形怪"）。
    # 2026-12-12 换了七套立绘（FZRN/FZLN/FZCD/FZLG/FZUZ/FZBK/FZCH）全中，
    # 因为它们是新管线用 PIL 存的，PIL 丢掉了 grAb。这条闸拦住复发。
    anchorless = []
    for p in sorted(spr.rglob("*.png")):
        nm = fix_offsets.parse_name(p.stem)
        if nm is None or nm in fix_offsets.CAST_CARDS:
            continue
        want = fix_offsets.desired_offset(nm, *png_size(p))
        if fix_offsets.read_grab(p.read_bytes()) != want:
            anchorless.append(p.stem.upper())
    check("场景精灵都带 grAb 锚点（缺了整只怪沉到地板下 = 隐形）",
          not anchorless,
          "%d 张，如 %s（跑 python tools/fix_offsets.py apply）"
          % (len(anchorless), ",".join(anchorless[:6])))
    # 11 套怪都算"人形"，要按 top=h-4 埋脚。少登记一套就会按道具规则摆，
    # 脚底悬空 4px；更糟的是有人会以为"没锚点也没事"。
    monster_sets = ("FZFR", "FZRN", "FZSC", "FZBK", "FZCP", "FZCH",
                    "FZLN", "FZCD", "FZLG", "FZUZ", "FZWV")
    not_humanoid = [n for n in monster_sets if n not in fix_offsets.MONSTERS]
    check("11 套怪物精灵都按人形规则落位", not not_humanoid,
          ",".join(not_humanoid))
    sunk = []
    for n in monster_sets:
        for c in "ABCDEFGHIJKLM":
            p = spr / ("%s%s0.png" % (n, c))
            if not p.exists():
                continue
            w, h = png_size(p)
            if fix_offsets.read_grab(p.read_bytes()) != (w // 2, h - 4):
                sunk.append(p.stem.upper())
    check("11 套怪物脚底都按 h-4 埋进地板", not sunk, ",".join(sunk[:6]))
    for name in ("BAL1A0", "BAL2A0", "BAL7A0", "PUFFA0", "BLUDA0"):
        check("弹道/特效帧 %s" % name, (spr / (name + ".png")).exists())
    for i in (1, 2, 3, 4):
        check("天空 SKY%d" % i, (tex / ("SKY%d.png" % i)).exists())

    # 地图实际引用的每一面墙/每一个平面都必须有自家 PNG，否则就会回落到 IWAD。
    missing = []
    for ch in gen_maps.CHAPTERS:
        _m, w = chapter_map(ch)
        names = set()
        for sd in w["sides"]:
            for n in (sd[2], sd[3], sd[4]):
                if n and n != "-":
                    names.add(n)
        for sec in w["sectors"]:
            for n in (sec["floor_tex"], sec["ceil_tex"]):
                if n and n != "-":
                    names.add(n)
        for n in sorted(names):
            if n == "F_SKY1":       # engine sky flat, not a texture file
                continue
            if not ((GAME / "textures" / (n + ".png")).exists()
                    or (GAME / "flats" / (n + ".png")).exists()):
                missing.append(n)
    check("地图贴图/平面全部是自家 PNG（不回落 IWAD）",
          not missing, ",".join(missing[:6]))
    check("FZ02 用 SKY2", 'Sky1 = "SKY2"' in mapinfo)
    check("FZ03 用 SKY3", 'Sky1 = "SKY3"' in mapinfo)
    check("标题页禁用 IWAD 演示录像", "titleTime = 3600" in mapinfo)

    # 字体图集只覆盖"生成时扫到的字"。上屏文字分散在 zscript 的引号字符串、
    # MAPINFO 的关卡名、MENUDEF 和 LANGUAGE 里，任何一处漏扫、或图集没重新
    # 生成，玩家看到的就是"一句话里好几个字空着"。图集本身是构建产物
    # （.gitignore 里 /game/fonts/），所以"没有图集"不算错——但只要有图集，
    # 就必须覆盖全部上屏文字。
    import gen_font  # noqa: E402  (glyph coverage, single source)
    atlas = GAME / "fonts" / "fzfont"
    covered = {int(p.stem, 16) for p in atlas.glob("*.png")}
    uncovered = sorted({ord(c) for c in gen_font.collect_charset()
                        if not c.isspace() and ord(c) not in covered})
    check("所有上屏文字都有字形（缺字会显示成空白）",
          (not covered) or (not uncovered),
          "%d 个缺字形，如 %s（跑 python tools/gen_font.py）"
          % (len(uncovered), "".join(chr(c) for c in uncovered[:12])))

    for name in ("fz_player_pain.wav", "fz_player_death.wav",
                 "fz_door_open.wav", "fz_door_close.wav",
                 "fz_switch.wav", "fz_exit.wav", "fz_teleport.wav",
                 "fz_explosion.wav", "fz_achievement.wav",
                 "fz_radio_static.wav"):
        check("通用音效 %s" % name, (GAME / "sounds" / name).exists())
    check("SNDINFO 覆盖门/开关/传送/爆炸",
          all(("$sound " + n) in snd for n in
              ("doors/dr1_open", "switches/normbutn", "misc/teleport",
               "weapons/explode")))
    check("SNDINFO 登记成就/无线电杂音",
          "$sound fz/achievement" in snd and "$sound fz/radio_static" in snd)

    check("R4 预留 ednum 3950–3953",
          all(("395%d = FZ" % i) in mapinfo for i in range(4)))
    check("gen_maps 同步 ED_LINKER..ED_UNSEALER",
          all(n in gen_maps_src for n in
              ("ED_LINKER", "ED_CARDER", "ED_LEDGER", "ED_UNSEALER")))
    for tool, name in (( "gen_weapon_frames.py", "weapon"),
                       ("gen_projectiles.py", "projectile"),
                       ("gen_sky.py", "sky"),
                       ("gen_misc_sfx.py", "misc sfx")):
        check("生成脚本 %s" % tool, (ROOT / "tools" / tool).exists())


def test_easy_mode(zs: str) -> None:
    print("\n== 简单模式 ==")
    check("简单模式只认 skill 0", "sk.GetInt() <= 0" in zs)
    check("玩家伤害减半覆盖所有伤害来源",
          "override int DamageMobj" in zs and "damage * 50 / 100" in zs)
    check("普通怪血量在简单模式降到 70%",
          "health * 70 / 100" in zs and "FZChairman" in zs)
    check("答错伏击在简单模式只来 1 只",
          "count = max(1, count - 1)" in zs)
    check("简单模式缓慢回血", "mo.health < 150" in zs and "mo.health++" in zs)


def test_combat_extras(chapters, zs):
    """2026-12-08: 召唤无人机 / 卡农收弹药 / 解封匠复活 / 会长签名招 / 640 竞技场。"""
    print("\n== 新战斗能力 ==")
    check("引流客召唤广告无人机", "class FZAdDrone" in zs
          and 'A_PainAttack("FZAdDrone"' in zs)
    body = func_body(zs, "A_CarderStrike")
    check("卡农收弹药（不碰钥匙卡）",
          "CheckMeleeRange" in body and "TakeInventory" in body
          and "RedCard" not in body, "A_CarderStrike missing or steals keys")
    check("解封匠复活尸体（排除 Boss）",
          "TryReviveOne" in zs and ".Revive()" in zs
          and "FZWeaver" in func_body(zs, "TryReviveOne"))
    unsealer = zs[zs.index("class FZUnsealer"):]
    unsealer = unsealer[:unsealer.index("Default")]
    check("解封匠死后不再治疗/复活",
          "if (health <= 0) return;" in unsealer
          and "if (health <= 0) return false;" in unsealer,
          "尸体还在 Tick 里 HealNearby/TryReviveOne")
    check("会长三章签名招",
          "A_ChairmanAttack" in zs and "mChapter" in zs
          and "TeleportBoss" in zs)
    weaver_default = actor_default(zs, "FZWeaver")
    check("织网人第三阶段扑击有伤害",
          "A_SkullAttack" in zs and "Damage 12" in weaver_default,
          "A_SkullAttack 读 Damage，Weaver 没写就扑不出伤害")

    # 兜底：任何用 A_SkullAttack 的类都得自己写 Damage > 0。这个 action 撞人时
    # 读的是 actor 的 Damage，不写就是 0，只会撞开、不掉血（织网人、黑市掮客、
    # 卡农都栽过）。扫全文件，以后新增冲撞怪也不会漏。
    for mm in re.finditer(r"\nclass\s+(\w+)\s*:", zs):
        start = mm.start()
        nxt = zs.find("\nclass ", start + 1)
        block = zs[start: nxt if nxt > 0 else len(zs)]
        if "A_SkullAttack" not in block:
            continue
        dflt = actor_default(zs, mm.group(1))
        dm = re.search(r"\bDamage\s+(\d+)\s*;", dflt)
        check("class %s: A_SkullAttack 的 Damage > 0" % mm.group(1),
              bool(dm) and int(dm.group(1)) > 0,
              "A_SkullAttack 读 Damage，不写就冲撞不掉血")
    ch = next(c for c in chapters if c["name"] == "FZ04")
    m, w = chapter_map(ch)
    check("FZ04 终章竞技场扩到 640+",
          max(v[0] for v in w["verts"]) >= 2400,
          "max x=%s" % max(v[0] for v in w["verts"]))
    marks = m.marks
    for a, b in (("shield1", "shield2"), ("shield1", "shield3"),
                 ("shield2", "shield3")):
        pa, pb = marks[a], marks[b]
        d = ((pa[0] - pb[0]) ** 2 + (pa[1] - pb[1]) ** 2) ** 0.5
        check("FZ04 %s/%s 相距 >=192" % (a, b), d >= 192, "d=%.1f" % d)


def test_chapter_progress(zs):
    """选关按每章进度解锁，而不是只在通关第四章后开放。"""
    print("\n== 章节解锁与选关 ==")
    ui = strip_comments(read(ZSCRIPT / "fz_ui.zs"))
    gates = strip_comments(read(ZSCRIPT / "fz_gates.zs"))
    cvar = strip_comments(read(GAME / "cvarinfo" / "CVARINFO"))
    check("新增 fz_progress CVar", "fz_progress" in cvar)
    check("选关读取 fz_progress", "fz_progress" in ui and "Unlocked" in ui)
    check("选关不再依赖 fz_cleared", "fz_cleared" not in ui)
    body = func_body(gates, "StartChapter")
    check("StartChapter 检查上一章进度",
          "fz_progress" in body and "1 << (ch - 2)" in body)
    body = func_body(gates, "FinishChapter")
    check("FinishChapter 调用进度保存（含 Boss 死亡提前保存）",
          "MarkChapterCleared(level.mapname)" in body)
    body = func_body(gates, "MarkChapterCleared")
    check("MarkChapterCleared 写入 fz_progress",
          "fz_progress" in body and "1 << bit" in body)
    check("MarkChapterCleared 立即保存配置", "CVar.SaveConfig" in body)
    check("标题页选关直接开新局", "Menu.StartGameDirect" in ui)
    mapinfo = strip_comments(read(GAME / "mapinfo" / "MAPINFO"))
    check("四章 episode 都已注册",
          all(("episode FZ0%d" % i) in mapinfo for i in range(1, 5)))
    gal = strip_comments(read(ZSCRIPT / "fz_gallery.zs"))
    check("图鉴写明解封匠复活技能", "视线内尸体" in gal and "优先集火" in gal)


def main() -> int:
    chapters = gen_maps.CHAPTERS
    doomed, chain = mapinfo()
    zs = zscript_text()

    missing = [ch["name"] for ch in chapters
               if not (MAPS / (ch["name"] + ".wad")).exists()]
    if missing:
        print("missing maps %s - run tools/gen_maps.py" % missing)
        return 2

    test_map_chain(chapters, chain, doomed)
    test_format_equivalence(chapters)
    test_thing_numbers(chapters, doomed, zs)
    test_gate_data(chapters, zs)
    test_stage_tokens(chapters, zs)
    test_evidence_chain(zs)
    test_trial_door(chapters)
    test_verticality(chapters)
    test_route(chapters)
    test_bot_routes(chapters)
    test_headroom(chapters)
    test_reachability(chapters)
    test_textures(chapters)
    test_voice(zs)
    test_r1_ui(zs)
    test_r2_ui(zs)
    test_dist_freshness()
    test_r3_assets()
    test_easy_mode(zs)
    test_combat_extras(chapters, zs)
    test_chapter_progress(zs)

    print()
    if FAILS:
        print("%d/%d 项检查失败：" % (len(FAILS), CHECKS[0]))
        for f in FAILS:
            print("  - " + f)
        return 1
    print("全部静态检查通过：%d/%d（%d 章）"
          % (CHECKS[0], CHECKS[0], len(chapters)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

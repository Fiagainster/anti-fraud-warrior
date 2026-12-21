#!/usr/bin/env python3
"""Generate the three chapters as UDMF PWADs (vanilla binary still available).

UDMF is plain text, so the map can be read, diffed and edited without a
Doom editor. The namespace is ZDoomTranslated on purpose: the engine runs
the classic xlat translation on it, which means line/sector specials keep
their *Doom* numbers. Writing the plain `zdoom` namespace instead would
demand hand-translating every special into its Hexen form (door 31 becomes
Door_LockedRaise plus a lock argument, exit 52 becomes Teleport_NewMap,
and the walk/use/shoot activation moves out of the special number into
separate linedef flags) - five chances to silently break gameplay in a way
that only shows up when a player walks into a door.

Pass `--format vanilla` to emit the old binary lumps instead.

Doors, locks and the exit switch use classic Doom linedef specials; gate
terminals are custom actors with their own DoomEd numbers (one class per
gate, since vanilla things have no args field).

Hard rules learned the painful way (do not regress):
  * texture/flat names are NUL padded, never space padded - space padding
    breaks lookups in UZDoom and renders the missing-texture checkerboard.
  * thing option flags must be 7 (all single-player skills). Bit 16 means
    "multiplayer only": with 7|16 every placed thing is filtered out of a
    single-player game (no terminals, no pickups, no monsters).
  * every room boundary is drawn exactly once, with ALL its gaps supplied
    in one call - re-calling rect_walls redraws walls over earlier gaps
    and seals corridors with invisible walls.
  * alcoves must sit strictly outside their host room, sharing the host's
    edge line; overlapping sector space degenerates BSP output.
  * DoomEd numbers in vanilla THINGS are read as SIGNED 16-bit: any
    ednum > 32767 arrives as a negative number and the thing is
    dropped as "Unknown type". Keep custom ednums <= 32767
    (we use 3920-3932).
  * every name used on sidedefs/sectors is validated against the IWAD at
    generation time; unknown names fail the build instead of the player.

UDMF lumps per map: FZxx marker, TEXTMAP, ENDMAP.
Vanilla lumps per map: FZxx marker, THINGS, LINEDEFS, SIDEDEFS, VERTEXES,
SECTORS. UZDoom builds nodes automatically when they are missing.
"""

import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "game/maps"
BOT_ROUTE_ZS = ROOT / "tools/testhooks/bot/zscript/fzbot_routes.zs"
IWAD = ROOT / "vendor/freedoom-0.13.0/freedoom1.wad"
LOCK_RED = 1

# ---------------------------------------------------------------- ednums --
# Custom gameplay things (must match game/mapinfo/MAPINFO doomednums).
# One gate class per gate id: vanilla THINGS have no args field, so the id
# has to be baked into the class. `3920 + (gate - 11)` looked obvious and
# was wrong: it produced 3930/3931 for chapter 2 (evidence crate + master
# proof) and 3940/3941 for chapter 3 (unregistered, so the engine silently
# dropped both terminals - no choice menu, no evidence, trial door shut).
GATE_EDNUM = {11: 3920, 12: 3921, 21: 3922, 22: 3923, 31: 3924, 32: 3925,
              13: 3926, 23: 3927, 33: 3928,
              14: 3933, 24: 3934, 34: 3935,
              # finale: cards 41-43, hidden 44, boss-room shields 45-47
              41: 3936, 42: 3937, 43: 3938, 44: 3939,
              45: 3940, 46: 3941, 47: 3942}
ED_EVIDENCE = 3930
ED_PROOF = 3931
ED_BRIEF = 3932
ED_APP = 3954
# R3 预留、R4 地图使用、R5 换皮：四只新怪的自定义 ednum
ED_LINKER = 3950
ED_CARDER = 3951
ED_LEDGER = 3952
ED_UNSEALER = 3953
ED_WEAVER = 3955
# R6 房间叙事道具：四章各摆一套，让"这是诈骗现场"推门就能看见。
ED_POSTER = 3970     # 扫码进群海报
ED_AD = 3971         # 招聘广告（境外客服）
ED_POS = 3972        # POS 机 + 一叠卡
ED_LIGHT = 3973      # 补光灯 + 手机架
ED_SEAL = 3974       # 封条
ED_SCRIPT = 3975     # 话术本
ED_BAIT = 3976       # 地上的红包（诱饵，捡了刷伏击）
ED_TRAINLIGHT = 3977 # 第一章培训室可打灭补光灯
ED_PHONE = 3978      # 第一章可选：小陈手机
ED_AUC1 = 3979       # 第二章拍卖台换位落点 1 地灯
ED_AUC2 = 3980
ED_AUC3 = 3981
ED_AUC4 = 3982
ED_CAM3 = 3983       # 第三章：三脚架摄像机（假视频办案棚）
ED_RACK3 = 3984      # 第三章：道具制服架
ED_BOX3 = 3985       # 第三章：现金快递箱
ED_LIFT1 = 3986      # 第四章：升降台 1F 按钮（永久可用）
ED_LIFT2 = 3987      # 第四章：升降台 2F 按钮（需蓝卡）
ED_LIFT3 = 3988      # 第四章：黄梯 B 上行至 3F（需黄卡）
ED_LIFT4 = 3989      # 第四章：黄梯 B 下行回 L2
ED_LIFT5 = 3990      # 第四章：红梯 C 上行至根核 576（需红卡）
ED_LIFT6 = 3991      # 第四章：红梯 C 下行回 L3
ED_LIFT_ACALL = 3992 # 第四章：L1 候梯侧外呼 A 回 1F（防车台留上层/重生卡关）
ED_LIFT_BCALL = 3993 # 第四章：L2 候梯侧外呼 B 回 2F
ED_LIFT_CCALL = 3994 # 第四章：L3 候梯侧外呼 C 回 L3

# Engine ednums we place. Keep names explicit: 4 is "player 4 start" and 8
# is "Backpack", both of which load without a single warning and quietly
# leave the arena empty.
ZOMBIE = 3004
SHOTGUNNER = 9
IMP = 3001
DEMON = 3002
BARON = 3003
CACO = 3005
STIMPACK = 2011
SHOTGUN = 2001
SHELLS = 2008
PLAYER1_START = 1

MONSTER_SET = {ZOMBIE, SHOTGUNNER, IMP, DEMON, BARON, CACO,
               ED_LINKER, ED_CARDER, ED_LEDGER, ED_UNSEALER, ED_WEAVER}

# ednums that must never show up as a monster: multi-player starts and the
# backpack (its sprite used to be FZEvidencePickup's placeholder; the crate
# now has real art, but the ednum is still a silent way to get an empty map).
FORBIDDEN_EDNUM = {2: "player 2 start", 3: "player 3 start",
                   4: "player 4 start", 8: "Backpack",
                   11: "deathmatch start 1", 12: "deathmatch start 2",
                   13: "deathmatch start 3", 14: "deathmatch start 4"}


def pad8(s):
    return s.encode("ascii")[:8].ljust(8, b"\0")


# ---------------------------------------------------------------- udmf --
UDMF_NS = "ZDoomTranslated"
UDMF_VERSION = "1.0"


def num(v):
    """UDMF is text: print integers as integers so the file stays readable
    and diffs stay small."""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def quoted(name):
    return '"%s"' % name


def tex(raw):
    """SIDEDEFS and SECTORS store NUL-padded 8-char names; UDMF wants plain
    strings and uses "-" for 'no texture'."""
    if isinstance(raw, str):
        return raw or "-"
    out = raw.rstrip(b"\0").decode("ascii")
    return out or "-"


def wad_from(lumps):
    """Assemble a PWAD from (lumpname, payload) pairs."""
    body = bytearray()
    headers = []
    offset = 12
    for name, data in lumps:
        headers.append((offset, len(data), pad8(name)))
        body += data
        offset += len(data)
    out = bytearray(struct.pack("<4sii", b"PWAD", len(lumps), offset))
    out += body
    for off, size, nd in headers:
        out += struct.pack("<ii8s", off, size, nd)
    return bytes(out)


def iwad_names():
    """Collect flat names (F* namespaces) and texture names (TEXTURE1/2)."""
    data = IWAD.read_bytes()
    magic, num, ofs = struct.unpack_from("<4sii", data, 0)
    if magic not in (b"IWAD", b"PWAD"):
        raise SystemExit("%s: not a WAD (%r)" % (IWAD, magic))
    dir_ = []
    for i in range(num):
        pos, size, nm = struct.unpack_from("<ii8s", data, ofs + 16 * i)
        dir_.append((nm.rstrip(b"\0").decode("ascii", "replace").upper(), pos, size))
    idx = {nm: (pos, size) for nm, pos, size in dir_}

    flats = set()
    depth = 0
    for nm, pos, size in dir_:
        if nm in ("F_START", "FF_START", "F1_START", "F2_START", "F3_START"):
            depth += 1
        elif nm in ("F_END", "FF_END", "F1_END", "F2_END", "F3_END"):
            depth = max(0, depth - 1)
        elif depth > 0 and size > 0:
            flats.add(nm)

    textures = set()
    for tl in ("TEXTURE1", "TEXTURE2"):
        if tl in idx:
            pos, size = idx[tl]
            count = struct.unpack_from("<i", data, pos)[0]
            offs = struct.unpack_from("<%di" % count, data, pos + 4)
            for o in offs:
                textures.add(data[pos + o:pos + o + 8].rstrip(b"\0")
                             .decode("ascii", "replace").upper())
    return flats, textures


class MapBuilder:
    """Format-agnostic map model: geometry in, PWAD bytes out.

    `udmf_text()` is the serialization that matters now; `wad_bytes()` is
    kept so the old binary path keeps working (and so the two can be diffed
    against each other).
    """
    def __init__(self):
        self.verts = []
        self.vmap = {}
        self.sectors = []
        self.sides = []
        self.lines = []
        self.things = []
        self.used_names = set()
        # landmarks the tests and the route generator read instead of
        # hard-coding coordinates that a layout change would silently break
        self.marks = {}
        self.route = []
        self.door_tag = 1000

    def vertex(self, x, y):
        key = (x, y)
        if key in self.vmap:
            return self.vmap[key]
        idx = len(self.verts)
        self.verts.append((x, y))
        self.vmap[key] = idx
        return idx

    def side(self, sector, middle):
        self.used_names.add(middle)
        idx = len(self.sides)
        self.sides.append((0, 0, pad8("-"), pad8("-"), pad8(middle), sector))
        return idx

    def side_upper(self, sector, upper, middle="-"):
        """Sidedef whose visible face is the UPPER texture. Classic Doom
        doors draw their leaf on the upper section (the gap between the
        closed door ceiling and the neighbour ceiling); putting the door
        graphic in the middle instead leaves a see-through 'air wall'."""
        self.used_names.add(upper)
        self.used_names.add(middle)
        idx = len(self.sides)
        self.sides.append((0, 0, pad8(upper), pad8("-"), pad8(middle), sector))
        return idx

    def side_upper_lower(self, sector, upper, lower):
        """Upper leaf + lower trim (for doors on raised landings)."""
        self.used_names.add(upper)
        self.used_names.add(lower)
        idx = len(self.sides)
        self.sides.append((0, 0, pad8(upper), pad8(lower), pad8("-"), sector))
        return idx

    def sector(self, floor_h, ceil_h, floor, ceil, light, special=0, tag=0):
        self.used_names.add(floor)
        self.used_names.add(ceil)
        idx = len(self.sectors)
        self.sectors.append((floor_h, ceil_h, pad8(floor), pad8(ceil),
                             light, special, tag))
        return idx

    def line(self, x1, y1, x2, y2, front, back=None, special=0, tag=0,
             blocking=True):
        v1 = self.vertex(x1, y1)
        v2 = self.vertex(x2, y2)
        flags = 0
        if back is not None:
            flags |= 4
        if blocking:
            flags |= 1
        idx = len(self.lines)
        self.lines.append((v1, v2, flags, special, tag, front, back))
        return idx

    def thing(self, x, y, type_, angle=0):
        idx = len(self.things)
        # options 7 = present on all single-player skills. NEVER set bit 16.
        self.things.append((x, y, angle, type_, 7))
        return idx

    def rect_walls(self, x1, y1, x2, y2, sector, wall, gaps=None):
        """Draw a room boundary once. gaps maps edge -> tuple or list of
        (lo, hi) coordinate ranges (world coords along the edge)."""
        gaps = gaps or {}
        # Counterclockwise (y-up): interior on the RIGHT of travel, so the
        # front sidedefs face inward.
        edges = [("s", (x2, y1), (x1, y1)), ("w", (x1, y1), (x1, y2)),
                 ("n", (x1, y2), (x2, y2)), ("e", (x2, y2), (x2, y1))]
        for side, (ax, ay), (bx, by) in edges:
            g = gaps.get(side)
            if g is None:
                gap_list = []
            elif isinstance(g, tuple) and g and isinstance(g[0], (int, float)):
                gap_list = [g]
            else:
                gap_list = list(g)
            horiz = abs(bx - ax) > 0
            for x0, y0, xb, yb, is_gap in self._segments(ax, ay, bx, by,
                                                         gap_list, horiz):
                if is_gap:
                    continue
                sd = self.side(sector, wall)
                self.line(x0, y0, xb, yb, front=sd, blocking=True)

    @staticmethod
    def _segments(ax, ay, bx, by, gaps, horiz):
        """Split an edge at gap ranges; traversal-direction aware.

        All math stays on integer grid coords: t measures distance along
        the edge from (ax, ay) toward (bx, by)."""
        if not gaps:
            return [(ax, ay, bx, by, False)]
        length = abs(bx - ax) if horiz else abs(by - ay)
        fwd = (bx >= ax) if horiz else (by >= ay)

        def pt(t):
            if length == 0:
                return (ax, ay)
            if horiz:
                return (ax + (bx - ax) * t // length, ay)
            return (ax, ay + (by - ay) * t // length)

        rngs = []
        for ga, gb in gaps:
            t1 = (ga - ax) if horiz else (ga - ay)
            t2 = (gb - ax) if horiz else (gb - ay)
            if not fwd:
                t1, t2 = -t1, -t2
            lo, hi = sorted((t1, t2))
            lo = max(0, min(length, lo))
            hi = max(0, min(length, hi))
            if hi > lo:
                rngs.append((lo, hi))
        rngs.sort()
        segs = []
        cur = 0
        for lo, hi in rngs:
            if lo > cur:
                segs.append((*pt(cur), *pt(lo), False))
            if hi > cur:
                segs.append((*pt(max(cur, lo)), *pt(hi), True))
            cur = max(cur, hi)
        if cur < length:
            segs.append((*pt(cur), bx, by, False))
        return segs

    def open_v(self, x, y0, y1, sec_east, sec_west, special=0, face="-"):
        # The higher-ceiling side needs an upper texture, otherwise the
        # strip between the two ceilings is drawn as a see-through hole
        # (the outdoor plaza is 256 high, the rooms are 128).
        up_e = face if self.sectors[sec_east][1] > self.sectors[sec_west][1] else "-"
        up_w = face if self.sectors[sec_west][1] > self.sectors[sec_east][1] else "-"
        sd_e = self.side_upper(sec_east, up_e) if up_e != "-" else self.side(sec_east, "-")
        sd_w = self.side_upper(sec_west, up_w) if up_w != "-" else self.side(sec_west, "-")
        self.line(x, y0, x, y1, front=sd_e, back=sd_w, blocking=False,
                  special=special)

    def open_h(self, x0, x1, y, sec_south, sec_north, special=0, face="-"):
        up_s = face if self.sectors[sec_south][1] > self.sectors[sec_north][1] else "-"
        up_n = face if self.sectors[sec_north][1] > self.sectors[sec_south][1] else "-"
        sd_s = self.side_upper(sec_south, up_s) if up_s != "-" else self.side(sec_south, "-")
        sd_n = self.side_upper(sec_north, up_n) if up_n != "-" else self.side(sec_north, "-")
        self.line(x0, y, x1, y, front=sd_s, back=sd_n, blocking=False,
                  special=special)

    def side3(self, sector, upper="-", lower="-", middle="-"):
        """Sidedef with all three sections set. Doorway lines between rooms
        of different ceiling/floor height need a real texture in the upper /
        lower slot, otherwise the engine has nothing to draw in the gap."""
        for name in (upper, lower, middle):
            self.used_names.add(name)
        idx = len(self.sides)
        self.sides.append((0, 0, pad8(upper), pad8(lower), pad8(middle), sector))
        return idx

    # ------------------------------------------------------ room layout --

    @staticmethod
    def _edge_pieces(a, b, links, opens):
        """Split an axis-aligned edge running a->b into wall / link / open
        pieces, in traversal order.

        links: [(lo, hi, other_sector, special)]  drawn here, two-sided
        opens: [(lo, hi)]                         left to the neighbour
        """
        lo, hi = (a, b) if a <= b else (b, a)
        cuts = []
        for l0, l1, other, sp in links:
            x0, x1 = max(lo, min(l0, l1)), min(hi, max(l0, l1))
            if x1 > x0:
                cuts.append((x0, x1, "link", other, sp))
        for o0, o1 in opens:
            x0, x1 = max(lo, min(o0, o1)), min(hi, max(o0, o1))
            if x1 > x0:
                cuts.append((x0, x1, "open", None, 0))
        cuts.sort()
        pieces = []
        cur = lo
        for x0, x1, kind, other, sp in cuts:
            if x0 > cur:
                pieces.append((cur, x0, "wall", None, 0))
            pieces.append((x0, x1, kind, other, sp))
            cur = x1
        if cur < hi:
            pieces.append((cur, hi, "wall", None, 0))
        if b < a:
            pieces = [(x1, x0, k, o, s) for x0, x1, k, o, s in reversed(pieces)]
        return pieces

    def room(self, x1, y1, x2, y2, sector, wall, links=None, opens=None):
        """Draw a rectangular room, drawing every shared edge exactly once.

        links (drawn here, two-sided): {"n"|"s"|"e"|"w": [(lo, hi, other, sp)]}
        opens (neighbour draws it):    {"n"|"s"|"e"|"w": [(lo, hi)]}

        Splitting walls into pieces per edge is what keeps the old "air wall"
        bug out: a gap is a *range on one edge drawn once*, not two rooms
        each punching a hole and hoping they line up."""
        self.draw_edges({"s": ("h", y1, x2, x1),
                         "w": ("v", x1, y1, y2),
                         "n": ("h", y2, x1, x2),
                         "e": ("v", x2, y2, y1)},
                        sector, wall, links, opens)

    def chamfer_room(self, x1, y1, x2, y2, cut, sector, wall,
                     links=None, opens=None):
        """Rectangular room with all four corners cut at 45 degrees.

        Same links/opens contract as room(). The straight runs are shortened
        by `cut` at both ends and four diagonal walls close the shape, so the
        floor is an octagon instead of a box - the cheapest way to make a
        hall read as a place rather than as a corridor with ambitions.

        Every diagonal's front side faces inward (the direction is chosen so
        the engine's right-hand rule puts the sidedef in the room).

        The four straight runs must also be wound like room()'s: s and n run
        counter-clockwise (x2->x1 and x1->x2), and e / w must run *against*
        the y axis in the same sense (e: y2-c -> y1+c, w: y1+c -> y2-c).
        Getting e/w backwards is invisible in a diff and lethal in game: the
        one-sided wall's front sidedef ends up facing the void, so from
        inside the hall you are looking at the *back* of the wall. The engine
        draws nothing there - the sector reads as a black hole you can see
        straight through, and it stays black no matter how close you walk.
        Chapter 2's bazaar (the only chamfered room in the game) shipped with
        exactly that for a whole revision."""
        c = cut
        self.draw_edges({"s": ("h", y1, x2 - c, x1 + c),
                         "e": ("v", x2, y2 - c, y1 + c),
                         "n": ("h", y2, x1 + c, x2 - c),
                         "w": ("v", x1, y1 + c, y2 - c)},
                        sector, wall, links, opens)
        for p0, p1 in (((x2, y1 + c), (x2 - c, y1)),
                       ((x2 - c, y2), (x2, y2 - c)),
                       ((x1, y2 - c), (x1 + c, y2)),
                       ((x1 + c, y1), (x1, y1 + c))):
            sd = self.side(sector, wall)
            self.line(p0[0], p0[1], p1[0], p1[1], front=sd, blocking=True)

    def draw_edges(self, edges, sector, wall, links=None, opens=None):
        """Draw one room's four axis-aligned edges, piece by piece.

        edges: {"s"|"w"|"n"|"e": (axis, fixed, from, to)} - the direction of
        each run is chosen so its front sidedef faces into the room."""
        links = links or {}
        opens = opens or {}
        for key, (axis, fixed, a, b) in edges.items():
            pieces = self._edge_pieces(a, b, links.get(key, []),
                                       opens.get(key, []))
            for t0, t1, kind, other, sp in pieces:
                if kind == "open":
                    continue
                if axis == "h":
                    p0, p1 = (t0, fixed), (t1, fixed)
                else:
                    p0, p1 = (fixed, t0), (fixed, t1)
                if kind == "wall":
                    sd = self.side(sector, wall)
                    self.line(p0[0], p0[1], p1[0], p1[1], front=sd,
                              blocking=True)
                else:
                    sd_f = self.side3(sector, wall, wall, "-")
                    sd_b = self.side3(other, wall, wall, "-")
                    self.line(p0[0], p0[1], p1[0], p1[1], front=sd_f,
                              back=sd_b, blocking=False, special=sp)

    def solid_block(self, x1, y1, x2, y2, sector, wall):
        """Pillar: a closed one-sided loop standing inside `sector`.

        Traversed counter-clockwise so the front sidedefs face outward into
        the room; the inside of the block stays void, which is what makes it
        solid to both the player and the line of sight."""
        pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
        for i in range(4):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % 4]
            sd = self.side(sector, wall)
            self.line(ax, ay, bx, by, front=sd, blocking=True)

    def platform(self, x1, y1, x2, y2, outer, inner, wall):
        """Raised dais: a four-sided loop between `outer` and `inner`.

        The riser is drawn from the OUTER sector's lower texture - that is
        the side whose floor is lower, and the engine fills the step gap
        there."""
        for (ax, ay), (bx, by) in (((x1, y1), (x2, y1)),
                                   ((x2, y1), (x2, y2)),
                                   ((x2, y2), (x1, y2)),
                                   ((x1, y2), (x1, y1))):
            sd_f = self.side3(outer, "-", wall, "-")
            sd_b = self.side3(inner, "-", wall, "-")
            self.line(ax, ay, bx, by, front=sd_f, back=sd_b, blocking=False)

    def flight(self, x1, y1, x2, y2, n, base, rise, ceil_h, floor, ceil, light,
               wall):
        """Straight staircase: n sectors tiled along +y, each `rise` above
        the one before.

        End edges are deliberately left open - the room at the bottom and the
        room at the top each draw their own side as a two-sided link, which
        is the same one-edge-one-owner rule the rectangular rooms follow.
        Steps of 8-16 units are well under the 24-unit climb limit, so the
        flight is walkable without any special lines."""
        depth = (y2 - y1) // n
        if depth * n != y2 - y1:
            raise SystemExit("flight: depth %d does not divide into %d steps"
                             % (y2 - y1, n))
        secs = [self.sector(base + i * rise, ceil_h, floor, ceil, light)
                for i in range(n)]
        for i, s in enumerate(secs):
            ya, yb = y1 + depth * i, y1 + depth * (i + 1)
            sd = self.side(s, wall)
            self.line(x1, ya, x1, yb, front=sd, blocking=True)
            sd = self.side(s, wall)
            self.line(x2, yb, x2, ya, front=sd, blocking=True)
            if i:
                self.line(x1, ya, x2, ya,
                          front=self.side3(secs[i - 1], wall, wall, "-"),
                          back=self.side3(s, wall, wall, "-"), blocking=False)
        return secs

    # D1 doors (open once, STAY open): 31 = BLUE, 32 = yellow, 33 = RED.
    # DR doors (26/27/28) close again after a few seconds, which reads as
    # "the door keeps opening and closing" when the player is slow.
    # 26/27/28 = DR door requiring blue/yellow/red key. 31/32/33 are
    # no-key/blue-key/red-key D1 open-stay doors; using them made the
    # blue and yellow cards decorative (the door simply opened).
    DR_DOOR = {0: 32, 1: 33, 2: 34, 3: 32}

    def door(self, x1, y1, x2, y2, lock, sec_west, sec_east, face=None):
        """A classic Doom door slab between two sectors.

        The door sector sits at the *neighbours'* floor height, not at 0.
        A Doom door opens by raising its ceiling to the lowest neighbouring
        ceiling, so if its floor is wrong the doorway becomes a step: with
        floor 0 between two rooms at floor 128 (chapter 3's upper gallery)
        the leaf covered only the top half and the bottom 128 units were a
        hole you could see the boss room through - the missing lower texture
        simply had nothing to draw. Chapters 1 and 2 are all at floor 0,
        which is exactly why this survived until the two-storey map.
        """
        special = self.DR_DOOR[lock]
        if face is None:
            face = "DOORBLU" if lock in (0, 3) else ("DOORYEL" if lock == 2 else "DOORRED")
        fh = max(self.sectors[sec_west][0], self.sectors[sec_east][0])
        sec = self.sector(fh, fh, "FLOOR4_8", "FLOOR4_8", 170, special=0, tag=0)
        sd = self.side(sec, "DOORTRAK")
        self.line(x1, y2, x2, y2, front=sd, blocking=True)
        sd = self.side(sec, "DOORTRAK")
        self.line(x2, y1, x1, y1, front=sd, blocking=True)
        # NOTE: two-sided door leaves must NOT have ML_BLOCKING (flag 1) -
        # that bit makes the line impassable even when the door is open.
        # A closed door blocks via its zero-height sector, nothing else.
        sd_f = self.side_upper_lower(sec_west, face, "DOORTRAK")
        sd_b = self.side_upper_lower(sec, face, "DOORTRAK")
        self.line(x1, y2, x1, y1, front=sd_f, back=sd_b, blocking=False,
                  special=special, tag=0)
        sd_f = self.side_upper_lower(sec_east, face, "DOORTRAK")
        sd_b = self.side_upper_lower(sec, face, "DOORTRAK")
        self.line(x2, y1, x2, y2, front=sd_f, back=sd_b, blocking=False,
                  special=special, tag=0)

    def door_h(self, x1, y1, x2, y2, lock, sec_west, sec_east,
               face=None):
        """Same as door() but for a north-south passage: the door thickness
        is in y, the passage width in x. The key specials must sit on the
        horizontal face lines the player looks at, not on the side jambs -
        the original door() only handles east-west passages."""
        special = self.DR_DOOR[lock]
        if face is None:
            face = "DOORBLU" if lock in (0, 3) else ("DOORYEL" if lock == 2 else "DOORRED")
        fh = max(self.sectors[sec_west][0], self.sectors[sec_east][0])
        sec = self.sector(fh, fh, "FLOOR4_8", "FLOOR4_8", 170, special=0, tag=0)
        sd = self.side(sec, "DOORTRAK")
        self.line(x1, y1, x1, y2, front=sd, blocking=True)
        sd = self.side(sec, "DOORTRAK")
        self.line(x2, y2, x2, y1, front=sd, blocking=True)
        # North face (towards sec_west, the plaza). Winding matters: from
        # x2->x1 the right-hand side is north, so the plaza is the FRONT.
        sd_f = self.side_upper_lower(sec_west, face, "DOORTRAK")
        sd_b = self.side_upper_lower(sec, face, "DOORTRAK")
        self.line(x2, y2, x1, y2, front=sd_f, back=sd_b, blocking=False,
                  special=special, tag=0)
        # South face (towards sec_east): x1->x2 puts the front south.
        sd_f = self.side_upper_lower(sec_east, face, "DOORTRAK")
        sd_b = self.side_upper_lower(sec, face, "DOORTRAK")
        self.line(x1, y1, x2, y1, front=sd_f, back=sd_b, blocking=False,
                  special=special, tag=0)

    def door_wide(self, x1, y1, x2, y2, split_y, lock, sec_west, sec_east,
                  face=None, sec_west_hi=None, sec_east_hi=None):
        """One wide east-west door drawn as two leaf segments per face.

        Unlike placing two separate `door()` calls side by side, both leaf
        halves belong to the SAME door sector: pressing USE on either half
        raises that sector once, so both halves always open together and the
        leaf never shows as half blue slab / half open hole.
        """
        special = self.DR_DOOR[lock]
        if face is None:
            face = "DOORBLU" if lock in (0, 3) else ("DOORYEL" if lock == 2 else "DOORRED")
        fh = max(self.sectors[sec_west][0], self.sectors[sec_east][0])
        sec = self.sector(fh, fh, "FLOOR4_8", "FLOOR4_8", 170, special=0, tag=0)
        sd = self.side(sec, "DOORTRAK")
        self.line(x1, y2, x2, y2, front=sd, blocking=True)
        sd = self.side(sec, "DOORTRAK")
        self.line(x2, y1, x1, y1, front=sd, blocking=True)
        sw_hi = sec_west if sec_west_hi is None else sec_west_hi
        se_hi = sec_east if sec_east_hi is None else sec_east_hi
        for k, (ya, yb) in enumerate(((y1, split_y), (split_y, y2))):
            # west face (towards sec_west): right side is west, so y goes down
            self.line(x1, yb, x1, ya,
                      front=self.side_upper(sec_west if k == 0 else sw_hi, face),
                      back=self.side_upper(sec, face), blocking=False,
                      special=special, tag=0)
            # east face (towards sec_east): right side is east, so y goes up
            self.line(x2, ya, x2, yb,
                      front=self.side_upper(sec_east if k == 0 else se_hi, face),
                      back=self.side_upper(sec, face), blocking=False,
                      special=special, tag=0)

    def udmf_text(self):
        """Serialize to a UDMF TEXTMAP.

        UDMF assigns indices by order of appearance, so the arrays are
        emitted in their own index order and the references (v1/v2,
        sidefront/sideback, sidedef.sector) line up without an index field.
        """
        out = ['namespace = "%s";' % UDMF_NS,
               'version = "%s";' % UDMF_VERSION, ""]

        def emit(kind, idx, props):
            out.append("%s // %d" % (kind, idx))
            out.append("{")
            out.extend("\t%s = %s;" % kv for kv in props)
            out.append("}")
            out.append("")

        for i, (x, y) in enumerate(self.verts):
            emit("vertex", i, [("x", num(x)), ("y", num(y))])

        for i, (v1, v2, fl, sp, tg, front, back) in enumerate(self.lines):
            props = [("v1", str(v1)), ("v2", str(v2))]
            if front is not None:
                props.append(("sidefront", str(front)))
            if back is not None:
                props.append(("sideback", str(back)))
            # Only emit flags that are set: activation (playercross /
            # playeruse / shoot) is deliberately absent - xlat derives it
            # from the Doom special number itself.
            if fl & 1:
                props.append(("blocking", "true"))
            if fl & 4:
                props.append(("twosided", "true"))
            if sp:
                props.append(("special", str(sp)))
            if tg:
                props.append(("arg0", str(tg)))   # Doom line tag == arg0
            emit("linedef", i, props)

        for i, (xo, yo, up, lo, mid, sec) in enumerate(self.sides):
            emit("sidedef", i, [("sector", str(sec)),
                                ("texturetop", quoted(tex(up))),
                                ("texturebottom", quoted(tex(lo))),
                                ("texturemiddle", quoted(tex(mid))),
                                ("offsetx", num(xo)),
                                ("offsety", num(yo))])

        for i, (fh, ch, fl, c, lt, sp, tg) in enumerate(self.sectors):
            props = [("heightfloor", num(fh)), ("heightceiling", num(ch)),
                     ("texturefloor", quoted(tex(fl))),
                     ("textureceiling", quoted(tex(c))),
                     ("lightlevel", num(lt))]
            if sp:
                props.append(("special", str(sp)))
            if tg:
                props.append(("id", str(tg)))     # Doom sector tag == id
            emit("sector", i, props)

        for i, (x, y, ang, typ, fl) in enumerate(self.things):
            # Doom option bits: 1/2/4 = easy/medium/hard, 8 = ambush,
            # 16 = multiplayer only. UDMF has FIVE skill flags: skill1/2 are
            # easy, skill3 medium, skill4/5 hard. Writing only three of them
            # left skill4/skill5 at their default (false), so the 4th and
            # 5th difficulty loaded an empty map.
            props = [("x", num(x)), ("y", num(y)), ("angle", str(ang)),
                     ("type", str(typ)),
                     ("skill1", "true" if fl & 1 else "false"),
                     ("skill2", "true" if fl & 1 else "false"),
                     ("skill3", "true" if fl & 2 else "false"),
                     ("skill4", "true" if fl & 4 else "false"),
                     ("skill5", "true" if fl & 4 else "false"),
                     ("single", "false" if fl & 16 else "true"),
                     ("coop", "true"), ("dm", "true")]
            if fl & 8:
                props.append(("ambush", "true"))
            emit("thing", i, props)

        return "\n".join(out)

    def udmf_bytes(self, mapname):
        text = self.udmf_text().encode("ascii")
        return wad_from([(mapname, b""), ("TEXTMAP", text), ("ENDMAP", b"")])

    def wad_bytes(self, mapname):
        things = b"".join(struct.pack("<hhhHH", x, y, a, t, f)
                          for (x, y, a, t, f) in self.things)
        lines = b"".join(struct.pack("<HHHHhHH", v1, v2, fl, sp, tg,
                                     0xFFFF if r is None else r,
                                     0xFFFF if l is None else l)
                         for (v1, v2, fl, sp, tg, r, l) in self.lines)
        sides = b"".join(struct.pack("<hh8s8s8sh", xo, yo, u, lw, m, s)
                         for (xo, yo, u, lw, m, s) in self.sides)
        secs = b"".join(struct.pack("<hh8s8shhh", fh, ch, fl, c, lt, sp, tg)
                        for (fh, ch, fl, c, lt, sp, tg) in self.sectors)
        verts = b"".join(struct.pack("<hh", x, y) for (x, y) in self.verts)
        return wad_from([(mapname, b""), ("THINGS", things),
                         ("LINEDEFS", lines), ("SIDEDEFS", sides),
                         ("VERTEXES", verts), ("SECTORS", secs)])


def shared_edges(rooms):
    """（保留为诊断工具，不参与生成）列出两个房间共用但只由一侧拥有的墙。

    这里踩过一次坑，记下来免得再走一遍：Doom 里两个相邻扇区之间**必须**
    有同一条线的两个 sidedef（line 两侧都属于某个扇区），一面真正的墙则由
    两侧各自朝内的 one-sided line 叠在同一坐标上实现。所以"共线重叠"在这里
    不是 bug，是这类矩形房间拼法的正常产物 —— 每一侧都能看到属于自己的
    那张墙，不会露出背面（背面才是黑洞）。
    真正错的只有两种：绕向反了（正面朝外，ch2 的八角厅就是），以及共用同一
    对顶点被重复画（会让 BSP 产生重复 seg、use/音效射线打两遍）。
    """
    out = {r["sec"]: {} for r in rooms}

    def add(sec, edge, lo, hi):
        if hi > lo:
            out[sec].setdefault(edge, []).append((lo, hi))

    for i, a in enumerate(rooms):
        ax1, ay1, ax2, ay2 = a["rect"]
        for b in rooms[i + 1:]:
            bx1, by1, bx2, by2 = b["rect"]
            if ax2 == bx1:
                add(b["sec"], "w", max(ay1, by1), min(ay2, by2))
            elif bx2 == ax1:
                add(a["sec"], "w", max(ay1, by1), min(ay2, by2))
            if ay2 == by1:
                add(b["sec"], "s", max(ax1, bx1), min(ax2, bx2))
            elif by2 == ay1:
                add(a["sec"], "s", max(ax1, bx1), min(ax2, bx2))
    return out


def build_rooms(m, rooms, conns):
    """Draw a set of rectangular rooms plus their connections.

    rooms: [dict(sec=, rect=(x1,y1,x2,y2), wall=, extra_opens={})]
    conns: [(west_or_south, east_or_north, "v"|"h", coord, lo, hi, special)]

    Each connection is declared once and lands on exactly one side: the west
    room's east edge ("v") or the south room's north edge ("h"). The other
    room is told that range is somebody else's problem, so no edge is ever
    drawn twice *as an opening*, and no gap can be sealed by accident.

    Solid shared walls are the one place both rooms draw the same span on
    purpose (see shared_edges()): the wall needs a front sidedef facing each
    room, and a one-sided line only has one.
    """
    by_sec = {r["sec"]: r for r in rooms}
    links = {r["sec"]: {} for r in rooms}
    opens = {r["sec"]: {} for r in rooms}

    def add(bucket, sec, edge, item):
        bucket[sec].setdefault(edge, []).append(item)

    for a, b, axis, coord, lo, hi, sp in conns:
        if axis == "v":
            add(links, a, "e", (lo, hi, b, sp))
            add(opens, b, "w", (lo, hi))
        else:
            add(links, a, "n", (lo, hi, b, sp))
            add(opens, b, "s", (lo, hi))
    for r in rooms:
        sec = r["sec"]
        if sec not in by_sec:
            raise SystemExit("room sector %r not in rooms" % (sec,))
        x1, y1, x2, y2 = r["rect"]
        for edge, ranges in (r.get("extra_opens") or {}).items():
            opens[sec].setdefault(edge, []).extend(ranges)
        for edge, ranges in (r.get("extra_links") or {}).items():
            links[sec].setdefault(edge, []).extend(ranges)
        if r.get("chamfer"):
            m.chamfer_room(x1, y1, x2, y2, r["chamfer"], sec, r["wall"],
                           links=links[sec], opens=opens[sec])
        else:
            m.room(x1, y1, x2, y2, sec, r["wall"],
                   links=links[sec], opens=opens[sec])


LAYOUTS = {"pipeline": None, "legacy": None}   # filled in below


def build_chapter(palette, enemies1, enemies2, boss_adds, gate_a, gate_b,
                  gate_c=0, gate_hidden=0, layout="pipeline", finale=False,
                  shield_gates=None):
    if layout not in LAYOUTS:
        raise SystemExit("unknown layout %r, expected one of %s"
                         % (layout, ", ".join(sorted(LAYOUTS))))
    if layout in ("keychain", "core", "factory", "bazaar", "precinct3"):
        m = LAYOUTS[layout](palette, enemies1, enemies2, boss_adds,
                            gate_a, gate_b, gate_c, gate_hidden,
                            finale=finale) if layout == "factory" else \
            LAYOUTS[layout](palette, enemies1, enemies2, boss_adds,
                            gate_a, gate_b, gate_c, gate_hidden)
    else:
        m = LAYOUTS[layout](palette, enemies1, enemies2, boss_adds,
                            gate_a, gate_b)
    # Which waypoint stands at gate A? The retry scenario sends the bot back
    # there after a wrong answer, and hard-coding "wp 3" is how it ended up
    # rewinding to an evidence crate once the route changed.
    m.gate_wp = min(range(len(m.route)),
                    key=lambda i: ((m.route[i][0] - m.marks["gate_a"][0]) ** 2
                                   + (m.route[i][1] - m.marks["gate_a"][1]) ** 2))
    return m


def layout_legacy(palette, enemies1, enemies2, boss_adds, gate_a, gate_b):
    m = MapBuilder()
    wall = palette["wall"]
    cwall = palette["cwall"]
    floor = palette["floor"]
    ceil = palette["ceil"]

    brief = m.sector(0, 128, floor, ceil, 190)
    c1 = m.sector(0, 128, floor, ceil, 200)
    ga = m.sector(0, 128, floor, ceil, 210)
    a1 = m.sector(0, 128, floor, ceil, 180)
    evs = [m.sector(0, 128, floor, ceil, 200) for _ in range(3)]
    c2 = m.sector(0, 128, floor, ceil, 200)
    gb = m.sector(0, 128, floor, ceil, 210)
    a2 = m.sector(0, 128, floor, ceil, 180)
    boss = m.sector(0, 128, floor, ceil, 150)
    nook = m.sector(0, 128, floor, ceil, 220)

    # Room boundaries: each drawn exactly once, all gaps supplied at once.
    m.rect_walls(0, 0, 512, 512, brief, wall, gaps={"e": (192, 320)})
    m.rect_walls(512, 192, 704, 320, c1, cwall,
                 gaps={"w": (192, 320), "e": (192, 320), "n": (608, 672)})
    m.rect_walls(576, 320, 704, 544, ga, wall, gaps={"s": (608, 672)})
    m.rect_walls(704, -64, 1472, 576, a1, wall,
                 gaps={"w": (192, 320), "e": (192, 320),
                       "s": [(832, 896), (1024, 1088), (1216, 1280)]})
    m.rect_walls(800, -192, 992, -64, evs[0], wall, gaps={"n": (832, 896)})
    m.rect_walls(992, -192, 1184, -64, evs[1], wall, gaps={"n": (1024, 1088)})
    m.rect_walls(1184, -192, 1376, -64, evs[2], wall, gaps={"n": (1216, 1280)})
    m.rect_walls(1472, 192, 1664, 320, c2, cwall,
                 gaps={"w": (192, 320), "e": (192, 320), "n": (1568, 1632)})
    m.rect_walls(1536, 320, 1664, 544, gb, wall, gaps={"s": (1568, 1632)})
    m.rect_walls(1664, -64, 2432, 576, a2, wall,
                 gaps={"w": (192, 320), "e": (192, 320)})
    m.rect_walls(2464, -64, 3136, 576, boss, wall,
                 gaps={"w": (192, 320), "e": (192, 320)})
    # east side is left OPEN: the exit switch line below IS that wall.
    # Drawing both would stack two coincident lines and the use-trace
    # would hit the plain wall instead of the switch.
    m.rect_walls(3136, 192, 3328, 320, nook, cwall,
                 gaps={"w": (192, 320), "e": (192, 320)})

    m.open_v(512, 192, 320, sec_east=c1, sec_west=brief)
    m.open_v(704, 192, 320, sec_east=a1, sec_west=c1)
    m.open_h(608, 672, 320, sec_south=c1, sec_north=ga)
    m.open_h(832, 896, -64, sec_south=evs[0], sec_north=a1)
    m.open_h(1024, 1088, -64, sec_south=evs[1], sec_north=a1)
    m.open_h(1216, 1280, -64, sec_south=evs[2], sec_north=a1)
    m.open_v(1472, 192, 320, sec_east=c2, sec_west=a1)
    m.open_h(1568, 1632, 320, sec_south=c2, sec_north=gb)
    m.open_v(1664, 192, 320, sec_east=a2, sec_west=c2)
    # W1 Exit Level (special 52): walking into the exit nook ends the
    # chapter. The switch wall below is the visible "exit" landmark; the
    # walk-over trigger guarantees the transition even if a use-trace
    # misses the switch line.
    m.open_v(3136, 192, 320, sec_east=nook, sec_west=boss, special=52)

    m.door(2432, 192, 2464, 320, LOCK_RED, sec_west=a2, sec_east=boss)

    # winding matters: y DECREASES here (320 -> 192 = heading south), which
    # puts the front side - and the switch texture - on the WEST (player
    # side). Going north instead faces the void and renders black.
    sd = m.side(nook, "SW1EXIT")
    m.line(3328, 320, 3328, 192, front=sd, blocking=True, special=11)

    m.thing(128, 256, PLAYER1_START, angle=0)
    m.thing(256, 256, ED_BRIEF)  # briefing streamer
    # gate terminals: one class per gate (vanilla things have no args)
    m.thing(640, 480, GATE_EDNUM[gate_a])
    m.thing(1600, 496, GATE_EDNUM[gate_b])

    for evx in (896, 1088, 1280):
        m.thing(evx, -128, ED_EVIDENCE)
        m.thing(evx, -176, STIMPACK)

    m.thing(768, 256, SHOTGUN)
    m.thing(832, 192, SHELLS)
    m.thing(832, 320, SHELLS)
    m.thing(736, -16, 2012)
    m.thing(736, 528, 2012)
    m.thing(1728, 256, 2002)
    m.thing(1792, 192, 2007)
    m.thing(1792, 320, 2007)
    m.thing(1728, -16, 2018)
    m.thing(1728, 528, 2012)
    m.thing(2496, 256, 2018)
    m.thing(2496, 64, 2012)
    m.thing(2496, 448, 2007)

    for i, t in enumerate(enemies1):
        m.thing(896 + (i % 3) * 192, 32 + (i // 3) * 320, t, angle=180)
    for i, t in enumerate(enemies2):
        m.thing(1856 + (i % 3) * 160, 32 + (i // 3) * 320, t, angle=180)
    m.thing(2880, 256, BARON, angle=180)
    for i, t in enumerate(boss_adds):
        m.thing(2560, 64 + i * 192, t, angle=180)
    m.marks = {
        "start": (128, 256),
        "gate_a": (640, 480), "gate_b": (1600, 496),
        "boss": (2880, 256), "exit": (3308, 256),
        "evidence": [(896, -128), (1088, -128), (1280, -128)],
    }
    m.route = [
        (128, 256), (460, 256), (640, 256), (640, 470), (640, 256),
        (780, 256), (1088, 256), (864, -32), (896, -128), (864, -32),
        (1056, -32), (1088, -128), (1056, -32), (1248, -32), (1280, -128),
        (1248, -32), (1440, 256), (1584, 256), (1600, 486), (1600, 256),
        (1728, 256), (2208, 256), (2384, 256), (2512, 256), (2880, 256),
        (3180, 256), (3308, 256),
    ]
    return m


def layout_pipeline(palette, enemies1, enemies2, boss_adds, gate_a, gate_b):
    """Chapter 1 - "fraud order-brushing abyss": a zig-zag production line.

    A 160-wide spine runs east, turns north, turns east again; work rooms and
    evidence bays hang off it. Compared with the old single-hall layout the
    same floor space is cut into 16 sectors with three ceiling heights, so
    the player reads the level as rooms instead of one big box.

    Layout rules that the rest of the project depends on:
      * no door line other than the trial door (test_trial_door asserts the
        ONLY door specials in the map are the two red leaves)
      * every room boundary is drawn once, on one side of the connection
      * corridors stay >= 96 wide so the route bot can thread them
    """
    m = MapBuilder()
    wall, cwall = palette["wall"], palette["cwall"]
    ads = palette.get("ads", wall)   # 广告墙：起始舱用，玩家一进门就看见
    floor, ceil = palette["floor"], palette["ceil"]

    def sec(ceil_h, light, w=wall):
        return m.sector(0, ceil_h, floor, ceil, light)

    brief = sec(128, 190)
    cor_a = sec(112, 170)
    cor_b = sec(112, 160)
    cor_c = sec(112, 150, cwall)
    w1 = sec(160, 200)
    w2 = sec(144, 180)
    w3 = sec(176, 190)
    w4 = sec(128, 170)
    ev1 = sec(96, 215)
    ev2 = sec(96, 205)
    ev3 = sec(96, 210)
    niche_a = sec(96, 220, cwall)
    niche_b = sec(96, 220, cwall)
    boss = sec(192, 140)
    dais = m.sector(16, 192, floor, ceil, 175)
    nook = sec(128, 220, cwall)

    rooms = [
        dict(sec=brief, rect=(0, 0, 256, 256), wall=ads),
        dict(sec=cor_a, rect=(256, 88, 1120, 248), wall=wall),
        dict(sec=cor_b, rect=(960, 248, 1120, 640), wall=wall),
        dict(sec=cor_c, rect=(1120, 480, 1600, 640), wall=cwall,
             extra_opens={"e": [(480, 640)]}),      # trial door sits here
        dict(sec=w1, rect=(352, 248, 672, 568), wall=wall),
        dict(sec=w2, rect=(760, -232, 1080, 88), wall=wall),
        dict(sec=w3, rect=(1150, 640, 1290, 960), wall=wall),
        dict(sec=w4, rect=(1216, 320, 1536, 480), wall=cwall),
        dict(sec=ev1, rect=(672, 248, 832, 408), wall=wall),
        dict(sec=ev2, rect=(400, -8, 560, 88), wall=wall),
        dict(sec=ev3, rect=(1400, 640, 1540, 736), wall=cwall),
        dict(sec=niche_a, rect=(620, -8, 700, 88), wall=cwall),
        dict(sec=niche_b, rect=(1120, 340, 1200, 420), wall=cwall),
        dict(sec=boss, rect=(1648, 320, 2160, 768), wall=wall,
             extra_opens={"w": [(480, 640)]}),      # trial door sits here
        dict(sec=nook, rect=(2160, 480, 2352, 640), wall=cwall,
             extra_opens={"e": [(480, 640)]}),      # exit switch wall
    ]
    conns = [
        (brief, cor_a, "v", 256, 88, 248, 0),
        (cor_a, w1, "h", 248, 380, 580, 0),
        (w1, ev1, "v", 672, 248, 408, 0),
        (ev2, cor_a, "h", 88, 400, 560, 0),
        (niche_a, cor_a, "h", 88, 620, 700, 0),
        (w2, cor_a, "h", 88, 800, 960, 0),
        (cor_a, cor_b, "h", 248, 960, 1120, 0),
        (cor_b, niche_b, "v", 1120, 340, 420, 0),
        (cor_b, cor_c, "v", 1120, 480, 640, 0),
        (cor_c, w3, "h", 640, 1180, 1260, 0),
        (cor_c, ev3, "h", 640, 1400, 1540, 0),
        (w4, cor_c, "h", 480, 1296, 1456, 0),
        (boss, nook, "v", 2160, 480, 640, 52),
    ]
    build_rooms(m, rooms, conns)

    # trial door: the only door in the chapter
    m.door(1600, 480, 1648, 640, LOCK_RED, sec_west=cor_c, sec_east=boss)
    # exit switch on the nook's far wall (visual landmark; the actual level
    # change is the W1 line above, so a missed use-trace cannot soft-lock)
    sd = m.side(nook, "SW1EXIT")
    m.line(2352, 640, 2352, 480, front=sd, blocking=True, special=11)

    # pillars: cover without blocking the centre line of each room
    for box in ((400, 380, 448, 428), (576, 380, 624, 428)):
        m.solid_block(*box, w1, wall)
    for box in ((820, -140, 868, -92), (964, -140, 1012, -92)):
        m.solid_block(*box, w2, wall)
    m.solid_block(1196, 780, 1244, 828, w3, wall)
    for box in ((1250, 370, 1298, 418), (1454, 370, 1502, 418)):
        m.solid_block(*box, w4, cwall)
    for box in ((1728, 368, 1792, 432), (2016, 368, 2080, 432),
                (1728, 656, 1792, 720), (2016, 656, 2080, 720)):
        m.solid_block(*box, boss, wall)
    m.platform(1776, 448, 2032, 640, boss, dais, wall)

    m.thing(128, 128, PLAYER1_START, angle=0)
    m.thing(180, 128, ED_BRIEF)
    m.thing(660, 40, GATE_EDNUM[gate_a])
    m.thing(1160, 380, GATE_EDNUM[gate_b])

    crates = [(480, 30), (800, 320), (1470, 690)]
    for cx, cy in crates:
        m.thing(cx, cy, ED_EVIDENCE)
    m.thing(520, 30, STIMPACK)
    m.thing(760, 350, STIMPACK)
    m.thing(1440, 690, STIMPACK)
    m.thing(512, 300, SHOTGUN)
    m.thing(560, 340, SHELLS)
    m.thing(560, 260, SHELLS)
    m.thing(900, 40, 2012)          # medikit, w2
    m.thing(1260, 700, 2012)        # medikit, w3 (was 1200,800 = inside the pillar)
    # (1300,400) 会插进 x=1298 那根柱子里：半径 20 的弹药盒有 18 单位埋在
    # 石材里，玩家看到的是"捡不到、像卡在墙上的道具"。挪到房间东北角空地。
    m.thing(1410, 445, 2007)        # clip box, w4 (was 1300,400 = inside the pillar)
    m.thing(700, 190, 2007)
    m.thing(1000, 560, 2018)        # armour, cor_b
    m.thing(2300, 560, 2007)

    slots = [(430, 500, w1), (620, 500, w1), (600, 280, w1),
             (860, 60, w2), (1000, 60, w2), (900, -180, w2),
             (1200, 700, w3), (1220, 900, w3),
             (1360, 400, w4), (1480, 400, w4),
             (1040, 420, cor_b), (1250, 600, cor_c)]
    for i, t in enumerate(enemies1):
        x, y, _s = slots[i % len(slots)]
        m.thing(x, y, t, angle=180)
    for i, t in enumerate(enemies2):
        x, y, _s = slots[(i + 5) % len(slots)]
        m.thing(x, y, t, angle=180)
    m.thing(1900, 544, BARON, angle=180)
    for i, t in enumerate(boss_adds):
        m.thing(1740 + i * 260, 520, t, angle=180)

    m.marks = {
        "start": (128, 128),
        "gate_a": (660, 40), "gate_b": (1160, 380),
        "boss": (1700, 560), "exit": (2256, 560),
        "evidence": crates,
    }
    # 27 waypoints, same semantic indices as the legacy route so the test
    # driver (wp22 = trial door, wp23 = boss room, wp24 = boss centre,
    # wp25 = exit nook, wp26 = exit switch) keeps working unchanged.
    # Every leg stays inside one room or crosses a declared opening: the
    # static test walks these segments and fails on a single wall clip.
    m.route = [
        (128, 128),     # 0 spawn
        (210, 168),     # 1 briefing, heading for the spine
        (480, 168),     # 2 spine, above evidence bay 1
        (480, 30),      # 3 evidence 1
        (480, 168),     # 4 back on the spine
        (660, 168),     # 5 spine, above the gate-A niche
        (660, 40),      # 6 gate A terminal
        (660, 168),     # 7 back on the spine
        (500, 216),     # 8 work room 1 doorway
        (512, 300),     # 9 work room 1 (shotgun + first firefight)
        (660, 360),     # 10 evidence bay 1 doorway, inside work room 1
        (800, 320),     # 11 evidence 2
        (660, 360),     # 12 back out of the bay
        (500, 216),     # 13 out of work room 1, threading the pillar gap
        (860, 168),     # 14 spine, above work room 2
        (1040, 180),    # 15 spine, east end
        (1080, 380),    # 16 north corridor
        (1160, 375),    # 17 gate B terminal
        (1080, 380),    # 18 back in the corridor
        (1080, 600),    # 19 corridor, turning east
        (1300, 560),    # 20 upper corridor
        (1470, 690),    # 21 evidence 3, in the bay off the upper corridor
        (1560, 560),    # 22 trial door face (waits for outside USE)
        (1700, 560),    # 23 through the door, boss room
        (1900, 544),    # 24 boss centre, on the dais
        (2256, 560),    # 25 exit nook
        (2320, 560),    # 26 exit switch face
    ]
    return m


def layout_market(palette, enemies1, enemies2, boss_adds, gate_a, gate_b):
    """Chapter 2 - "black-market bazaar": an octagonal hall with six radial
    stalls, a back loading corridor and a warehouse boss room.

    The point is that it does not read like chapter 1: where the pipeline is
    long thin rooms in series, this is one tall room you can see across, with
    booths hanging off it. All stall openings sit on the four straight edges
    of the chamfered hall, so the connection machinery (`room`/`opens`) is
    still the only thing drawing shared edges - no diagonal is ever shared
    with another room, which keeps the "drawn twice" bug out.
    """
    m = MapBuilder()
    wall, cwall = palette["wall"], palette["cwall"]
    ads = palette.get("ads", wall)   # 广告墙：起始舱用，玩家一进门就看见
    floor, ceil = palette["floor"], palette["ceil"]

    def sec(ceil_h, light, w=wall):
        return m.sector(0, ceil_h, floor, ceil, light)

    brief = sec(128, 190)
    cor_in = sec(112, 170)
    hub = sec(192, 205)
    hub_dais = m.sector(16, 192, floor, ceil, 195)
    n1 = sec(144, 200)
    n2 = sec(144, 185)
    s1 = sec(136, 180)
    s2 = sec(136, 215)
    e1 = sec(152, 190)
    w1 = sec(128, 210)
    back = sec(104, 150, cwall)
    arena = sec(160, 175)
    boss = sec(192, 140)
    boss_dais = m.sector(16, 192, floor, ceil, 175)
    nook = sec(128, 220, cwall)

    rooms = [
        dict(sec=brief, rect=(0, 512, 256, 768), wall=wall),
        dict(sec=cor_in, rect=(256, 576, 640, 704), wall=wall),
        dict(sec=hub, rect=(640, 320, 1600, 1280), wall=wall, chamfer=128),
        # stalls: the booth walls are metal, the hall is brick - a one-line
        # reminder of which side of the counter you are standing on
        dict(sec=n1, rect=(800, 1280, 1040, 1520), wall=cwall,
             extra_opens={"s": [(800, 1040)]}),
        dict(sec=n2, rect=(1120, 1280, 1360, 1520), wall=cwall,
             extra_opens={"s": [(1120, 1360)]}),
        dict(sec=s1, rect=(800, 80, 1040, 320), wall=cwall,
             extra_opens={"n": [(800, 1040)]}),
        dict(sec=s2, rect=(1120, 80, 1360, 320), wall=cwall,
             extra_opens={"n": [(1120, 1360)]}),
        dict(sec=e1, rect=(1600, 720, 1888, 960), wall=cwall,
             extra_opens={"w": [(720, 960)]}),
        dict(sec=w1, rect=(368, 800, 640, 1040), wall=cwall,
             extra_opens={"e": [(800, 1040)]}),
        dict(sec=back, rect=(1600, 448, 2288, 576), wall=cwall,
             extra_opens={"w": [(448, 576)]}),
        dict(sec=arena, rect=(2288, 384, 2784, 960), wall=wall,
             extra_opens={"e": [(608, 736)]}),      # trial door sits here
        dict(sec=boss, rect=(2832, 320, 3424, 1024), wall=wall,
             extra_opens={"w": [(608, 736)]}),      # trial door sits here
        dict(sec=nook, rect=(3424, 608, 3616, 736), wall=cwall,
             extra_opens={"e": [(608, 736)]}),      # exit switch wall
    ]
    conns = [
        (brief, cor_in, "v", 256, 576, 704, 0),
        (cor_in, hub, "v", 640, 576, 704, 0),
        (w1, hub, "v", 640, 800, 1040, 0),
        (s1, hub, "h", 320, 800, 1040, 0),
        (s2, hub, "h", 320, 1120, 1360, 0),
        (hub, n1, "h", 1280, 800, 1040, 0),
        (hub, n2, "h", 1280, 1120, 1360, 0),
        (hub, e1, "v", 1600, 720, 960, 0),
        (hub, back, "v", 1600, 448, 576, 0),
        (back, arena, "v", 2288, 448, 576, 0),
        (boss, nook, "v", 3424, 608, 736, 52),
    ]
    build_rooms(m, rooms, conns)

    # trial door: the only door in the chapter
    m.door(2784, 608, 2832, 736, LOCK_RED, sec_west=arena, sec_east=boss)
    sd = m.side(nook, "SW1EXIT")
    m.line(3616, 736, 3616, 608, front=sd, blocking=True, special=11)

    # market fixtures: crates along the hall walls, stalls keep their floor
    # clear so the booths read as walk-in counters
    for box in ((1400, 400, 1480, 470), (1400, 600, 1480, 670),
                (1400, 1120, 1480, 1190), (660, 450, 740, 520),
                (700, 1120, 780, 1190)):
        m.solid_block(*box, hub, wall)
    m.platform(860, 600, 1160, 860, hub, hub_dais, wall)

    for box in ((2340, 400, 2400, 470), (2660, 840, 2720, 910)):
        m.solid_block(*box, arena, wall)
    for box in ((2900, 380, 2960, 450), (3300, 380, 3360, 450),
                (2900, 900, 2960, 970), (3300, 900, 3360, 970)):
        m.solid_block(*box, boss, wall)
    m.platform(2980, 600, 3280, 760, boss, boss_dais, wall)

    m.thing(128, 640, PLAYER1_START, angle=0)
    m.thing(180, 640, ED_BRIEF)
    m.thing(500, 920, GATE_EDNUM[gate_a])
    m.thing(1240, 1400, GATE_EDNUM[gate_b])

    crates = [(920, 200), (1700, 840), (1950, 512)]
    for cx, cy in crates:
        m.thing(cx, cy, ED_EVIDENCE)
    m.thing(700, 760, SHOTGUN)
    m.thing(760, 760, SHELLS)
    m.thing(700, 820, SHELLS)
    m.thing(940, 240, STIMPACK)
    m.thing(1290, 240, STIMPACK)
    m.thing(1740, 900, STIMPACK)
    m.thing(900, 1180, 2012)        # medikit, hall north
    m.thing(1520, 700, 2012)        # medikit, hall east (was 1450,620 = inside a crate pillar)
    m.thing(2500, 500, 2007)        # clip box, arena
    m.thing(2100, 470, 2007)        # clip box, back corridor
    m.thing(2560, 800, 2018)        # armour, arena
    m.thing(3350, 660, 2007)
    m.thing(3100, 672, BARON, angle=180)
    for i, t in enumerate(boss_adds):
        m.thing(2950 + i * 300, 780, t, angle=180)

    # (1400,1100) 和 (1950,470) 会让半径 30 的 Demon 有 8~10 单位埋进墙里
    # （玩家看到的是"怪半个身子在石材里"）。两个点沿 y 各让 20 单位。
    slots = [(700, 1100), (900, 1100), (1400, 1078), (790, 505),
             (1450, 545), (900, 250), (1250, 250), (1750, 900),
             (1500, 600), (2400, 900), (2600, 450), (1950, 490)]
    for i, t in enumerate(enemies1):
        x, y = slots[i % len(slots)]
        m.thing(x, y, t, angle=180)
    for i, t in enumerate(enemies2):
        x, y = slots[(i + 6) % len(slots)]
        m.thing(x, y, t, angle=180)

    m.marks = {
        "start": (128, 640),
        "gate_a": (500, 920), "gate_b": (1240, 1400),
        "boss": (2900, 672), "exit": (3500, 672),
        "evidence": crates,
    }
    m.route = [
        (128, 640),     # 0 spawn
        (300, 640),     # 1 corridor out of the briefing room
        (560, 640),     # 2 hall doorway
        (700, 640),     # 3 inside the hall
        (700, 850),     # 4 west side, in front of the west booth
        (450, 920),     # 5 gate A, inside the west booth
        (700, 850),     # 6 back into the hall
        (920, 600),     # 7 south side of the hall
        (920, 200),     # 8 evidence 1, south booth
        (920, 560),     # 9 out of the booth
        (1240, 700),    # 10 hall centre, on the raised dais
        (1240, 1180),   # 11 north side of the hall
        (1240, 1400),   # 12 gate B, north booth
        (1240, 1180),   # 13 back into the hall
        (1500, 900),    # 14 east side
        (1700, 840),    # 15 evidence 2, east booth
        (1500, 780),    # 16 back into the hall
        (1500, 512),    # 17 hall east, by the loading corridor
        (1700, 512),    # 18 loading corridor
        (1950, 512),    # 19 evidence 3, on the loading dock
        (2400, 512),    # 20 warehouse floor
        (2600, 660),    # 21 warehouse centre
        (2760, 672),    # 22 trial door face (waits for outside USE)
        (2860, 672),    # 23 through the door, boss warehouse
        (3100, 672),    # 24 boss centre, on the dais
        (3500, 672),    # 25 exit nook
        (3568, 672),    # 26 exit switch face
    ]
    return m


def layout_precinct(palette, enemies1, enemies2, boss_adds, gate_a, gate_b):
    """Chapter 3 - "the fake police station": two storeys joined by a flight
    of stairs.

    The briefing hall is deliberately double height (ceiling 256) so the
    staircase reads as going *up* to somewhere, and the upper storey sits at
    floor 128 with much lower ceilings - the change in headroom is what
    makes it feel like a different floor rather than a raised platform.

    The two storeys never overlap in plan: the upper corridor and its rooms
    are east/north of the hall, and the flight is the only thing that
    bridges the height difference.
    """
    m = MapBuilder()
    wall, cwall = palette["wall"], palette["cwall"]
    ads = palette.get("ads", wall)   # 广告墙：起始舱用，玩家一进门就看见
    floor, ceil = palette["floor"], palette["ceil"]

    def sec(floor_h, ceil_h, light, w=wall):
        return m.sector(floor_h, ceil_h, floor, ceil, light)

    brief = sec(0, 128, 190)
    hall = sec(0, 256, 200)          # double height: the staircase needs room
    cells = sec(0, 128, 160, cwall)
    case = sec(0, 160, 185)
    u_cor = sec(128, 192, 180)
    archive = sec(128, 224, 195)
    interro = sec(128, 224, 210)
    boss = sec(128, 224, 150)
    boss_dais = sec(144, 224, 175)
    nook = sec(128, 224, 220, cwall)

    # eight 16-unit steps = one storey; floors 16..128
    steps = m.flight(560, 576, 752, 704, 8, 16, 16, 192, floor, ceil, 175,
                     wall)

    rooms = [
        dict(sec=brief, rect=(0, 0, 256, 256), wall=ads),
        dict(sec=hall, rect=(256, 64, 1152, 576), wall=wall,
             extra_links={"n": [(560, 752, steps[0], 0)]}),
        dict(sec=cells, rect=(256, -256, 1152, 64), wall=cwall),
        dict(sec=case, rect=(1152, 160, 1504, 480), wall=wall),
        dict(sec=u_cor, rect=(560, 704, 1408, 832), wall=wall,
             extra_links={"s": [(560, 752, steps[-1], 0)]},
             extra_opens={"e": [(704, 832)]}),      # trial door sits here
        dict(sec=archive, rect=(704, 832, 1024, 1088), wall=wall),
        dict(sec=interro, rect=(1088, 832, 1376, 1088), wall=cwall),
        dict(sec=boss, rect=(1456, 608, 1904, 1088), wall=wall,
             extra_opens={"w": [(704, 832)]}),      # trial door sits here
        dict(sec=nook, rect=(1904, 704, 2096, 832), wall=cwall,
             extra_opens={"e": [(704, 832)]}),      # exit switch wall
    ]
    conns = [
        (brief, hall, "v", 256, 96, 224, 0),
        (cells, hall, "h", 64, 400, 560, 0),
        (hall, case, "v", 1152, 240, 400, 0),
        (u_cor, archive, "h", 832, 704, 896, 0),
        (u_cor, interro, "h", 832, 1120, 1296, 0),
        (boss, nook, "v", 1904, 704, 832, 52),
    ]
    build_rooms(m, rooms, conns)

    # trial door between the upper gallery and the boss office
    m.door(1408, 704, 1456, 832, LOCK_RED, sec_west=u_cor, sec_east=boss)
    sd = m.side(nook, "SW1EXIT")
    m.line(2096, 832, 2096, 704, front=sd, blocking=True, special=11)

    # lobby columns and a reception desk in the hall
    for box in ((850, 450, 920, 520), (1010, 200, 1080, 270),
                (300, 470, 370, 540)):
        m.solid_block(*box, hall, wall)
    # cell block: a row of holding cells as dead-end niches is too much
    # geometry for the payoff, so the cells are one corridor with pillars
    for box in ((400, -240, 460, -200), (600, -240, 660, -200),
                (800, -240, 860, -200)):
        m.solid_block(*box, cells, cwall)
    for box in ((1520, 620, 1580, 690), (1780, 620, 1840, 690),
                (1520, 850, 1580, 920), (1780, 850, 1840, 920)):
        m.solid_block(*box, boss, wall)
    m.platform(1640, 720, 1760, 816, boss, boss_dais, wall)

    m.thing(128, 128, PLAYER1_START, angle=0)
    m.thing(180, 128, ED_BRIEF)
    m.thing(1170, 330, GATE_EDNUM[gate_a])
    m.thing(1230, 780, GATE_EDNUM[gate_b])

    crates = [(450, -180), (800, 960), (1230, 960)]
    for cx, cy in crates:
        m.thing(cx, cy, ED_EVIDENCE)
    m.thing(500, -100, SHOTGUN)
    m.thing(560, -100, SHELLS)
    m.thing(560, -160, SHELLS)
    m.thing(700, 300, STIMPACK)
    m.thing(1340, 300, STIMPACK)
    m.thing(900, -60, 2012)         # medikit, cell block
    m.thing(1380, 800, 2012)        # medikit, upper gallery (was 1440,780 = inside the trial door)
    m.thing(760, 1000, 2007)        # clip box, archive
    m.thing(1300, 1030, 2018)       # armour, interrogation room
    m.thing(1600, 760, 2012)        # medikit, boss office
    m.thing(1700, 768, BARON, angle=180)
    for i, t in enumerate(boss_adds):
        # y=820 时半径 31 的 Cacodemon 正好蹭进下面那对柱子 1 单位；让到 806
        m.thing(1560 + i * 240, 806, t, angle=180)

    slots = [(500, 200), (700, 200), (960, 300), (1000, 300), (600, -120),
             (900, -120), (1200, 240), (1350, 400), (700, 760), (900, 780),
             (1150, 900), (1300, 900)]
    for i, t in enumerate(enemies1):
        x, y = slots[i % len(slots)]
        m.thing(x, y, t, angle=180)
    for i, t in enumerate(enemies2):
        x, y = slots[(i + 5) % len(slots)]
        m.thing(x, y, t, angle=180)

    m.marks = {
        "start": (128, 128),
        "gate_a": (1170, 330), "gate_b": (1230, 780),
        "boss": (1600, 768), "exit": (1990, 768),
        "evidence": crates,
    }
    m.route = [
        (128, 128),     # 0 spawn
        (230, 160),     # 1 briefing room door
        (400, 160),     # 2 lobby, west end
        (400, 340),     # 3 lobby, in front of the cell block
        (450, -180),    # 4 evidence 1, cell block
        (700, -180),    # 5 down the cell row
        (520, -60),     # 6 back to the cell block door
        (450, 340),     # 7 lobby again
        (700, 340),     # 8 lobby centre
        (900, 340),     # 9 lobby east
        (1200, 320),    # 10 gate A, in the case room
        (900, 340),     # 11 back into the lobby
        (560, 540),     # 12 foot of the stairs
        (656, 600),     # 13 up the flight
        (656, 660),     # 14 still climbing
        (720, 780),     # 15 upper gallery
        (820, 960),     # 16 evidence 2, archive
        (800, 780),     # 17 back on the gallery
        (1000, 780),    # 18 gallery
        (1230, 780),    # 19 gate B
        (1230, 960),    # 20 evidence 3, interrogation room
        (1230, 780),    # 21 back on the gallery
        (1394, 770),    # 22 trial door face (waits for outside USE)
        (1500, 768),    # 23 through the door, boss office
        (1700, 768),    # 24 boss centre, on the dais
        (1990, 768),    # 25 exit nook
        (2060, 768),    # 26 exit switch face
    ]
    return m


LAYOUTS.update({"pipeline": layout_pipeline, "market": layout_market,
                "precinct": layout_precinct, "legacy": layout_legacy})


# ------------------------------------------------- R4 themed chapter maps --
#
# The R4 maps all shared one keychain skeleton, so changing the palette was
# the only difference between chapters. These three layouts keep the same
# *rules* (three mandatory terminals + one hidden, blue/yellow/red keys, 3
# evidence crates, boss + exit) but change the actual plan:
#
#   factory  - a long east-west fraud floor: hall -> three work rooms in a row
#   bazaar   - an octagonal night market: three stalls around one hall
#   precinct - an L-shaped fake police station: lobby -> case room / upstairs
#
# Route files are generated from m.route, and every route is exactly 26
# waypoints: 22 = trial-door face, 23 = inside boss room, 24 = boss centre,
# 25 = exit. The drive tests key off those indices.

def _tile_spec(floor, ceil, ft, ct, light, wall):
    return dict(floor=floor, ceil=ceil, floor_tex=ft, ceil_tex=ct,
                light=light, wall=wall)


def connect_open(m, ra, rb, axis, coord, lo, hi, special=0, front_west=False,
                 special_at=None):
    """Open a boundary between two TiledRegions, cell pair by cell pair.

    A single long two-sided line is NOT enough when either side has several
    grid cells along the opening: only one cell would own the line, leaving
    the others with an open polygon.  Split at both regions' breakpoints and
    draw one line per pair of adjacent cells.  axis='v': ra is west, rb east;
    axis='h': ra is south, rb north.
    """
    if axis == "v":
        cuts = sorted({lo, hi} |
                      {v for v in ra.ys if lo < v < hi} |
                      {v for v in rb.ys if lo < v < hi})
        for a, b in zip(cuts, cuts[1:]):
            mid = (a + b) / 2.0
            ca, cb = ra.cell_at(coord - 1, mid), rb.cell_at(coord + 1, mid)
            if front_west:
                m.line(coord, b, coord, a, front=ra._side(ca, cb),
                       back=rb._side(cb, ca), blocking=False,
                       special=special if (special_at is None or (a, b) == tuple(special_at)) else 0)
            else:
                m.line(coord, a, coord, b, front=rb._side(cb, ca),
                       back=ra._side(ca, cb), blocking=False,
                       special=special if (special_at is None or (a, b) == tuple(special_at)) else 0)
    else:
        cuts = sorted({lo, hi} |
                      {v for v in ra.xs if lo < v < hi} |
                      {v for v in rb.xs if lo < v < hi})
        for a, b in zip(cuts, cuts[1:]):
            mid = (a + b) / 2.0
            ca, cb = ra.cell_at(mid, coord - 1), rb.cell_at(mid, coord + 1)
            # westward line: right side is north (rb)
            m.line(b, coord, a, coord, front=rb._side(cb, ca),
                   back=ra._side(ca, cb), blocking=False,
                   special=special if (special_at is None or (a, b) == tuple(special_at)) else 0)


class TiledRegion:
    """A rectangular room split into a grid of walkable sectors.

    FZ01's vertical blockout is much easier to keep watertight this way: every
    adjacent pair shares exactly one two-sided line, every outer edge is a
    one-sided wall unless listed in `openings`, and a height change is just a
    cell property (Doom fills the riser from the lower texture on the taller
    side).  `openings` are (side, fixed coordinate, lo, hi) tuples in region
    coordinates: side is w/e/s/n, e.g. ("n", 512, 480, 544).
    """

    def __init__(self, m, bounds, xs, ys, cell_fn, openings=()):
        self.m = m
        self.bounds = tuple(bounds)
        x1, y1, x2, y2 = bounds
        self.xs = sorted(set([x1, x2] + [v for v in xs if x1 <= v <= x2]))
        self.ys = sorted(set([y1, y2] + [v for v in ys if y1 <= v <= y2]))
        self.openings = list(openings)
        self.cells = {}
        for i in range(len(self.xs) - 1):
            for j in range(len(self.ys) - 1):
                ax, bx = self.xs[i], self.xs[i + 1]
                ay, by = self.ys[j], self.ys[j + 1]
                if bx <= ax or by <= ay:
                    continue
                spec = cell_fn(ax, ay, bx, by)
                if spec is None:
                    continue
                sec = m.sector(spec["floor"], spec["ceil"], spec["floor_tex"],
                               spec["ceil_tex"], spec["light"])
                c = dict(spec)
                c["sec"] = sec
                c["rect"] = (ax, ay, bx, by)
                self.cells[(i, j)] = c
        self._draw()

    def _open(self, side, fixed, lo, hi):
        for s, c, a, b in self.openings:
            if s == side and c == fixed and a <= lo and hi <= b:
                return True
        return False

    def _side(self, me, other):
        # Both sides carry the filler texture: Doom draws the upper/lower
        # strip from the sidedef that faces the viewer, and which side that
        # is depends on travel direction.  Supplying it on both sides costs
        # nothing and avoids black "holes" above/below a step.
        up = me["wall"] if me["ceil"] != other["ceil"] else "-"
        low = me["wall"] if me["floor"] != other["floor"] else "-"
        if up == "-" and low == "-":
            return self.m.side(me["sec"], "-")
        return self.m.side3(me["sec"], up, low, "-")

    def _draw(self):
        m = self.m
        cells = self.cells
        for (i, j), c in cells.items():
            ax, ay, bx, by = c["rect"]
            # North side: shared boundary faces the cell below; both sides open.
            nb = cells.get((i, j + 1))
            if nb is not None:
                m.line(ax, by, bx, by, front=self._side(c, nb),
                       back=self._side(nb, c), blocking=False)
            elif not self._open("n", by, ax, bx):
                m.line(ax, by, bx, by, front=m.side(c["sec"], c["wall"]), blocking=True)
            # East side.
            nb = cells.get((i + 1, j))
            if nb is not None:
                m.line(bx, ay, bx, by, front=self._side(nb, c),
                       back=self._side(c, nb), blocking=False)
            elif not self._open("e", bx, ay, by):
                m.line(bx, by, bx, ay, front=m.side(c["sec"], c["wall"]), blocking=True)
            # West and south outer walls only; shared sides were drawn above.
            if (i - 1, j) not in cells and not self._open("w", ax, ay, by):
                m.line(ax, ay, ax, by, front=m.side(c["sec"], c["wall"]), blocking=True)
            if (i, j - 1) not in cells and not self._open("s", ay, ax, bx):
                m.line(bx, ay, ax, ay, front=m.side(c["sec"], c["wall"]), blocking=True)

    def cell_at(self, x, y):
        strict = []
        loose = []
        for c in self.cells.values():
            ax, ay, bx, by = c["rect"]
            if ax <= x <= bx and ay <= y <= by:
                loose.append(c)
                if ax < x < bx and ay < y < by:
                    strict.append(c)
        if not loose:
            raise SystemExit("TiledRegion %s: no cell at (%s,%s)" % (self.bounds, x, y))
        return strict[0] if strict else loose[0]

    def sec(self, x, y):
        return self.cell_at(x, y)["sec"]


def layout_factory(palette, enemies1, enemies2, boss_adds, gate_a, gate_b,
                   gate_c, gate_hidden, finale=False):
    """Chapter 1 - vertical sorting-floor remake.

    The 896x512 hall is tiled into real walkable height sectors:
      B1 pit  -32  (two -16 ramps at its east/west ends)
      L0     0     main floor
      L1     +48   QC deck reached by 3x16 stairs
      L2     +96   steel gallery reached by two 6x16 flights
    Room B adds a +32 show stage and a +96 rear gantry leading to a second
    blue-locked door back onto L2.  All raised sectors are adjacent plateaus;
    none sits on top of another walkable sector.
    """
    m = MapBuilder()
    wall = palette["wall"]
    cwall = palette["cwall"]
    floor = palette["floor"]
    ceil = palette["ceil"]

    # ---- palette helpers ---------------------------------------------------
    ft_floor, ft_grate = "FZ1FLOOR", "FZ1GRATE"
    ft_deck, ft_steps, ft_gallery = "FLOOR5_3", "FLOOR5_3", "FLOOR4_8"
    ft_conv = "FZ1CONV"
    ct = "FZ1CEIL"

    # =====================================================================
    # 1) Hall: axis-aligned partition into exact height sectors
    # =====================================================================
    hx = [256, 280, 336, 432, 456, 464, 480, 496, 544, 576, 624, 720,
          880, 912, 1040, 1104, 1152]
    hy = [0, 64, 88, 96, 112, 136, 160, 184, 208, 220, 256, 288, 320,
          324, 352, 368, 384, 400, 416, 432, 448, 496, 512]

    def hall_cell(ax, ay, bx, by):
        mx, my = (ax + bx) / 2.0, (ay + by) / 2.0
        # east flight of L2: six 24-deep strips climbing east from y=64 to 208
        if 1040 <= mx < 1104 and 64 <= my < 208:
            k = int((my - 64) // 24) + 1
            return _tile_spec(16 * k, 288, ft_steps, ct, 190, "FZ1SERV")
        # L2 gallery: north leg (x 576..1104, y 448..512) + east leg
        if (576 <= mx < 1104 and 448 <= my < 512) or \
           (1040 <= mx < 1104 and 208 <= my < 448):
            return _tile_spec(96, 288, ft_gallery, ct, 210, "FZ1CABL")
        # north flight of L2: 6x16, x 624..720, y 352..448
        if 624 <= mx < 720 and 352 <= my < 448:
            k = int((my - 352) // 16) + 1
            return _tile_spec(16 * k, 288, ft_steps, ct, 195, "FZ1SERV")
        # L1 QC deck x 280..456, y 352..496 (+48)
        if 280 <= mx < 456 and 352 <= my < 496:
            return _tile_spec(48, 288, ft_deck, ct, 220, "FZ1SERV")
        # L1 stairs x 336..432, y 256..352: three 32-deep strips, 16 each
        if 336 <= mx < 432 and 256 <= my < 352:
            k = int((my - 256) // 32) + 1
            return _tile_spec(16 * k, 288, ft_steps, ct, 200, "FZ1SERV")
        # conveyor trench: ramps at both ends are -16, main bed -32
        if 464 <= mx < 496 and 220 <= my < 324:
            return _tile_spec(-16, 288, ft_conv, ct, 175, "FZ1CABL")
        if 496 <= mx < 880 and 220 <= my < 324:
            return _tile_spec(-32, 288, ft_conv, ct, 170, "FZ1CABL")
        if 880 <= mx < 912 and 220 <= my < 324:
            return _tile_spec(-16, 288, ft_conv, ct, 175, "FZ1CABL")
        # main floor 0
        return _tile_spec(0, 288, ft_grate, ct, 200, "FZ1SERV")

    hall = TiledRegion(m, (256, 0, 1152, 512), hx, hy, hall_cell, openings=[
        ("w", 256, 96, 160),      # from briefing room
        ("n", 512, 480, 544),     # open mouth into room A (L0)
        ("n", 512, 1040, 1104),   # +96 blue return door from B
        ("s", 0, 336, 432),       # blue door to training room (96 wide)
    ])

    # =====================================================================
    # 2) Briefing room
    # =====================================================================
    start = TiledRegion(
        m, (0, 0, 256, 256), [0, 256], [0, 96, 160, 256],
        lambda ax, ay, bx, by: _tile_spec(0, 128, "FZ1OFF", ct, 190, "FZ1ADS"),
        openings=[("e", 256, 96, 160)])
    connect_open(m, start, hall, "v", 256, 96, 160)

    # =====================================================================
    # 3) Room A: order desk (+16 dais), safe nook, covers
    # =====================================================================
    axs = [320, 344, 464, 480, 512, 544, 592, 624, 656, 688, 736]
    # Keep two 64-high rows free at y=640..768: the A->B blue door is 128 wide
    # (two adjacent blue door leaves) so neither players nor the bot need to
    # thread a single 32-unit centre line.
    ays = [512, 600, 604, 632, 640, 704, 768, 800, 864]

    def a_cell(ax, ay, bx, by):
        mx, my = (ax + bx) / 2.0, (ay + by) / 2.0
        # partition nook beside the north wall: a void cell, not a solid_block
        if 592 <= mx < 624 and 800 <= my < 864:
            return None
        # The terminal's back wall is the pinned task board (not plain metal).
        if 624 <= mx < 736 and 800 <= my < 864:
            return _tile_spec(0, 160, ft_floor, ct, 205, "FZ1BOARD")
        if 344 <= mx < 464 and 604 <= my < 640:
            return _tile_spec(16, 160, ft_deck, ct, 210, "FZ1SERV")
        return _tile_spec(0, 160, ft_floor, ct, 195, "FZ1SERV")

    room_a = TiledRegion(m, (320, 512, 736, 864), axs, ays, a_cell, openings=[
        ("s", 512, 480, 544),     # from hall, open
        ("e", 736, 640, 704),     # blue door to B, lower leaf
        ("e", 736, 704, 768),     # blue door to B, upper leaf (128 total)
    ])
    # open mouth: hall is south, A north; split where either grid splits
    connect_open(m, hall, room_a, "h", 512, 480, 544)
    # cover blocks sit strictly inside one base cell (never on a cell border)
    m.solid_block(484, 724, 508, 748, room_a.sec(496, 736), cwall)
    m.solid_block(660, 606, 684, 630, room_a.sec(672, 618), cwall)

    # =====================================================================
    # 4) Room B: hostess floor, +32 show stage, +96 rear gantry
    # =====================================================================
    bxs = [768, 864, 896, 904, 920, 936, 952, 960, 968, 984, 1000, 1040,
           1104, 1168, 1184]
    bys = [544, 632, 640, 704, 768, 848, 864]

    def b_cell(ax, ay, bx, by):
        mx, my = (ax + bx) / 2.0, (ay + by) / 2.0
        # partition behind the terminal: void cells reaching the north wall
        if 864 <= mx < 896 and 768 <= my < 864:
            return None
        # rear gantry: x 1000..1104, y 544..632, floor +96
        if 1000 <= mx < 1104 and 544 <= my < 632:
            return _tile_spec(96, 224, ft_gallery, ct, 190, "FZ1CABL")
        # six-step flight to gantry: x 904..1000, 16 deep, 16 rise
        if 904 <= mx < 1000 and 544 <= my < 632:
            k = int((mx - 904) // 16) + 1
            return _tile_spec(16 * k, 224, ft_steps, ct, 185, "FZ1SERV")
        # show stage: x 960..1168, y 704..848, +32; base ->16 ->32
        if 960 <= mx < 1168 and 704 <= my < 848:
            if my < 768:
                return _tile_spec(16, 224, ft_steps, ct, 215, "FZ1SERV")
            return _tile_spec(32, 224, ft_deck, ct, 225, "FZ1SERV")
        # east wall behind the show stage: the wall of over-bright payouts
        if 1168 <= mx < 1184 and 704 <= my < 848:
            return _tile_spec(0, 224, ft_grate, ct, 205, "FZ1WIN")
        return _tile_spec(0, 224, ft_grate, ct, 190, "FZ1SERV")

    room_b = TiledRegion(m, (768, 544, 1184, 864), bxs, bys, b_cell, openings=[
        ("w", 768, 640, 704),     # blue door from A, lower leaf
        ("w", 768, 704, 768),     # blue door from A, upper leaf (128 total)
        ("e", 1184, 640, 704),    # yellow door to C
        ("s", 544, 1040, 1104),   # +96 blue return door to the hall gallery
    ])

    # =====================================================================
    # 5) Room C: frozen-withdrawal floor (+16 counter), safe nook
    # =====================================================================
    cxs = [1216, 1260, 1360, 1496, 1528, 1632]
    cys = [512, 640, 704, 720, 740, 800, 820, 864]

    def c_cell(ax, ay, bx, by):
        mx, my = (ax + bx) / 2.0, (ay + by) / 2.0
        if 1496 <= mx < 1528 and 800 <= my < 864:
            return None
        # terminal nook backed by the frozen-withdrawal screen wall
        if 1528 <= mx < 1632 and 800 <= my < 864:
            return _tile_spec(0, 160, ft_floor, ct, 195, "FZ1FRZ")
        if 1260 <= mx < 1360 and 740 <= my < 820:
            return _tile_spec(16, 160, ft_deck, ct, 195, "FZ1SERV")
        return _tile_spec(0, 160, ft_floor, ct, 180, "FZ1SERV")

    room_c = TiledRegion(m, (1216, 512, 1632, 864), cxs, cys, c_cell, openings=[
        ("w", 1216, 640, 704),    # yellow door from B
        ("e", 1632, 640, 704),    # red trial door to boss
    ])

    # =====================================================================
    # 6) Boss room: +32 dividend dais with two-step stairs, four pillars
    # =====================================================================
    bxs2 = [1664, 1740, 1772, 1792, 1808, 1824, 1984, 2000, 2016, 2048, 2080]
    bys2 = [384, 520, 552, 576, 608, 640, 704, 736, 768, 792, 824, 864]

    def boss_cell(ax, ay, bx, by):
        mx, my = (ax + bx) / 2.0, (ay + by) / 2.0
        # four cover pillars are void cells at the corners of the dais
        if (1740 <= mx < 1772 or 2016 <= mx < 2048) and \
           ((520 <= my < 552) or (792 <= my < 824)):
            return None
        if 1824 <= mx < 1984 and 576 <= my < 768:
            return _tile_spec(32, 256, ft_deck, ct, 200, "FZ1SERV")
        # west stair: floor rises 0 -> 16 (x1792..1808) -> 32 (x1808..1824)
        if 1792 <= mx < 1808 and 608 <= my < 736:
            return _tile_spec(16, 256, ft_steps, ct, 185, "FZ1SERV")
        if 1808 <= mx < 1824 and 608 <= my < 736:
            return _tile_spec(32, 256, ft_deck, ct, 195, "FZ1SERV")
        # east stair: floor drops 32 (x1984..2000) -> 16 (x2000..2016) -> 0
        if 1984 <= mx < 2000 and 608 <= my < 736:
            return _tile_spec(32, 256, ft_deck, ct, 195, "FZ1SERV")
        if 2000 <= mx < 2016 and 608 <= my < 736:
            return _tile_spec(16, 256, ft_steps, ct, 185, "FZ1SERV")
        return _tile_spec(0, 256, ft_grate, ct, 165, "FZ1SERV")

    boss = TiledRegion(m, (1664, 384, 2080, 864), bxs2, bys2, boss_cell, openings=[
        ("w", 1664, 640, 704),    # red trial door
        ("e", 2080, 576, 704),    # W1 exit line into nook
    ])

    # =====================================================================
    # 7) Exit nook, training room
    # =====================================================================
    nook = TiledRegion(
        m, (2080, 576, 2240, 704), [2080, 2240], [576, 704],
        lambda ax, ay, bx, by: _tile_spec(0, 128, ft_floor, ct, 220, "FZ1CABL"),
        openings=[("w", 2080, 576, 704), ("e", 2240, 576, 704)])
    # Special 52 is the W1 exit line; WorldLinePreActivated sees it as
    # Exit_Normal after xlat.  Direction copied from the old build: downward
    # line, front=boss on the west, back=nook on the east.
    # One W1 exit trigger across the middle of the 128-high opening (the
    # other pieces are ordinary open boundaries); the exit switch remains
    # the always-available trigger, also gated by WorldLinePreActivated.
    connect_open(m, boss, nook, "v", 2080, 576, 704, special=52, front_west=True,
                 special_at=(640, 704))
    m.line(2240, 704, 2240, 576, front=m.side(nook.sec(2200, 672), "SW1EXIT"),
           blocking=True, special=11)

    txs = [320, 336, 432, 470, 520, 560, 586, 600, 640]
    tys = [-320, -304, -176, -160, -144, -32]

    def train_cell(ax, ay, bx, by):
        mx, my = (ax + bx) / 2.0, (ay + by) / 2.0
        if 432 <= mx < 640 and -320 <= my < -176:
            if 600 <= mx < 640:
                return _tile_spec(32, 160, ft_deck, ct, 205, "FZ1WIN")
            return _tile_spec(32, 160, ft_deck, ct, 190, "FZ1SERV")
        if 470 <= mx < 586 and -176 <= my < -160:
            return _tile_spec(32, 160, ft_steps, ct, 185, "FZ1SERV")
        if 470 <= mx < 586 and -160 <= my < -144:
            return _tile_spec(16, 160, ft_steps, ct, 175, "FZ1SERV")
        return _tile_spec(0, 160, ft_floor, ct, 150, "FZ1CABL")

    training = TiledRegion(m, (320, -320, 640, -32), txs, tys, train_cell, openings=[
        ("n", -32, 336, 432)])

    # =====================================================================
    # 8) Doors (the two room boundaries both leave matching gaps)
    # =====================================================================
    # A->B is one 128-wide blue door: a single door sector owns both leaf
    # halves, so USE opens the whole gate at once (two independent narrow
    # doors left the second half looking like a stuck blue slab).
    m.door_wide(736, 640, 768, 768, 704, 0,
                room_a.sec(720, 672), room_b.sec(780, 672),
                sec_west_hi=room_a.sec(720, 736),
                sec_east_hi=room_b.sec(780, 736))
    m.door(1184, 640, 1216, 704, 2, room_b.sec(1176, 672), room_c.sec(1230, 672))
    m.door(1632, 640, 1664, 704, 1, room_c.sec(1600, 672), boss.sec(1680, 672))
    # return: hall is south (y<512), B is north (y>544); both at +96
    m.door_h(1040, 512, 1104, 544, 0, room_b.sec(1072, 560), hall.sec(1072, 505))
    # training room: room is south, hall is north; both at 0.  The opening is
    # 96 wide and aligns with one grid cell on each side (no split leaf lines).
    m.door_h(336, -32, 432, 0, 0, hall.sec(384, 10), training.sec(384, -40))

    # =====================================================================
    # 9) Things, player start, enemies, pickups, terminals, evidence
    # =====================================================================
    gate_pos = {gate_a: (680, 808), gate_b: (820, 752),
                gate_c: (1560, 808), gate_hidden: (620, -100)}
    for gid, (x, y) in gate_pos.items():
        m.thing(x, y, GATE_EDNUM[gid])

    m.thing(128, 128, PLAYER1_START, angle=0)
    m.thing(180, 128, ED_BRIEF)

    # hall: shotgun on the +48 QC deck; two shills on L0, linker on L2
    m.thing(350, 420, SHOTGUN)
    m.thing(385, 430, SHELLS)
    m.thing(415, 430, SHELLS)
    m.thing(960, 392, 2012)
    m.thing(600, 30, 2018)
    m.thing(700, 40, ED_BAIT)
    m.thing(540, 120, enemies1[0])
    m.thing(760, 120, enemies1[1])
    m.thing(800, 480, enemies1[5])     # linker, on the +96 north gallery
    for x, y, t, ang in ((300, 60, ED_POSTER, 0), (420, 390, ED_LIGHT, 180),
                         (960, 390, ED_POS, 180), (900, 330, ED_SCRIPT, 180)):
        m.thing(x, y, t, angle=ang)

    # A: two yellow cows on the floor, one shill; evidence 1 by the desk
    for x, y, t in ((390, 740, enemies1[3]), (690, 740, enemies1[4]),
                    (500, 580, enemies1[2])):
        m.thing(x, y, t, angle=180)
    m.thing(650, 760, ED_EVIDENCE)
    m.thing(400, 620, ED_SCRIPT)
    m.thing(660, 790, ED_POS)

    # B: runner on stage, runner on L0, yellow cow in the middle; chaingun
    m.thing(1090, 780, enemies2[0])
    m.thing(940, 748, enemies2[1])
    m.thing(1024, 656, enemies2[2])
    m.thing(912, 744, ED_EVIDENCE)
    m.thing(800, 608, 2002)        # chaingun
    m.thing(840, 606, 2007)
    m.thing(860, 606, 2007)
    m.thing(1100, 820, ED_LIGHT, angle=180)
    m.thing(1140, 800, ED_AD, angle=180)

    # C: yellow cow, carder behind the side screen; evidence 3; bait in corner
    m.thing(1340, 696, enemies2[3])
    m.thing(1240, 760, enemies2[4])
    m.thing(1420, 770, ED_EVIDENCE)
    m.thing(1240, 840, ED_BAIT)
    m.thing(1460, 550, ED_POSTER, angle=180)
    m.thing(1320, 832, ED_SCRIPT, angle=180)
    m.thing(600, 780, ED_SEAL, angle=180)   # A: sealed desk near the nook

    # training / hidden: stage props, hidden terminal, APP, supplies
    m.thing(350, -100, ED_APP)
    m.thing(570, -250, STIMPACK)
    m.thing(500, -250, STIMPACK)
    for x, y in ((450, -240), (510, -240), (570, -240)):
        m.thing(x, y, ED_TRAINLIGHT)
    m.thing(530, -280, ED_PHONE)
    m.thing(610, -210, ED_SCRIPT)

    # Boss: chairman on the +32 dais; two initial yellow cows on L0
    boss_x, boss_y = 1880, 672
    m.thing(boss_x, boss_y, BARON, angle=180)
    for i, t in enumerate(boss_adds):
        m.thing(1750 + i * 270, 730, t, angle=180)

    # exit proof (FZStage3) is spawned on death, as before; no static actor

    # =====================================================================
    # 10) Landmarks and the 27-point bot route
    # =====================================================================
    m.marks = {
        "start": (128, 128),
        "gate_a": (680, 808), "gate_b": (820, 752),
        "gate_c": (1560, 808), "gate_hidden": (620, -100),
        "boss": (1700, 672),          # adjacent to the trial door; test contract
        "boss_actor": (boss_x, boss_y),
        "exit": (2160, 672),
        "evidence": [(650, 760), (912, 744), (1420, 770)],
        "door_blue": (752, 672), "door_yellow": (1200, 672),
        "door_red": (1648, 672), "door_hidden": (384, -16),
        "return_door": (1072, 528),
        "qc_deck": (350, 420), "gallery": (800, 480),
        "pit": (700, 270), "pit_ramp": (488, 270),
        "b_stage": (1090, 780), "b_bridge": (1072, 576),
        "boss_dais": (1880, 672),
    }
    m.route = [
        (128, 128),            # 0  start
        (230, 128),            # 1
        (330, 128),            # 2  hall mouth
        (384, 230),            # 3  L1 stair foot
        (384, 420),            # 4  L1 QC deck / shotgun
        (550, 552),            # 5  drop into room A through its mouth
        (680, 800),            # 6  gate 11 approach (GateA, within pickup reach)
        (650, 760),            # 7  evidence 1 (just outside the A nook)
        (704, 672),            # 8  line up for the blue door (near-side centre)
        (800, 672),            # 9  inside B
        (820, 748),            # 10 gate 12 approach
        (912, 744),            # 11 evidence 2 (south of B partition)
        (904, 588),            # 12 B gantry stair foot
        (1072, 576),           # 13 landing (+96)
        (1072, 480),           # 14 through return blue door onto hall L2
        (1072, 576),           # 15 back through door into B (loop)
        (904, 588),            # 16 down stairs to B floor
        (1220, 672),           # 17 through yellow door into C
        (1440, 770),           # 18 evidence 3
        (1560, 780),           # 19 gate 13 approach
        (1580, 700),           # 20
        (1600, 672),           # 21 trial-door line-up
        (1616, 672),           # 22 trial-door face (driver taps E)
        (1690, 672),           # 23 inside boss room
        (1760, 672),           # 24 before the dais (kill-boss seam)
        (1900, 672),           # 25 dais / Boss center (picks up FZMasterProof)
        (2160, 672),           # 26 exit nook (past the W1 exit line)
        (2210, 672),           # 27 exit switch face
    ]
    return m


def layout_core(palette, enemies1, enemies2, boss_adds, gate_a, gate_b,
                gate_c, gate_hidden):
    """Finale - three floors, three separate lifts, one root core.

    L1 (floor 0) blue wiring hall; Lift A (tag 4041) -> L2 floor 192,
    yellow ledger/clearing counters; Lift B (tag 4042) -> L3 floor 384,
    red root corridor; Lift C (tag 4043) -> Weaver core floor 576.
    Each lift is a tagged sector moved by Floor_MoveToValue via
    FZElevatorButton.Used (BlueCard/YellowCard/RedCard gates). No teleport.
    """
    m = MapBuilder()
    wall, cwall = palette["wall"], palette["cwall"]
    ads = palette.get("ads", wall)
    floor, ceil = palette["floor"], palette["ceil"]

    def sec(ceil_h, light, w=wall, fl=floor):
        return m.sector(0, ceil_h, fl, ceil, light)

    start = sec(160, 200, fl="FZ4OFF")
    hidden = sec(160, 150, w="FZ4PANEL")
    cor = sec(128, 180, w="FZ4PANEL")
    hall = sec(256, 200, w="FZ4CORE", fl="FZ4L1F")
    blue = sec(160, 210, w="FZ4CORE", fl="FZ4L1F")
    lift_a = m.sector(0, 608, "FZ4LIFT", ceil, 225, tag=4041)
    l2 = m.sector(192, 384, "FZ4L2F", "FZ4L2C", 224)
    lift_b = m.sector(192, 800, "FZ4LIFT", ceil, 225, tag=4042)
    annex = m.sector(384, 608, "FZ4L3F", "FZ4L3C", 202)
    red = m.sector(384, 544, "FZ4L3F", "FZ4L3C", 188)
    lift_c = m.sector(384, 800, "FZ4LIFT", "FZ4L3C", 224, tag=4043)
    core = m.sector(576, 800, "FZ4L3F", "FZ4L3C", 160)
    nook = m.sector(576, 720, "FZ4L3F", "FZ4L3C", 214)

    rooms = [
        # L1 - blue wiring floor.
        dict(sec=start, rect=(0, 640, 256, 896), wall=ads,
             extra_opens={"s": [(64, 192)]}),
        dict(sec=hidden, rect=(0, 352, 256, 608), wall="FZ4W1",
             extra_opens={"n": [(64, 192)]}),
        dict(sec=cor, rect=(256, 704, 640, 832), wall="FZ4W1"),
        dict(sec=hall, rect=(640, 640, 1472, 1152), wall="FZ4W1"),
        dict(sec=blue, rect=(832, 1152, 1248, 1536), wall="FZ4W1"),
        # Lift A: L1 <-> L2 (blue card unlocks its 2F button).
        dict(sec=lift_a, rect=(1280, 1152, 1472, 1344), wall="FZ4W1",
             extra_opens={"n": [(1280, 1472)]}),
        # L2 - yellow ledger/clearing floor (blue landing door on south).
        dict(sec=l2, rect=(1280, 1376, 2112, 1760), wall="FZ4W2",
             extra_opens={"s": [(1280, 1472)]}),
        # Lift B: L2 <-> L3 (boarding from L2 is an open bay; the yellow D1
        # door is at the TOP L3 landing, directly in front of the car).
        dict(sec=lift_b, rect=(2112, 1376, 2336, 1568), wall="FZ4W2",
             extra_opens={"s": [(2144, 2336)]}),
        # L3 arrival annex and red root corridor (yellow door gap y1344..1376).
        dict(sec=annex, rect=(2144, 1216, 2336, 1344), wall="FZ4W3",
             extra_opens={"n": [(2144, 2336)]}),
        dict(sec=red, rect=(1824, 832, 2368, 1216), wall="FZ4W3"),
        # Lift C: L3 <-> root core (third car, red card; red trial door at top).
        dict(sec=lift_c, rect=(2368, 960, 2560, 1152), wall="FZ4W3",
             extra_opens={"e": [(960, 1152)]}),
        dict(sec=core, rect=(2592, 672, 3232, 1312), wall="FZ4W3",
             chamfer=64, extra_opens={"w": [(960, 1152)]}),
        dict(sec=nook, rect=(3232, 960, 3392, 1120), wall="FZ4W3",
             extra_opens={"e": [(960, 1120)]}),
    ]
    conns = [
        (start, cor, "v", 256, 704, 832, 0),
        (cor, hall, "v", 640, 720, 816, 0),
        (hall, blue, "h", 1152, 960, 1120, 0),
        (hall, lift_a, "h", 1152, 1280, 1472, 0),
        (l2, lift_b, "v", 2112, 1392, 1520, 0),
        (red, annex, "h", 1216, 2176, 2320, 0),
        (red, lift_c, "v", 2368, 960, 1152, 0),
        (core, nook, "v", 3232, 960, 1120, 52),
    ]
    build_rooms(m, rooms, conns)
    # Hide44 (blue door, L1). Lift A has a blue landing door at L2; Lift B's
    # yellow landing door is at its L3 exit (not on the L2 side wall); Lift C's trial red door
    # sits at its top landing between the car and the Weaver core.
    m.door_h(64, 608, 192, 640, 0, start, hidden)
    m.door_h(1280, 1344, 1472, 1376, 0, l2, lift_a)
    m.door_h(2144, 1344, 2336, 1376, 2, lift_b, annex)
    m.door(2560, 960, 2592, 1152, 1, lift_c, core)
    sd = m.side(nook, "SW1EXIT")
    m.line(3392, 1120, 3392, 960, front=sd, blocking=True, special=11)

    # L1 wiring hall: two blue server-rack islands make real cover lanes.
    m.solid_block(900, 840, 980, 900, hall, "FZ4W1")
    m.solid_block(1040, 780, 1120, 840, hall, "FZ4W1")
    # L2 clearing floor: two staggered ledger counters = distinct yellow
    # zig-zag lane around the yellow terminal.
    m.solid_block(1520, 1600, 1700, 1640, l2, "FZ4LEDG")
    m.solid_block(1770, 1450, 1950, 1490, l2, "FZ4LEDG")
    # L3 root corridor: two root buttress pillars narrow the three-thread path.
    m.solid_block(1930, 900, 1980, 960, red, "FZ4ROOT")
    m.solid_block(1930, 1080, 1980, 1140, red, "FZ4ROOT")

    # Lift buttons: A has 1F/2F; B and C each have Up and Down so return
    # trips are possible without the car ever being called away.
    m.thing(1296, 1320, ED_LIFT1, angle=0)   # A: 1F down/always (away from 2F)
    m.thing(1296, 1248, ED_LIFT2, angle=0)   # A: 2F up/BlueCard
    m.thing(2316, 1424, ED_LIFT3, angle=0)   # B: up to 3F / YellowCard
    m.thing(2316, 1512, ED_LIFT4, angle=0)   # B: down to 2F / always
    m.thing(2548, 1024, ED_LIFT5, angle=0)   # C: up to core 576 / RedCard
    m.thing(2548, 1130, ED_LIFT6, angle=0)   # C: down to L3 / always
    # 下层候梯侧的外呼按钮：车台留在上层、阵亡重生或意外离台时仍能把
    # 空车叫回来。位置在闸口外、不挡中心动线；它们不随车台移动。
    m.thing(1424, 1112, ED_LIFT_ACALL, angle=0)  # L1 hall, call A down to 0
    m.thing(2082, 1410, ED_LIFT_BCALL, angle=0)  # L2 landing, call B down to 192
    m.thing(2338, 982, ED_LIFT_CCALL, angle=0)   # L3 landing, call C down to 384

    # Narrative props, one visual motif per floor.
    for px, py, t in (
        (760, 1040, 3960), (820, 1080, 3961), (700, 720, ED_SEAL),
        (1380, 1590, 3960), (1990, 1420, 3961), (2000, 1680, ED_AD),
        (2040, 880, 3960), (2310, 870, ED_SEAL), (1900, 1140, 3961),
        (2720, 1200, 3960), (3040, 820, 3961),
    ):
        m.thing(px, py, t)

    # Bait: off-route dead corners (>=96 from the main route).
    for bx, by in ((1180, 720), (856, 1500), (1310, 1700), (1870, 900)):
        m.thing(bx, by, ED_BAIT)

    # Terminals, evidence, APP and supplies.
    m.thing(1030, 1360, GATE_EDNUM[gate_a], angle=180)
    m.thing(1880, 1540, GATE_EDNUM[gate_b], angle=180)
    m.thing(2100, 1000, GATE_EDNUM[gate_c], angle=180)
    m.thing(128, 480, GATE_EDNUM[gate_hidden], angle=180)
    crates = [(1150, 1450), (2050, 1560), (2220, 1080)]
    for x, y in crates:
        m.thing(x, y, ED_EVIDENCE)
    m.thing(180, 400, ED_APP)
    m.thing(330, 768, STIMPACK)
    m.thing(400, 768, 2004)          # 净网脉冲保底 on L1
    m.thing(760, 720, SHELLS)
    m.thing(1450, 1440, 2007)
    m.thing(2040, 1700, 2012)
    m.thing(2300, 1120, 2007)
    m.thing(2240, 920, 2012)
    m.thing(120, 768, PLAYER1_START, angle=0)
    m.thing(2912, 992, ED_WEAVER, angle=180)
    m.thing(2640, 1180, ED_BRIEF)

    # Field roster (11, same budget): L1 3, L2 4, L3 4.
    foes4 = [
        (ED_LEDGER, 900, 1030), (ED_LINKER, 1160, 1040), (DEMON, 1060, 1260),
        (ED_CARDER, 1580, 1560), (ED_UNSEALER, 1650, 1400),
        (SHOTGUNNER, 1980, 1580), (SHOTGUNNER, 1360, 1660),
        (ED_LINKER, 1880, 880), (ED_LEDGER, 2240, 880),
        (ED_UNSEALER, 2080, 1130), (DEMON, 1870, 1130),
    ]
    for t, x, y in foes4:
        m.thing(x, y, t, angle=180)
    for i, t in enumerate(boss_adds[:2]):
        m.thing(2700 + i * 380, 1100, t, angle=180)

    tower_spots = ((2686, 880), (3138, 880), (2912, 1236))
    for i, (tx, ty) in enumerate(tower_spots):
        m.thing(tx, ty, GATE_EDNUM[45 + i])

    m.marks = {
        "start": (120, 768),
        "gate_a": (1030, 1360), "gate_b": (1880, 1540),
        "gate_c": (2100, 1000), "gate_hidden": (128, 480),
        "boss": (2640, 1024), "boss_actor": (2912, 992),
        "exit": (3330, 1040),
        "shield1": (2686, 880), "shield2": (3138, 880), "shield3": (2912, 1236),
        "evidence": crates,
        "door_blue": (1376, 1360), "door_yellow": (2240, 1360),
        "door_red": (2576, 1056), "door_hidden": (128, 624),
        "liftA": (1376, 1248), "liftB": (2240, 1472), "liftC": (2464, 1056),
        "lift_l2": (1376, 1405), "lift_l3": (2240, 1320),
        "lift_core": (2700, 1056),
        "btnA2": (1296, 1248), "btnBup": (2316, 1424), "btnCup": (2548, 1024),
    }
    m.route = [
        (120, 768), (700, 760), (1000, 1165), (1030, 1340), (1150, 1450),
        (1040, 1165), (1270, 1080), (1330, 1180), (1316, 1248), (1376, 1248),
        (1376, 1405), (1640, 1540), (1870, 1540), (2050, 1560), (2080, 1460),
        (2170, 1456), (2270, 1424), (2240, 1320), (2220, 1190), (2100, 1010),
        (2220, 1080), (2500, 1024), (2540, 1056), (2700, 1056), (2912, 992),
        (2686, 880), (2912, 992), (3138, 880), (2912, 992), (2912, 1236),
        (2912, 992), (3280, 1040), (3350, 1040),
    ]
    return m

def layout_bazaar(palette, enemies1, enemies2, boss_adds, gate_a, gate_b,
                  gate_c, gate_hidden):
    """Chapter 2 - "night market": an octagonal hall with three booths
    hanging off it (north-west, north-east, east) and a hidden alley south.
    Blue/yellow/red doors all open off the hall, so it plays hub-and-spoke,
    not the corridor chain of chapter 1."""
    m = MapBuilder()
    wall, cwall = palette["wall"], palette["cwall"]
    ads = palette.get("ads", wall)   # 广告墙：起始舱用，玩家一进门就看见
    floor, ceil = palette["floor"], palette["ceil"]

    def sec(ceil_h, light, w=wall, fl=floor):
        return m.sector(0, ceil_h, fl, ceil, light)

    brief = sec(128, 190, fl="FZ2OFF")   # 起始舱地面：夜市水泥地
    cor = sec(112, 170, w=cwall)
    # the bazaar is an open-air night market: sky ceiling, taller than the
    # stalls, so the neon sign and the octagonal silhouette read from afar
    hub = m.sector(0, 256, floor, "FZ2CANO", 205)
    n2 = sec(144, 185, w=cwall, fl="FZ2GRATE")
    e1 = sec(160, 195, fl="FZ2FLOOR")
    back = sec(112, 140, w=cwall)
    boss = sec(224, 150)
    nook = sec(128, 220, w=cwall)
    # Two-storey side wing, built the way the old precinct works: the flight
    # is its own run of sectors, and the lower/upper rooms link to its first/
    # last step with extra_links. No room is placed underneath the steps.
    loft_low = sec(256, 190, w="FZ2METL")
    loft_up = m.sector(64, 256, "FZ2FLOOR", "FZ2CEIL", 245)
    steps = m.flight(64, 600, 256, 760, 5, 0, 16, 256,
                     "FZ2GRATE", "FZ2CEIL", 220, "FZ2METL")

    rooms = [
        dict(sec=brief, rect=(0, 256, 256, 512), wall=ads),
        dict(sec=cor, rect=(256, 352, 320, 416), wall=cwall),
        dict(sec=hub, rect=(320, 0, 1280, 768), wall="FZ2NEON", chamfer=96,
             extra_opens={"n": [(480, 544), (880, 944)], "s": [(960, 1024)],
                          "e": [(320, 384)], "w": [(530, 590)]}),
        dict(sec=n2, rect=(768, 800, 1120, 1088), wall="FZ2PHISH",
             extra_opens={"s": [(880, 944)]}),
        dict(sec=e1, rect=(1312, 224, 1632, 512), wall="FZ2LIVE",
             extra_opens={"w": [(320, 384)], "e": [(320, 384)]}),
        dict(sec=back, rect=(832, -352, 1152, -32), wall=cwall,
             extra_opens={"n": [(960, 1024)]}),
        dict(sec=boss, rect=(1664, 224, 2080, 512), wall="FZ2PRICE",
             extra_opens={"w": [(320, 384)]}),
        dict(sec=nook, rect=(2080, 320, 2240, 448), wall=cwall,
             extra_opens={"e": [(320, 448)]}),
        dict(sec=loft_low, rect=(0, 512, 320, 600), wall="FZ2NEON",
             extra_opens={"e": [(530, 590)]},
             extra_links={"n": [(64, 256, steps[0], 0)]}),
        dict(sec=loft_up, rect=(0, 760, 320, 900), wall="FZ2NEON",
             extra_links={"s": [(64, 256, steps[-1], 0)]},
             extra_opens={"e": [(820, 884)]}),
    ]
    conns = [
        (brief, cor, "v", 256, 352, 416, 0),
        (cor, hub, "v", 320, 352, 416, 0),
        (boss, nook, "v", 2080, 320, 448, 52),
    ]
    build_rooms(m, rooms, conns)
    m.line(320, 530, 320, 590,
           front=m.side3(hub, "FZ2METL", "FZ2METL", "-"),
           back=m.side3(loft_low, "FZ2METL", "FZ2METL", "-"),
           blocking=False)

    # ---- north stall rework: a real +64 high landing, three descending
    # steps and the raised +16 booth no longer overlap.  The old full-room
    # raised platform n1p is replaced by one tiled region so the bridge can
    # land inside the stall's own footprint (no 3D-floor trick).
    n1xs = [320, 352, 370, 480, 512, 544, 576, 608, 690, 704]
    n1ys = [768, 790, 820, 884, 1070, 1088]

    def n1_cell(ax, ay, bx, by):
        mx, my = (ax + bx) / 2.0, (ay + by) / 2.0
        if 820 <= my < 884:
            if mx < 512:
                return _tile_spec(64, 160, "FZ2GRATE", "CEIL3_4", 218, "FZ2METL")
            if mx < 544:
                return _tile_spec(48, 160, "FZ2GRATE", "CEIL3_4", 214, "FZ2METL")
            if mx < 576:
                return _tile_spec(32, 160, "FZ2GRATE", "CEIL3_4", 210, "FZ2METL")
            if mx < 608:
                return _tile_spec(16, 160, "FZ2GRATE", "CEIL3_4", 206, "FZ2METL")
            if mx < 690:
                return _tile_spec(16, 160, "FZ2GRATE", "CEIL3_4", 210, "FZ2TARP")
            return _tile_spec(0, 160, "FZ2GRATE", "CEIL3_4", 200, "FZ2TARP")
        if 370 <= mx < 690 and 790 <= my < 1070:
            return _tile_spec(16, 160, "FZ2GRATE", "CEIL3_4", 210, "FZ2TARP")
        if my >= 1070:
            return _tile_spec(0, 160, "FZ2GRATE", "CEIL3_4", 195, "FZ2ESCW")
        return _tile_spec(0, 160, "FZ2GRATE", "CEIL3_4", 200, "FZ2TARP")

    # The strip x=320..352 is only the short bridge link from loft_up; all
    # other cells in that strip are void and must not be carved out.
    def n1_visible_cell(ax, ay, bx, by):
        mx = (ax + bx) / 2.0
        if mx < 352:
            if 820 <= (ay + by) / 2.0 < 884:
                return n1_cell(ax, ay, bx, by)
            return None
        return n1_cell(ax, ay, bx, by)

    n1t = TiledRegion(m, (320, 768, 704, 1088), n1xs, n1ys,
                      n1_visible_cell,
                      openings=[("s", 768, 480, 544),
                                ("w", 320, 820, 884)])
    # Hybrid boundary: hub is still the original chamfered single sector.
    # Two-sided lines are split at the region grid point x=512.
    hub_shadow = {"floor": 0, "ceil": 256, "wall": "FZ2NEON"}
    for a, b in ((480, 512), (512, 544)):
        c = n1t.cell_at((a + b) / 2.0, 779)
        m.line(b, 768, a, 768,
               front=n1t._side(c, hub_shadow),
               back=m.side3(hub, "FZ2NEON", "-", "-"),
               blocking=False)
    # Hybrid boundary: legacy loft_up (floor64, ceil256) meets the new
    # bridge cell at x=320, y=820..884.
    c = n1t.cell_at(336, 852)
    m.line(320, 820, 320, 884,
           front=n1t._side(c, {"floor": 64, "ceil": 256, "wall": "FZ2NEON"}),
           back=m.side3(loft_up, "FZ2NEON", "-", "-"),
           blocking=False)

    # n2 hangs 32 above the hall for its door; n1 is an open call-booth
    m.door_h(880, 768, 944, 800, 0, n2, hub)
    m.door(1280, 320, 1312, 384, 2, hub, e1)
    m.door(1632, 320, 1664, 384, 1, e1, boss)
    m.door_h(960, -32, 1024, 0, 0, hub, back)
    sd = m.side(nook, "SW1EXIT")
    m.line(2240, 448, 2240, 320, front=sd, blocking=True, special=11)

    # market fixtures: no raised trade dais. The first dais move still left
    # a stepped silhouette in the entrance's right-hand view (the old grange
    # steps h1-h3), so both the dais and h1-h3 are removed from the lobby.
    # The west entrance now reads as one flat, open market floor; the raised
    # +64 loft/bridge and n1 stair-run remain intact for the actual platforming.
    for box in ((640, 120, 700, 180), (660, 40, 720, 100),
                (560, 600, 620, 660), (1040, 600, 1100, 660)):
        m.solid_block(*box, hub, wall)
    # ---- terrain: raised stall floors, a stepped hub corner, a trade pit ----
    n2p = m.sector(16, 144, "FZ2GRATE", "CEIL3_4", 205)
    e1p = m.sector(16, 160, "FZ2FLOOR", "CEIL3_1", 205)
    m.platform(790, 820, 1090, 1070, n2, n2p, cwall)
    m.platform(1330, 240, 1610, 500, e1, e1p, cwall)

    pit = m.sector(-16, 256, "FZF3FLR", "FZ2CANO", 155)
    m.platform(420, 100, 600, 300, hub, pit, cwall)
    # Auction hall: a two-step +32 dais under the boss, plus four readable
    # floor anchors (boss teleports there in fz_actors.TeleportBoss) and two
    # pairs of low cover pillars that do not hide the anchors.
    boss_step = m.sector(16, 224, "FZ2GRATE", ceil, 222)
    boss_top = m.sector(32, 224, "FZ2FLOOR", ceil, 232)
    m.platform(1800, 288, 1960, 448, boss, boss_step, wall)
    m.platform(1816, 304, 1944, 432, boss_step, boss_top, wall)
    # Low cover pillars sit just outside the dais corners; they must not cut
    # the straight read-line from the red door (wp23) to any of the four
    # teleport anchors (the old positions blocked the bot's proof pickup).
    for box in ((1680, 240, 1712, 272), (2032, 240, 2064, 272),
                (1680, 464, 1712, 496), (2032, 464, 2064, 496)):
        m.solid_block(*box, boss, wall)
    # Non-blocking floor-lamp / number markers at the four boss teleport
    # anchors; fz_actors.TeleportBoss uses the same four coordinates.
    for i, (ax, ay) in enumerate(((1750, 288), (2010, 288),
                                  (1750, 448), (2010, 448))):
        m.thing(ax, ay, ED_AUC1 + i, angle=0)
    m.thing(160, 840, 3965)       # knowledge card on the upper floor
    m.thing(120, 840, 3961)       # neon sign
    m.thing(220, 840, ED_AD)      # "境外客服"招聘广告贴在上层出口

    # stall shelves sit on the raised floor, so their sidedefs must belong
    # to the raised sector (using the ground sector reads as a back-face)
    for x, y, sec in ((810, 860, n2p), (1010, 860, n2p),
                      (1360, 260, e1p), (1530, 260, e1p)):
        m.solid_block(x, y, x + 60, y + 60, sec, cwall)

    # ---- 房间叙事：黑市摊位 ----
    # 摊主手边是 POS 机 + 一叠卡（当场收钱）；扫码海报把人拉进交易群；
    # 摊上摊着话术本；门口贴封条，提示这里早就该被封。
    for x, y, t in ((760, 300, ED_POSTER), (1200, 600, ED_AD),
                    (450, 950, ED_POS), (1050, 980, ED_SCRIPT),
                    (400, 600, ED_SEAL)):
        m.thing(x, y, t, angle=180)
    # 诱饵：两处离主路远的角落（静态检查要求离路点 >= 96）
    # 旧坐标 (300,620)/(1300,900) 在扇区外；这里换到两处室内墙角。
    # first bait sits down in the −16 trade pit (design v0.1), second stays
    # at the hall's far south-east corner away from every main waypoint.
    for bx, by in ((500, 220), (1168, 740)):
        m.thing(bx, by, ED_BAIT)

    m.thing(128, 384, PLAYER1_START, angle=0)
    m.thing(180, 384, ED_BRIEF)
    m.thing(650, 920, GATE_EDNUM[gate_a])
    m.thing(980, 900, GATE_EDNUM[gate_b])
    m.thing(1480, 350, GATE_EDNUM[gate_c])
    m.thing(992, -176, GATE_EDNUM[gate_hidden])

    crates = [(640, 1020), (1040, 1000), (1510, 390)]
    for cx, cy in crates:
        m.thing(cx, cy, ED_EVIDENCE)
    m.thing(480, 700, SHOTGUN)
    m.thing(520, 700, SHELLS)
    m.thing(520, 760, SHELLS)
    # 第二幕后半：黄门后的摊位 3 给净网脉冲与净网能量
    m.thing(1350, 450, 2004)
    m.thing(912, 750, 3966)   # knowledge card: fake police
    m.thing(1400, 460, 2047)
    m.thing(1430, 430, 2048)
    m.thing(700, 620, 2012)
    m.thing(1150, 650, 2012)
    m.thing(900, -240, STIMPACK)
    m.thing(1060, -240, ED_APP)
    m.thing(1880, 368, BARON, angle=180)
    for i, t in enumerate(boss_adds):
        m.thing(1712 + i * 298, 440, t, angle=180)

    # P0 enemy grammar ("choose which target first"):
    #   L0 hub: 2 runners + 2 scalpers + 1 carder
    #   +64 bridge/landing: 2 linkers + 1 shill (the optional high-first play)
    #   n1 platform: 1 ledger; n2 platform: 2 runners; e1 platform: 1 scalper
    #   boss room: 2 runners at the floor anchors + the boss's half-HP runner
    foes = [
        (SHOTGUNNER, 600, 500), (SHOTGUNNER, 800, 600),
        (DEMON, 650, 620), (DEMON, 960, 560), (ED_CARDER, 480, 400),
        (ED_LINKER, 410, 852), (ED_LINKER, 485, 852), (ZOMBIE, 430, 900),
        (ED_LEDGER, 560, 1040),
        (SHOTGUNNER, 840, 1000), (SHOTGUNNER, 900, 980),
        (DEMON, 1580, 460),
    ]
    for t, x, y in foes:
        m.thing(x, y, t, angle=180)

    m.marks = {
        "start": (128, 384),
        "gate_a": (650, 920), "gate_b": (980, 900),
        "gate_c": (1480, 350), "gate_hidden": (992, -176),
        # marks.boss is the trial-door neighbour sector used by static tests;
        # the actor itself stands on the +32 dais at boss_actor.
        "boss": (1680, 368), "boss_actor": (1880, 368), "exit": (2160, 368),
        "evidence": crates,
        "door_blue": (912, 784), "door_yellow": (1296, 352),
        "door_red": (1648, 352), "door_hidden": (992, -16),
        "trade_pit": (500, 220), "loft_high": (160, 790),
        "bridge": (440, 852), "landing": (620, 852),
        "boss_dais": (1880, 368), "boss_anchor": (1750, 288),
    }
    m.route = [
        (128, 384), (300, 384), (480, 450), (480, 650),
        (512, 790), (640, 900), (640, 1020), (520, 740),
        (800, 650), (912, 750), (912, 840), (980, 900),
        (1040, 1000), (912, 840), (912, 740), (1050, 560),
        (1200, 450), (1260, 350), (1330, 350), (1510, 390),
        (1480, 350), (1580, 380), (1620, 368), (1720, 368),
        (1880, 368), (2160, 368),
    ]
    # Optional loop test route (fz_bot_loop=1): hub -> west loft low ->
    # five-step flight -> +64 loft -> bridge -> descending steps into n1 ->
    # blue terminal -> back out through the north stall mouth.  The normal
    # ground route above stays the mainline; this one proves the high road
    # actually connects both ways.
    m.route_loop = [
        (128, 384), (300, 384), (480, 450), (300, 560),
        (160, 620), (160, 790), (320, 852), (440, 852),
        (620, 852), (650, 920), (520, 740),
    ]
    return m


def layout_precinct3(palette, enemies1, enemies2, boss_adds, gate_a, gate_b,
                     gate_c, gate_hidden):
    """Chapter 3 - "fake police station": an L-shaped building. The lobby
    leads east to the case desk and north through a blue door to the
    interrogation/archive wing; the director's office is behind the red
    trial door. No other chapter uses this L-plan."""
    m = MapBuilder()
    wall, cwall = palette["wall"], palette["cwall"]
    ads = palette.get("ads", wall)   # 广告墙：起始舱用，玩家一进门就看见
    floor, ceil = palette["floor"], palette["ceil"]

    def sec(ceil_h, light, w=wall, fl=floor):
        return m.sector(0, ceil_h, fl, ceil, light)

    brief = sec(128, 190, fl="FZ3OFF")   # 起始舱地面：机关走廊地砖
    lobby = sec(256, 200)
    case = sec(160, 190, fl="FZ3CARP")
    interro = sec(144, 180, w="FZ3LOCK", fl="FZ3FLOOR")
    archive = sec(160, 195, w="FZ3PAPER", fl="FZ3FLOOR")
    boss = sec(224, 140, w="FZ3STAGE", fl="FZ3CARP")
    # Keep the hidden room the same height as the lobby: the old 112-unit
    # box forced an upper-texture strip over the blue door, and that doorway
    # was the only place the chapter-3 crash reproduced. A normal-height
    # room removes the strip entirely.
    hidden = sec(256, 135, w="FZ3RAW")
    nook = sec(128, 220, w=cwall)

    rooms = [
        dict(sec=brief, rect=(0, 0, 256, 256), wall=ads,
             extra_opens={"s": [(64, 192)]}),
        dict(sec=lobby, rect=(256, 0, 1024, 512), wall=wall,
             extra_opens={"n": [(384, 448)]}),
        dict(sec=case, rect=(1024, 128, 1408, 512), wall="FZ3GLASS"),
        dict(sec=interro, rect=(256, 544, 640, 896), wall="FZ3LOCK",
             extra_opens={"e": [(640, 704)], "s": [(384, 448)]}),
        dict(sec=archive, rect=(672, 544, 1056, 896), wall="FZ3PAPER",
             extra_opens={"w": [(640, 704)], "e": [(640, 704)]}),
        dict(sec=boss, rect=(1088, 544, 1504, 896), wall="FZ3STAGE",
             extra_opens={"w": [(640, 704)]}),
        # Keep the hidden room on the same pattern as the finale (a simple
        # south alcove off the start room). The old room hung off the lobby's
        # south wall and only crashed when re-entered after a death/restart.
        dict(sec=hidden, rect=(0, -384, 256, -32), wall="FZ3RAW",
             extra_opens={"n": [(64, 192)]}),
        dict(sec=nook, rect=(1504, 640, 1664, 768), wall=cwall,
             extra_opens={"e": [(640, 768)]}),
    ]
    conns = [
        (brief, lobby, "v", 256, 96, 160, 0),
        (lobby, case, "v", 1024, 240, 400, 0),
        (boss, nook, "v", 1504, 640, 768, 52),
    ]
    build_rooms(m, rooms, conns)

    m.door(640, 640, 672, 704, 2, interro, archive)
    m.door(1056, 640, 1088, 704, 1, archive, boss)
    m.door_h(64, -32, 192, 0, 0, brief, hidden)
    # the blue door to the interrogation wing
    m.door_h(384, 512, 448, 544, 0, interro, lobby)
    sd = m.side(nook, "SW1EXIT")
    m.line(1664, 768, 1664, 640, front=sd, blocking=True, special=11)

    # reception desk, holding-cell bars, archive shelves, director's dais
    reception = m.sector(16, 256, "FLOOR5_3", ceil, 220)
    m.platform(580, 160, 790, 280, lobby, reception, cwall)
    for box in ((320, 60, 380, 120), (700, 80, 760, 140),
                (320, 400, 380, 460)):
        m.solid_block(*box, lobby, wall)
    for box in ((300, 600, 340, 640), (300, 800, 340, 840),
                (500, 600, 540, 640), (500, 800, 540, 840)):
        m.solid_block(*box, interro, cwall)
    for box in ((700, 580, 760, 640), (700, 820, 760, 880),
                (990, 580, 1050, 640), (990, 820, 1050, 880)):
        m.solid_block(*box, archive, cwall)
    # Archive shelves become real lateral cover lanes: a short north shelf
    # and a south shelf leave a ≥64 middle aisle around the -16 shredder pit.
    m.solid_block(800, 580, 840, 660, archive, cwall)
    m.solid_block(908, 800, 968, 840, archive, cwall)
    # Case intake counter: glass window stays, a +16 writing counter sits
    # back-left; blue terminal moves behind it to (1320,440).
    case_counter = m.sector(16, 160, "FLOOR5_3", ceil, 210)
    m.platform(1120, 300, 1260, 450, case, case_counter, cwall)
    boss_dais = m.sector(16, 224, "FZF3FLR", ceil, 175)
    # keep the boss itself on the outer sector: the trial-door test asks the
    # boss mark's sector to be the door's neighbour
    m.platform(1310, 730, 1460, 850, boss, boss_dais, wall)
    # Four low stage-flat / lamp-stand pillars in the fake video command
    # room: they create绕行 lanes for the homing wanted shots but stay out
    # of the red-door→boss and boss→exit centre line.
    for box in ((1124, 800, 1160, 836), (1182, 556, 1218, 592),
                (1470, 800, 1498, 836), (1470, 574, 1498, 610)):
        m.solid_block(*box, boss, wall)

    # ---- terrain: four-tier +64 lobby observation terrace, records pit ----
    # The old decorative +16/+32/+48 pyramid at the NE corner is replaced by
    # a climbable four-tier work terrace. All tiers are nested non-overlapping
    # sectors (16 high steps), top +64 gives an optional overlook without
    # making the chapter depend on a second storey.
    g1 = m.sector(16, 256, "FLOOR5_3", ceil, 215)
    g2 = m.sector(32, 256, "FLOOR5_3", ceil, 225)
    g3 = m.sector(48, 256, "FZF3FLR", ceil, 235)
    g4 = m.sector(64, 256, "FZF3FLR", ceil, 242)
    m.platform(800, 240, 1000, 480, lobby, g1, cwall)
    m.platform(820, 256, 984, 464, g1, g2, cwall)
    m.platform(840, 272, 968, 448, g2, g3, cwall)
    m.platform(860, 288, 952, 432, g3, g4, cwall)
    pit = m.sector(-16, 160, "FZF3FLR", ceil, 150)
    m.platform(760, 720, 900, 820, archive, pit, cwall)
    b1 = m.sector(16, 224, "FLOOR5_3", ceil, 190)
    m.platform(1100, 600, 1200, 700, boss, b1, cwall)

    # ---- 房间叙事：假警局 ----
    # 台面上是假的"协查笔录"（话术本）；门上贴封条；墙上扫码海报——
    # 真派出所不会让你扫码进群，这一眼就该看出来。
    for x, y, t in ((600, 300, ED_SCRIPT), (900, 480, ED_SEAL),
                    (930, 620, 3960), (780, 680, ED_POSTER),
                    (1150, 650, ED_SEAL)):
        m.thing(x, y, t, angle=180)
    # Backstage props: a camera in the interrogation set and command棚, a
    # plain-uniform rack and packed cash box in the hidden prop room.
    m.thing(300, 566, ED_CAM3, angle=0)
    m.thing(1445, 630, ED_CAM3, angle=0)
    m.thing(70, -100, ED_RACK3, angle=0)
    m.thing(195, -95, ED_BOX3, angle=0)
    # 诱饵：档案坑与审讯室的角落（离路点 >= 96）
    for bx, by in ((700, 800), (1380, 200)):
        m.thing(bx, by, ED_BAIT)

    m.thing(128, 128, PLAYER1_START, angle=0)
    m.thing(180, 128, ED_BRIEF)
    m.thing(1320, 440, GATE_EDNUM[gate_a])
    m.thing(575, 760, GATE_EDNUM[gate_b])
    m.thing(930, 620, GATE_EDNUM[gate_c])
    m.thing(128, -208, GATE_EDNUM[gate_hidden])

    crates = [(1280, 320), (400, 780), (986, 790)]
    for cx, cy in crates:
        m.thing(cx, cy, ED_EVIDENCE)
    m.thing(340, 320, SHOTGUN)
    m.thing(380, 320, SHELLS)
    m.thing(380, 260, SHELLS)
    m.thing(300, 260, 2012)
    m.thing(960, 260, 2018)
    m.thing(900, 650, 2047)
    m.thing(920, 700, 3967)   # knowledge card: money mule
    m.thing(860, 620, 2048)
    m.thing(80, -240, STIMPACK)
    m.thing(180, -280, ED_APP)
    m.thing(1280, 720, BARON, angle=180)
    for i, t in enumerate(boss_adds):
        m.thing(1140 + i * 130, 600, t, angle=180)

    # P0 enemy grammar (12 field enemies, same budget as before):
    # Lobby ground: FakeCop×2 + Runner×2 + Scalper×2; optional +64 terrace:
    # Unsealer×1; case desk: Ledger×1; interrogation: Unsealer+Runner;
    # archive lanes: Broker×2 + Shill. Boss initial adds stay 2 FakeCops +
    # 1 Unsealer; half-HP add (FZFakeCop) unchanged via fz_actors.
    foes3 = [
        (CACO, 500, 200), (CACO, 900, 180),
        (SHOTGUNNER, 520, 360), (SHOTGUNNER, 400, 400),
        (3001, 560, 80), (3001, 600, 380),
        (ED_UNSEALER, 920, 390),
        (ED_LEDGER, 1350, 220),
        (ED_UNSEALER, 580, 600), (SHOTGUNNER, 380, 660),
        (3002, 730, 760), (3002, 980, 730), (3004, 730, 700),
    ]
    for t, x, y in foes3:
        m.thing(x, y, t, angle=180)

    m.marks = {
        "start": (128, 128),
        "gate_a": (1320, 440), "gate_b": (575, 760),
        "gate_c": (930, 620), "gate_hidden": (128, -208),
        "boss": (1280, 720), "exit": (1580, 700),
        "evidence": crates,
        "door_blue": (416, 528), "door_yellow": (656, 672),
        "door_red": (1072, 672), "door_hidden": (128, -16),
        "gallery3": (900, 350), "case_counter": (1180, 370),
        "archive_pit": (830, 770), "boss_dais": (1380, 790),
    }
    m.route = [
        (128, 128), (230, 128), (330, 128), (400, 160), (900, 320),
        (1310, 430), (1280, 320), (1000, 320), (700, 360), (500, 480),
        (416, 490), (416, 580), (448, 690), (560, 740), (400, 780),
        (520, 780), (620, 672), (690, 672), (800, 700), (920, 640),
        (986, 790), (1010, 700), (1040, 672), (1120, 672),
        (1280, 720), (1580, 700),
    ]
    # Optional +64 observation-terrace route for regression: four 16-step
    # tiers in the lobby, top at (880,360), then straight back down.
    m.route_loop = [
        (128, 128), (230, 128), (330, 128), (400, 160), (700, 320),
        (790, 360), (810, 360), (830, 360), (850, 360), (880, 360),
        (850, 360), (830, 360), (810, 360), (780, 360), (700, 360),
    ]
    return m


# ------------------------------------------------------------- R4 layout --
def layout_keychain(palette, enemies1, enemies2, boss_adds, gate_a, gate_b,
                    gate_c, gate_hidden):
    """R4 common topology: outdoor plaza + three key rooms + hidden room.

    S -> P (outdoor) -> Z1 (blue) -> blue door -> Z2 (yellow) -> yellow door
    -> Z3 (red) -> red door -> Boss -> exit. Hidden H is a blue-door side room.
    """
    m = MapBuilder()
    wall = palette["wall"]
    cwall = palette["cwall"]
    floor = palette["floor"]
    ceil = palette["ceil"]

    S = m.sector(0, 128, floor, ceil, 190)
    C = m.sector(0, 128, floor, ceil, 190)
    P = m.sector(0, 256, floor, "F_SKY1", 220)      # outdoor plaza
    # 三个钥匙区不再共用同一种地面/天花/亮度：进哪个门一眼能认出来。
    # 每个房间再分内外两层——外圈 32 宽的环廊是 0 高，内场抬高 8，
    # 平台边线同时是“走道/场地”的分界，房间不再是一整个空盒子。
    Z1 = m.sector(0, 160, "FLOOR4_8", "CEIL1_2", 190)
    Z1i = m.sector(8, 160, "FLOOR4_8", "CEIL1_2", 210)
    Z2 = m.sector(0, 144, "FLOOR5_3", "CEIL3_4", 180)
    Z2i = m.sector(8, 144, "FLOOR5_3", "CEIL3_4", 200)
    Z3 = m.sector(0, 160, "FZF3FLR", "CEIL3_1", 170)
    Z3i = m.sector(8, 160, "FZF3FLR", "CEIL3_1", 185)
    B = m.sector(0, 192, "FLOOR5_3", "CEIL3_1", 150)
    # Boss 房不抬高整块地面（门口判定要认最外层扇区），只在两侧做
    # 抬高的“审判席”台，路线和 Boss 本体仍留在平地上。
    Bs1 = m.sector(16, 192, "FLOOR5_3", "CEIL3_1", 180)
    Bs2 = m.sector(16, 192, "FZF3FLR", "CEIL3_1", 170)
    H = m.sector(0, 112, floor, "CEIL1_2", 150)
    Hi = m.sector(8, 112, floor, "CEIL1_2", 135)
    N = m.sector(0, 128, floor, ceil, 220)
    # 广场信标台、三个终端台：都给路线上的 8/16 小台阶，远低于引擎 24
    # 的爬升上限；台面换用地板材质，远看有高差和色块。
    Pd = m.sector(16, 256, "FLOOR5_3", "F_SKY1", 230)
    Z1g = m.sector(16, 160, "FLOOR5_3", "CEIL1_2", 230)
    Z2g = m.sector(16, 144, "FLOOR5_3", "CEIL3_4", 220)
    Z3g = m.sector(16, 160, "FLOOR5_3", "CEIL3_1", 200)

    m.rect_walls(0, 320, 384, 576, S, wall, gaps={"e": (416, 480)})
    m.rect_walls(384, 416, 512, 480, C, cwall,
                 gaps={"w": (416, 480), "e": (416, 480)})
    m.rect_walls(512, 0, 1280, 768, P, wall,
                 gaps={"w": [(416, 480), (640, 704)],
                       "e": (480, 544), "n": (800, 864), "s": (800, 864)})
    m.rect_walls(640, 768, 1024, 1152, Z1, wall, gaps={"s": (800, 864)})
    m.rect_walls(1312, 320, 1792, 704, Z2, wall,
                 gaps={"w": (480, 544), "e": (480, 544)})
    # Z3 ends at -32 so the yellow door slab (y -32..0) sits in a real
    # 32-unit gap, not inside the room: same boundary-sharing bug as the
    # hidden door below.
    m.rect_walls(640, -384, 1024, -32, Z3, wall, gaps={"n": (800, 864)})
    m.rect_walls(1824, 320, 2208, 704, B, wall,
                 gaps={"w": (480, 544), "e": (480, 544)})
    # H ends at 480, leaving the same 32-unit door gap as the other key
    # doors (P 1280→Z2 1312). Sharing the x=512 boundary with P and putting
    # the door slab inside P exposed the slab's N/S jambs to the plaza - the
    # audit caught it as an unclosed boundary (black/see-through sliver).
    m.rect_walls(128, 640, 480, 768, H, wall, gaps={"e": (640, 704)})
    m.rect_walls(2208, 480, 2272, 544, N, cwall,
                 gaps={"w": (480, 544), "e": (480, 544)})

    m.open_v(384, 416, 480, sec_east=C, sec_west=S)
    m.open_v(512, 416, 480, sec_east=P, sec_west=C, face=wall)
    m.open_h(800, 864, 768, sec_south=P, sec_north=Z1, face=wall)
    m.open_v(2208, 480, 544, sec_east=N, sec_west=B, special=52,
             face=wall)

    # blue / yellow / red / hidden key doors
    m.door(1280, 480, 1312, 544, 0, P, Z2)
    m.door_h(800, -32, 864, 0, 2, P, Z3)
    m.door(1792, 480, 1824, 544, 1, Z2, B)
    m.door(480, 640, 512, 704, 0, H, P)

    # 抬高内场：平台边线是双向可走的台阶，不会挡路线；环廊宽 32，
    # 让玩家从门里进来先过一段外圈走道，再上到主场地。
    m.platform(672, 800, 992, 1120, Z1, Z1i, cwall)
    m.platform(1344, 352, 1760, 672, Z2, Z2i, cwall)
    m.platform(672, -352, 992, -64, Z3, Z3i, cwall)
    m.platform(160, 672, 448, 736, H, Hi, cwall)

    # 每道必经终端站上一座小台；台面比内场再高 8，总爬升 16。
    m.platform(768, 896, 896, 1024, Z1i, Z1g, cwall)
    m.platform(1488, 448, 1616, 576, Z2i, Z2g, cwall)
    m.platform(768, -256, 896, -128, Z3i, Z3g, cwall)
    # Boss 房两侧的审判席：抬高 16，放在路线 y≈512 的南北两侧。
    m.platform(2072, 352, 2160, 440, B, Bs1, cwall)
    m.platform(2072, 584, 2160, 672, B, Bs2, cwall)

    # 广场信标：抬高的方台 + 中央方柱 + 四角短柱，给露天广场一个视觉锚点。
    # 方台整体避开北侧原有的掩体柱（1088,96-1152,160），否则几何会打架。
    m.platform(1040, 190, 1200, 350, P, Pd, cwall)
    m.solid_block(1100, 250, 1140, 290, Pd, cwall)
    for x, y in ((1058, 208), (1182, 208), (1058, 332), (1182, 332)):
        m.solid_block(x, y, x + 16, y + 16, Pd, cwall)

    # 广场四角柱与现有掩体一起，把大空场切出层次。
    for x, y in ((552, 72), (1224, 72), (552, 664), (1224, 664)):
        m.solid_block(x, y, x + 32, y + 32, P, cwall)

    # 起点走廊也加两组壁柱，避免开场第一眼是一面白墙。
    for x, y in ((32, 336), (336, 336), (32, 512), (336, 512)):
        m.solid_block(x, y, x + 16, y + 40, S, cwall)

    # 内场墙面的竖向壁柱：打断整面平墙，也给环廊投影。离平台边线留 8，
    # 避免和双向台阶线共线。
    for x, y, sec in ((680, 880, Z1i), (680, 1016, Z1i),
                      (976, 880, Z1i), (976, 1016, Z1i),
                      (1352, 408, Z2i), (1352, 600, Z2i),
                      (1744, 408, Z2i), (1744, 600, Z2i),
                      (680, -304, Z3i), (680, -160, Z3i),
                      (976, -304, Z3i), (976, -160, Z3i)):
        m.solid_block(x, y, x + 8, y + 24, sec, cwall)

    # plaza cover
    m.solid_block(640, 96, 704, 160, P, wall)
    m.solid_block(1088, 96, 1152, 160, P, wall)
    m.solid_block(640, 560, 704, 624, P, wall)

    # exit switch on the east wall of the nook (winding: y decreases)
    sd = m.side(N, "SW1EXIT")
    m.line(2272, 544, 2272, 480, front=sd, blocking=True, special=11)

    m.thing(192, 448, PLAYER1_START, angle=0)
    m.thing(256, 448, ED_BRIEF)
    m.thing(832, 960, GATE_EDNUM[gate_a])
    m.thing(1552, 512, GATE_EDNUM[gate_b])
    m.thing(832, -192, GATE_EDNUM[gate_c])
    m.thing(320, 704, GATE_EDNUM[gate_hidden])

    for ex, ey in ((832, 1080), (1650, 620), (832, -300)):
        m.thing(ex, ey, ED_EVIDENCE)
    m.thing(600, 384, SHOTGUN)
    m.thing(600, 416, SHELLS)
    m.thing(960, 384, 2012)
    m.thing(1100, 384, 2018)
    m.thing(300, 700, 2012)

    # Z3 is only 384 wide (640..1024): 180 spacing put the third enemy at
    # x=1060, in the void. 140 keeps every spawn inside both rooms.
    for i, t in enumerate(enemies1):
        m.thing(700 + (i % 3) * 140, 520 + (i // 3) * 160, t, angle=180)
    for i, t in enumerate(enemies2):
        m.thing(700 + (i % 3) * 140, -80 - (i // 3) * 120, t, angle=180)
    m.thing(2000, 512, BARON, angle=180)
    for i, t in enumerate(boss_adds):
        m.thing(1880, 400 + i * 96, t, angle=180)

    m.marks = {
        "start": (192, 448),
        "gate_a": (832, 960), "gate_b": (1552, 512),
        "gate_c": (832, -192), "gate_hidden": (320, 704),
        "boss": (2000, 512), "exit": (2260, 512),
        "evidence": [(832, 1080), (1650, 620), (832, -300)],
        "door_blue": (1296, 512), "door_yellow": (832, -16),
        "door_red": (1808, 512), "door_hidden": (496, 672),
    }
    m.route = [
        (192, 448), (448, 448), (832, 600), (832, 960),
        (832, 1080), (896, 384),
        (1264, 512), (1320, 512), (1552, 512), (1650, 620),
        (1600, 512), (1320, 512), (896, 512),
        (832, -16), (832, -64), (832, -192), (832, -300),
        (832, -64), (896, 384),
        (1264, 512), (1320, 512), (1600, 512),
        (1808, 512), (1840, 512), (2064, 512), (2260, 512),
    ]
    return m


LAYOUTS.update({"keychain": layout_keychain, "factory": layout_factory,
                "core": layout_core, "bazaar": layout_bazaar,
                "precinct3": layout_precinct3})


CHAPTERS = [
    dict(name="FZ01", layout="factory",
         palette=dict(ads="FZ1ADS", wall="FZ1SERV", cwall="FZ1CABL", floor="FZ1FLOOR",
                      ceil="FZ1CEIL"),
         enemies1=[ZOMBIE, ZOMBIE, ZOMBIE, IMP, IMP, ED_LINKER],
         enemies2=[SHOTGUNNER, SHOTGUNNER, IMP, IMP, ED_CARDER],
         boss_adds=[IMP, IMP],
         gate_a=11, gate_b=12, gate_c=13, gate_hidden=14),
    dict(name="FZ02", layout="bazaar",
         palette=dict(ads="FZ2ADS", wall="FZ2BRCK", cwall="FZ2METL", floor="FZ2ASPH",
                      ceil="FZ2CEIL"),
         enemies1=[SHOTGUNNER, SHOTGUNNER, DEMON, DEMON, ZOMBIE, ED_CARDER],
         enemies2=[SHOTGUNNER, SHOTGUNNER, SHOTGUNNER, DEMON, DEMON, DEMON,
                   ED_LEDGER],
         boss_adds=[SHOTGUNNER, SHOTGUNNER],
         gate_a=21, gate_b=22, gate_c=23, gate_hidden=24),
    dict(name="FZ03", layout="precinct3",
         palette=dict(ads="FZ3ADS", wall="FZ3TILE", cwall="FZ3WOOD", floor="FZ3FLOOR",
                      ceil="FZ3CEIL"),
         enemies1=[SHOTGUNNER, IMP, IMP, IMP, ZOMBIE, ED_UNSEALER],
         enemies2=[CACO, CACO, DEMON, DEMON, SHOTGUNNER, ED_LEDGER],
         boss_adds=[CACO, CACO, ED_UNSEALER],
         gate_a=31, gate_b=32, gate_c=33, gate_hidden=34),
    # R5 finale: the core server. Reuses the factory plan as the "data tower"
    # and adds three shield terminals in the boss room (45-47).
    dict(name="FZ04", layout="core", finale=False,
         palette=dict(ads="FZ4ADS", wall="FZ4CORE", cwall="FZ4PANEL", floor="FZ4FLOOR",
                      ceil="FZ4CEIL"),
         enemies1=[ED_LINKER, ED_CARDER, ED_LEDGER, ED_UNSEALER, DEMON],
         enemies2=[ED_LINKER, ED_LEDGER, ED_UNSEALER, SHOTGUNNER, DEMON,
                   SHOTGUNNER],
         boss_adds=[ED_CARDER, ED_LEDGER],
         gate_a=41, gate_b=42, gate_c=43, gate_hidden=44,
         shield_gates=[45, 46, 47]),
]


def check_things(ch, m):
    """Fail the build when a chapter's thing list would break the flow.

    Every one of these has already happened once and each one fails
    silently in game, so they are asserted at generation time."""
    types = [t[3] for t in m.things]
    problems = []

    def count(t):
        return types.count(t)

    gates = [ch["gate_a"], ch["gate_b"], ch.get("gate_c", 0),
             ch.get("gate_hidden", 0)]
    gates = [g for g in gates if g]
    for gid in gates:
        if gid not in GATE_EDNUM:
            problems.append("gate id %d has no ednum" % gid)
            continue
        if count(GATE_EDNUM[gid]) != 1:
            problems.append("gate %d (ednum %d) placed %d times"
                            % (gid, GATE_EDNUM[gid], count(GATE_EDNUM[gid])))
    if len(set(gates)) != len(gates):
        problems.append("chapter reuses a gate id: %s" % gates)
    if count(PLAYER1_START) != 1:
        problems.append("player 1 starts: %d" % count(PLAYER1_START))
    if count(ED_BRIEF) != 1:
        problems.append("briefing actors: %d" % count(ED_BRIEF))
    if count(ED_EVIDENCE) != 3:
        problems.append("evidence crates: %d (want 3, one per alcove)"
                        % count(ED_EVIDENCE))
    bosses = count(BARON) + count(ED_WEAVER)
    if bosses != 1:
        problems.append("chapter bosses: %d (want exactly 1 baron/weaver)"
                        % bosses)
    for gid in ch.get("shield_gates", []):
        if count(GATE_EDNUM[gid]) != 1:
            problems.append("shield gate %d placed %d times"
                            % (gid, count(GATE_EDNUM[gid])))
    # R6 房间叙事：一章至少摆三件"现实诈骗物件"，否则推门看不出是诈骗现场。
    theme = [ED_POSTER, ED_AD, ED_POS, ED_LIGHT, ED_SEAL, ED_SCRIPT]
    theme_count = sum(count(t) for t in theme)
    if theme_count < 3:
        problems.append("thematic props: %d (want >= 3 so the room reads as a "
                        "scam site without any text)" % theme_count)
    # 诱饵摆在路线旁边会让机器人踩到、白挨一次伏击。要求每只诱饵离所有
    # 路点至少 96 单位，且每章至少有一只（玩家自己探索时会撞见）。
    if count(ED_BAIT) < 1:
        problems.append("bait: none placed")
    for x, y, _ang, t, _opt in m.things:
        if t != ED_BAIT:
            continue
        near = min(((x - wx) ** 2 + (y - wy) ** 2) ** 0.5 for wx, wy in m.route)
        if near < 96:
            problems.append("bait at (%d,%d) is %.0f units from the bot route "
                            "(>= 96 required)" % (x, y, near))
    for bad, what in FORBIDDEN_EDNUM.items():
        if count(bad):
            problems.append("ednum %d (%s) placed %d times"
                            % (bad, what, count(bad)))
    gate_ednums = set(GATE_EDNUM.values())
    for group in ("enemies1", "enemies2", "boss_adds"):
        for t in ch[group]:
            if t not in MONSTER_SET:
                problems.append("%s has ednum %d, which is not a monster"
                                % (group, t))
    # a gate terminal must not share an ednum with anything else
    allowed = {GATE_EDNUM[g] for g in gates}
    allowed |= {GATE_EDNUM[g] for g in ch.get("shield_gates", [])}
    for t in types:
        if t in gate_ednums and t not in allowed:
            problems.append("stray gate ednum %d in %s" % (t, ch["name"]))
    if problems:
        raise SystemExit("%s: %s" % (ch["name"], "; ".join(sorted(set(problems)))))



def own_tex_names() -> set:
    """Names supplied by our own PK3 (game/textures, game/flats).

    The IWAD-only check below is what keeps a typo from shipping as a
    checkerboard wall. Custom art is legitimate, so the check becomes
    "IWAD **or** a file we actually ship" - and it stays strict, because a
    name only counts once the PNG exists."""
    names = set()
    for sub in ("textures", "flats"):
        d = ROOT / "game" / sub
        if not d.is_dir():
            continue
        for p in d.rglob("*.png"):
            names.add(p.stem.upper())
    return names


def validate(built):
    flats, textures = iwad_names()
    known = flats | textures | own_tex_names()
    bad = sorted({n for m in built.values() for n in m.used_names
                  if n not in known and n != "-"})
    if bad:
        raise SystemExit("names not in IWAD (flat or texture): "
                         + ", ".join(bad))
    only_tex = sorted({n for m in built.values() for n in m.used_names
                       if n in textures and n not in flats})
    if only_tex:
        print("textures used as flats (fine in ZDoom): " + ", ".join(only_tex))
    print("validated %d maps against %s: %d flats, %d textures"
          % (len(built), IWAD.name, len(flats), len(textures)))


FORMATS = ("udmf", "vanilla")


def parse_format(argv):
    """`--format udmf|vanilla`, default udmf."""
    fmt = "udmf"
    for i, a in enumerate(argv):
        if a in ("--format", "-f"):
            if i + 1 >= len(argv):
                raise SystemExit("--format needs a value: " + "|".join(FORMATS))
            fmt = argv[i + 1].lower()
        elif a.startswith("--format="):
            fmt = a.split("=", 1)[1].lower()
    if fmt not in FORMATS:
        raise SystemExit("unknown format %r, expected one of %s"
                         % (fmt, ", ".join(FORMATS)))
    return fmt


def bot_routes_zs(built) -> str:
    """Render the automation bot's per-chapter route as ZScript.

    The route used to be hand-written into fzbot.zs. Every map reshuffle
    then silently left the robot walking last week's floor plan - the run
    still "passed" because the bot just got stuck in a wall and timed out
    on a route nobody re-read. Generating it from the same model that
    emits the geometry means a layout change can never drift.
    """
    out = [
        "// fzbot_routes.zs - GENERATED by tools/gen_maps.py, do not edit.",
        "//",
        "// Route for the automation bot, one block per chapter keyed on",
        "// level.mapname. Regenerate with `python tools/gen_maps.py`;",
        "// tools/test_game_logic.py fails when this file drifts from the maps.",
        "class FZBotRoutes",
        "{",
        "\tstatic int Count(String map)",
        "\t{",
    ]
    for name, m in built.items():
        out.append('\t\tif (map == "%s") return %d;' % (name, len(m.route)))
    out += ["\t\treturn 0;", "\t}", ""]

    # Optional alternate route for the FZ02 upper-loop regression.  Only FZ02
    # defines route_loop; other chapters return 0 so the bot's normal route
    # is untouched unless fz_bot_loop is explicitly set on FZ02.
    out += ["\tstatic int LoopCount(String map)", "\t{"]
    for name, m in built.items():
        out.append('\t\tif (map == "%s") return %d;'
                   % (name, len(getattr(m, "route_loop", ()))))
    out += ["\t\treturn 0;", "\t}", ""]

    out += ["\t// waypoint that stands at gate A: the retry scenario walks",
            "\t// back here after a wrong answer",
            "\tstatic int GateA(String map)",
            "\t{"]
    for name, m in built.items():
        out.append('\t\tif (map == "%s") return %d;' % (name, m.gate_wp))
    out += ["\t\treturn 0;", "\t}", ""]

    for fn, idx in (("X", 0), ("Y", 1)):
        out += ["\tstatic double %s(String map, int i)" % fn, "\t{"]
        for n, (name, m) in enumerate(built.items()):
            out.append('\t\t%s (map == "%s")'
                       % ("if" if n == 0 else "else if", name))
            out.append("\t\t{")
            out.append("\t\t\tswitch (i)")
            out.append("\t\t\t{")
            for i, p in enumerate(m.route):
                out.append("\t\t\t\tcase %d: return %d;" % (i, p[idx]))
            out.append("\t\t\t}")
            out.append("\t\t}")
        out += ["\t\treturn 0;", "\t}", ""]
    for fn, idx in (("LoopX", 0), ("LoopY", 1)):
        out += ["\tstatic double %s(String map, int i)" % fn, "\t{"]
        first_loop = True
        for n, (name, m) in enumerate(built.items()):
            r = getattr(m, "route_loop", ())
            if not r:
                continue
            out.append('\t\t%s (map == "%s")'
                       % ("if" if first_loop else "else if", name))
            first_loop = False
            out.append("\t\t{")
            out.append("\t\t\tswitch (i)")
            out.append("\t\t\t{")
            for i, p in enumerate(r):
                out.append("\t\t\t\tcase %d: return %d;" % (i, p[idx]))
            out.append("\t\t\t}")
            out.append("\t\t}")
        out += ["\t\treturn 0;", "\t}", ""]
    out.append("}")
    return "\n".join(out) + "\n"


def main(argv=None):
    fmt = parse_format(sys.argv[1:] if argv is None else argv)
    OUT.mkdir(parents=True, exist_ok=True)
    built = {}
    for ch in CHAPTERS:
        m = build_chapter(**{k: v for k, v in ch.items() if k != "name"})
        check_things(ch, m)
        path = OUT / (ch["name"] + ".wad")
        if fmt == "udmf":
            data = m.udmf_bytes(ch["name"])
        else:
            data = m.wad_bytes(ch["name"])
        path.write_bytes(data)
        built[ch["name"]] = m
        print("%s  %-7s %6d bytes  sectors %d  lines %d  things %d  "
              "gates %d/%d"
              % (path, fmt, len(data), len(m.sectors), len(m.lines),
                 len(m.things), GATE_EDNUM[ch["gate_a"]],
                 GATE_EDNUM[ch["gate_b"]]))
    validate(built)

    BOT_ROUTE_ZS.parent.mkdir(parents=True, exist_ok=True)
    BOT_ROUTE_ZS.write_text(bot_routes_zs(built), encoding="utf-8")
    print("%s  %d waypoints" % (BOT_ROUTE_ZS, sum(len(m.route) for m in built.values())))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""用 音乐美术生成/pixelpipe 给四个新精英怪重画 13 帧。

这个脚本不直接改游戏逻辑，只把生成结果写入：
  art/sprites/<FZxx>/A..M.png
  game/sprites/<FZxx><A..M>0.png

依赖外部目录 D:/Project/音乐美术生成/pixelpipe（含 ARK_API_KEY 的 .env）。
先跑一个家族：
  python tools/gen_enemy_sprites.py L
全部：
  python tools/gen_enemy_sprites.py all

L=引流客 D=卡农 G=账房 U=解封匠。
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIPE = Path(r"D:\Project\音乐美术生成\pixelpipe")
if not PIPE.is_dir():
    raise SystemExit(f"pixelpipe not found: {PIPE}")
sys.path.insert(0, str(PIPE))

import gate  # noqa: E402
import prompts  # noqa: E402
import run  # noqa: E402
import shots  # noqa: E402


def posture_changes(attack_windup: str, attack_release: str,
                    recoil: str) -> list[tuple[str, str, int, str, float, bool]]:
    """(frame, change, height, ref, darken, lying)"""
    return [
        ("A", "", 60, "", 1.0, False),
        ("B", "he is mid-stride: his left leg is forward and planted flat, his right leg "
              "trails with the heel lifted; nothing above the waist changes.", 60, "A", 1.0, False),
        ("C", "his legs are together underneath him, both knees bent, body about two blocks "
              "lower; the prop in his hands stays where it is.", 58, "B", 1.0, False),
        ("D", "the other leg steps forward: right leg planted in front, left leg trailing; "
              "nothing above the waist changes.", 60, "C", 1.0, False),
        ("E", "legs together, both knees slightly bent, body about two blocks lower; "
              "transition pose.", 58, "D", 1.0, False),
        ("F", attack_windup, 62, "A", 1.0, False),
        ("G", attack_release, 62, "F", 1.0, False),
        ("H", recoil, 60, "A", 1.0, False),
        ("I", "he has just been shot: head snaps back, arms fly outward, the prop leaves his "
              "hands and falls below his waist.", 60, "A", 1.0, False),
        ("J", "his knees buckle and his body folds forward and down, hands reaching toward "
              "the ground, still falling.", 48, "I", 1.0, False),
        ("K", "he is down on both knees, shoulders collapsed, head hanging near his knees.", 34, "J", 1.0, False),
        ("L", "he has fallen over sideways onto the ground, lying on his side, limbs spread, "
              "whole body along the bottom edge.", 14, "K", 1.0, True),
        ("M", "a corpse lying flat on the ground on his side, completely still, a flat dark "
              "dirty silhouette along the bottom edge, no gaps.", 10, "L", 0.68, True),
    ]


def make_family(key: str, sprite: str, title: str, desc: str,
                windup: str, release: str, recoil: str) -> shots.Family:
    return shots.Family(
        key, sprite, title, desc, (64, 72),
        [shots.Shot(f, c, h, ref=r, darken=d, lying=ly)
         for f, c, h, r, d, ly in posture_changes(windup, release, recoil)],
    )


def _env_key(name: str) -> str:
    env = Path(r"D:\Project\音乐美术生成\.env")
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError(f"{name} missing")


def _dash_t2i(prompt: str, out: Path, seed: int) -> None:
    """DashScope wanx2.1-t2i-turbo, async task, one image."""
    key = _env_key("DASHSCOPE_API_KEY")
    body = {
        "model": "wanx2.1-t2i-turbo",
        "input": {"prompt": prompt},
        "parameters": {"size": "1024*1024", "n": 1, "seed": int(seed)},
    }
    req = urllib.request.Request(
        "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + key,
                 "X-DashScope-Async": "enable"},
        method="POST",
    )
    task = json.loads(urllib.request.urlopen(req, timeout=60).read())
    tid = task["output"]["task_id"]
    for _ in range(90):
        time.sleep(2)
        q = urllib.request.Request(
            "https://dashscope.aliyuncs.com/api/v1/tasks/" + tid,
            headers={"Authorization": "Bearer " + key})
        data = json.loads(urllib.request.urlopen(q, timeout=60).read())
        out_data = data.get("output", {})
        if out_data.get("task_status") == "SUCCEEDED":
            url = out_data["results"][0]["url"]
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(urllib.request.urlopen(url, timeout=120).read())
            return
        if out_data.get("task_status") in ("FAILED", "CANCELED"):
            raise RuntimeError(str(data)[:500])
    raise RuntimeError("DashScope task timeout")


def _dash_obtain(fam: shots.Family, shot: shots.Shot,
                 ref_path: Path | None, force: bool):
    """T2I fallback: no i2i chain, but the full character description plus pose."""
    p = run.OUT / fam.sprite / ("%s.jpg" % shot.frame)
    meta_p = run.OUT / fam.sprite / ("%s.gate.json" % shot.frame)
    if p.exists() and not force and meta_p.exists():
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        if meta.get("ok"):
            return p, meta
    desc = prompts.FAMILIES[fam.key]
    prompt = prompts.anchor(desc + "\nPOSE FOR THIS FRAME: " + shot.change)
    last = {}
    for attempt in range(3):
        if attempt:
            prompt += "\nIMPORTANT: one single character, full body, pure white background."
        _dash_t2i(prompt, p, seed=20261212 + attempt)
        ok, notes, metrics = gate.check(run._load(p),
                                        max_aspect=7.0 if shot.lying else 2.2)
        last = {"ok": ok, "notes": notes, "metrics": metrics, "attempt": attempt + 1}
        if ok:
            break
    meta_p.parent.mkdir(parents=True, exist_ok=True)
    meta_p.write_text(json.dumps(last, ensure_ascii=False, indent=2), encoding="utf-8")
    return p, last


FAMILIES = {
    "L": make_family(
        "L", "FZLN", "引流客",
        """Character: a young scam-traffic runner in a dark teal hooded jacket, hood up, face a
shadowed dark smudge with two tiny pale eyes. He holds a cheap smartphone in one hand; the
screen is a flat cyan-white QR-code pattern and a small red "link" tag. A thin red chain of
link icons trails from the phone around his wrist. Hunched shoulders, skinny build, worn
sneakers, no readable text.""",
        "he thrusts the phone up and forward toward the viewer, the QR screen flaring pale cyan, "
        "the red link chain pulled taut; his other hand reaches out to grab.",
        "his hand snaps forward and the phone is thrown free, spinning; the red link chain whips "
        "outward, his body leaning after it.",
        "he recoils backward, one forearm across his face, the phone swinging on its chain."),
    "D": make_family(
        "D", "FZCD", "卡农",
        """Character: a pale masked card dealer in a torn purple hooded cloak, face a white
cracked porcelain mask with hollow black eye holes, no mouth. He holds a fan of blank bank
cards between both hands; one card shows a flat cyan magnetic stripe. A thin red thread ties
the cards to his wrist. His lower body fades into a dark violet mist instead of legs.""",
        "he flicks the card fan open toward the viewer; the blank cards spread into a wide "
        "crescent, the cyan stripe catching the light.",
        "the fan snaps forward and three cards fly out of frame, the red thread trailing; his "
        "cloak billows.",
        "he recoils, the card fan folding shut against his chest, mask tilted."),
    "G": make_family(
        "G", "FZLG", "账房",
        """Character: an old ledger-keeper in a dark green buttoned coat, round glasses, flat
white hair, thin hunched body. He holds a thick open ledger in one hand and a wooden abacus
in the other; the abacus beads are flat orange. A few paper banknotes are tucked under the
ledger. His face is a low-detail pale smudge, no readable text.""",
        "he lifts the ledger and abacus up in front of his chest, both arms braced, the abacus "
        "beads rattling; he leans forward.",
        "he hurls the ledger forward and the pages fan out of frame like flat white blades; the "
        "abacus swings after it.",
        "he recoils, clutching the ledger to his chest, glasses knocked askew."),
    "R": make_family(
        "R", "FZRN", "跑分马仔",
        """Character: a jumpy young money-runner in a red-black courier jacket and a cheap
baseball cap, lean and tense. He clutches a blocky black POS card terminal in one hand, a fan
of blank bank cards in the other, and a small cash bag is slung across his chest. A thin red
lanyard and a fake "agent" badge hang at his neck. No readable text.""",
        "he thrusts the POS terminal forward with both hands, the card fan spreading; his cap "
        "tilts up and he leans into the push.",
        "the POS terminal is shoved out of frame and the bank cards fly out in a wide arc; his "
        "cash bag swings across his chest.",
        "he flinches back, arms up, the card fan scattering against his face."),
    "B": make_family(
        "B", "FZBK", "黑市掮客",
        """Character: a heavy black-market broker in a dark charcoal suit with a long coat,
black sunglasses, gold rings and a thick gold chain. He holds a scuffed black briefcase in
one hand and a cheap burner phone in the other; the briefcase is cracked open showing a stack
of blank bank cards and a flat gold bar. A fake luxury watch glints on his wrist. Wide
shoulders, smug stance, no readable text.""",
        "he lifts the briefcase and burner phone up to chest height, the cracked lid showing "
        "the cards and gold bar, and leans forward.",
        "he swings the briefcase forward, the lid flying open; blank cards and a gold bar fly "
        "out of frame, the burner phone still in his other hand.",
        "he recoils, the briefcase hugged to his chest, sunglasses knocked crooked."),
    "C": make_family(
        "C", "FZCH", "幕后主谋",
        """Character: a tall, heavy fraud-ring chairman in a long black-red coat with a high
collar, a gold chain of office and a large flat gold ring on one hand. His face is a smooth
pale porcelain half-mask with a single dark eye slit; the lower half is a shadow. He holds a
red ledger in one hand and a heavy bronze official seal in the other. A red wax seal and a
few blank bank cards hang from his belt. Wide shoulders, imposing silhouette, no readable
text.""",
        "he lifts the bronze seal high and steps forward, the red ledger held against his chest "
        "like a shield.",
        "he drives the seal down and forward; a flat red stamp-mark flashes across the frame, "
        "the ledger pages fanning out.",
        "he recoils, one arm across the porcelain mask, the ledger knocked aside."),
    "U": make_family(
        "U", "FZUZ", "解封匠",
        """Character: a heavy industrial "unsealer" in orange-black welding armor, a dark
welding mask with a narrow pale visor, thick gloved hands. One hand holds a huge syringe with
a flat cyan liquid window; the other holds a short bolt-cutter. A red wax seal stamp hangs
from his belt. Heavy boots, broad shoulders, no readable text.""",
        "he raises the syringe overhead and steps forward, the cyan window glowing, the bolt-"
        "cutter held ready at his side.",
        "he drives the syringe down and forward; a flat cyan jet crosses the frame, the bolt-"
        "cutter swinging after it, his body following through.",
        "he staggers backward, the syringe knocked aside, one arm up to guard his visor."),
}


# 章 Boss 用 96x120 画布：旧 FZCH 是 64x64 假警察换色再放大 1.7 倍，
# 在 FZ04 的 96x120 织网人旁边明显像小怪。新母版直接画 96x120。
FAMILIES["R"].canvas = (64, 64)
FAMILIES["C"].canvas = (96, 120)
for _shot in FAMILIES["C"].shots:
    _shot.height_px = int(round(_shot.height_px * 1.8))


def main(argv: list[str]) -> int:
    wanted = (argv[1].upper() if len(argv) > 1 else "all")
    keys = list(FAMILIES) if wanted == "all" else [wanted]
    for key in keys:
        if key not in FAMILIES:
            raise SystemExit(f"unknown family {key}; use {', '.join(FAMILIES)} or all")
        shots.FAMILIES[key] = FAMILIES[key]
        prompts.FAMILIES[key] = FAMILIES[key].description
        print(f"== {key} {FAMILIES[key].sprite} {FAMILIES[key].title} ==", flush=True)
        meta = run.run_family(key, None, True)
        print(f"done {key}: {len(meta['frames'])} frames", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

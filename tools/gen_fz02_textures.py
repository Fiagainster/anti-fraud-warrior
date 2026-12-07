"""Generate the FZ02 night-market material set with DashScope.

Ark Seedream was closed in the previous round; DashScope t2i is used only
for flat/seamless material studies. The output is then quantised and made
tileable by the same script, and the raw 1024 drafts stay in art/textures
(gitignored under art/source only; art/textures is a deliverable).
"""
import base64, json, time, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
ENV = Path(r"D:\Project\音乐美术生成\.env")
RAW = ROOT / "art" / "textures" / "fz02" / "raw"
OUT_TEX = ROOT / "game" / "textures"
OUT_FLAT = ROOT / "game" / "flats"
RAW.mkdir(parents=True, exist_ok=True)
OUT_TEX.mkdir(parents=True, exist_ok=True)
OUT_FLAT.mkdir(parents=True, exist_ok=True)

def key():
    env = {}
    for line in ENV.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1); env[k.strip()] = v.strip()
    return env["DASHSCOPE_API_KEY"]

def t2i(prompt, out):
    if out.exists() and out.stat().st_size > 4096: return out
    body = {"model": "wanx2.1-t2i-turbo", "input": {"prompt": prompt},
            "parameters": {"size": "1024*1024", "n": 1}}
    req = urllib.request.Request(
        "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + key(),
                 "X-DashScope-Async": "enable"}, method="POST")
    r = json.loads(urllib.request.urlopen(req, timeout=60).read())
    tid = r["output"]["task_id"]
    for _ in range(80):
        time.sleep(3)
        q = urllib.request.Request("https://dashscope.aliyuncs.com/api/v1/tasks/" + tid,
                                   headers={"Authorization": "Bearer " + key()})
        d = json.loads(urllib.request.urlopen(q, timeout=60).read())
        st = d["output"].get("task_status")
        if st == "SUCCEEDED":
            url = d["output"]["results"][0]["url"]
            out.write_bytes(urllib.request.urlopen(url, timeout=60).read())
            return out
        if st in ("FAILED", "CANCELED"):
            raise RuntimeError(json.dumps(d)[:600])
    raise RuntimeError("timeout")

def tileable(im, size=128, edge=12):
    """Resize, quantise, then wrap-blend the edge bands so the tile repeats."""
    im = im.convert("RGB").resize((size, size), Image.LANCZOS)
    a = np.array(im).astype(np.float32)
    # blend a narrow band with the opposite edge (linear wrap)
    for i in range(edge):
        w = (i + 1) / (edge + 1)
        a[:, i] = a[:, i] * w + a[:, size - edge + i] * (1 - w)
        a[:, size - 1 - i] = a[:, size - 1 - i] * w + a[:, edge - 1 - i] * (1 - w)
        a[i, :] = a[i, :] * w + a[size - edge + i, :] * (1 - w)
        a[size - 1 - i, :] = a[size - 1 - i, :] * w + a[edge - 1 - i, :] * (1 - w)
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    out = out.quantize(colors=48, method=Image.MEDIANCUT).convert("RGB")
    return out

jobs = [
 ("FZ2ASPH", "texture", "seamless tileable pixel art texture, wet dark asphalt street at night, shallow puddles reflecting cyan and magenta neon, small cracks and drain grate details, top-down, flat orthographic, no text, no logo, 1990s game texture"),
 ("FZ2NEON", "texture", "seamless tileable pixel art sci-fi wall panel, dark blue-grey metal, vertical cyan and magenta neon light strips, rivets and cable channels, night market back-alley, flat orthographic, no text, no logo, 1990s game texture"),
 ("FZ2TARP", "texture", "seamless tileable pixel art waterproof market tarp, alternating deep teal and warm orange stripes, creases and grommets, slightly worn, flat orthographic, no text, no logo, 1990s game texture"),
 ("FZ2METL", "texture", "seamless tileable pixel art corrugated metal wall, dark grey galvanised steel, rust streaks, scratches, night market stall construction, flat orthographic, no text, no logo, 1990s game texture"),
 ("FZ2BRCK", "texture", "seamless tileable pixel art old brick wall, dark red-brown bricks, grimy mortar, damp stains, subtle neon spill on one edge, flat orthographic, no text, no logo, 1990s game texture"),
 ("FZ2FLOOR", "texture", "seamless tileable pixel art wet concrete pavement, dark grey, thin puddle reflections and small debris, top-down, flat orthographic, no text, no logo, 1990s game texture"),
 ("FZ2GRATE", "texture", "seamless tileable pixel art industrial metal floor grate, dark steel bars, cyan light leaking from below, top-down, flat orthographic, no text, no logo, 1990s game texture"),
 ("FZ2CEIL", "texture", "seamless tileable pixel art dark ceiling panels, exposed ducts and one long cool-white fluorescent light strip, night market back room, top-down, flat orthographic, no text, no logo, 1990s game texture"),
]
for name, kind, prompt in jobs:
    raw = RAW / (name + ".png")
    try:
        t2i(prompt, raw)
        tile = tileable(Image.open(raw))
        dest = (OUT_TEX if kind == "texture" else OUT_FLAT) / (name + ".png")
        tile.save(dest)
        print("%-8s -> %s %s" % (name, dest.parent.name, tile.size))
    except Exception as e:
        print("FAIL", name, type(e).__name__, str(e)[:200])

import json,time,urllib.request
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(r"D:\Project\反诈战士"); ENV=Path(r"D:\Project\音乐美术生成\.env")
RAW=ROOT/"art/textures/fz03/raw"; TEX=ROOT/"game/textures"; FLAT=ROOT/"game/flats"
RAW.mkdir(parents=True,exist_ok=True)
def key():
    env={}
    for line in ENV.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k,v=line.split("=",1); env[k.strip()]=v.strip()
    return env["DASHSCOPE_API_KEY"]
def t2i(prompt,out):
    if out.exists() and out.stat().st_size>4096: return
    body={"model":"wanx2.1-t2i-turbo","input":{"prompt":prompt},"parameters":{"size":"1024*1024","n":1}}
    req=urllib.request.Request("https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis",
        data=json.dumps(body).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+key(),"X-DashScope-Async":"enable"},method="POST")
    r=json.loads(urllib.request.urlopen(req,timeout=60).read()); tid=r["output"]["task_id"]
    for _ in range(80):
        time.sleep(3)
        q=urllib.request.Request("https://dashscope.aliyuncs.com/api/v1/tasks/"+tid,headers={"Authorization":"Bearer "+key()})
        d=json.loads(urllib.request.urlopen(q,timeout=60).read()); st=d["output"].get("task_status")
        if st=="SUCCEEDED":
            out.write_bytes(urllib.request.urlopen(d["output"]["results"][0]["url"],timeout=60).read()); return
        if st in ("FAILED","CANCELED"): raise RuntimeError(str(d)[:300])
    raise RuntimeError("timeout")
def tile(im,size=128,edge=12):
    im=im.convert("RGB").resize((size,size),Image.LANCZOS); a=np.array(im).astype(np.float32)
    for i in range(edge):
        w=(i+1)/(edge+1)
        a[:,i]=a[:,i]*w+a[:,size-edge+i]*(1-w)
        a[:,size-1-i]=a[:,size-1-i]*w+a[:,edge-1-i]*(1-w)
        a[i,:]=a[i,:]*w+a[size-edge+i,:]*(1-w)
        a[size-1-i,:]=a[size-1-i,:]*w+a[edge-1-i,:]*(1-w)
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8)).quantize(colors=48,method=Image.MEDIANCUT).convert("RGB")
jobs={
"FZ3TILE":("texture","seamless tileable pixel art cold grey-green ceramic wall tiles of a fake police station, grime in grout, small chips, flat orthographic, no text, no logo, 1990s game texture"),
"FZ3WOOD":("texture","seamless tileable pixel art dark wood wall panel of an interrogation room, scratches, brass trim line, flat orthographic, no text, no logo, 1990s game texture"),
"FZ3LOCKER":("texture","seamless tileable pixel art beige metal evidence lockers with small vents and number plates but no readable text, police archive wall, flat orthographic, no text, no logo, 1990s game texture"),
"FZ3GLASS":("texture","seamless tileable pixel art frosted glass partition with dark metal frame, faint reflection, police office, flat orthographic, no text, no logo, 1990s game texture"),
"FZ3STONE":("texture","seamless tileable pixel art cold concrete wall of a government building, stains and cracks, faint fake police emblem embossed but no text, flat orthographic, no text, no logo, 1990s game texture"),
"FZ3FLOOR":("flat","seamless tileable pixel art scuffed grey-green linoleum floor, faint reflections, police station corridor, top-down, flat orthographic, no text, no logo, 1990s game texture"),
"FZ3CARPET":("flat","seamless tileable pixel art dark navy office carpet, subtle fibers, director office, top-down, flat orthographic, no text, no logo, 1990s game texture"),
"FZ3CEIL":("flat","seamless tileable pixel art suspended ceiling tiles with one long cool fluorescent light strip, police station, top-down, flat orthographic, no text, no logo, 1990s game texture"),
}
for n,(kind,p) in jobs.items():
    raw=RAW/(n+".png")
    try:
        t2i(p,raw); out=tile(Image.open(raw)); dest=(TEX if kind=="texture" else FLAT)/(n+".png"); out.save(dest); print(n,dest.parent.name)
    except Exception as e: print("FAIL",n,type(e).__name__,str(e)[:120])

import json,time,urllib.request
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(r"D:\Project\反诈战士"); ENV=Path(r"D:\Project\音乐美术生成\.env")
RAW=ROOT/"art/textures/fz01/raw"; TEX=ROOT/"game/textures"; FLAT=ROOT/"game/flats"; RAW.mkdir(parents=True,exist_ok=True)
def key():
    env={}
    for line in ENV.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k,v=line.split("=",1); env[k.strip()]=v.strip()
    return env["DASHSCOPE_API_KEY"]
def t2i(prompt,out):
    if out.exists() and out.stat().st_size>4096: return
    body={"model":"wanx2.1-t2i-turbo","input":{"prompt":prompt},"parameters":{"size":"1024*1024","n":1}}
    req=urllib.request.Request("https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis",data=json.dumps(body).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+key(),"X-DashScope-Async":"enable"},method="POST")
    r=json.loads(urllib.request.urlopen(req,timeout=60).read()); tid=r["output"]["task_id"]
    for _ in range(80):
        time.sleep(3); q=urllib.request.Request("https://dashscope.aliyuncs.com/api/v1/tasks/"+tid,headers={"Authorization":"Bearer "+key()})
        d=json.loads(urllib.request.urlopen(q,timeout=60).read()); st=d["output"].get("task_status")
        if st=="SUCCEEDED": out.write_bytes(urllib.request.urlopen(d["output"]["results"][0]["url"],timeout=60).read()); return
        if st in ("FAILED","CANCELED"): raise RuntimeError(str(d)[:300])
    raise RuntimeError("timeout")
def tile(im):
    im=im.convert("RGB").resize((128,128),Image.LANCZOS); a=np.array(im).astype(np.float32); e=12
    for i in range(e):
        w=(i+1)/(e+1)
        a[:,i]=a[:,i]*w+a[:,127-i]*(1-w); a[:,127-i]=a[:,127-i]*w+a[:,i]*(1-w)
        a[i,:]=a[i,:]*w+a[127-i,:]*(1-w); a[127-i,:]=a[127-i,:]*w+a[i,:]*(1-w)
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8)).quantize(colors=48,method=Image.MEDIANCUT).convert("RGB")
jobs={"FZ1SERV":("texture","seamless tileable pixel art dark server-room wall, perforated steel panels, cyan status LEDs, cable conduits, flat orthographic, no text, no logo, 1990s game texture"),
"FZ1CABL":("texture","seamless tileable pixel art cable tray wall, bundles of grey and orange cables, metal brackets, industrial fraud-factory server room, flat orthographic, no text, no logo, 1990s game texture"),
"FZ1HAZ":("texture","seamless tileable pixel art hazard-striped factory wall, black and orange diagonal warning stripes, scuffed metal, flat orthographic, no text, no logo, 1990s game texture"),
"FZ1CRT":("texture","seamless tileable pixel art wall of old CRT monitors in dark server racks, green and cyan glow, no readable text, flat orthographic, no logo, 1990s game texture"),
"FZ1FLOOR":("flat","seamless tileable pixel art dark industrial floor tiles, metal seams and oil stains, top-down, flat orthographic, no text, no logo, 1990s game texture"),
"FZ1GRATE":("flat","seamless tileable pixel art heavy metal floor grate, cyan light leaking from cables below, top-down, flat orthographic, no text, no logo, 1990s game texture"),
"FZ1CEIL":("flat","seamless tileable pixel art dark industrial ceiling, hanging cable ducts and one cold fluorescent strip, top-down, flat orthographic, no text, no logo, 1990s game texture"),
"FZ1PIPE":("texture","seamless tileable pixel art industrial pipe wall, vertical steel pipes with valves, condensation, server factory, flat orthographic, no text, no logo, 1990s game texture")}
for n,(kind,p) in jobs.items():
    try:
        raw=RAW/(n+".png"); t2i(p,raw); out=tile(Image.open(raw)); dest=(TEX if kind=="texture" else FLAT)/(n+".png"); out.save(dest); print(n)
    except Exception as e: print("FAIL",n,type(e).__name__,str(e)[:100])

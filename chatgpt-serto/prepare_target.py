"""Make blind line strips and overlapping RTL tiles from manually supplied geometry.
Usage: python prepare_target.py page.jpg geometry.json target_dir
Geometry coordinates normalized 0..1. No reference text or PAGE XML is accepted.
"""
import sys,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

def prepare(source,geometry,out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True); im=Image.open(source).convert('RGB'); a=np.asarray(im); w,h=im.size
    manifest=[]
    for i,r in enumerate(geometry['lines'],1):
        x0=round(r['left']*w); x1=round(r['right']*w); xs=np.arange(x0,x1); yb=np.interp(xs,[x0,x1-1],[r['center_left']*h,r['center_right']*h]); half=round(r['half_height']*h)
        ys=np.rint(yb[None,:]+np.arange(-half,half+1)[:,None]).astype(int).clip(0,h-1); strip=Image.fromarray(a[ys,xs[None,:]])
        strip.save(out/f'L{i:02}.png'); tiles=[]; width=strip.width; size=int(width*0.42); step=int(width*0.29)
        for k,start in enumerate(range(0,width,step),1):
            end=min(start+size,width); name=f'L{i:02}_T{k:02}.png'; strip.crop((width-end,0,width-start,strip.height)).save(out/name); tiles.append(dict(id=k,right_origin_start=start,right_origin_end=end,image=name));
            if end==width: break
        manifest.append(dict(line=i,image=f'L{i:02}.png',tiles=tiles))
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)); return manifest
if __name__=='__main__': prepare(sys.argv[1],json.loads(Path(sys.argv[2]).read_text()),sys.argv[3])

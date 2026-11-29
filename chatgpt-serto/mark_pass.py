"""Blind color/component proposal pass. Coordinates are pixels, x from right.
No target XML, lexical lookup, or automatic Unicode labeling. OpenCV required.
Usage: python mark_pass.py STRIPS_DIR OUTPUT_DIR
Optional: python mark_pass.py STRIPS_DIR OUTPUT_DIR --anchors anchors.json
Anchors: {"1": [{"token":1,"letter":1,"start":0,"end":25}, ...]}.
Letter and token indices are 1-based; spans are manually assigned on the strips.
"""
import argparse, json, re
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw

def layers(rgb):
    h,w=rgb.shape[:2]; scale=max(h/100,0.5)
    r,g,b=rgb.astype(np.int16).transpose(2,0,1)
    lab=cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB).astype(np.int16)
    aa=lab[:,:,1]; local=cv2.GaussianBlur(aa.astype(np.float32),(0,0),max(4,8*scale))
    red=((r-g>30)&(aa>145)&(aa-local>5)&(g<190)).astype(np.uint8)*255
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    k=max(9,int(round(25*scale))|1)
    bg=cv2.morphologyEx(gray,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k)))
    contrast=bg.astype(np.int16)-gray.astype(np.int16)
    dark=((contrast>40)&(gray<152)&(red==0)).astype(np.uint8)*255
    return red,dark

def propose(rgb, anchors=()):
    h,w=rgb.shape[:2]; s=max(h/100,.5); red,dark=layers(rgb)
    density=(dark>0).sum(axis=1).astype(float)
    peak=int(np.argmax(np.convolve(density,np.ones(max(3,int(9*s))),mode='same')))
    out=[]
    for color,mask in [('red',red),('dark',dark)]:
        n,lab,stats,cent=cv2.connectedComponentsWithStats(mask,8)
        for i in range(1,n):
            x,y,bw,bh,a=map(int,stats[i]); cx,cy=map(float,cent[i])
            if a<max(5,9*s*s) or a>550*s*s or bw>45*s or bh>35*s: continue
            if bw*bh==0 or a/(bw*bh)<.18 or max(bw,bh)/max(1,min(bw,bh))>5: continue
            if color=='dark' and (bw>21*s or bh>22*s): continue
            right=w-1-cx
            hits=[{'token':a['token'],'letter':a['letter']} for a in anchors if a['start']<=right<a['end']]
            out.append(dict(color=color,bbox=[x,y,bw,bh],x_r=round(right,1),y=round(cy,1),area=a,relative_to_body=round(cy-peak,1),anchor_options=hits,unicode=None,status='unreviewed'))
    out.sort(key=lambda c:(c['x_r'],c['y'],c['color']))
    for i,c in enumerate(out,1): c['id']=f'M{i:03}'
    return red,dark,peak,out

def preview(rgb,red,dark,peak,items):
    h,w=rgb.shape[:2]; pad=35; foot=42
    im=Image.new('RGB',(w,3*h+pad+foot),'white'); d=ImageDraw.Draw(im)
    im.paste(Image.fromarray(rgb),(0,pad))
    for j,mask,col in [(1,red,(180,35,35)),(2,dark,(36,43,60))]:
        a=np.full_like(rgb,255); a[mask>0]=col; im.paste(Image.fromarray(a),(0,pad+j*h))
    d.text((3,2),'Original / red mask / dark mask; x from right',fill='black')
    for x in range(0,w,100):
        xx=w-1-x; d.text((max(0,xx-25),19),str(x),fill='black'); d.line((xx,30,xx,34),fill='gray')
    for c in items:
        x,y,bw,bh=c['bbox']; j=1 if c['color']=='red' else 2; yy=pad+j*h+y
        col='#b02520' if j==1 else '#145b9d'; d.rectangle((x-2,yy-2,x+bw+1,yy+bh+1),outline=col,width=1)
        d.text((max(0,x-6),max(pad+j*h,yy-12)),c['id'][1:],fill=col)
    d.text((3,3*h+pad+8),f'{len(items)} proposals; not labeled marks. Dark mask also contains letters.',fill='black')
    return im

def process(source,out,anchors=None):
    source=Path(source);out=Path(out);out.mkdir(parents=True,exist_ok=True); records=[]
    for p in sorted(source.glob('L*.png')):
        if not re.fullmatch(r'L\d+\.png',p.name): continue
        line=int(p.stem[1:]); rgb=np.array(Image.open(p).convert('RGB')); a=(anchors or {}).get(str(line),[])
        for x in a:
            if not (0<=x['start']<x['end']<=rgb.shape[1]): raise ValueError(f'Bad anchor L{line}: {x}')
        red,dark,peak,candidates=propose(rgb,a)
        preview(rgb,red,dark,peak,candidates).save(out/f'{p.stem}_marks.png')
        Image.fromarray(red).save(out/f'{p.stem}_red.png');Image.fromarray(dark).save(out/f'{p.stem}_dark.png')
        records.append(dict(line=line,source=p.name,width=rgb.shape[1],height=rgb.shape[0],body_peak_y=peak,candidates=candidates,anchors=a))
    if not records: raise ValueError('No line images Lxx.png found')
    (out/'candidates.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))
    return records

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('out');p.add_argument('--anchors',type=Path);a=p.parse_args()
    r=process(a.source,a.out,json.loads(a.anchors.read_text()) if a.anchors else None)
    print(len(r),'lines;',sum(len(x['candidates']) for x in r),'unreviewed candidates')

import xml.etree.ElementTree as ET, glob, os, re, json, unicodedata as U, math
from pathlib import Path
from collections import Counter, defaultdict
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.distance import cdist
OUT=Path(__file__).resolve().parent; ROOT=OUT.parent; (OUT/'lines').mkdir(exist_ok=True); (OUT/'samples').mkdir(exist_ok=True)
PAIRS=[('A','0002_SMMJ_00036__007(1).xml','0002_SMMJ_00036__007.JPG'),('B','0180_SMMJ_00036__185.xml','0180_SMMJ_00036__185.JPG'),('C','0139_SMMJ_00036__144.xml','0139_SMMJ_00036__144(1).JPG'),('D','0013_SMMJ_00036__018.xml','0013_SMMJ_00036__018.JPG'),('E','0093_SMMJ_00036__098.xml','0093_SMMJ_00036__098.JPG'),('F','0219_SMMJ_00036__224.xml','0219_SMMJ_00036__224.JPG'),('G','0105_SMMJ_00036__110.xml','0105_SMMJ_00036__110.JPG')]
LET=set('ܐܒܓܕܗܘܙܚܛܝܟܠܡܢܣܥܦܨܩܪܫܬ'); NON=set('ܐܕܗܘܙܨܪ')
def letters(s): return ''.join(c for c in s if c in LET)
def groups(s):
 out=[]
 for c in s:
  if not out or out[-1][-1] in NON: out.append(c)
  else: out[-1]+=c
 return out
def coords(s,sx,sy): return np.array([[float(a)*sx,float(b)*sy] for a,b in (p.split(',') for p in s.split())]).round().astype(int)
def ix(x): return int(re.search(r'index:(\d+)',x.get('custom','index:0')).group(1))
def ink_mask(im,poly):
 # Luminance threshold local to paper; red rubrics included by minimum channel.
 gray=im.min(2); bg=cv2.GaussianBlur(gray,(0,0),7); ink=((gray.astype(float)<bg.astype(float)-24)&(gray<160)&(poly>0)).astype('uint8')
 return ink

def clean_core(ink):
 n,lab,stats,_=cv2.connectedComponentsWithStats(ink,8); core=np.zeros_like(ink)
 for i,(x,y,w,h,a) in enumerate(stats[1:],1):
  if a>=12 and w>=3 and h>=4 and (a>=23 or w>=6 or h>=8): core[lab==i]=1
 return core

def spans(core):
 z=np.flatnonzero(core.sum(0)>0)
 if not len(z):return []
 return [(int(a[0]),int(a[-1]+1)) for a in np.split(z,np.where(np.diff(z)>1)[0]+1)]
def split(core,n,minimum=3):
 sp=spans(core)
 if len(sp)<n or not sp:return None
 gaps=sorted([(sp[i+1][0]-sp[i][1],i) for i in range(len(sp)-1)],reverse=True)
 chosen=gaps[:n-1]; rejected=gaps[n-1:]; lo=min([g for g,i in chosen],default=999); hi=max([g for g,i in rejected],default=0)
 if n>1 and (lo<minimum or lo-hi<2):return None
 cuts=[sp[0][0]]+sorted([(sp[i+1][0]+sp[i][1])//2 for g,i in chosen])+[sp[-1][1]]
 return list(zip(cuts,cuts[1:]))[::-1],lo,hi

def image_feature(ink):
 y,x=np.where(ink>0)
 if not len(x):return None
 a=ink[y.min():y.max()+1,x.min():x.max()+1]
 h,w=a.shape; img=cv2.resize(a.astype('float32'),(48,24),interpolation=cv2.INTER_AREA)
 # Distances use shape + aspect ratio; no text/language prior.
 return np.r_[img.flatten()/np.sqrt(img.size),np.log((w+1)/(h+1))*.22]

def crop_line(im,ln,sx,sy):
 pts=coords(ln.find('{*}Coords').get('points'),sx,sy); base=coords(ln.find('{*}Baseline').get('points'),sx,sy)
 x0,y0=pts.min(0); x1,y1=pts.max(0)+1
 rgb=im[y0:y1,x0:x1].copy(); mask=np.zeros(rgb.shape[:2],np.uint8);cv2.fillPoly(mask,[pts-[x0,y0]],1)
 ink=ink_mask(rgb,mask)
 # Flatten baseline, maintaining line's actual width. Use nearest for binary.
 bx=base[:,0]-x0; by=base[:,1]-y0; order=np.argsort(bx); shift=np.interp(np.arange(rgb.shape[1]),bx[order],by[order]); target=int(np.median(shift)); xx,yy=np.meshgrid(np.arange(rgb.shape[1]),np.arange(rgb.shape[0])); mapy=(yy+shift-target).astype('float32'); mapx=xx.astype('float32')
 flat=cv2.remap(ink,mapx,mapy,cv2.INTER_NEAREST,borderValue=0); color=cv2.remap(rgb,mapx,mapy,cv2.INTER_LINEAR,borderValue=(255,255,255));
 return color,flat,[int(x0),int(y0),int(x1),int(y1)]

from normalize import normalize
lines=[]
for page,xml,img in PAIRS:
 doc=ET.parse(ROOT/xml); p=doc.find('.//{*}Page'); im=np.array(Image.open(ROOT/img).convert('RGB')); sx=im.shape[1]/int(p.get('imageWidth'));sy=im.shape[0]/int(p.get('imageHeight'))
 for ci,region in enumerate(sorted([r for r in p.findall('{*}TextRegion') if 'MainZone' in r.get('custom','')],key=ix),1):
  for li,ln in enumerate(sorted(region.findall('{*}TextLine'),key=ix),1):
   t=ln.findtext('{*}TextEquiv/{*}Unicode',''); rid=f'{page}{ci}.{li:02}'; rgb,ink,bbox=crop_line(im,ln,sx,sy); Image.fromarray(rgb).save(OUT/'lines'/f'{rid}.jpg',quality=90); Image.fromarray(255-ink*255).save(OUT/'lines'/f'{rid}_ink.png')
   lines.append(dict(id=rid,page=page,image=img,xml=xml,region_id=region.get('id'),line_id=ln.get('id'),text=normalize(t),original_text=t,bbox=bbox,crop=f'lines/{rid}.jpg',ink=f'lines/{rid}_ink.png'))
(OUT/'lines.json').write_text(json.dumps(lines,ensure_ascii=False,indent=2)); print(Counter(r['page'] for r in lines))

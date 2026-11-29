from pathlib import Path
import xml.etree.ElementTree as ET
import json, unicodedata as U, shutil, collections, hashlib, os
from evaluate import main_lines
import numpy as np
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).parent; ROOT=OUT/'sources'
manifest=json.loads((ROOT/'manifest.json').read_text())
SOURCES=[(r['page'],r['stem']) for r in manifest['pages']]
region_map={r['page']:r.get('region_ids') for r in manifest['pages']}
for r in manifest['pages']:
    for ext in ('jpg','xml'):
        p=ROOT/(r['stem']+'.'+ext)
        if hashlib.sha256(p.read_bytes()).hexdigest()!=r[ext+'_sha256']:
            raise ValueError(f'Source hash mismatch: {p}')
font=ImageFont.truetype(os.environ.get('SYRIAC_FONT','/usr/share/fonts/truetype/noto/NotoSansSyriac-Regular.ttf'),29)
latin=ImageFont.truetype(os.environ.get('LATIN_FONT','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),18)
def pts(el): return np.array([list(map(int,p.split(','))) for p in el.get('points').split()])
def rectified(im,line,sx,sy):
    p=pts(line.find('./{*}Coords')); b=pts(line.find('./{*}Baseline')); p=p*[sx,sy]; b=b*[sx,sy]; b=b[np.argsort(b[:,0])]; x0=max(0,int(p[:,0].min())); x1=min(im.width,int(p[:,0].max())+1)
    xs=np.arange(x0,x1); yb=np.interp(xs,b[:,0],b[:,1]); offs=p[:,1]-np.interp(p[:,0],b[:,0],b[:,1]); lo=int(np.floor(offs.min()))-3; hi=int(np.ceil(offs.max()))+4
    yy=np.rint(yb[None,:]+np.arange(lo,hi)[:,None]).astype(int).clip(0,im.height-1)
    arr=np.asarray(im); crop=arr[yy,xs[None,:]]
    return Image.fromarray(crop),x0,lo

def ruler(im):
    canvas=Image.new('RGB',(im.width,im.height+30),'white'); canvas.paste(im,(0,30)); d=ImageDraw.Draw(canvas)
    for i in range(0,im.width,100):
        x=im.width-1-i; d.line((x,20,x,29),fill='#999',width=1); d.text((max(0,x-3),0),str(i),font=latin,fill='black',anchor='rt')
    return canvas

def sheet(page,rows,filename):
    W=max(1200,max(im.width for _,im,t in rows)+70); H=sum(im.height+144 for _,im,t in rows)+45
    a=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(a); d.text((14,8),f'Serto reference | {page} | right-origin pixel ruler',font=latin,fill='black'); y=40
    for n,im,t in rows:
        d.text((12,y+7),f'L{n:02}',font=latin,fill='black'); a.paste(ruler(im),(W-10-im.width,y)); d.text((12,y+im.height+37),'Serto',font=latin,fill='black'); d.text((W-14,y+im.height+34),t,font=font,fill='black',anchor='rt',direction='rtl',language='syr-Syrj'); d.text((12,y+im.height+88),'Estrangela',font=latin,fill='black'); d.text((W-14,y+im.height+85),t,font=font,fill='black',anchor='rt',direction='rtl',language='syr-Syre'); y+=im.height+144
    a.save(filename)

index=[]; glyphs=collections.defaultdict(list); marks=collections.defaultdict(list)
for page,stem in SOURCES:
    path=OUT/'references'/page; path.mkdir(parents=True,exist_ok=True)
    im=Image.open(ROOT/(stem+'.jpg')).convert('RGB'); doc=ET.parse(ROOT/(stem+'.xml')); pg=doc.find('.//{*}Page'); sx=im.width/int(pg.get('imageWidth')); sy=im.height/int(pg.get('imageHeight'))
    shutil.copyfile(ROOT/(stem+'.xml'),path/'source.xml')
    lines=main_lines(pg,region_map[page]); rows=[]
    for n,l in enumerate(lines,1):
        t=l.find('./{*}TextEquiv/{*}Unicode').text or ''; iml,x0,lo=rectified(im,l,sx,sy); name=f'L{n:02}.png'; iml.save(path/name); ruler(iml).save(path/f'L{n:02}_ruler.png'); rel=f'references/{page}/{name}'; words=t.split(); record=dict(page=page,line=n,id=l.get('id'),image=rel,source=stem,text=t,words=words,custom=l.get('custom',''),width=iml.width,x_origin=x0,baseline_offset=lo); index.append(record); rows.append((n,iml,t))
        for w,token in enumerate(words,1):
            letters=[c for c in token if '\u0710'<=c<='\u072c' and U.category(c).startswith('L')]; nonjoin=set('ܐܕܗܘܙܨܪܬ')
            for i,c in enumerate(letters):
                prev=i>0 and letters[i-1] not in nonjoin; nxt=i+1<len(letters) and c not in nonjoin; form='medial' if prev and nxt else 'final' if prev else 'initial' if nxt else 'isolated'; glyphs[c].append(dict(page=page,line=n,word=w,token=token,letter=i+1,form=form,image=rel))
            for c in token:
                if U.category(c)[0] in 'MP' or c=='\u070f': marks[c].append(dict(page=page,line=n,word=w,token=token,image=rel))
    for k in range(0,len(rows),5): sheet(page,rows[k:k+5],path/f'sheet_{k//5+1}.png')
(OUT/'index.json').write_text(json.dumps(dict(version=manifest['atlas_version'],script='Serto',lines=index,graphemes=glyphs,marks=marks),ensure_ascii=False,indent=2))
print('lines',len(index),'tokens',sum(len(r['words']) for r in index),'graphemes',len(glyphs),'letter occurrences',sum(map(len,glyphs.values())),'marks',[(f'U+{ord(k):04X}',len(v)) for k,v in marks.items()])

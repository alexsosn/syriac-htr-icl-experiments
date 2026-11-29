"""Forced alignment for mark time windows. Coordinates are estimates, not verified mark boxes."""
import json,unicodedata as U,collections
from pathlib import Path
import numpy as np,torch,cv2
from PIL import Image,ImageDraw,ImageFont
from infer import Model,prep
from normalize import LETTERS
P=Path(__file__).parent; rows=json.loads((P/'lines.json').read_text());torch.set_num_threads(4)

def align(logp,target):
 ext=np.zeros(2*len(target)+1,dtype=int);ext[1::2]=target;T=len(logp);S=len(ext);dp=np.full(S,-np.inf);dp[0]=logp[0,0];dp[1]=logp[0,ext[1]];back=np.zeros((T,S),np.int8);valid=np.zeros(S,bool);valid[2:]=(ext[2:]!=0)&(ext[2:]!=ext[:-2]);
 for t in range(1,T):
  cand=np.stack([dp,np.r_[-np.inf,dp[:-1]],np.where(valid,np.r_[-np.inf,-np.inf,dp[:-2]],-np.inf)]);back[t]=cand.argmax(0);dp=cand.max(0)+logp[t,ext]
 s=S-1 if dp[-1]>=dp[-2] else S-2
 if not np.isfinite(dp[s]):return []
 path=[s]
 for t in range(T-1,0,-1):s-=int(back[t,s]);path.append(s)
 path=np.array(path[::-1]);return [np.flatnonzero(path==2*i+1) for i in range(len(target))]

if __name__=='__main__':
 ck=torch.load(P/'full_v6.pt',weights_only=True);v=ck['vocab'];m=Model(len(v));m.load_state_dict(ck['model']);m.eval();samples=[];groups=collections.defaultdict(list);rubrics=[]
 with torch.no_grad():
  for j in range(0,len(rows),24):
   batch=rows[j:j+24];z=m(torch.from_numpy(np.stack([prep(P/r['ink'],True) for r in batch]))[:,None]).numpy()
   for k,r in enumerate(batch):
    text=r['text'];logp=z[:,k];a=255-cv2.imread(str(P/r['ink']),0);yy,xx=np.where(a>0);left=max(0,xx.min()-2);right=min(a.shape[1],xx.max()+3);w=right-left
    rgb=cv2.imread(str(P/r['crop']));h,s,vv=cv2.split(cv2.cvtColor(rgb,cv2.COLOR_BGR2HSV));redpix=((h<8)|(h>170))&(s>120)&(vv>95)&(a>0);rf=float(redpix.sum()/max(1,(a>0).sum()));
    if rf>.08:rubrics.append(dict(line=r['id'],text=text,crop=r['crop'],red_fraction=rf))
    if not text:continue
    spans=align(logp,[v.index(c)+1 for c in text]);
    for i,(c,t) in enumerate(zip(text,spans)):
     if c in LETTERS+' ' or not len(t):continue
     peak=int(t[np.argmax(logp[t,v.index(c)+1])]);p=float(np.exp(logp[peak,v.index(c)+1]));center=right-(peak+.5)*w/len(logp);radius=max(5,w/len(logp)*3);rec=dict(mark=c,codepoint=f'U+{ord(c):04X}',line=r['id'],page=r['page'],index=i,text=text,crop=r['crop'],x0=max(0,int(center-radius)),x1=min(a.shape[1],int(center+radius+1)),score=p,red_fraction=rf);samples.append(rec);groups[c].append(rec)
 selected=[]
 for c,rs in sorted(groups.items()):
  chosen=[]
  for page in 'ABCDEFG':
   rr=[r for r in rs if r['page']==page];
   if rr:chosen.append(max(rr,key=lambda r:r['score']))
  selected+=chosen
 (P/'mark_alignment.json').write_text(json.dumps(dict(note='Approximate full-height CTC windows; scores uncalibrated; not manually verified.',candidates=samples,selected=selected,rubric_candidates=rubrics),ensure_ascii=False,indent=2));print('marks',len(samples),'selected',len(selected),'red lines',len(rubrics))
 font=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoSansSyriac-Regular.ttf',26);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
 for sheet,idx in enumerate(range(0,len(groups),5),1):
  marks=list(sorted(groups))[idx:idx+5];im=Image.new('RGB',(2530,45+len(marks)*125),'white');d=ImageDraw.Draw(im);d.text((12,8),'SMMJ 00036 | approximate mark alignment | full-height candidate windows',font=small,fill='black')
  for j,c in enumerate(marks):
   y=45+j*125;d.line((0,y,2180,y),fill='#cccccc');d.text((10,y+12),f'U+{ord(c):04X}',font=small,fill='black');d.text((10,y+36),('ܐ'+c if U.category(c).startswith('M') else c),font=font,fill='black')
   for n,r in enumerate([r for r in selected if r['mark']==c]):
    x=145+n*337;a=Image.open(P/r['crop']);sc=min(320/a.width,60/a.height);a=a.resize((int(a.width*sc),int(a.height*sc)));im.paste(a,(x,y+8));d.rectangle((x+r['x0']*sc,y+8,x+r['x1']*sc,y+8+a.height),outline='red',width=2);d.text((x,y+72),f"{r['line']} p={r['score']:.2f}",font=small,fill='black');d.text((x+320,y+91),r['text'],font=font,anchor='ra',direction='rtl',fill='black')
  im.save(P/f'mark_alignment_{sheet}.png')

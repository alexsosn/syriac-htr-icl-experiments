"""Visual evidence from frozen CTC: exact path-summed scores, approximate RTL anchors.
No external language model. Suggestions never modify the hypothesis.
"""
import argparse, json, math, unicodedata as U
from pathlib import Path
import cv2, numpy as np, torch
from ctc import Model, prep, norm, base, sha, greedy, beam, dist

def load(p):
    ck=torch.load(p,map_location='cpu',weights_only=True);v,bv=ck['vocab'],ck['base_vocab'];m=Model(len(v),len(bv));m.load_state_dict(ck['model']);m.eval();return m,(v,bv)
def logscore(z,t,v):
    t=norm(t)
    if any(c not in v for c in t): return None
    y=torch.tensor([v.index(c)+1 for c in t],dtype=torch.long)
    s=-float(torch.nn.functional.ctc_loss(z[:,None,:],y,torch.tensor([len(z)]),torch.tensor([len(y)]),reduction='sum'))
    return s if math.isfinite(s) else None

def anchors(z,t,v,width):
    """CTC Viterbi alignment; full-height windows, NOT ground-truth glyph boxes."""
    if not t or any(c not in v for c in t):return []
    target=[v.index(c)+1 for c in t];ext=np.zeros(2*len(target)+1,dtype=int);ext[1::2]=target;T=len(z);S=len(ext)
    dp=np.full(S,-np.inf);dp[0]=z[0,0];dp[1]=z[0,ext[1]];back=np.zeros((T,S),np.int8);valid=np.zeros(S,bool);valid[2:]=(ext[2:]!=0)&(ext[2:]!=ext[:-2])
    for i in range(1,T):
        cand=np.stack([dp,np.r_[-np.inf,dp[:-1]],np.where(valid,np.r_[-np.inf,-np.inf,dp[:-2]],-np.inf)]);back[i]=cand.argmax(0);dp=cand.max(0)+z[i,ext]
    s=S-1 if dp[-1]>=dp[-2] else S-2
    if not np.isfinite(dp[s]):return []
    path=[s]
    for i in range(T-1,0,-1):s-=int(back[i,s]);path.append(s)
    path=np.array(path[::-1]);out=[]
    for i,c in enumerate(t):
        ts=np.flatnonzero(path==2*i+1)
        if not len(ts):return []
        k=int(ts[np.argmax(z[ts,target[i]])]);p=float(np.exp(z[k,target[i]]));lo=max(0,(k-3)*width/T);hi=min(width,(k+4)*width/T)
        out.append(dict(index=i,char=c,codepoint=f'U+{ord(c):04X}',right_origin_start=round(lo,2),right_origin_end=round(hi,2),right_origin_peak=round((k+.5)*width/T,2),peak_score=p,peak_argmax=bool(z[k].argmax()==target[i])))
    return out

def verify(a):
    m,vs=load(a.model);lines=a.hypothesis.read_text().splitlines();images=sorted((p for p in a.strips.glob('L*.png') if p.stem[1:].isdigit()),key=lambda p:int(p.stem[1:]));out=[]
    if [int(p.stem[1:]) for p in images]!=list(range(1,len(lines)+1)):raise ValueError('Line correspondence mismatch')
    with torch.inference_mode():
        for p,t in zip(images,lines):
            width=cv2.imread(str(p)).shape[1];r={'line':int(p.stem[1:]),'image_sha256':sha(p),'proposal':t}
            zs=m(torch.from_numpy(prep(p))[None,None])
            for name,z,v,tt in zip(('full','base'),zs,vs,(norm(t),base(t))):
                z=z[:,0];cs=beam(z.numpy(),v); candidates=[dict(text=c['text'],log_score=logscore(z,c['text'],v)) for c in cs];candidates.sort(key=lambda c:c['log_score'] if c['log_score'] is not None else -math.inf,reverse=True)
                best=candidates[0];s=logscore(z,tt,v);delta=s-best['log_score'] if s is not None and best['log_score'] is not None else None
                r[name]=dict(candidates=candidates,proposal_score=s,delta_vs_beam_best=delta,requires_review=tt!=best['text'],anchors=anchors(z.numpy(),tt,v,width))
            out.append(r)
    with a.out.open('x') as f:json.dump(dict(mode='advisory_only',model_sha256=sha(a.model),hypothesis_sha256=sha(a.hypothesis),lines=out),f,ensure_ascii=False,indent=2,allow_nan=False)

def atlas(a):
    m,vs=load(a.model);rows=json.loads((a.atlas/'index.json').read_text())['lines'];ck=torch.load(a.model,weights_only=True);allowed=set(ck['training_pages']);rows=[r for r in rows if r['page'] in allowed];out=[];a.out.mkdir(parents=True,exist_ok=False)
    with torch.inference_mode():
        for r in rows:
            p=a.atlas/r['image'];im=cv2.imread(str(p));w=im.shape[1];zs=m(torch.from_numpy(prep(p))[None,None])
            for name,z,v,t in zip(('full','base'),zs,vs,(norm(r['text']),base(r['text']))):
                z=z[:,0];cer=dist(t,greedy(z,v))/max(1,len(t));
                if cer>.30:continue
                for item in anchors(z.numpy(),t,v,w):
                    c=item['char'];isletter=0x0710<=ord(c)<=0x072c and U.category(c).startswith('L')
                    if (name=='base' and not isletter) or (name=='full' and (isletter or c==' ')):continue
                    if item['peak_score']<.65 or not item['peak_argmax']:continue
                    lo=item['right_origin_start'];hi=item['right_origin_end'];x0=max(0,w-math.ceil(hi));x1=min(w,w-math.floor(lo));
                    if x1<=x0:continue
                    f=f"{r['page']}_L{r['line']:02}_{name}_{item['index']:03}.png";cv2.imwrite(str(a.out/f),im[:,x0:x1]);out.append(dict(**item,page=r['page'],line=r['line'],line_id=r['id'],line_fit_CER=cer,source=r['image'],crop=f,head=name))
    (a.out/'index.json').write_text(json.dumps(dict(note='Weak model-aligned windows; not verified glyph boxes. Scores uncalibrated.',model_sha256=sha(a.model),candidates=out),ensure_ascii=False,indent=2));print(json.dumps(dict(candidates=len(out),letters=sum(x['head']=='base' for x in out),marks=sum(x['head']=='full' for x in out),classes=len(set(x['char'] for x in out)))))

if __name__=='__main__':
    torch.set_num_threads(3);p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True);v=sub.add_parser('verify');v.add_argument('model',type=Path);v.add_argument('strips',type=Path);v.add_argument('hypothesis',type=Path);v.add_argument('out',type=Path);s=sub.add_parser('atlas');s.add_argument('model',type=Path);s.add_argument('atlas',type=Path);s.add_argument('out',type=Path);a=p.parse_args();(verify if a.cmd=='verify' else atlas)(a)

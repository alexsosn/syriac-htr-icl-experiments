"""Visual CTC adapted from SMMJ v6; no language model or external text."""
import argparse, hashlib, json, random, unicodedata as U
from collections import defaultdict
from pathlib import Path
import cv2, numpy as np, torch
from torch import nn

def norm(s): return ' '.join(U.normalize('NFC',s).split())
def base(s): return ' '.join(''.join(c for c in norm(s) if (0x0710<=ord(c)<=0x072c and U.category(c).startswith('L')) or c==' ').split())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def prep(p):
    rgb=cv2.imread(str(p)); gray=rgb.min(2)
    bg=cv2.morphologyEx(gray,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(31,31)))
    a=np.clip((bg.astype(np.float32)-gray-14)/105,0,1)
    return cv2.resize(a[:,::-1],(320,32),interpolation=cv2.INTER_AREA).astype(np.float32)
class Model(nn.Module):
    def __init__(self,n,nb):
        super().__init__(); layers=[]; prev=1
        for k,c in enumerate((16,24,40,48)):
            layers.extend([nn.Conv2d(prev,c,3,padding=1),nn.BatchNorm2d(c),nn.ReLU(),nn.MaxPool2d(2 if k==0 else (2,1))]);prev=c
        self.cnn=nn.Sequential(*layers);self.seq=nn.Sequential(nn.Conv1d(96,96,7,padding=3),nn.ReLU(),nn.Conv1d(96,96,7,padding=3),nn.ReLU())
        self.full=nn.Conv1d(96,n+1,1);self.base=nn.Conv1d(96,nb+1,1)
    def forward(self,x):
        h=self.seq(self.cnn(x).flatten(1,2));return tuple(f(h).log_softmax(1).permute(2,0,1) for f in (self.full,self.base))
def greedy(z,v):
    seq=z.argmax(-1).tolist();return norm(''.join(v[c-1] for i,c in enumerate(seq) if c and (i==0 or c!=seq[i-1])))
def beam(z,v,width=16,k=5):
    neg=float('-inf'); bs={(): (0.,neg)}
    for frame in z:
        nx=defaultdict(lambda:[neg,neg])
        for p,(b,n) in bs.items():
            total=np.logaddexp(b,n);nx[p][0]=np.logaddexp(nx[p][0],total+frame[0])
            for c in np.argsort(frame)[-min(len(frame),12):]:
                c=int(c)
                if not c:continue
                q=p+(c,)
                if p and p[-1]==c:
                    nx[p][1]=np.logaddexp(nx[p][1],n+frame[c]);nx[q][1]=np.logaddexp(nx[q][1],b+frame[c])
                else:nx[q][1]=np.logaddexp(nx[q][1],total+frame[c])
        bs=dict(sorted(nx.items(),key=lambda x:np.logaddexp(*x[1]),reverse=True)[:width])
    out=[];seen=set()
    for p,s in sorted(bs.items(),key=lambda x:np.logaddexp(*x[1]),reverse=True):
        t=norm(''.join(v[c-1] for c in p))
        if t not in seen:out.append({'text':t,'log_score':float(np.logaddexp(*s))});seen.add(t)
        if len(out)==k:break
    return out
def dist(a,b):
    d=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        p,d=d,[i]
        for j,y in enumerate(b,1):d.append(min(d[-1]+1,p[j]+1,p[j-1]+(x!=y)))
    return d[-1]
def score(a,b):
    a,b=norm(' '.join(a)),norm(' '.join(b));c=dist(a,b);w=dist(a.split(),b.split());return dict(char_errors=c,chars=len(a),word_errors=w,words=len(a.split()),CER=100*c/len(a),WER=100*w/len(a.split()))
def train(a):
    root=a.atlas; rows=json.loads((root/'index.json').read_text())['lines']; ids=[i for i,r in enumerate(rows) if r['page']!=a.hold_page];held=[i for i in range(len(rows)) if i not in ids]
    if a.hold_page and not held:raise ValueError('Unknown held page')
    texts=[norm(r['text']) for r in rows]; bases=list(map(base,texts));v=''.join(sorted(set(''.join(texts[i] for i in ids))));bv=''.join(sorted(set(''.join(bases[i] for i in ids))))
    X=torch.from_numpy(np.stack([prep(root/r['image']) for r in rows]))[:,None];m=Model(len(v),len(bv));opt=torch.optim.AdamW(m.parameters(),lr=.001);loss=nn.CTCLoss(); hist=[]
    def target(z,tt,v,ii):
        y=[torch.tensor([v.index(c)+1 for c in tt[i]],dtype=torch.long) for i in ii];return loss(z,torch.cat(y),torch.full((len(ii),),z.size(0),dtype=torch.long),torch.tensor([len(t) for t in y]))
    def predict(ii):
        m.eval();out=[[],[]]
        with torch.no_grad():
            for j in range(0,len(ii),16):
                for h,(z,vv) in enumerate(zip(m(X[ii[j:j+16]]),(v,bv))):out[h]+=[greedy(t,vv) for t in z.transpose(0,1)]
        return out
    for ep in range(1,a.epochs+1):
        m.train();random.shuffle(ids);ls=[]
        for j in range(0,len(ids),16):
            ii=ids[j:j+16];x=torch.roll(X[ii],(random.randint(-1,1),random.randint(-2,2)),dims=(2,3));z,b=m(x);l=target(z,texts,v,ii)+.35*target(b,bases,bv,ii)
            if not torch.isfinite(l):raise ValueError('Nonfinite loss')
            opt.zero_grad();l.backward();nn.utils.clip_grad_norm_(m.parameters(),5);opt.step();ls.append(float(l.detach()))
        if ep==1 or ep%10==0 or ep==a.epochs:
            h=predict(ids);r=dict(epoch=ep,loss=float(np.mean(ls)),fit_full=score([texts[i] for i in ids],h[0]));hist.append(r);print(json.dumps(r),flush=True)
    a.out.mkdir(parents=True,exist_ok=False);ck=a.out/'model.pt';torch.save(dict(model=m.state_dict(),vocab=v,base_vocab=bv,training_pages=sorted(set(rows[i]['page'] for i in ids)),epochs=a.epochs),ck)
    report=dict(training_lines=len(ids),held_page=a.hold_page,held_lines=len(held),epochs=a.epochs,history=hist,checkpoint_sha256=sha(ck),index_sha256=sha(root/'index.json'),held_geometry='gold line crops; retrospective only',fit_scope='in-sample')
    if held:
        h=predict(held);report['held_full']=score([texts[i] for i in held],h[0]);report['held_base_letters']=score([bases[i] for i in held],h[1]);report['held_full_letters']=score([bases[i] for i in held],list(map(base,h[0])));(a.out/'held_predictions.json').write_text(json.dumps([dict(line=rows[i]['line'],full=x,base=y) for i,x,y in zip(held,*h)],ensure_ascii=False,indent=2))
    (a.out/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='history'}),flush=True)
def infer(a):
    ck=torch.load(a.model,map_location='cpu',weights_only=True);v,bv=ck['vocab'],ck['base_vocab'];m=Model(len(v),len(bv));m.load_state_dict(ck['model']);m.eval();out=[]
    with torch.inference_mode():
        for p in sorted(a.strips.glob('L*.png')):
            if not p.stem[1:].isdigit():continue
            z=m(torch.from_numpy(prep(p))[None,None]);r={'line':int(p.stem[1:]),'image_sha256':sha(p)}
            for name,logp,vv in zip(('full','base'),z,(v,bv)):
                r[name]={'greedy':greedy(logp[:,0],vv),'beam':beam(logp[:,0].numpy(),vv)}
            out.append(r)
    if not out:raise ValueError('No line strips')
    with a.out.open('x') as f:json.dump(dict(model_sha256=sha(a.model),lines=out),f,ensure_ascii=False,indent=2)
if __name__=='__main__':
    torch.set_num_threads(3);torch.manual_seed(47);random.seed(47);p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True);t=sub.add_parser('train');t.add_argument('atlas',type=Path);t.add_argument('out',type=Path);t.add_argument('--epochs',type=int,default=60);t.add_argument('--hold-page');i=sub.add_parser('infer');i.add_argument('model',type=Path);i.add_argument('strips',type=Path);i.add_argument('out',type=Path);a=p.parse_args();(train if a.cmd=='train' else infer)(a)

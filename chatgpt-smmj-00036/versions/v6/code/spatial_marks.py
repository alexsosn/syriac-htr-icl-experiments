"""Visual suffix classifier: native-resolution patches anchored by base CTC Viterbi.
All coordinates are weak labels, not manually verified glyph boxes. No external text.
Reference-free use: python spatial_marks.py apply --model ... --aligner ... --hypotheses ... --line-dir ... --output ...
"""
import argparse, json, random, math, collections, unicodedata as U
from pathlib import Path
import cv2, numpy as np, torch
from torch import nn
from rapidfuzz.distance import Levenshtein as L
from infer import Model,prep
from normalize import normalize,base,LETTERS
P=Path(__file__).parent
BV=' '+LETTERS

def align(logp,target):
 if not target:return []
 ext=np.zeros(2*len(target)+1,dtype=int);ext[1::2]=target;T=len(logp);S=len(ext)
 dp=np.full(S,-np.inf);dp[0]=logp[0,0];dp[1]=logp[0,ext[1]];back=np.zeros((T,S),np.int8);valid=np.zeros(S,bool);valid[2:]=(ext[2:]!=0)&(ext[2:]!=ext[:-2])
 for t in range(1,T):
  cand=np.stack([dp,np.r_[-np.inf,dp[:-1]],np.where(valid,np.r_[-np.inf,-np.inf,dp[:-2]],-np.inf)])
  back[t]=cand.argmax(0);dp=cand.max(0)+logp[t,ext]
 s=S-1 if dp[-1]>=dp[-2] else S-2
 if not np.isfinite(dp[s]):return []
 path=[s]
 for t in range(T-1,0,-1):s-=int(back[t,s]);path.append(s)
 path=np.array(path[::-1]);return [np.flatnonzero(path==2*i+1) for i in range(len(target))]

def split(text):
 text=normalize(text); b=''; suff=['']
 for c in text:
  if c in BV:b+=c;suff.append('')
  else:suff[-1]+=c
 if b!=base(text) or not b:return None
 return b,suff

def assemble(b,s):return normalize(s[0]+''.join(c+t for c,t in zip(b,s[1:])))

def load_align(path):
 ck=torch.load(path,weights_only=True,map_location='cpu');v=ck['vocab'];m=Model(len(v));m.load_state_dict(ck['model']);m.eval();assert v==BV;return m

def features(path,text,model):
 parsed=split(text)
 if parsed is None:return None
 b,s=parsed; a=255-cv2.imread(str(path),0);yy,xx=np.where(a>0)
 if not len(xx):return None
 left=max(0,xx.min()-2);right=min(a.shape[1],xx.max()+3);a=a[:,left:right][:,::-1].copy()
 with torch.inference_mode(): z=model(torch.from_numpy(prep(path,True))[None,None])[:,0].numpy()
 spans=align(z,[BV.index(c)+1 for c in b]);
 if len(spans)!=len(b) or any(not len(t) for t in spans):return None
 peaks=np.array([t[np.argmax(z[t,BV.index(c)+1])] for t,c in zip(spans,b)]);confidence=np.array([np.exp(z[t,BV.index(c)+1]) for t,c in zip(peaks,b)])
 # Native image scale normalized by line height, not fixed 256x32; horizontal context at both anchors.
 w=max(1,round(a.shape[1]*48/a.shape[0])); img=cv2.resize(a,(w,48),interpolation=cv2.INTER_LINEAR)
 centers=(peaks+.5)*w/len(z); bounds=(centers[:-1]+centers[1:])/2
 gap=np.median(np.diff(centers)) if len(centers)>1 else 12
 centers=np.r_[max(0,centers[0]-gap*.65),centers];bounds=np.r_[centers[0],bounds,min(w-1,centers[-1]+gap*.65)]
 padded=np.pad(img,((0,0),(24,24)))
 def patch(x):i=int(round(x));return padded[:,i:i+48]
 X=np.stack([np.stack([patch(c),patch(d)]) for c,d in zip(centers,bounds)])
 conf=np.r_[confidence[0],confidence];return b,s,X,conf,centers/w

class MarkNet(nn.Module):
 def __init__(self,n):
  super().__init__();self.net=nn.Sequential(nn.Conv2d(2,12,3,padding=1),nn.BatchNorm2d(12),nn.ReLU(),nn.MaxPool2d(2),nn.Conv2d(12,24,3,padding=1),nn.BatchNorm2d(24),nn.ReLU(),nn.MaxPool2d(2),nn.Conv2d(24,32,3,padding=1),nn.ReLU(),nn.AdaptiveAvgPool2d((6,6)),nn.Flatten(),nn.Linear(1152,96),nn.ReLU(),nn.Dropout(.15),nn.Linear(96,n))
 def forward(self,x):return self.net(x)

def dataset(rows,aligner):
 xs=[];ys=[];meta=[];skipped=[]
 for r in rows:
  f=features(P/r['ink'],r['text'],aligner)
  if f is None:skipped.append(r['id']);continue
  b,s,x,conf,centers=f
  # Reject unreliable weak anchor labels (retain low confidence in inference for diagnostics).
  for i,t in enumerate(s):
   if conf[i]<.35:continue
   xs.append(x[i]);ys.append(t);meta.append((r['id'],i,float(conf[i]),float(centers[i])))
 return np.stack(xs),ys,meta,skipped

def train(rows,aligner,output,epochs=10):
 torch.manual_seed(47);random.seed(47);np.random.seed(47)
 x,y,meta,skip=dataset(rows,aligner);counts=collections.Counter(y);labels=['']+sorted(k for k in counts if k);Y=torch.tensor([labels.index(t) for t in y]);X=torch.from_numpy(x);model=MarkNet(len(labels));opt=torch.optim.AdamW(model.parameters(),lr=.001);pos=np.flatnonzero(Y.numpy()!=0);neg=np.flatnonzero(Y.numpy()==0);history=[]
 weights=torch.tensor([1. if not t else min(3.,math.sqrt(max(counts.values())/max(1,counts[t]))/10) for t in labels]);weights[0]=1
 for ep in range(epochs):
  # Retain all rare positive anchors, sample 4x as many negative anchors each epoch.
  inds=np.r_[pos,np.random.choice(neg,min(len(neg),4*len(pos)),replace=False)];np.random.shuffle(inds);model.train();ls=[]
  for j in range(0,len(inds),96):
   ii=inds[j:j+96]; z=model(torch.roll(X[ii].float()/255,(random.randint(-1,1),random.randint(-1,1)),dims=(2,3)));loss=nn.functional.cross_entropy(z,Y[ii],weight=weights);opt.zero_grad();loss.backward();opt.step();ls.append(float(loss.detach()))
  history.append(float(np.mean(ls)));print('mark fit',output.name,ep+1,history[-1],flush=True)
 torch.save({'model':model.state_dict(),'labels':labels,'training_pages':sorted(set(r['page'] for r in rows)),'training_rows':len(rows),'anchors':len(y),'label_counts':dict(counts),'skipped_lines':skip,'loss':history},output)
 return model.eval(),labels,dict(rows=len(rows),anchors=len(y),positive=len(pos),labels=counts,skipped=skip,loss=history)

def proposals(path,text,aligner,model,labels):
 f=features(path,text,aligner)
 if f is None:return None
 b,s,x,conf,centers=f
 with torch.inference_mode(): probs=model(torch.from_numpy(x).float()/255).softmax(1).numpy()
 return b,s,probs,conf,centers

def apply(p,labels,threshold,margin,anchor_min=.35):
 if p is None:return None,[]
 b,s,probs,conf,centers=p; out=s.copy();changes=[]
 for i,(old,pr,c,x) in enumerate(zip(s,probs,conf,centers)):
  best=int(pr.argmax());new=labels[best];oldp=float(pr[labels.index(old)]) if old in labels else 0.
  if old==new or old not in labels or c<anchor_min:continue
  if pr[best]>=threshold and pr[best]-oldp>=margin:
   # Forbid combining marks on virtual start and spaces.
   if (i==0 or b[i-1]==' ') and any(U.category(k).startswith('M') for k in new):continue
   out[i]=new;changes.append(dict(anchor=i,old=old,new=new,prob=float(pr[best]),previous_prob=oldp,anchor_confidence=float(c),x_relative_rtl=float(x)))
 result=assemble(b,out)
 if base(result)!=b:return assemble(b,s),[]
 return result,changes

def metrics(ref,hyp):
 out={}
 for mode in ('full','no_marks','letters'):
  a=[normalize(x,mode) for x in ref];b=[normalize(x,mode) for x in hyp]
  n=sum(map(len,a));nw=sum(len(x.split()) for x in a);e=sum(L.distance(x,y) for x,y in zip(a,b));w=sum(L.distance(x.split(),y.split()) for x,y in zip(a,b));out[mode]=dict(CER=e/n,WER=w/nw,char_errors=e,word_errors=w,chars=n,words=nw,exact=sum(x==y for x,y in zip(a,b)))
 return out

def frozen(folder,refrows,aligner,model,labels):
 h=json.loads((folder/'hybrid.json').read_text());refmap={r['id']:r['text'] for r in refrows};ref=[refmap[r['line']] for r in h];seed=[r['text'] for r in h];ps=[proposals(folder/'lines'/f"{r['line']}_ink.png",r['text'],aligner,model,labels) for r in h];return h,ref,seed,ps

def evaluate(f,labels,t,m):
 h,ref,seed,ps=f; outs=[apply(p,labels,t,m) if p is not None else (s,[]) for p,s in zip(ps,seed)];return metrics(ref,[o[0] for o in outs]),outs

def main():
 p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
 q=sub.add_parser('experiment');q.add_argument('--frozen-f',type=Path,required=True);q.add_argument('--frozen-g',type=Path,required=True);q.add_argument('--epochs',type=int,default=10)
 q=sub.add_parser('production');q.add_argument('--epochs',type=int,default=10)
 q=sub.add_parser('apply');q.add_argument('--model',type=Path,required=True);q.add_argument('--aligner',type=Path,required=True);q.add_argument('--hypotheses',type=Path,required=True);q.add_argument('--line-dir',type=Path,required=True);q.add_argument('--output',type=Path,required=True);q.add_argument('--threshold',type=float,default=.95);q.add_argument('--margin',type=float,default=.5)
 a=p.parse_args();torch.set_num_threads(3)
 if a.command=='apply':
  ck=torch.load(a.model,weights_only=True);labels=ck['labels'];m=MarkNet(len(labels));m.load_state_dict(ck['model']);m.eval();al=load_align(a.aligner);rs=json.loads(a.hypotheses.read_text());out=[]
  for r in rs:
   pr=proposals(a.line_dir/f"{r['line']}_ink.png",r['text'],al,m,labels);suggested,changes=apply(pr,labels,a.threshold,a.margin) if pr is not None else (r['text'],[]);out.append(dict(line=r['line'],text=r['text'],suggested=suggested,changes=changes,advisory_only=True))
  if a.output.exists():raise FileExistsError(a.output)
  a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2));return
 rows=json.loads((P/'lines.json').read_text())
 if a.command=='production':
  al=load_align(P/'base_v6.pt');m,labels,info=train(rows,al,P/'spatial_marks_v6.pt',a.epochs);(P/'spatial_marks_v6_fit.json').write_text(json.dumps(info,ensure_ascii=False,indent=2));return
 al=load_align(P/'base_v5.pt');m,labels,info=train([r for r in rows if r['page'] in 'ABCDE'],al,P/'spatial_marks_abcde.pt',a.epochs)
 F=frozen(a.frozen_f,rows,al,m,labels);baseF=metrics(F[1],F[2]);grid=[]
 # Include no-op baseline; choose minimum full character error, then full word error, then fewer changes.
 for t in (.5,.65,.8,.9,.95,1.01):
  for margin in (.2,.5,.75):
   met,outs=evaluate(F,labels,t,margin);grid.append(dict(threshold=t,margin=margin,metrics=met,changes=sum(len(x[1]) for x in outs)))
 best=min(grid,key=lambda x:(x['metrics']['full']['char_errors'],x['metrics']['full']['word_errors'],x['changes']));print('F selected',best,flush=True)
 G=frozen(a.frozen_g,rows,al,m,labels);met,outs=evaluate(G,labels,best['threshold'],best['margin']);report=dict(protocol='retrospective: A-E classifier, F calibration, G test; frozen v5 alignment model trained A-F; automatic crops and frozen hybrid seeds for F/G; G excluded from classifier, aligner and tuning',training=info,calibration_baseline=baseF,calibration_grid=grid,selected=best,test_baseline=metrics(G[1],G[2]),test=met,test_changes=sum(len(x[1]) for x in outs),test_skipped=sum(p is None for p in G[3]));(P/'spatial_marks_ablation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));(P/'spatial_marks_G_predictions.json').write_text(json.dumps([dict(line=r['line'],seed=r['text'],suggested=o[0],changes=o[1]) for r,o in zip(G[0],outs)],ensure_ascii=False,indent=2));print('G result',report['test_baseline']['full'],met['full'],report['test_changes'],flush=True)
if __name__=='__main__':main()

import json, random
from pathlib import Path
import numpy as np, torch
from torch import nn
from infer import Model, prep
from normalize import normalize,base,LETTERS
from rapidfuzz.distance import Levenshtein as L
P=Path(__file__).parent
rows=json.loads((P/'lines.json').read_text()); torch.set_num_threads(4);torch.manual_seed(47);random.seed(47)
X=torch.from_numpy(np.stack([prep(P/r['ink'],True) for r in rows]))[:,None]
class Multi(Model):
 def __init__(self,n,nb):
  super().__init__(n);self.letters=nn.Conv1d(96,nb+1,1)
 def both(self,x):
  h=self.seq[:-1](self.cnn(x).flatten(1,2));return self.seq[-1](h).log_softmax(1).permute(2,0,1),self.letters(h).log_softmax(1).permute(2,0,1)
def decode(z,v):
 return [normalize(''.join(v[c-1] for j,c in enumerate(s) if c and (j==0 or c!=s[j-1]))) for s in z.argmax(-1).T.tolist()]
def metric(ids,hyps):
 out={}
 for mode in ('full','no_marks','letters'):
  a=[normalize(rows[i]['text'],mode) for i in ids];b=[normalize(h,mode) for h in hyps];e=sum(L.distance(x,y) for x,y in zip(a,b));w=sum(L.distance(x.split(),y.split()) for x,y in zip(a,b));n=sum(map(len,a));nw=sum(len(x.split()) for x in a);out[mode]=dict(CER=e/n,WER=w/nw,chars=n,words=nw,char_errors=e,word_errors=w,exact_lines=sum(x==y for x,y in zip(a,b)))
 return out
def predict(m,ids,v):
 m.eval();h=[]
 with torch.no_grad():
  for j in range(0,len(ids),32):h+=decode(m(X[ids[j:j+32]]),v)
 return h
def init(v,bv):
 ck=torch.load(P/'full_v5.pt',weights_only=True);m=Multi(len(v),len(bv));sd=m.state_dict()
 for k,t in ck['model'].items():
  if k not in ('seq.4.weight','seq.4.bias'):sd[k]=t.clone()
  else:
   sd[k].zero_() if k.endswith('weight') else sd[k].fill_(-3.)
   for j,c in enumerate('\0'+ck['vocab']):sd[k][('\0'+v).index(c)]=t[j]
 for k,t in ck['aux_head'].items():sd['letters.'+k]=t.clone()
 m.load_state_dict(sd);return m
def train(m,ids,v,bv,epochs,aux,eval_ids,tag):
 Y=[torch.tensor([v.index(c)+1 for c in r['text']],dtype=torch.long) if all(c in v for c in r['text']) else None for r in rows]; B=[torch.tensor([bv.index(c)+1 for c in base(r['text'])],dtype=torch.long) for r in rows]; opt=torch.optim.AdamW(m.parameters(),lr=.00015);lossfn=nn.CTCLoss(zero_infinity=False);hist=[];best=(float('inf'),float('inf'))
 def loss(z,ys,ii):return lossfn(z,torch.cat([ys[i] for i in ii]),torch.full((len(ii),),z.size(0),dtype=torch.long),torch.tensor([len(ys[i]) for i in ii]))
 for ep in range(1,epochs+1):
  m.train();random.shuffle(ids);ls=[]
  for j in range(0,len(ids),24):
   ii=ids[j:j+24]; x=torch.roll(X[ii],(random.randint(-1,1),random.randint(-2,2)),dims=(2,3)); z,b=m.both(x);l=loss(z,Y,ii)+aux*loss(b,B,ii);assert torch.isfinite(l);opt.zero_grad();l.backward();nn.utils.clip_grad_norm_(m.parameters(),5);opt.step();ls.append(l.item())
  if True:
   h=predict(m,eval_ids,v);met=metric(eval_ids,h);hist.append(dict(epoch=ep,loss=float(np.mean(ls)),metrics=met));print(tag,ep,met['full'],flush=True)
   (P/f'{tag}_report.json').write_text(json.dumps(hist,indent=2));key=(met['full']['CER'],met['full']['WER'])
   if key<best:
    best=key;torch.save(dict(model={k:t for k,t in m.state_dict().items() if not k.startswith('letters.')},aux_head=m.letters.state_dict(),vocab=v,base_vocab=bv,training_pages='ABCDEFG',training_lines=len(ids),epoch=ep),P/f'{tag}.pt')
 return m
if __name__=='__main__':
 bv=' '+LETTERS;old=torch.load(P/'full_v5.pt',weights_only=True);v=old['vocab']+''.join(sorted(set(''.join(r['text'] for r in rows))-set(old['vocab'])));ids=list(range(len(rows))); assert len(rows)==927 and '\u0724' not in v and '\u073f' in v
 m=init(v,bv);h=predict(m,ids,v);(P/'initial_fit_v6.json').write_text(json.dumps(metric(ids,h),indent=2)); print('initial fit (mixed seen/unseen)',metric(ids,h)['full'],flush=True)
 train(m,ids.copy(),v,bv,12,.35,ids,'full_v6')
 ck=torch.load(P/'full_v6.pt',weights_only=True);sd=ck['model'].copy();sd['seq.4.weight']=ck['aux_head']['weight'];sd['seq.4.bias']=ck['aux_head']['bias'];torch.save(dict(model=sd,vocab=bv,kind='auxiliary base head exported from full_v6',training_pages='ABCDEFG',training_lines=len(ids)),P/'base_v6.pt')
 m.load_state_dict(ck['model']|{'letters.'+k:t for k,t in ck['aux_head'].items()});h=predict(m,ids,v);(P/'fit_predictions_v6.json').write_text(json.dumps([dict(line=r['id'],hypothesis=t) for r,t in zip(rows,h)],ensure_ascii=False,indent=2))

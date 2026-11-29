import json, random
from pathlib import Path
import numpy as np, torch
from torch import nn
from infer import Model, prep
from normalize import normalize,base,LETTERS
P=Path(__file__).parent
rows=json.loads((P/'lines.json').read_text()); torch.set_num_threads(4); torch.manual_seed(47); random.seed(47); np.random.seed(47)
X=torch.from_numpy(np.stack([prep(P/r['ink'],True) for r in rows]))[:,None]
base_vocab=' '+LETTERS
full_vocab=base_vocab+''.join(sorted(set(''.join(r['text'] for r in rows))-set(base_vocab)))
def edit(a,b):
 p=list(range(len(b)+1))
 for i,x in enumerate(a,1):
  q=[i]
  for j,y in enumerate(b,1):q.append(min(q[-1]+1,p[j]+1,p[j-1]+(x!=y)))
  p=q
 return p[-1]
def decode(z,vocab):
 return [' '.join(''.join(vocab[c-1] for j,c in enumerate(seq) if c and (j==0 or c!=seq[j-1])).split()) for seq in z.argmax(-1).T.tolist()]
def metrics(ref,hyp):
 out={}
 for mode in ('full','no_marks','letters'):
  a=[normalize(t,mode) for t in ref];b=[normalize(t,mode) for t in hyp]; n=sum(map(len,a));w=sum(len(t.split()) for t in a);e=sum(edit(x,y) for x,y in zip(a,b));we=sum(edit(x.split(),y.split()) for x,y in zip(a,b));out[mode]=dict(CER=e/n,WER=we/w,char_errors=e,chars=n,word_errors=we,words=w,exact_lines=sum(x==y for x,y in zip(a,b)))
 return out
def predict(model,ids,vocab):
 model.eval(); h=[]
 with torch.no_grad():
  for i in range(0,len(ids),32): h.extend(decode(model(X[ids[i:i+32]]),vocab))
 return h
def run(kind,vocab,epochs,checkpoint):
 targets=[base(r['text']) if kind=='base' else r['text'] for r in rows]; chars={c:i+1 for i,c in enumerate(vocab)}; Y=[torch.tensor([chars[c] for c in t],dtype=torch.long) for t in targets]
 ids=[i for i,t in enumerate(targets) if t]; old=torch.load(checkpoint,weights_only=True,map_location='cpu'); model=Model(len(vocab));state=model.state_dict()
 for k,v in old['model'].items():
  if k not in ('seq.4.weight','seq.4.bias'):state[k]=v.clone()
  else:
   if k.endswith('bias'):state[k].fill_(-3.)
   else:state[k].zero_()
   for i,c in enumerate('\0'+old['vocab']): state[k][('\0'+vocab).index(c)]=v[i]
 model.load_state_dict(state);opt=torch.optim.AdamW(model.parameters(),lr=.0009);lossfn=nn.CTCLoss(zero_infinity=False); hist=[]
 for ep in range(1,epochs+1):
  model.train(); random.shuffle(ids); losses=[]
  for j in range(0,len(ids),24):
   ii=ids[j:j+24]; x=torch.roll(X[ii],(random.randint(-1,1),random.randint(-3,3)),dims=(2,3)); z=model(x); y=torch.cat([Y[i] for i in ii]); lengths=torch.tensor([len(Y[i]) for i in ii]); loss=lossfn(z,y,torch.full((len(ii),),z.size(0),dtype=torch.long),lengths); assert torch.isfinite(loss);opt.zero_grad();loss.backward();nn.utils.clip_grad_norm_(model.parameters(),5);opt.step();losses.append(loss.item())
  if ep==1 or ep%3==0 or ep==epochs:
   h=predict(model,list(range(len(rows))),vocab);m=metrics([r['text'] for r in rows],h);hist.append(dict(epoch=ep,loss=float(np.mean(losses)),metrics=m));print(kind,ep,round(np.mean(losses),3),round(m['letters' if kind=='base' else 'full']['CER'],4),flush=True)
   torch.save(dict(model=model.state_dict(),vocab=vocab,training_pages='ABCD',training_lines=len(ids),normalization='U+0724 -> U+0723, NFC',epoch=ep),P/f'ctc_{kind}_abcd.pt')
   (P/f'{kind}_report.json').write_text(json.dumps(dict(vocab=vocab,training_lines=len(ids),history=hist,fit=m,fit_predictions=[dict(line=r['id'],reference=r['text'],hypothesis=t) for r,t in zip(rows,h)]),ensure_ascii=False,indent=2))
if __name__=='__main__':
 run('base',base_vocab,9,P/'initial_abc.pt');run('full',full_vocab,24,P/'ctc_base_abcd.pt')

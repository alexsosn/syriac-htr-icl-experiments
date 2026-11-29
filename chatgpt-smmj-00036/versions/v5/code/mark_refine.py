"""Constrained visual rescoring of diacritics, punctuation and abbreviations."""
import argparse,json,unicodedata as U, math
from pathlib import Path
import torch
from rapidfuzz.distance import Levenshtein as L
from infer import Model,prep
from normalize import normalize,base,LETTERS
P=Path(__file__).parent
PENALTIES=(0.,1.,2.,4.,8.,16.)
def neighbors(text,vocab):
 marks=[c for c in vocab if c not in LETTERS+' ']; out=set()
 for i,c in enumerate(text):
  if c in marks:out.add(normalize(text[:i]+text[i+1:]))
 for i in range(len(text)+1):
  prev=text[i-1] if i else ''; nxt=text[i] if i<len(text) else ''
  for c in marks:
   if c=='\u070f': ok=bool(nxt) and nxt in LETTERS
   elif U.category(c).startswith('M'):ok=bool(prev) and (prev in LETTERS or U.category(prev).startswith('M')) and c!=prev
   else:ok=bool(prev) and (prev in LETTERS or U.category(prev).startswith('M')) and (not nxt or nxt==' ')
   if ok:out.add(normalize(text[:i]+c+text[i:]))
 return {x for x in out if x!=text and base(x)==base(text)}
def scores(z,texts,vocab):
 enc={c:i+1 for i,c in enumerate(vocab)}; out={}; valid=[s for s in texts if all(c in enc for c in s)]
 for start in range(0,len(valid),128):
  ts=valid[start:start+128]; n=len(ts); ys=[torch.tensor([enc[c] for c in s],dtype=torch.long) for s in ts]; lens=torch.tensor([len(y) for y in ys]); y=torch.cat(ys)
  v=-torch.nn.functional.ctc_loss(z[:,None,:].expand(-1,n,-1).contiguous(),y,torch.full((n,),len(z),dtype=torch.long),lens,reduction='none',zero_infinity=False)
  out.update(zip(ts,map(float,v)))
 out.update((s,float('-inf')) for s in texts if s not in out);return out

def refine(z,seed,vocab,penalties=PENALTIES,rounds=2):
 seed=normalize(seed)
 if any(c not in vocab for c in seed): return {'seed':seed,'status':'out_of_vocabulary','choices':{str(p):seed for p in penalties},'candidates':[]}
 cache=scores(z,[seed],vocab); frontier={seed}; seen=set()
 for i in range(rounds):
  new=set().union(*(neighbors(t,vocab) for t in frontier))-cache.keys()
  cache.update(scores(z,sorted(new),vocab)); seen|=frontier; frontier=set()
  for p in penalties:
   frontier.add(min(cache,key=lambda t:(-(cache[t]-p*L.distance(seed,t)),L.distance(seed,t),t)))
  frontier-=seen
  if not frontier:break
 choices={str(p):min(cache,key=lambda t:(-(cache[t]-p*L.distance(seed,t)),L.distance(seed,t),t)) for p in penalties}
 assert all(base(t)==base(seed) for t in choices.values())
 return {'seed':seed,'status':'ok','choices':choices,'candidates_scored':len(cache),'candidates':[{'text':t,'ctc_score':cache[t],'edits':L.distance(seed,t)} for t in sorted(set(choices.values())|{seed}) if math.isfinite(cache[t])]}
def load_model(path):
 ck=torch.load(path,map_location='cpu',weights_only=True);v=ck['vocab'];m=Model(len(v));m.load_state_dict(ck['model']);m.eval();return m,v
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('image',type=Path);p.add_argument('--seed',required=True);p.add_argument('--model',type=Path,default=P/'full_v5.pt');p.add_argument('--binary',action='store_true');p.add_argument('--penalty',type=float,default=4);a=p.parse_args();torch.set_num_threads(4);m,v=load_model(a.model)
 with torch.inference_mode(): z=m(torch.from_numpy(prep(a.image,a.binary))[None,None])[:,0];print(json.dumps(refine(z,a.seed,v,(a.penalty,)),ensure_ascii=False,indent=2,allow_nan=False))

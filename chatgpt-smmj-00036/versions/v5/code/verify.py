"""Visual support for proposed full diplomatic readings; no language model or reference needed."""
import argparse,json,math
from pathlib import Path
import torch,numpy as np
from infer import Model,prep,beam_search
from normalize import normalize
from rapidfuzz.distance import Levenshtein as L

def score(logp,text,vocab):
 text=normalize(text)
 if any(c not in vocab for c in text):return float('-inf')
 y=torch.tensor([vocab.index(c)+1 for c in text],dtype=torch.long)
 return -float(torch.nn.functional.ctc_loss(logp[:,None,:],y,torch.tensor([len(logp)]),torch.tensor([len(y)]),reduction='sum'))

def check(logp,vocab,proposed=None):
 beams=beam_search(logp.numpy(),vocab,32,8)
 for b in beams:b['exact_ctc_log_score']=score(logp,b['text'],vocab)
 beams.sort(key=lambda b:b['exact_ctc_log_score'],reverse=True)
 best=beams[0];res={'visual_best':best,'candidates':beams}
 if proposed is not None:
  proposed=normalize(proposed);s=score(logp,proposed,vocab);d=s-best['exact_ctc_log_score'];res['proposal']={'text':proposed,'exact_ctc_log_score':s if math.isfinite(s) else None,'delta_vs_best':d if math.isfinite(d) else None,'edit_distance':L.distance(best['text'],proposed),'requires_visual_review':proposed!=best['text']}
 return res
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('image',type=Path);p.add_argument('--binary',action='store_true');p.add_argument('--proposed');p.add_argument('--model',type=Path,default=Path(__file__).with_name('full_v5.pt'));a=p.parse_args();torch.set_num_threads(4);ck=torch.load(a.model,weights_only=True);v=ck['vocab'];m=Model(len(v));m.load_state_dict(ck['model']);m.eval()
 with torch.no_grad():z=m(torch.from_numpy(prep(a.image,a.binary))[None,None])[:,0]
 print(json.dumps(check(z,v,a.proposed),ensure_ascii=False,indent=2,allow_nan=False))

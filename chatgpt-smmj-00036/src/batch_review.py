"""Produce advisory mark candidates for frozen line hypotheses; no changes to input."""
import argparse,json,hashlib
from pathlib import Path
import torch
from infer import prep
from mark_refine import load_model,refine
P=Path(__file__).parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('hypotheses',type=Path);p.add_argument('line_dir',type=Path);p.add_argument('output',type=Path);p.add_argument('--model',type=Path,default=P/'full_v4.pt');p.add_argument('--penalty',type=float,default=4.);a=p.parse_args();torch.set_num_threads(4)
if a.output.resolve()==a.hypotheses.resolve() or a.output.exists():p.error('Use a new output path')
rows=json.loads(a.hypotheses.read_text());m,v=load_model(a.model);out=[]
with torch.inference_mode():
 for r in rows:
  line=r['line']; x=prep(a.line_dir/f'{line}_ink.png',True);z=m(torch.from_numpy(x)[None,None])[:,0];s=refine(z,r['text'],v,(a.penalty,));alt=s['choices'][str(a.penalty)];out.append({'line':line,'text':r['text'],'suggested':alt,'requires_review':alt!=s['seed'],'evidence':s})
a.output.write_text(json.dumps({'mode':'advisory_only','source_sha256':hashlib.sha256(a.hypotheses.read_bytes()).hexdigest(),'model_sha256':hashlib.sha256(a.model.read_bytes()).hexdigest(),'penalty':a.penalty,'lines':out},ensure_ascii=False,indent=2,allow_nan=False))

"""Score frozen page hypotheses, with a consistent shared normalization."""
import argparse,json
from pathlib import Path
from rapidfuzz.distance import Levenshtein as L
from normalize import normalize
P=Path(__file__).parent

def score(ref,hyp):
 out={}
 for mode in ('full','no_marks','letters'):
  a=normalize(ref,mode); b=normalize(hyp,mode); aa=a.split();bb=b.split();e=L.distance(a,b);w=L.distance(aa,bb)
  out[mode]={'CER':e/len(a),'WER':w/len(aa),'char_errors':e,'chars':len(a),'word_errors':w,'words':len(aa),'char_edit_ops':{k:sum(op.tag==k for op in L.editops(a,b)) for k in ('replace','insert','delete')},'word_edit_ops':{k:sum(op.tag==k for op in L.editops(aa,bb)) for k in ('replace','insert','delete')}}
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('hypotheses',nargs='+',type=Path);p.add_argument('--page',default='D');p.add_argument('--out',type=Path);a=p.parse_args();rows=json.loads((P/'lines.json').read_text());ref=' '.join(r['text'] for r in rows if r['page']==a.page);res={}
 for f in a.hypotheses:
  h=json.loads(f.read_text());hyp=' '.join(r.get('text',r.get('hypothesis','')) for r in h);res[f.stem]=score(ref,hyp)
 if a.out:a.out.write_text(json.dumps(res,ensure_ascii=False,indent=2))
 print(json.dumps(res,ensure_ascii=False,indent=2))

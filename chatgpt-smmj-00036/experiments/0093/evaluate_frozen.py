import json, sys, re, hashlib, xml.etree.ElementTree as ET
from pathlib import Path
from rapidfuzz.distance import Levenshtein as L
P=Path(__file__).parent
sys.path.insert(0,str(P.parent/'syriac_atlas_v3'))
from normalize import normalize
from evaluate import score
xml=Path(sys.argv[1]) if len(sys.argv)>1 else P.parent/'0093_SMMJ_00036__098.xml'
r=ET.parse(xml); ns={'p':r.getroot().tag.split('}')[0][1:]}
def idx(el): return int(re.search(r'readingOrder\s*\{index:(\d+)',el.get('custom')).group(1))
regions=sorted(r.findall('.//p:TextRegion',ns),key=idx)
refs=[[l.findtext('p:TextEquiv/p:Unicode',default='',namespaces=ns) for l in sorted(t.findall('p:TextLine',ns),key=idx)] for t in regions if 'MainZone' in t.get('custom','')]
ref=sum(refs,[]); modes=('full','no_marks','letters')
manifest=json.loads((P/'freeze_manifest.json').read_text()); assert all(hashlib.sha256((P/k).read_bytes()).hexdigest()==v for k,v in manifest.items())
def totals(pairs,mode):
 c=w=nc=nw=exact=0
 for a,b in pairs:
  a,b=normalize(a,mode),normalize(b,mode); c+=L.distance(a,b); w+=L.distance(a.split(),b.split()); nc+=len(a);nw+=len(a.split());exact+=a==b
 return dict(CER=c/nc,WER=w/nw,char_errors=c,chars=nc,word_errors=w,words=nw,exact=exact)
out={'reference':xml.name,'freeze_verified':True,'lines_per_column':list(map(len,refs)),'results':{}}
for name in ('ctc_base','ctc_full','hybrid'):
 rows=json.loads((P/f'{name}.json').read_text()); assert len(rows)==len(ref)
 assert all(len([h for h in rows if h['line'].startswith(f'E{i}.')])==len(col) for i,col in enumerate(refs,1))
 hyp=[h['text'] for h in rows]; res={'page':score(' '.join(ref),' '.join(hyp)),'line':{m:totals(zip(ref,hyp),m) for m in modes},'columns':[score(' '.join(col),' '.join(h['text'] for h in rows if h['line'].startswith(f'E{i}.'))) for i,col in enumerate(refs,1)]}
 if name!='hybrid':
  res['beam_top1']={m:totals(zip(ref,[h['candidates'][0]['text'] for h in rows]),m) for m in modes}
  res['oracle5']={}
  for m in modes:
   # independent minima for character and word distances, over actual beam candidates only
   cd=wd=nc=nw=0; exact=0
   for a,h in zip(ref,rows):
    a=normalize(a,m); cand=[normalize(k['text'],m) for k in h['candidates']]; cd+=min(L.distance(a,b) for b in cand);wd+=min(L.distance(a.split(),b.split()) for b in cand);nc+=len(a);nw+=len(a.split());exact+=a in cand
   res['oracle5'][m]=dict(CER=cd/nc,WER=wd/nw,char_errors=cd,chars=nc,word_errors=wd,words=nw,exact=exact)
 out['results'][name]=res
(P/'evaluation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
for n,r in out['results'].items():
 print(n)
 for k in ('page','line','beam_top1','oracle5'):
  if k in r: print(k,[(m,round(v['CER']*100,2),round(v['WER']*100,2),v['char_errors'],v['word_errors'],v.get('exact')) for m,v in r[k].items()])
 print('cols',[(round(c['letters']['CER']*100,2),round(c['letters']['WER']*100,2)) for c in r['columns']]);print('denom',r['page']['letters']['chars'],r['page']['letters']['words'],r['page']['full']['chars'])
 print('edit',r['page']['letters']['char_edit_ops'])

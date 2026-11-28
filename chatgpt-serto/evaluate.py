import unicodedata as U, xml.etree.ElementTree as ET, json, sys
from pathlib import Path

def reference(path):
    root=ET.parse(path).getroot()
    return [l.find('./{*}TextEquiv/{*}Unicode').text or '' for r in root.findall('.//{*}TextRegion') if 'type:MainZone;' in r.get('custom','') for l in r.findall('./{*}TextLine')]

def norm(s,mode):
    s=U.normalize('NFC',s)
    if mode!='full': s=''.join(c for c in s if not U.category(c).startswith('M') and c!='\u070f')
    if mode=='letters': s=''.join(c for c in s if not U.category(c).startswith('P'))
    return ' '.join(s.split())

def distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        prev,row=row,[i]
        for j,y in enumerate(b,1): row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
    return row[-1]

def score(r,h,mode):
    a,b=norm(r,mode),norm(h,mode)
    return dict(char_errors=distance(a,b),chars=len(a),word_errors=distance(a.split(),b.split()),words=len(a.split()))

def evaluate(r,h):
    out={m:score(' '.join(r),' '.join(h),m) for m in ['full','no_marks','letters']}
    for m,s in out.items():
        s.update(CER=100*s['char_errors']/s['chars'],WER=100*s['word_errors']/s['words'])
    return dict(page=out,lines=[dict(line=i+1,**score(a,b,'letters')) for i,(a,b) in enumerate(zip(r,h))],ref_lines=len(r),hyp_lines=len(h))
if __name__=='__main__':
    print(json.dumps(evaluate(reference(sys.argv[1]),Path(sys.argv[2]).read_text().splitlines()),indent=2))

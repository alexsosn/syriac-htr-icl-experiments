"""Apply manually confirmed marks to a frozen base-letter draft.
Input draft is one line per image, only Syriac letters and spaces.
Review JSON: list of {line,token,letter,codepoint,placement,evidence}.
Indices 1-based. placement=before/after; evidence is a list of candidate IDs
(or explicit manual crop reference for a missed component). No automatic labeling.
Punctuation-only tokens use placement=standalone_before/standalone_after with letter=0.
"""
import argparse,json,unicodedata as U
from pathlib import Path
MARKS={0x0323,0x0307,0x0308,0x0740}; PUNCT={0x002e,0x003a,*range(0x0700,0x070e)}

def apply(lines,reviews):
    groups={}; seen=set()
    for r in reviews:
        l,t,i=r['line'],r['token'],r['letter']; p=r['placement']; c=int(r['codepoint'].removeprefix('U+'),16)
        if not (1<=l<=len(lines)) or not r.get('evidence'): raise ValueError(f'No valid line/evidence: {r}')
        words=lines[l-1].split()
        if not 1<=t<=len(words): raise ValueError(f'Invalid token: {r}')
        if p.startswith('standalone_'):
            if i!=0 or c not in PUNCT or p not in ('standalone_before','standalone_after'): raise ValueError(r)
        else:
            if not 1<=i<=len(words[t-1]) or p not in ('before','after'): raise ValueError(r)
            if c in MARKS and p!='after' or c==0x070f and p!='before' or c in PUNCT and p!='after' or c not in MARKS|PUNCT|{0x070f}: raise ValueError(f'Invalid mark/placement: {r}')
        k=(l,t,i,p,c)
        if k in seen: raise ValueError(f'Duplicate mark: {r}')
        seen.add(k); groups.setdefault((l,t,i,p),[]).append(chr(c))
    out=[]
    for l,line in enumerate(lines,1):
        if any(not (0x0710<=ord(c)<=0x072c or c.isspace()) for c in line): raise ValueError(f'Draft L{l} contains non-base letters')
        row=[]
        for t,w in enumerate(line.split(),1):
            row.extend(groups.get((l,t,0,'standalone_before'),[])); s=''
            for i,c in enumerate(w,1): s+=''.join(groups.get((l,t,i,'before'),[]))+c+''.join(groups.get((l,t,i,'after'),[]))
            row.append(s);row.extend(groups.get((l,t,0,'standalone_after'),[]))
        out.append(U.normalize('NFC',' '.join(row)))
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('draft',type=Path);p.add_argument('reviews',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.write_text('\n'.join(apply(a.draft.read_text().splitlines(),json.loads(a.reviews.read_text())))+'\n')

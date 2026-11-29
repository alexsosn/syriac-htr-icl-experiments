"""After reveal: mark disagreements on exactly matched base-letter tokens.
Not a substitute for full CER/WER. No mark location ground truth inferred.
"""
import argparse,collections,difflib,json,unicodedata as U
from pathlib import Path
from evaluate import reference,norm

def marks(word):
    count=0; result=[]
    for c in U.normalize('NFC',word):
        if 0x0710<=ord(c)<=0x072c: count+=1
        elif U.category(c)[0] in 'MP' or c=='\u070f': result.append((count,f'U+{ord(c):04X}'))
    return collections.Counter(result)

def audit(ref,hyp):
    a=' '.join(ref).split();b=' '.join(hyp).split()
    sm=difflib.SequenceMatcher(None,[norm(w,'letters') for w in a],[norm(w,'letters') for w in b],autojunk=False)
    totals=collections.defaultdict(collections.Counter); matched=0; exact=0
    for i,j,n in sm.get_matching_blocks():
        for g,h in zip(a[i:i+n],b[j:j+n]):
            if not norm(g,'letters'): continue
            matched+=1; gm,hm=marks(g),marks(h); exact+=gm==hm
            for key,v in gm.items(): totals[key[1]]['gold']+=v
            for key,v in hm.items(): totals[key[1]]['hyp']+=v
            for key,v in (gm&hm).items(): totals[key[1]]['exact_position']+=v
            for key,v in (gm-hm).items(): totals[key[1]]['missing_or_misplaced']+=v
            for key,v in (hm-gm).items(): totals[key[1]]['extra_or_misplaced']+=v
    return dict(matched_base_tokens=matched,exact_marks_and_punctuation_tokens=exact,reference_tokens=len(a),hypothesis_tokens=len(b),by_codepoint=dict(totals),scope='Only base-exact aligned tokens; moved marks count once missing and once extra; standalone punctuation excluded')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('xml');p.add_argument('hyp',type=Path);p.add_argument('--region',action='append');a=p.parse_args();print(json.dumps(audit(reference(a.xml,a.region),a.hyp.read_text().splitlines()),indent=2))

"""Retrieve contextual visual examples, not predicted character coordinates.
Usage: python retrieve.py ܬ final [max_examples] or python retrieve.py U+0740
"""
import json,sys
from pathlib import Path
from collections import defaultdict
x=json.loads(Path(__file__).with_name('index.json').read_text()); q=sys.argv[1]
if q.startswith('U+'): q=chr(int(q[2:],16))
form=sys.argv[2] if len(sys.argv)>2 else 'any'; limit=int(sys.argv[3]) if len(sys.argv)>3 else 6
pool=x['graphemes'].get(q,x['marks'].get(q,[])); pool=[r for r in pool if form=='any' or r.get('form')==form]
groups=defaultdict(list)
for r in pool: groups[r['page']].append(r)
result=[]; seen=set()
while groups and len(result)<limit:
    for p in list(groups):
        g=groups[p]
        while g:
            r=g.pop(0); key=(r['page'],r['line']);
            if key not in seen: result.append(r); seen.add(key); break
        if not g: del groups[p]
        if len(result)>=limit: break
print(json.dumps(result,ensure_ascii=False,indent=2))

"""Render weakly aligned native-resolution mark patches and rubric lines for visual review.
The labels come from reference transcriptions; anchors are CTC estimates, not verified mark boxes.
"""
from pathlib import Path
import collections, json, unicodedata as U
import numpy as np, torch
from PIL import Image,ImageDraw,ImageFont
from spatial_marks import load_align,features
P=Path(__file__).parent
rows=json.loads((P/'lines.json').read_text()); al=load_align(P/'base_v6.pt'); torch.set_num_threads(3)
font=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoSansSyriac-Regular.ttf',32)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16)
header=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',24)
records=collections.defaultdict(list)
for r in rows:
 f=features(P/r['ink'],r['text'],al)
 if f is None:continue
 b,s,x,conf,centers=f
 for i,t in enumerate(s):
  for c in set(t):
   records[c].append((r,i,t,x[i],float(conf[i]),float(centers[i])))
order=['\u0307','\u0323','\u0308','.',';',':','\u0706','\u0700','\u0707','\u070f']
order=[c for c in order if c in records]+[c for c in sorted(records) if c not in order]
selected=[]
for j in range(0,len(order),5):
 classes=order[j:j+5];im=Image.new('RGB',(1690,65+len(classes)*150),'white');d=ImageDraw.Draw(im);d.text((12,8),'SMMJ 00036 — contrastive mark anchors v6 | weak labels',font=header,fill='black')
 for row,c in enumerate(classes):
  y=55+row*150; d.line((0,y,1690,y),fill='#ccc');d.text((8,y+12),f'U+{ord(c):04X}',font=small,fill='black');d.text((10,y+42),('ܐ'+c if U.category(c).startswith('M') or c=='\u070f' else c),font=font,fill='black');d.text((8,y+95),f'{len(records[c])} anchors',font=small,fill='black')
  opts=[]
  for page in 'ABCDEFG':
   a=[r for r in records[c] if r[0]['page']==page];a.sort(key=lambda t:(-t[4],t[0]['id'],t[1]));
   if a:opts.append(a[0])
  for k,(r,i,t,x,conf,center) in enumerate(opts):
   xx=175+k*214
   for channel in (0,1):
    a=Image.fromarray(255-x[channel][:,::-1]).resize((90,90),Image.Resampling.NEAREST); im.paste(a,(xx+channel*94,y+6));d.line((xx+channel*94+45,y+6,xx+channel*94+45,y+96),fill='#d44',width=1)
   d.text((xx,y+100),f'{r["id"]} | a={i}',font=small,fill='black');d.text((xx,y+121),f'align p={conf:.2f}',font=small,fill='black')
   selected.append(dict(codepoint=f'U+{ord(c):04X}',mark=c,line=r['id'],page=r['page'],anchor=i,suffix=t,align_confidence=conf,x_relative_rtl=center,ink=r['ink']))
 im.save(P/f'contrastive_marks_{j//5+1}.png')
(P/'contrastive_marks.json').write_text(json.dumps(dict(note='Weakly labeled patches: left = base anchor; right = following boundary; shown in original RTL orientation; coordinates are in flipped model space. Red line = patch center, not a verified mark box.',counts={f'U+{ord(c):04X}':len(v) for c,v in records.items()},selected=selected),ensure_ascii=False,indent=2))
# Rubric color evidence; candidates only, not automatically classified rubric text.
rs=json.loads((P/'mark_alignment.json').read_text())['rubric_candidates']; cols=3;cw=500;ch=145;im=Image.new('RGB',(cols*cw,48+((len(rs)+cols-1)//cols)*ch),'white');d=ImageDraw.Draw(im);d.text((10,8),'SMMJ 00036 — red ink candidate lines v6',font=header,fill='black')
for i,r in enumerate(rs):
 x=i%cols*cw;y=48+(i//cols)*ch;a=Image.open(P/r['crop']);sc=min((cw-20)/a.width,75/a.height);a=a.resize((round(a.width*sc),round(a.height*sc)));im.paste(a,(x+8,y));d.text((x+8,y+80),f'{r["line"]} red={r["red_fraction"]:.1%}',font=small,fill='black');d.text((x+cw-12,y+105),r['text'],font=font,anchor='ra',direction='rtl',fill='black')
im.save(P/'red_ink_candidates.png')
print('contrastive',len(records),'classes',len(selected),'examples; rubrics',len(rs))

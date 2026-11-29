from pathlib import Path
import json,unicodedata as U
from collections import Counter
from PIL import Image,ImageDraw,ImageFont
from normalize import LETTERS
P=Path(__file__).parent; rows=json.loads((P/'lines.json').read_text()); marks=Counter(c for r in rows for c in r['text'] if c not in LETTERS+' ')
font=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoSansSyriac-Regular.ttf',29); small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15); header=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22)
records=[]
for c,n in sorted(marks.items()):
 samples=[]
 for p in 'ABCDEFG':
  a=[r for r in rows if r['page']==p and c in r['text']];a.sort(key=lambda r:(len(r['text']),r['id']));
  if a:samples.append(a[0])
 records.append(dict(mark=c,codepoint=f'U+{ord(c):04X}',name=U.name(c),count=n,examples=[dict(line=r['id'],text=r['text'],crop=r['crop']) for r in samples]))
for sheet in range(0,len(records),6):
 rr=records[sheet:sheet+6]; im=Image.new('RGB',(2250,65+len(rr)*145),'white'); d=ImageDraw.Draw(im);d.text((12,10),'SMMJ 00036 | marks & punctuation | reference lines, not glyph boxes',font=header,fill='black')
 for j,r in enumerate(rr):
  y=55+j*145;d.line((0,y,2180,y),fill='#cccccc');mark=r['mark'];d.text((10,y+8),('ܐ'+mark if U.category(mark).startswith('M') or mark=='\u070f' else mark),font=font,fill='black');d.text((10,y+52),r['codepoint']+f" n={r['count']}",font=small,fill='black')
  for k,s in enumerate(r['examples']):
   x=175+k*290; a=Image.open(P/s['crop']);sc=min(275/a.width,61/a.height);a=a.resize((int(a.width*sc),int(a.height*sc)));im.paste(a,(x,y+8));d.text((x,y+75),s['line'],font=small,fill='black');d.text((x+275,y+97),s['text'],font=font,fill='black',anchor='ra',direction='rtl')
 im.save(P/f'marks_{sheet//6+1}.png')
(P/'marks.json').write_text(json.dumps(records,ensure_ascii=False,indent=2));print(marks)

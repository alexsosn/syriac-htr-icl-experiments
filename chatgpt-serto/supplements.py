"""Generate contrastive, short-token and mark sheets from gold line references.
No handwritten word/letter boxes inferred; token ordinals identify context.
"""
from pathlib import Path
import json, unicodedata as U, collections, os
from PIL import Image,ImageDraw,ImageFont
from evaluate import norm
P=Path(__file__).parent
x=json.loads((P/'index.json').read_text()); lines={(r['page'],r['line']):r for r in x['lines']}; tokens=collections.defaultdict(list)
for r in x['lines']:
    for i,w in enumerate(r['words'],1):
        n=norm(w,'letters')
        if n: tokens[n].append(dict(page=r['page'],line=r['line'],word=i,token=w,image=r['image']))
font=ImageFont.truetype(os.environ.get('SYRIAC_FONT','/usr/share/fonts/truetype/noto/NotoSansSyriac-Regular.ttf'),34)
small=ImageFont.truetype(os.environ.get('LATIN_FONT','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),18)
header=ImageFont.truetype(os.environ.get('LATIN_BOLD_FONT','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),23)
def pick(rows,n=2):
    seen=set(); result=[]
    for r in sorted(rows,key=lambda a:(a['page'] not in ('80v','127','68v'),a['page']!='80v',a['line'])):
        if r['page'] not in seen: result.append(r); seen.add(r['page'])
        if len(result)==n: return result
    for r in rows:
        if r not in result: result.append(r)
        if len(result)==n: break
    return result
families=[('divine name',['ܐܠܗܐ','ܐܠܗܗ','ܐܠܗܟ']),('soul suffix',['ܢܦܫܐ','ܢܦܫܗ','ܢܦܫܟ','ܢܦܫܝܟ']),('heart',['ܠܒܐ','ܠܒܝܫ','ܠܒܪ']),('strength',['ܚܝܠܐ','ܚܝܠܟ']),('mind',['ܪܥܝܢܐ','ܪܥܝܢܝܟ']),('first',['ܩܕܡܝ','ܩܕܡܝܐ']),('pronouns',['ܐܢ','ܐܢܐ','ܐܢܬ','ܐܢܬܝ','ܐܢܬܘܢ','ܐܢܬܬܐ']),('copula',['ܗܘ','ܗܘܐ','ܗܘܘ','ܗܘܬ','ܗܘܝ']),('comparison',['ܐܟ','ܐܝܟ','ܐܝܟܐ','ܐܝܡܟܐ']),('love',['ܕܬܚܒ','ܘܕܬܪܚܡ']),('saw',['ܚܙܝܗܝ','ܘܚܙܐ'])]
families += [('80v temporal phrases',['ܩܕܡ','ܕܢܬܒܛܢ','ܥܕܠܐ']),('80v abbreviations',['ܥܠܘ','ܚܠܦܘ','ܥܠܘܗܝ']),('80v endings',['ܕܒܚܬܐ','ܕܒܚܐ','ܟܐܝܢ','ܫܪܝ','ܗܘܬ','ܗܘܐ'])]
families += [('colophon names and places',['ܡܘܫܐ','ܐܝܣܚܩ','ܡܪܕܢܝܐ','ܩܐܠܘܒ','ܒܒܝܐܢܐ','ܦܪܕܝܢܐܢܕܘܣ','ܟܐܪܠܘܣ','ܕܣܦܐܢܝܐ']),('colophon formulae',['ܠܡܟܬܒ','ܟܬܒܬܗ','ܟܬܘܒܐ','ܐܫܬܡܠܝ','ܡܚܝܠܐ','ܝܥܩܘܒܝܐ','ܐܚܘ','ܕܐܝܬܘ'])]
contrast={name:[dict(key=w,**r) for w in ws for r in pick(tokens[w],1)] for name,ws in families}
short={w:pick(tokens[w],2) for w in ['ܡܢ','ܠܗ','ܕܝܢ','ܐܢ','ܐܢܬ','ܐܢܐ','ܗܘ','ܗܝ','ܥܠ','ܠܐ','ܟܕ','ܚܕ','ܗܒ','ܘ']}
marks={f'U+{ord(k):04X} {U.name(k,"UNKNOWN")}':pick(v,3) for k,v in x['marks'].items()}
boundary={}
for p,n in [('68v',1),('129',9),('114',16),('68v',18),('127',5),('127',12),('127',18),('80v',1),('80v',13),('80v',18),('160',1),('160',2),('160',14),('160',17)]:
 r=lines[p,n]; boundary[f'{p} L{n:02}']=[dict(page=p,line=n,word=i+1,token=r['words'][i],image=r['image']) for i in sorted(set([0,len(r['words'])-1]))]

def sheet(title,rows,out):
    W=1460; H=55+sum(160+min(125,Image.open(P/r['image']).height) for label,r in rows); a=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(a); d.text((16,12),title,font=header,fill='#142b3c'); y=55
    for label,r in rows:
        line=lines[r['page'],r['line']]; crop=Image.open(P/r['image']).convert('RGB'); crop.thumbnail((W-40,125))
        d.text((16,y),f'{label} | {r["page"]} L{r["line"]:02} | token {r["word"]}/{len(line["words"])} (RTL)',font=small,fill='#142b3c')
        d.text((16,y+26),'Serto',font=small,fill='#555555'); d.text((W-25,y+21),r['token'],font=font,fill='black',anchor='rt',direction='rtl',language='syr-Syrj')
        d.text((16,y+65),'Estrangela',font=small,fill='#555555'); d.text((W-25,y+60),r['token'],font=font,fill='black',anchor='rt',direction='rtl',language='syr-Syre')
        a.paste(crop,(W-20-crop.width,y+103))
        xx=W-20; yy=y+107+crop.height
        for j,tok in enumerate(line['words'],1):
            width=d.textlength(tok,font=font,direction='rtl',language='syr-Syrj')
            if j==r['word']: d.rectangle((xx-width-3,yy-2,xx+3,yy+40),fill='#e3eef7')
            d.text((xx,yy),tok,font=font,fill='#153f63' if j==r['word'] else 'black',anchor='rt',direction='rtl',language='syr-Syrj'); xx-=width+13
        y+=160+min(125,Image.open(P/r['image']).height); d.line((15,y-4,W-15,y-4),fill='#cccccc')
    a.save(out)

D=P/'supplements'; D.mkdir(exist_ok=True)
for kind,data in [('contrast',contrast),('short',short),('marks',marks),('boundary',boundary)]:
    rows=[(label,r) for label,rs in data.items() for r in rs]
    for i in range(0,len(rows),5): sheet(f'{kind} | gold line context | {i//5+1}',rows[i:i+5],D/f'{kind}_{i//5+1:02}.png')
a=Image.new('RGB',(1100,110+22*48),'white'); d=ImageDraw.Draw(a); d.text((15,12),'Syriac alphabet | same Unicode, two type styles',font=header,fill='black')
for cx,lab in [(20,'Codepoint'),(270,'Serto'),(530,'Estrangela'),(795,'Gold occurrences')]: d.text((cx,62),lab,font=small,fill='black')
for i,(c,v) in enumerate(sorted(x['graphemes'].items())):
 y=100+48*i; d.text((20,y+5),f'U+{ord(c):04X}',font=small,fill='black'); d.text((320,y),c,font=font,fill='black',language='syr-Syrj',direction='rtl'); d.text((590,y),c,font=font,fill='black',language='syr-Syre',direction='rtl'); d.text((800,y+5),str(len(v)),font=small,fill='black'); d.line((15,y+45,1085,y+45),fill='#dddddd')
a.save(D/'alphabet.png')
(P/'supplements.json').write_text(json.dumps(dict(contrast=contrast,short=short,marks=marks,boundary=boundary),ensure_ascii=False,indent=2))
print({k:sum(map(len,v.values())) for k,v in [('contrast',contrast),('short',short),('marks',marks),('boundary',boundary)]})

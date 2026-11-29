from train import *
from collections import defaultdict, Counter
from PIL import Image,ImageDraw,ImageFont
import cv2
vocab=base_vocab; chars={c:i+1 for i,c in enumerate(vocab)}; texts=[base(r['text']) for r in rows];Y=[torch.tensor([chars[c] for c in t]) for t in texts]; model=Model(len(vocab)); model.load_state_dict(torch.load(P/'base_v6.pt',weights_only=True)['model'])
def viterbi(logp,target):
 seq=[0];
 for c in target:seq.extend([c,0])
 T,C=logp.shape; S=len(seq); dp=np.full((T,S),-np.inf); back=np.zeros((T,S),np.int16);dp[0,0]=logp[0,0]; dp[0,1]=logp[0,seq[1]]
 for t in range(1,T):
  for s in range(S):
   cand=[(dp[t-1,s],s)]
   if s>0:cand.append((dp[t-1,s-1],s-1))
   if s>1 and seq[s] and seq[s]!=seq[s-2]:cand.append((dp[t-1,s-2],s-2))
   v,k=max(cand);dp[t,s]=v+logp[t,seq[s]];back[t,s]=k
 s=S-1 if dp[-1,S-1]>dp[-1,S-2] else S-2; path=[s]
 for t in range(T-1,0,-1):s=int(back[t,s]);path.append(s)
 path=np.array(path[::-1]);return [np.flatnonzero(path==2*i+1) for i in range(len(target))]
non=set('ܐܕܗܘܙܨܪܬ'); model.eval(); samples=[]; predictions=[]; (P/'aligned').mkdir(exist_ok=True)
with torch.no_grad():
 for j in range(0,len(rows),16):
  zs=model(X[j:j+16]).numpy(); hyps=decode(torch.from_numpy(zs),vocab)
  for k,hyp in enumerate(hyps):
   i=j+k;r=rows[i]; text=texts[i]; logp=zs[:,k];
   if not text:continue
   cer=edit(text,' '.join(hyp.split()))/max(len(text),1); spans=viterbi(logp,Y[i].tolist()); peaks=[int(s[np.argmax(logp[s,chars[c]])]) if len(s) else -1 for s,c in zip(spans,text)]; a=255-cv2.imread(str(P/r['ink']),0); yy,xx=np.where(a>0); l=max(0,xx.min()-2); rr=min(a.shape[1],xx.max()+3); w=rr-l
   predictions.append(dict(line=r['id'],reference=text,hypothesis=hyp,cer=cer))
   for pos,(c,peak) in enumerate(zip(text,peaks)):
    if c==' ' or peak<0 or cer>.15:continue
    prob=float(np.exp(logp[peak,chars[c]]));
    if prob<.85 or np.argmax(logp[peak])!=chars[c]:continue
    prev=pos>0 and text[pos-1]!=' ' and text[pos-1] not in non; nxt=pos+1<len(text) and text[pos+1]!=' ' and c not in non; form='medial' if prev and nxt else 'final' if prev else 'initial' if nxt else 'isolated'
    # Inter-peak midpoints, not physical glyph boundaries; minimum width for context.
    t0=(peaks[pos-1]+peak)/2 if pos else max(0,peak-3);t1=(peak+peaks[pos+1])/2 if pos+1<len(peaks) else min(len(logp),peak+4); x0=max(0,int(rr-t1/len(logp)*w));x1=min(a.shape[1],int(np.ceil(rr-t0/len(logp)*w))); center=rr-(peak+.5)/len(logp)*w
    if x1<=x0:continue
    samples.append(dict(char=c,form=form,line=r['id'],page=r['page'],index=pos,score=prob,line_cer=cer,x0=x0,x1=x1,center=center,text=text))
# select distinct pages where possible, 3 per form. Render original line context with colored target window.
groups=defaultdict(list)
for s in samples:groups[(s['char'],s['form'])].append(s)
selected=[]
for key,ss in groups.items():
 ss.sort(key=lambda s:(-s['score'],s['line_cer'])); chosen=[]
 for page in 'ABCDEFG':
  opts=[s for s in ss if s['page']==page];
  if opts:chosen.append(opts[0])
 for s in ss:
  if len(chosen)>=7:break
  if s not in chosen:chosen.append(s)
 selected.extend(chosen)
font=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoSansSyriac-Regular.ttf',32); small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15); large=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',23)
order=vocab[1:]; forms=['isolated','initial','medial','final']; rowmap={r['id']:r for r in rows}
for sheet,start in enumerate(range(0,len(order),5),1):
 letters=order[start:start+5]; cellw=330; cellh=570; im=Image.new('RGB',(140+4*cellw,75+len(letters)*cellh),'white'); d=ImageDraw.Draw(im);d.text((12,8),'SMMJ 00036 | CTC alignment candidates | v6',font=large,fill='black')
 for f,form in enumerate(forms):d.text((145+f*cellw,48),form,font=small,fill='black')
 for j,c in enumerate(letters):
  y=75+j*cellh;d.text((35,y+90),c,font=font,fill='black');d.line((0,y,im.width,y),fill='#cccccc')
  for f,form in enumerate(forms):
   x=140+f*cellw;d.line((x,y,x,y+cellh),fill='#cccccc'); opts=[s for s in selected if s['char']==c and s['form']==form];
   if not opts:d.text((x+10,y+12),'No candidate',font=small,fill='#999999');continue
   for n,s in enumerate(opts):
    a=Image.open(P/rowmap[s['line']]['ink']).convert('RGB'); sc=min(310/a.width,51/a.height); a=a.resize((int(a.width*sc),int(a.height*sc))); sy=y+n*78+8; im.paste(a,(x+6,sy));d.rectangle((x+6+s['x0']*sc,sy,x+6+s['x1']*sc,sy+a.height-1),outline='#be332d',width=2);d.text((x+6,sy+53),f"{s['line']}  p={s['score']:.2f}",font=small,fill='#333333')
 im.save(P/f'ctc_atlas_{sheet}.png')
(P/'ctc_alignment.json').write_text(json.dumps({'candidates':samples,'selected':selected,'note':'Model-derived CTC time windows, NOT verified glyph boxes. Probabilities are uncalibrated. All pages used for fitting this model.'},ensure_ascii=False,indent=2));(P/'ctc_fit_predictions.json').write_text(json.dumps(predictions,ensure_ascii=False,indent=2));print('alignment',len(samples),'selected',len(selected),'letters',len(set(s['char'] for s in samples)),'forms',len(groups),'fit CER',sum(edit(p['reference'],p['hypothesis']) for p in predictions)/sum(len(p['reference']) for p in predictions),flush=True)

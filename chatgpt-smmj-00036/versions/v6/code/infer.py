"""Recognize manually segmented RTL line crops. Does not read reference text."""
import argparse, json
from pathlib import Path
import cv2, numpy as np, torch
from torch import nn
from normalize import normalize
from collections import defaultdict
class Model(nn.Module):
 def __init__(self,n):
  super().__init__();self.cnn=nn.Sequential(nn.Conv2d(1,16,3,padding=1),nn.BatchNorm2d(16),nn.ReLU(),nn.MaxPool2d(2),nn.Conv2d(16,24,3,padding=1),nn.BatchNorm2d(24),nn.ReLU(),nn.MaxPool2d((2,1)),nn.Conv2d(24,40,3,padding=1),nn.BatchNorm2d(40),nn.ReLU(),nn.MaxPool2d((2,1)),nn.Conv2d(40,48,3,padding=1),nn.BatchNorm2d(48),nn.ReLU(),nn.MaxPool2d((2,1))); self.seq=nn.Sequential(nn.Conv1d(96,96,7,padding=3),nn.ReLU(),nn.Conv1d(96,96,7,padding=3),nn.ReLU(),nn.Conv1d(96,n+1,1))
 def forward(self,x): return self.seq(self.cnn(x).flatten(1,2)).log_softmax(1).permute(2,0,1)
def prep(path,binary):
 rgb=cv2.imread(str(path));
 if rgb is None:raise ValueError(f'Cannot read {path}')
 if binary:a=255-cv2.cvtColor(rgb,cv2.COLOR_BGR2GRAY)
 else:
  gray=rgb.min(2); bg=cv2.GaussianBlur(gray,(0,0),7);a=(((gray.astype(float)<bg.astype(float)-24)&(gray<160))*255).astype('uint8')
 yy,xx=np.where(a>0)
 if not len(xx):raise ValueError(f'No ink in {path}')
 a=a[:,max(0,xx.min()-2):xx.max()+3]; return cv2.resize(a[:,::-1],(256,32),interpolation=cv2.INTER_AREA).astype(np.float32)/255
def beam_search(logp,vocab,beam_width=16,top_k=5):
 """CTC prefix beam search without dictionary or language-model scores."""
 neg=float('-inf'); beams={(): (0.,neg)}
 for frame in logp:
  nxt=defaultdict(lambda:[neg,neg]); candidates=np.argsort(frame)[-min(len(frame),12):]
  for pre,(pb,pnb) in beams.items():
   total=np.logaddexp(pb,pnb); nxt[pre][0]=np.logaddexp(nxt[pre][0],total+frame[0])
   for c in candidates:
    c=int(c)
    if c==0:continue
    if pre and pre[-1]==c:
     nxt[pre][1]=np.logaddexp(nxt[pre][1],pnb+frame[c]);ext=pre+(c,);nxt[ext][1]=np.logaddexp(nxt[ext][1],pb+frame[c])
    else:
     ext=pre+(c,);nxt[ext][1]=np.logaddexp(nxt[ext][1],total+frame[c])
  beams=dict(sorted(nxt.items(),key=lambda kv:np.logaddexp(*kv[1]),reverse=True)[:beam_width])
 result=[];seen=set()
 for pre,v in sorted(beams.items(),key=lambda kv:np.logaddexp(*kv[1]),reverse=True):
  text=normalize(''.join(vocab[c-1] for c in pre))
  if text not in seen:result.append(dict(text=text,log_score=float(np.logaddexp(*v))));seen.add(text)
  if len(result)>=top_k:break
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('images',nargs='+',type=Path);p.add_argument('--model',type=Path,default=Path(__file__).with_name('full_v6.pt'));p.add_argument('--binary',action='store_true',help='Use preprocessed black-on-white line masks');p.add_argument('--top-k',type=int,default=5);p.add_argument('--beam-width',type=int,default=16);args=p.parse_args();torch.set_num_threads(4)
 if not 1<=args.top_k<=args.beam_width: p.error('Require 1 <= top-k <= beam-width')
 ck=torch.load(args.model,map_location='cpu',weights_only=True);vocab=ck['vocab'];model=Model(len(vocab));model.load_state_dict(ck['model']);model.eval();res=[]
 with torch.no_grad():
  for path in args.images:
   a=prep(path,args.binary); logits=model(torch.from_numpy(a)[None,None])[:,0]; seq=logits.argmax(-1).tolist(); text=normalize(''.join(vocab[c-1] for i,c in enumerate(seq) if c and (i==0 or c!=seq[i-1]))); res.append(dict(image=str(path),text=text,candidates=beam_search(logits.numpy(),vocab,args.beam_width,args.top_k)))
 print(json.dumps(res,ensure_ascii=False,indent=2))

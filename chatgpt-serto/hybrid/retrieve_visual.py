"""Nearest model-aligned contextual windows; retrieval is advisory, never a classifier."""
import argparse,json
from pathlib import Path
import cv2,numpy as np
from ctc import sha
HOG=cv2.HOGDescriptor((32,32),(16,16),(8,8),(8,8),9)
def feature(p):
    rgb=cv2.imread(str(p));g=rgb.min(2);bg=cv2.morphologyEx(g,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(21,21)))
    a=np.clip((bg.astype(float)-g-12)*2,0,255).astype('uint8');a=cv2.resize(a,(32,32),interpolation=cv2.INTER_AREA);f=HOG.compute(a).ravel();return f/max(np.linalg.norm(f),1e-8)
def build(root,out):
    ix=root/'index.json';rows=json.loads(ix.read_text())['candidates'];x=np.stack([feature(root/r['crop']) for r in rows]);np.savez_compressed(out,features=x,index_sha256=sha(ix))
def search(root,features,query,head='base',exclude_page=None,k=8):
    ix=root/'index.json';rows=json.loads(ix.read_text())['candidates'];z=np.load(features,allow_pickle=False)
    if str(z['index_sha256'])!=sha(ix):raise ValueError('Index changed')
    d=z['features']@feature(query);rank=np.argsort(-d);out=[]
    for i in rank:
        r=rows[i]
        if r['head']!=head or r['page']==exclude_page:continue
        out.append(dict(**r,similarity=float(d[i])))
        if len(out)==k:break
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True);b=sub.add_parser('build');b.add_argument('atlas',type=Path);b.add_argument('features',type=Path);s=sub.add_parser('search');s.add_argument('atlas',type=Path);s.add_argument('features',type=Path);s.add_argument('query',type=Path);s.add_argument('--head',choices=['base','full'],default='base');s.add_argument('--exclude-page');s.add_argument('-k',type=int,default=8);a=p.parse_args()
    if a.cmd=='build':build(a.atlas,a.features)
    else:print(json.dumps(search(a.atlas,a.features,a.query,a.head,a.exclude_page,a.k),ensure_ascii=False,indent=2))

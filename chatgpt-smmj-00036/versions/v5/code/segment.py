import cv2,numpy as np,json,argparse
from pathlib import Path
from scipy.signal import find_peaks
from scipy.ndimage import gaussian_filter1d,median_filter
from PIL import Image,ImageDraw
p=argparse.ArgumentParser(description='Segment four manually bounded columns, RTL, no reference XML.')
p.add_argument('image',type=Path);p.add_argument('output',type=Path);p.add_argument('--column',action='append',nargs=4,type=float,required=True,metavar=('LEFT','RIGHT','TOP','BOTTOM'),help='Bounds in coordinates of image scaled to width 1488, from right to left');p.add_argument('--prefix',default='F');args=p.parse_args()
if len(args.column)!=4:p.error('Supply exactly four --column bounds, right to left')
P=args.output;P.mkdir(parents=True,exist_ok=False);(P/'lines').mkdir()
im=cv2.imread(str(args.image));
if im is None:p.error('Cannot open image')
im=cv2.resize(im,(2048,round(im.shape[0]*2048/im.shape[1])),interpolation=cv2.INTER_AREA) if im.shape[1]!=2048 else im
s=im.shape[1]/1488
for l,r,t,b in args.column:
 if not 0<=l<r<=1488 or not 0<=t<b<=im.shape[0]/s:p.error('Invalid column bounds')
if not all(args.column[i][0]>args.column[i+1][0] for i in range(3)):p.error('Column bounds must be right to left')
rows=[]
for j,(l,r,top,bottom) in enumerate(args.column,1):
 x0,x1=round(l*s),round(r*s); a=im[:,x0:x1]; g=a.min(2); bg=cv2.GaussianBlur(g,(0,0),7); b=((g.astype(float)<bg.astype(float)-24)&(g<160)).astype('uint8'); p=gaussian_filter1d(b.sum(1).astype(float),2.5); peaks,_=find_peaks(p,distance=18,prominence=8); peaks=np.array([y for y in peaks if top<y/s<bottom]);print(j,len(peaks),np.round(peaks/s,1))
 w=b.shape[1]; centers=[]
 for y in peaks:
  xs=np.arange(12,w,16); ys=[]
  for x in xs:
   pr=gaussian_filter1d(b[:,max(0,x-21):min(w,x+22)].sum(1).astype(float),2); offs=np.arange(-10,11); score=pr[y+offs]-0.055*offs**2; ys.append(y+offs[np.argmax(score)])
  ys=gaussian_filter1d(median_filter(ys,size=3),1.2);centers.append(np.interp(np.arange(w),xs,ys))
 centers=np.array(centers); n,lab,stats,cent=cv2.connectedComponentsWithStats(b,8); masks=np.zeros((len(peaks),*b.shape),dtype=np.uint8)
 for k,(x,y,ww,hh,area) in enumerate(stats[1:],1):
  if area<2 or y<round((top-8)*s) or y>round((bottom+5)*s):continue
  xc=min(w-1,int(cent[k][0])); q=(lab[y:y+hh,x:x+ww]==k); inkrows=np.where(q)[0]+y; anchor=np.quantile(inkrows,.70) if hh>5 else cent[k][1]+5
  idx=np.argmin(abs(centers[:,xc]-anchor));
  if abs(centers[idx,xc]-anchor)>21:continue
  if hh>24:
   yy,xx=np.where(q); gx=xx+x;gy=yy+y
   near=np.argmin(abs(centers[:,gx]-4-gy[None,:]),axis=0)
   masks[near,gy,gx]=1
  else: masks[idx,y:y+hh,x:x+ww][q]=1
 sheet=Image.new('RGB',(w+48,len(peaks)*47),'white'); d=ImageDraw.Draw(sheet)
 color_sheet=Image.new('RGB',(w+48,len(peaks)*47),'white'); dc=ImageDraw.Draw(color_sheet)
 for i,y in enumerate(peaks):
  center=centers[i]; xx,yy=np.meshgrid(np.arange(w),np.arange(40)); my=(yy+center-24).astype('float32'); mx=xx.astype('float32'); m=cv2.remap(masks[i],mx,my,cv2.INTER_NEAREST); color=cv2.remap(a,mx,my,cv2.INTER_LINEAR,borderValue=(255,255,255)); name=f'{args.prefix}{j}.{i+1:02}'; path=P/'lines'/f'{name}_ink.png'; cv2.imwrite(str(path),255-m*255);cv2.imwrite(str(P/'lines'/f'{name}.png'),color)
  rows.append(dict(line=name,peak_y=int(y),x0=x0,x1=x1)); sheet.paste(Image.fromarray(255-m*255).convert('RGB'),(48,i*47));d.text((0,i*47+12),name,fill='black');color_sheet.paste(Image.fromarray(cv2.cvtColor(color,cv2.COLOR_BGR2RGB)),(48,i*47));dc.text((0,i*47+12),name,fill='black')
 sheet.save(P/f'col{j}.png');color_sheet.save(P/f'color{j}.png')
(P/'segmentation.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))

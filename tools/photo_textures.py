"""Cut real Palani photos (Wikimedia Commons) into game textures.
usage: photo_textures.py <photo folder> <output folder>
Quads are fractions of the photo: top-left, top-right, bottom-right, bottom-left."""
import sys
import cv2,numpy as np
from scipy.ndimage import gaussian_filter
SRC,OUT=sys.argv[1:3]
load=lambda n:cv2.imread(f'{SRC}/{n}.jpg')
def frac(crop,size,pts):
    x0,y0,x1,y1=crop;w,h=size;return [(x0+(x1-x0)*x/w,y0+(y1-y0)*y/h) for x,y in pts]
def warp(n,q,w,h):
    im=load(n);H,W=im.shape[:2];a=np.float32([(x*W,y*H) for x,y in q]);b=np.float32([(0,0),(w,0),(w,h),(0,h)])
    return cv2.warpPerspective(im,cv2.getPerspectiveTransform(a,b),(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def level(im,mean=None,clip=1.0):
    f=im.astype(np.float32);l=f.mean();return np.clip((f-l)*clip+(mean or l),0,255).astype(np.uint8)
def tile(im,size,mean=205,soft=40):
    """even out the light, then cross-fade the edges so it repeats without a seam"""
    f=im.astype(np.float32);f=f-np.stack([gaussian_filter(f[...,c],soft) for c in range(3)],-1)+mean
    h,w=f.shape[:2];m=min(h,w)//4
    for ax in(0,1):
        n=f.shape[ax];t=np.linspace(0,1,m).reshape((-1,1,1) if ax==0 else (1,-1,1))
        a=np.take(f,range(m),ax);b=np.take(f,range(n-m,n),ax);r=np.take(f,range(0,n-m),ax).copy()
        sl=[slice(None)]*3;sl[ax]=slice(0,m);r[tuple(sl)]=a*t+b*(1-t);f=r
    return cv2.resize(np.clip(f,0,255).astype(np.uint8),(size,size),interpolation=cv2.INTER_AREA)
A24=((.74,.06,1,.68),(390,620));A17=((0,.68,.38,.92),(900,425));B17=((.42,.64,.75,.92),(900,572));C25=((.72,.05,1,.55),(521,620))
FRONTS=[ # photo, quad, floors in the crop
 ('24',frac(*A24,[(149,300),(228,272),(228,462),(149,474)]),2),
 ('24',frac(*A24,[(70,336),(145,296),(145,466),(70,486)]),2),
 ('24',frac(*A24,[(231,255),(326,222),(326,518),(231,524)]),3),
 ('17',frac(*A17,[(297,150),(500,150),(500,342),(297,342)]),3),
 ('17',frac(*B17,[(152,100),(293,104),(297,249),(152,249)]),3),
 ('17',frac(*B17,[(368,146),(625,146),(625,241),(368,241)]),2),
 ('17',frac(*B17,[(367,332),(605,330),(605,449),(367,449)]),2),
 ('25',frac(*C25,[(345,110),(505,110),(505,440),(345,460)]),3)]
def clean(im,i):
    """paint out overhead cables (thin dark lines) and a bird"""
    if i not in(0,1,2,7):return im
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY);c=cv2.morphologyEx(g,cv2.MORPH_CLOSE,np.ones((13,1),np.uint8));m=((c.astype(int)-g)>14).astype(np.uint8)*255
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((1,15),np.uint8));m=cv2.dilate(m,np.ones((5,3),np.uint8))
    if i==7:m[330:400,310:360]=255
    return cv2.inpaint(im,m,5,cv2.INPAINT_TELEA)
at=np.zeros((1024,2048,3),np.uint8)
for i,(n,q,fl) in enumerate(FRONTS):
    im=clean(warp(n,q,512,512),i);b=cv2.GaussianBlur(im,(0,0),2);im=cv2.addWeighted(im,1.5,b,-.5,0);f=im.astype(np.float32);hi=np.percentile(f,92);at[i//4*512:i//4*512+512,i%4*512:i%4*512+512]=np.clip(f*min(1.6,222/hi),0,255)
cv2.imwrite(f'{OUT}/photo-walls.jpg',at,[1,84])
# shops: food stall, metal shutters
k=1.11;A=((0,.42,.42,.95),(737,620));B=((.3,0,1,.6),(899,578))
sh=np.zeros((512,1024,3),np.uint8)
sh[:,:512]=np.clip(warp('24',frac(*A,[(x*k,y*k) for x,y in[(106,234),(241,240),(239,462),(106,452)]]),512,512).astype(np.float32)*1.35,0,255)
sh[:,512:]=np.clip(warp('19',frac(*B,[(x*k,y*k) for x,y in[(668,190),(806,165),(806,505),(668,500)]]),512,512).astype(np.float32)*1.5,0,255)
sh[100:272,130:345]=cv2.GaussianBlur(sh[100:272,130:345],(0,0),9)
cv2.imwrite(f'{OUT}/photo-shops.jpg',sh,[1,84])
def box(n,x0,y0,x1,y1):
    im=load(n);H,W=im.shape[:2];return im[int(y0*H):int(y1*H),int(x0*W):int(x1*W)]
g=np.zeros((512,1536,3),np.uint8)
for i,(im,s) in enumerate([(box('25',.68,.85,.985,.995),30),(box('25',.03,.85,.30,.995),30),(box('23',.42,.79,.66,.94),30)]):
    c=tile(im,512,205,s);g[:,i*512:i*512+512]=c
for i,n in enumerate(['road','dirt','street']):cv2.imwrite(f'{OUT}/photo-{n}.jpg',g[:,i*512:i*512+512],[1,84])
cv2.imwrite(f'{OUT}/photo-hill.jpg',tile(box('25',.44,.375,.59,.50),512,190,40),[1,84])
W=((.6,.6,1,.95),(899,574))
w=warp('52',frac(*W,[(x*k,y*k) for x,y in[(251,117),(414,121),(408,412),(251,391)]]),512,512);cv2.imwrite(f'{OUT}/photo-stripes.jpg',np.clip(w.astype(np.float32)*1.15,0,255),[1,84])
P=((0,.1,1,.75),(899,437))
cv2.imwrite(f'{OUT}/photo-tower.jpg',np.clip(warp('14',frac(*P,[(x*k,y*k) for x,y in[(331,90),(455,90),(499,331),(279,331)]]),512,768).astype(np.float32)*1.15,0,255),[1,84])
def cut(n,x0,y0,x1,y1,w,h,cx,cy,rx,ry,thr,edge=.08):
    im=cv2.resize(box(n,x0,y0,x1,y1),(w,h),interpolation=cv2.INTER_AREA).astype(np.float32);l=im.max(-1)
    a=np.clip((thr-l)/26,0,1);Y,X=np.mgrid[0:h,0:w];d=np.hypot((X/w-cx)/rx,(Y/h-cy)/ry);ang=np.arctan2(Y/h-cy,X/w-cx)
    lim=1+.07*np.sin(ang*9)+.05*np.sin(ang*17+1);a*=np.clip((lim-d)/edge,0,1)
    solid=a>.6;bl=np.stack([cv2.GaussianBlur(im[...,c]*solid,(0,0),5) for c in range(3)],-1)/(cv2.GaussianBlur(solid.astype(np.float32),(0,0),5)[...,None]+1e-3)
    im=np.where(solid[...,None],im,bl);return np.dstack([np.clip(im*1.3,0,255),a*255]).astype(np.uint8)
fr=lambda c,s,x,y:frac(c,s,[(x*k,y*k)])[0]
T=((.3,.05,.95,.75),(824,620))
a,b=fr(*T,40,55),fr(*T,675,425);t1=cut('49',*a,*b,1024,600,.5,.5,.5,.5,178)
a,b=fr(*P,-2+2,50),fr(*P,272,338);t2=cut('14',*a,*b,512,512,.49,.5,.5,.5,150)
c=np.zeros((1024,1024,4),np.uint8);c[:600]=t1;c[604:1024,:420]=cv2.resize(t2,(420,420),interpolation=cv2.INTER_AREA)
cv2.imwrite(f'{OUT}/photo-trees.webp',c.astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,82])

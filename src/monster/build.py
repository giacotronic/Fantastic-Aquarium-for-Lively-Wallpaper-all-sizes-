import numpy as np, cv2, io, base64, json, sys, os
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
if (len(sys.argv)>1 and int(sys.argv[1]) not in (5120,3840)): os.environ.setdefault('SCENEOUT',os.path.join(HERE,'scene','out16',''))
from comp import load, water, fogged, over, O
# usage: python3 -B build.py [WIDTH]      5120 or 3840: 32:9   ·   1920 (or any other): 16:9
# the 16:9 build reads its landscape renders from SCENEOUT (default scene/out16/)
W=int(sys.argv[1]) if len(sys.argv)>1 else 5120
# 5120 and 3840 are the 32:9 tank; every other width builds the 16:9 tank
TALL=W not in (5120,3840)
H=W*9//16 if TALL else W*9//32
FW=8 if TALL else 12
K=(W/FW)/320
def b64(im,fmt,**kw):
    b=io.BytesIO(); im.save(b,fmt,**kw); print(fmt,im.size,len(b.getvalue())//1024,'kB')
    return f'data:image/{fmt.lower()};base64,'+base64.b64encode(b.getvalue()).decode()
def u8(a): return Image.fromarray((a.clip(0,1)*255+0.5).astype(np.uint8))
def dilated(name):
    d=load(name+'_data.png'); valid=d[...,3]>0.6
    _,lab=cv2.distanceTransformWithLabels((~valid).astype(np.uint8),cv2.DIST_L2,3,labelType=cv2.DIST_LABEL_PIXEL)
    idx=np.zeros(lab.max()+1,np.int64); flat=np.flatnonzero(valid.ravel()); idx[lab.ravel()[flat]]=flat
    return d[...,:3].reshape(-1,3)[idx[lab.ravel()]].reshape(d.shape[0],d.shape[1],3)
A={}
# ---------- landscape ----------
def glowmap(n,w,h):
    g=load(n+'_glow.png'); g=cv2.resize(g,(w,h),interpolation=cv2.INTER_AREA)
    return (g[...,:3]*g[...,3:]).astype(np.float32)
GW,GH=(1280,720) if TALL else (2560,720)
PPU=(GW/FW)/(2560/12)                       # glow pixels per world unit, relative to the 32:9 build
far,_=fogged('far','far_data.png',W,H,0.22,load('far_glow.png'))
bg=over(water(W,H),far)
bg=cv2.GaussianBlur(bg,(0,0),3.2*K)
bg=cv2.resize(bg,(W//2,H//2),interpolation=cv2.INTER_AREA)
A['bg']=b64(u8(bg),'JPEG',quality=91)
prev=cv2.resize(bg,(W,H))
vis=glowmap('far',GW,GH)*0.45
for i,n in enumerate(['hard','back','mid'],1):
    c,_=fogged(n,n+'_data.png',W,H,0.0,load(n+'_glow.png'))
    d=dilated(n)
    z=cv2.resize(d[...,0],(W,H))*16-3
    pm=c.copy(); pm[...,:3]*=pm[...,3:]
    b1=cv2.GaussianBlur(pm,(0,0),1.3*K); b2=cv2.GaussianBlur(pm,(0,0),2.8*K)
    t=np.clip((z-1.9)/1.6,0,1)[...,None]; t2=np.clip((z-3.5)/2.0,0,1)[...,None]
    pm=pm*(1-t)+b1*t; pm=pm*(1-t2)+b2*t2
    na=np.maximum(cv2.GaussianBlur(pm[...,3],(0,0),1.0*K),1e-3)[...,None]; un=pm[...,:3]/np.maximum(pm[...,3:],1e-3)
    sharp=(un-cv2.GaussianBlur(pm[...,:3],(0,0),1.0*K)/na)*pm[...,3:]**3; pm[...,:3]=np.clip(pm[...,:3]+sharp*0.3*(1-t),0,pm[...,3:])
    a=pm[...,3:]; rgb=pm[...,:3]/np.maximum(a,1e-4)
    rgba=np.dstack([rgb,a[...,0]]).astype(np.float32)
    A[f'c{i}']=b64(u8(rgba),'WEBP',quality=90,alpha_quality=92,method=5)
    k=np.ones((5,5),np.uint8)
    jump=((cv2.dilate(d[...,0],k)-cv2.erode(d[...,0],k))>0.028*(2560/12)/(d.shape[1]/FW)).astype(np.float32)
    jump=np.clip(cv2.GaussianBlur(cv2.dilate(jump,np.ones((3,3),np.uint8)),(0,0),1.0),0,1)
    dd=d.copy(); dd[...,2]=d[...,2]*(1-jump)
    A[f'd{i}']=b64(u8(dd),'PNG',optimize=True)
    prev=over(prev,rgba)
    la=cv2.resize(rgba[...,3],(GW,GH))[...,None]
    zz=cv2.resize(d[...,0],(GW,GH))*16-3
    att=np.exp(-np.clip(zz-0.9,0,None)*0.085)[...,None]
    vis=vis*(1-la)+glowmap(n,GW,GH)*att*la
halo=cv2.GaussianBlur(vis,(0,0),4*PPU)*0.55+cv2.GaussianBlur(vis,(0,0),17*PPU)*0.8+cv2.GaussianBlur(vis,(0,0),55*PPU)*0.55
halo=cv2.resize(halo+vis*0.35,((960,540) if TALL else (1280,360)),interpolation=cv2.INTER_AREA)
A['halo']=b64(u8(halo),'JPEG',quality=88)
u8(prev).save(HERE+('/out/static16.png' if TALL else '/out/static.png'))
# ---------- creatures ----------
NAMES=['horror','maw','blade','squid','puffer','prism','shrimp']
S,SH=4096,2048
parts=[]
for n in NAMES:
    m=json.load(open(f'{HERE}/out/c/{n}.json'))
    for p in m['parts']:
        im=np.array(Image.open(f'{HERE}/out/c/{n}_{p}.png').convert('RGBA')).astype(np.float32)/255
        h,w=im.shape[:2]
        g=np.array(Image.open(f'{HERE}/out/c/{n}_{p}_glow.png').convert('RGBA')).astype(np.float32)/255
        g=cv2.resize(g,(w,h)); g=(g[...,:3]*g[...,3:]).astype(np.float32)
        pad=int(w*0.05)
        g=np.pad(g,((pad,pad),(pad,pad),(0,0))); im=np.pad(im,((pad,pad),(pad,pad),(0,0)))
        bloom=cv2.GaussianBlur(g,(0,0),w*0.005)*0.45+cv2.GaussianBlur(g,(0,0),w*0.022)*0.55+g*0.10
        mask=(im[...,3]>0.008)|(bloom.max(-1)>0.02)
        ys,xs=np.nonzero(mask)
        y0,y1,x0,x1=max(0,ys.min()-3),min(mask.shape[0],ys.max()+4),max(0,xs.min()-3),min(mask.shape[1],xs.max()+4)
        fx0,fx1,fz0,fz1=m['frame']
        ux=(fx1-fx0)/w; uz=(fz1-fz0)/h
        box=[fx0+(x0-pad)*ux, fz1-(y0-pad)*uz, (x1-x0)*ux, (y1-y0)*uz]
        # soft edge so the halo never ends in a straight line
        bl=bloom[y0:y1,x0:x1].copy(); hh,ww=bl.shape[:2]; r=max(6,int(w*0.03))
        ex=np.clip(np.minimum(np.arange(ww),np.arange(ww)[::-1])/r,0,1); ey=np.clip(np.minimum(np.arange(hh),np.arange(hh)[::-1])/r,0,1)
        bl*= (ex[None,:]*ey[:,None])[...,None]
        parts.append(dict(n=n,p=p,img=im[y0:y1,x0:x1],glow=bl,box=box,meta=m))
atlas=np.zeros((SH,S,4),np.float32); glow=np.zeros((SH,S,3),np.float32)
x=y=8; rowh=0
for q in sorted(parts,key=lambda q:-q['img'].shape[0]):
    h,w=q['img'].shape[:2]
    if x+w+12>S: x=8; y+=rowh+20; rowh=0
    assert y+h<SH, 'atlas full'
    atlas[y:y+h,x:x+w]=q['img']; glow[y:y+h,x:x+w]=q['glow']; q['rect']=[x/S,y/SH,w/S,h/SH]
    x+=w+20; rowh=max(rowh,h)
print('atlas used rows',y+rowh)
A['atlas']=b64(u8(atlas),'WEBP',quality=94,alpha_quality=100,method=5)
A['glow']=b64(u8(cv2.resize(glow,(S//2,SH//2),interpolation=cv2.INTER_AREA)),'JPEG',quality=90)
# body thickness per creature, in model space
TS=1024; thick=np.zeros((TS,TS),np.float32); cre={}
x=y=4; rowh=0
for n in NAMES:
    m=json.load(open(f'{HERE}/out/c/{n}.json'))
    al=np.array(Image.open(f'{HERE}/out/c/{n}_body.png').convert('RGBA'))[...,3]
    h,w=al.shape
    k=int(w*0.07)|1
    body=cv2.morphologyEx((al>200).astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k)))
    num,lab,st,_=cv2.connectedComponentsWithStats(body)
    body=(lab==1+np.argmax(st[1:,4])).astype(np.uint8)
    dist=cv2.distanceTransform(np.pad(body,1),cv2.DIST_L2,5)[1:-1,1:-1]
    t=np.sqrt(dist/dist.max()); t=cv2.GaussianBlur(t,(0,0),w*0.02)
    tw=300; th=int(round(h*tw/w))
    if x+tw+8>TS: x=4; y+=rowh+8; rowh=0
    thick[y:y+th,x:x+tw]=cv2.resize(t,(tw,th),interpolation=cv2.INTER_AREA)
    fx0,fx1,fz0,fz1=m['frame']
    c=dict(frame=[fx0,fz1,fx1-fx0,fz1-fz0],thick=[x/TS,y/TS,tw/TS,th/TS],hinge=m.get('hinge'),maxopen=m.get('maxopen',0),parts={})
    for q in parts:
        if q['n']==n: c['parts'][q['p']]=dict(rect=q['rect'],box=q['box'])
    cre[n]=c; x+=tw+8; rowh=max(rowh,th)
A['thick']=b64(u8(np.dstack([thick]*3)),'PNG',optimize=True)
A['cre']=cre
eco=open(HERE+'/ecosystem.js').read()
s=open(HERE+'/app.html').read().replace('__WIDTH__',str(W)).replace('__HEIGHT__',str(H)).replace('/*__ECOSYSTEM__*/',eco).replace('__ASSETS__',json.dumps(A))
out=f'{HERE}/Monster_Aquarium_{W}x{H}.html'
open(out,'w').write(s); print('total',len(s)//1024,'kB',out)

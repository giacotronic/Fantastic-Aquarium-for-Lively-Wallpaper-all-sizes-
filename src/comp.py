import numpy as np, cv2, sys, os
from PIL import Image
O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out','')
def load(n): return np.array(Image.open(O+n).convert('RGBA')).astype(np.float32)/255
def water(w,h):
    y=np.linspace(0,1,h)[:,None]; x=np.linspace(0,1,w)[None,:]
    stops=[(0,(0.40,0.66,0.62)),(0.16,(0.20,0.47,0.47)),(0.45,(0.065,0.245,0.265)),(0.75,(0.025,0.11,0.12)),(1,(0.01,0.045,0.05))]
    c=np.stack([np.interp(y,[s[0] for s in stops],[s[1][k] for s in stops]) for k in range(3)],-1)
    c=np.repeat(c,w,1)
    g=np.exp(-((x-0.54)/0.2)**2)*np.exp(-((y-0.2)/0.5)**2)
    c=c+g[...,None]*np.array([0.14,0.22,0.19])
    v=1-0.5*np.abs(x-0.52)**1.7*2
    return (c*np.clip(v,0.35,1)[...,None]).astype(np.float32)
CAMD=18
def fogged(name,data,w,h,extra=0.0):
    b=load(name+'_beauty.png'); b=cv2.resize(b,(w,h),interpolation=cv2.INTER_AREA)
    if data is None: return b,None
    d=load(data)
    # take depth only from solid pixels and spread it outwards, so soft edges get the fog of their object
    valid=cv2.erode((d[...,3]>0.95).astype(np.uint8),np.ones((3,3),np.uint8))>0
    _,lab=cv2.distanceTransformWithLabels((~valid).astype(np.uint8),cv2.DIST_L2,3,labelType=cv2.DIST_LABEL_PIXEL)
    idx=np.zeros(lab.max()+1,np.int64); flat=np.flatnonzero(valid.ravel()); idx[lab.ravel()[flat]]=flat
    near=d.reshape(-1,4)[idx[lab.ravel()]].reshape(d.shape)
    near[valid]=d[valid]
    d=cv2.resize(near,(w,h),interpolation=cv2.INTER_LINEAR)
    z=d[...,0]*16-3   # metres behind front plane
    f=1-np.exp(-np.clip(z-0.6,0,None)*0.11-extra)
    wc=water(w,h)
    rgb=b[...,:3]
    rgb=rgb*(1-f[...,None]*np.array([1.18,0.9,0.9],np.float32)).clip(0,1)+wc*(f[...,None])
    b=b.copy(); b[...,:3]=rgb.clip(0,1)
    return b,d
def over(dst,src):
    a=src[...,3:4]; return src[...,:3]*a+dst*(1-a)
if __name__=='__main__':
    b=load('all_beauty.png'); h,w=b.shape[:2]
    c=over(water(w,h),b)
    Image.fromarray((c*255).astype(np.uint8)).save(O+'preview.png')

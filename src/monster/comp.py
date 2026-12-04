import numpy as np, cv2, sys, os
from PIL import Image
O=os.environ.get('SCENEOUT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'scene','out',''))
def load(n): return np.array(Image.open(O+n).convert('RGBA')).astype(np.float32)/255
def water(w,h):
    y=np.linspace(0,1,h)[:,None]; x=np.linspace(0,1,w)[None,:]
    stops=[(0,(0.075,0.285,0.375)),(0.16,(0.038,0.160,0.265)),(0.45,(0.021,0.072,0.160)),(0.75,(0.019,0.034,0.090)),(1,(0.006,0.012,0.032))]
    c=np.stack([np.interp(y,[s[0] for s in stops],[s[1][k] for s in stops]) for k in range(3)],-1)
    c=np.repeat(c,w,1)
    c=c+(np.exp(-((x-0.54)/0.19)**2)*np.exp(-((y-0.12)/0.45)**2))[...,None]*np.array([0.05,0.20,0.22])
    c=c+(np.exp(-((x-0.40)/0.24)**2)*np.exp(-((y-0.68)/0.2)**2))[...,None]*np.array([0.055,0.015,0.10])
    c=c+(np.exp(-((x-0.74)/0.14)**2)*np.exp(-((y-0.55)/0.24)**2))[...,None]*np.array([0.015,0.07,0.075])
    v=1-0.55*np.abs(x-0.52)**1.7*2
    return (c*np.clip(v,0.3,1)[...,None]).astype(np.float32)
def spread(d):
    """take values from solid pixels only and carry them outwards"""
    valid=cv2.erode((d[...,3]>0.95).astype(np.uint8),np.ones((3,3),np.uint8))>0
    _,lab=cv2.distanceTransformWithLabels((~valid).astype(np.uint8),cv2.DIST_L2,3,labelType=cv2.DIST_LABEL_PIXEL)
    idx=np.zeros(lab.max()+1,np.int64); flat=np.flatnonzero(valid.ravel()); idx[lab.ravel()[flat]]=flat
    near=d.reshape(-1,4)[idx[lab.ravel()]].reshape(d.shape); near[valid]=d[valid]
    return near
def fogged(name,data,w,h,extra=0.0,glow=None):
    b=load(name+'_beauty.png'); b=cv2.resize(b,(w,h),interpolation=cv2.INTER_AREA)
    if data is None: return b,None
    d=cv2.resize(spread(load(data)),(w,h),interpolation=cv2.INTER_LINEAR)
    z=d[...,0]*16-3
    f=1-np.exp(-np.clip(z-0.9,0,None)*0.105-extra)
    wc=water(w,h)
    rgb=b[...,:3]*(1-f[...,None]*np.array([1.12,0.96,0.9],np.float32)).clip(0,1)+wc*f[...,None]
    if glow is not None:
        # luminous things cut through the murk better than lit surfaces
        g=cv2.resize(glow,(w,h),interpolation=cv2.INTER_AREA)
        rgb=1-(1-rgb)*(1-np.clip(g[...,:3]*(f*0.55)[...,None],0,1))
    b=b.copy(); b[...,:3]=rgb.clip(0,1)
    return b,d
def over(dst,src):
    a=src[...,3:4]; return src[...,:3]*a+dst*(1-a)
if __name__=='__main__':
    b=load('all_beauty.png'); h,w=b.shape[:2]
    c=over(water(w,h),b)
    Image.fromarray((c.clip(0,1)*255).astype(np.uint8)).save(O+'preview.png')

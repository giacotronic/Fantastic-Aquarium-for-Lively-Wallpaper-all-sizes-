from PIL import Image
import numpy as np, cv2, json
import os, sys
# usage: python3 sprites.py [width]   (3840 or 5120)
W=int(sys.argv[1]) if len(sys.argv)>1 else 3840
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'sprites',f'{W}x{W*9//32}'); os.makedirs(OUT,exist_ok=True)
C='/tmp/fish/cut/'; 
# (name, file, flipToFaceRight, rotation_deg, component_index)
L=[('card1','card_26863890',True,0,0),('card2','card_26863889',True,0,0),('card3','card_26863891',True,0,0),('card4','card_26863891',True,17,1),('card5','card_5970486',False,0,0),
   ('rum1','rum_23480211',True,0,0),('rum2','rum_23480416',False,0,0),('rum3','rum_23479504',True,-22,0),
   ('ang1','angx_4764791',True,0,0),('ang2','angx_6034293',True,0,0),('ang3','angx_150690850',False,0,0)]
meta={}
for n,f,flip,rot,ci in L:
    a=np.array(Image.open(C+f+'.png').convert('RGBA'))
    al=a[...,3].astype(np.float32)/255
    al=np.clip((al-0.08)/0.88,0,1)
    if f=='angx_4764791':   # remove stray background reeds right of the fish
        h,w=al.shape
        poly=np.array([[0,0],[1.0,0],[1.0,.07],[.83,.10],[.79,.22],[.80,.40],[.86,.55],[.915,.66],[.87,.70],[.90,.82],[.75,1],[0,1]])*[w,h]
        m=np.zeros((h,w),np.uint8);cv2.fillPoly(m,[poly.astype(np.int32)],1);al*=cv2.GaussianBlur(m.astype(np.float32),(5,5),1)
    num,lab,st,_=cv2.connectedComponentsWithStats((al>0.45).astype(np.uint8))
    order=sorted(range(1,num),key=lambda i:-st[i,4])
    comps=order[:2] if f=='card_26863891' else order[:1]
    if f=='card_26863891': comps=sorted(comps,key=lambda i:st[i,1])
    k=comps[ci]
    keep=cv2.dilate((lab==k).astype(np.uint8),np.ones((15,15),np.uint8))
    al*=keep
    rgb=a[...,:3].astype(np.float32)
    # push interior colours outward to remove background fringe
    core=(al>0.93).astype(np.uint8); core=cv2.erode(core,np.ones((3,3),np.uint8))
    w=core.astype(np.float32); ext=rgb.copy()
    acc=cv2.GaussianBlur(rgb*w[...,None],(0,0),3); wa=cv2.GaussianBlur(w,(0,0),3)[...,None]
    fr=np.clip(1-(al-0.5)*2.2,0,1)[...,None]*(wa>0.05)*(1-w[...,None])
    rgb=rgb*(1-fr*0.75)+(acc/np.maximum(wa,1e-4))*fr*0.75
    im=Image.fromarray(np.dstack([rgb.clip(0,255),al*255]).astype(np.uint8),'RGBA')
    if flip: im=im.transpose(Image.FLIP_LEFT_RIGHT)
    if rot: im=im.rotate(rot,resample=Image.BICUBIC,expand=True)
    bb=Image.fromarray(((np.array(im)[...,3]>20)*255).astype(np.uint8)).getbbox(); im=im.crop(bb)
    mx=(960 if W>3840 else 640) if n.startswith('ang') else (640 if W>3840 else 400)
    s=min(1,mx/max(im.size)); im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
    P=Image.new('RGBA',(im.width+8,im.height+8)); P.paste(im,(4,4)); P.save(f'{OUT}/{n}.png')
    print(n,P.size)

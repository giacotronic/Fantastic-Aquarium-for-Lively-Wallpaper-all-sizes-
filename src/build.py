import numpy as np, cv2, io, base64, json, sys, html, os
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
from comp import load, water, fogged, over, O
# usage: python3 build.py [3840|5120|1920]   (3840/5120 are 32:9, 1920 is 16:9)
W=int(sys.argv[1]) if len(sys.argv)>1 else 3840
WIDE=W!=1920
H=W*9//32 if WIDE else W*9//16
# K: pixels per scene unit relative to the 3840 render (320 px per unit)
K=(W/(12 if WIDE else 7.2))/320; BIG=W>3840; SPRITES='3840x1080' if not WIDE else f'{W}x{H}'
def b64(im,fmt,**kw):
    b=io.BytesIO(); im.save(b,fmt,**kw); print(fmt,im.size,len(b.getvalue())//1024,'kB')
    return f'data:image/{fmt.lower()};base64,'+base64.b64encode(b.getvalue()).decode()
def u8(a): return Image.fromarray((a.clip(0,1)*255+0.5).astype(np.uint8))
def dilated(name):
    d=load(name+'_data.png'); valid=d[...,3]>0.6
    _,lab=cv2.distanceTransformWithLabels((~valid).astype(np.uint8),cv2.DIST_L2,3,labelType=cv2.DIST_LABEL_PIXEL)
    idx=np.zeros(lab.max()+1,np.int64); flat=np.flatnonzero(valid.ravel()); idx[lab.ravel()[flat]]=flat
    out=d[...,:3].reshape(-1,3)[idx[lab.ravel()]].reshape(d.shape[0],d.shape[1],3)
    return out
A={}
# static backdrop: water plus the distant, soft planting
far,fd=fogged('far','far_data.png',W,H,0.22)
bg=over(water(W,H),far)
bg=cv2.GaussianBlur(bg,(0,0),3.2*K)
bg=cv2.resize(bg,(W//2,H//2),interpolation=cv2.INTER_AREA)
A['bg']=b64(u8(bg),'JPEG',quality=90)
prev=bg=cv2.resize(bg,(W,H))
for i,n in enumerate(['hard','back','mid'],1):
    c,_=fogged(n,n+'_data.png',W,H)
    d=dilated(n)
    z=cv2.resize(d[...,0],(W,H))*16-3
    # gentle depth of field behind the focal plane
    pm=c.copy(); pm[...,:3]*=pm[...,3:]
    b1=cv2.GaussianBlur(pm,(0,0),1.3*K); b2=cv2.GaussianBlur(pm,(0,0),2.8*K)
    t=np.clip((z-1.9)/1.6,0,1)[...,None]; t2=np.clip((z-3.5)/2.0,0,1)[...,None]
    pm=pm*(1-t)+b1*t; pm=pm*(1-t2)+b2*t2
    # local contrast for crispness in the focal range
    na=np.maximum(cv2.GaussianBlur(pm[...,3],(0,0),1.0*K),1e-3)[...,None]; un=pm[...,:3]/np.maximum(pm[...,3:],1e-3)
    sharp=(un-cv2.GaussianBlur(pm[...,:3],(0,0),1.0*K)/na)*pm[...,3:]**3; pm[...,:3]=np.clip(pm[...,:3]+sharp*0.3*(1-t),0,pm[...,3:])
    a=pm[...,3:]; rgb=pm[...,:3]/np.maximum(a,1e-4)
    rgba=np.dstack([rgb,a[...,0]])
    A[f'c{i}']=b64(u8(rgba),'WEBP',quality=88,alpha_quality=92,method=5)
    # no caustics across depth jumps: interpolated depth would sweep the light pattern into a dotted fringe
    k=np.ones((5,5),np.uint8)
    jump=((cv2.dilate(d[...,0],k)-cv2.erode(d[...,0],k))>0.028*2560/d.shape[1]).astype(np.float32)
    jump=np.clip(cv2.GaussianBlur(cv2.dilate(jump,np.ones((3,3),np.uint8)),(0,0),1.0),0,1)
    dd=d.copy(); dd[...,2]=d[...,2]*(1-jump)
    A[f'd{i}']=b64(u8(dd),'PNG',optimize=True)
    prev=over(prev,rgba.astype(np.float32))
u8(prev).save(O+'static.png')
# ---- fish atlas + body thickness
names=['ang1','ang2','ang3','card1','card2','card3','card4','card5','rum1','rum2','rum3']
S=4096 if BIG else 2048; atlas=Image.new('RGBA',(S,S)); thick=np.zeros((S,S),np.float32); sprites={}
x=y=8; rowh=0
for n in names:
    im=Image.open(f'{HERE}/sprites/{SPRITES}/{n}.png').convert('RGBA'); w,h=im.size
    if x+w+16>S: x=8; y+=rowh+24; rowh=0
    assert y+h<S
    atlas.paste(im,(x,y))
    al=np.array(im)[...,3]
    k=int(w*(0.10 if n.startswith('ang') else 0.085))|1
    body=cv2.morphologyEx((al>190).astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k)))
    num,lab,st,_=cv2.connectedComponentsWithStats(body)
    body=(lab==1+np.argmax(st[1:,4])).astype(np.uint8)
    dist=cv2.distanceTransform(np.pad(body,1),cv2.DIST_L2,5)[1:-1,1:-1]
    t=np.sqrt(dist/dist.max()); t=cv2.GaussianBlur(t,(0,0),w*0.012)
    thick[y:y+h,x:x+w]=t
    sprites[n]=[x/S,y/S,w/S,h/S,h/w]
    x+=w+24; rowh=max(rowh,h)
A['atlas']=b64(atlas,'WEBP',quality=94,alpha_quality=100,method=5)
A['thick']=b64(u8(np.dstack([thick]*3)).resize((S//2,S//2),Image.LANCZOS),'PNG',optimize=True)
A['sprites']=sprites
# ---- credits
meta=json.load(open('/tmp/fish/meta.json'))
src={'ang1':'angx_4764791','ang2':'angx_6034293','ang3':'angx_150690850','card1':'card_26863890','card2':'card_26863889','card3':'card_26863891','card5':'card_5970486','rum1':'rum_23480211','rum2':'rum_23480416','rum3':'rum_23479504'}
rows=[]
LIC={'CC BY-SA 2.0':'https://creativecommons.org/licenses/by-sa/2.0/','CC BY-SA 3.0':'https://creativecommons.org/licenses/by-sa/3.0/','CC BY-SA 4.0':'https://creativecommons.org/licenses/by-sa/4.0/'}
A_=lambda u,t:f'<a href="{html.escape(u)}" target="_blank" rel="noopener">{html.escape(t)}</a>'
md=[]
for f in dict.fromkeys(src.values()):
    m=meta[f+'.jpg']; t=m['title'].replace('File:','')
    used=', '.join(k for k,v in src.items() if v==f)
    if f=='card_26863891': used='card3, card4'
    rows.append(f'<li>{A_(m["page"],t)} – {html.escape(m["author"])}, {A_(LIC[m["lic"]],m["lic"])}</li>')
    md.append(f'| `{used}` | [{t}]({m["page"].replace("(","%28").replace(")","%29")}) | {m["author"]} | [{m["lic"]}]({LIC[m["lic"]]}) |')
cred=('<b>Bildnachweise / Credits</b><br>Fischfotos von Wikimedia Commons. Änderungen: freigestellt, gespiegelt, teils gedreht, skaliert, Ränder retuschiert, in der Simulation verformt und farblich angepasst. Die bearbeiteten Fischbilder stehen unter '+A_(LIC['CC BY-SA 4.0'],'CC BY-SA 4.0')+'.<ul>'+''.join(rows)+'</ul>Texturen: '+A_('https://ambientcg.com','ambientCG')+' ('+A_('https://creativecommons.org/publicdomain/zero/1.0/','CC0 1.0')+'). Landschaft gerendert mit Blender Cycles.')
open(f'{HERE}/credits_rows.md','w').write('\n'.join(md)+'\n')
s=open(f'{HERE}/app.html').read().replace('__WIDTH__',str(W)).replace('__HEIGHT__',str(H)).replace('__RATIO__','32:9' if WIDE else '16:9').replace('__ASSETS__',json.dumps(A)).replace('__CREDITS__',cred)
open(f'{HERE}/Aquarium_{W}x{H}.html','w').write(s); print('total',len(s)//1024,'kB')

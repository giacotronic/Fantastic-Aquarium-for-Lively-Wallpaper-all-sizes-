import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler, noise
args=sys.argv[sys.argv.index('--')+1:]
W,H,SPP,LAYERS,PASS=int(args[0]),int(args[1]),int(args[2]),args[3].split(','),args[4]
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
import os
HERE=os.path.dirname(os.path.abspath(__file__))
S=bpy.context.scene
T=os.environ.get('TEXDIR','/tmp/tex/')
# layout: 32:9 (12 x 3.375) and 16:9 (8 x 4.5) are two separately composed arrangements of the same elements
WIDE=W/H>2.5
SX=1.0 if WIDE else 2/3       # horizontal spacing of the ground relief
ZS=1.0
RS=1.0
NS=1.0 if WIDE else 0.74
CAMD=18.0; CAMZ=2.05 if WIDE else 2.6; FW=12.0 if WIDE else 8.0; FH=FW*H/W
def num(n): return n if WIDE else max(1,int(round(n*NS)))

def img(path,noncolor=False):
    i=bpy.data.images.load(path,check_existing=True)
    if noncolor: i.colorspace_settings.name='Non-Color'
    return i
def mat(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; return m
def N(nt,t,**kw):
    n=nt.nodes.new(t)
    for k,v in kw.items(): setattr(n,k,v)
    return n
def pbr(name,tex,scale,tint=(1,1,1),rough=None,bump=0.6,sat=1.0,val=1.0,algae=0.0,into=None):
    m=into or mat(name); nt=m.node_tree; L=nt.links.new
    b=nt.nodes.new('ShaderNodeBsdfPrincipled') if into else nt.nodes['Principled BSDF']
    tc=N(nt,'ShaderNodeTexCoord'); mp=N(nt,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,)*3
    L(tc.outputs['Object'],mp.inputs['Vector'])
    def tx(kind,nc=False):
        t=N(nt,'ShaderNodeTexImage'); t.image=img(f'{T}{tex}/{tex}_2K-JPG_{kind}.jpg',nc); t.projection='BOX'; t.projection_blend=0.3
        L(mp.outputs['Vector'],t.inputs['Vector']); return t
    c=tx('Color')
    hs=N(nt,'ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=sat; hs.inputs['Value'].default_value=val
    L(c.outputs['Color'],hs.inputs['Color'])
    mu=N(nt,'ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY'); mu.inputs[0].default_value=1; mu.inputs[7].default_value=(*tint,1)
    L(hs.outputs['Color'],mu.inputs[6]); out=mu.outputs[2]
    if algae>0:
        ge=N(nt,'ShaderNodeNewGeometry'); sx=N(nt,'ShaderNodeSeparateXYZ'); L(ge.outputs['Normal'],sx.inputs[0])
        nz=N(nt,'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=3.2; nz.inputs['Detail'].default_value=9; nz.inputs['Roughness'].default_value=0.72
        L(ge.outputs['Position'],nz.inputs['Vector'])
        ad=N(nt,'ShaderNodeMath',operation='MULTIPLY_ADD'); L(sx.outputs['Z'],ad.inputs[0]); ad.inputs[1].default_value=0.16; L(nz.outputs['Fac'],ad.inputs[2])
        mr=N(nt,'ShaderNodeMapRange'); mr.inputs[1].default_value=0.60; mr.inputs[2].default_value=0.76; mr.inputs[4].default_value=algae; L(ad.outputs[0],mr.inputs[0])
        n2=N(nt,'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=38; L(ge.outputs['Position'],n2.inputs['Vector'])
        cr=N(nt,'ShaderNodeValToRGB'); e=cr.color_ramp.elements; e[0].position=0.35; e[0].color=(0.008,0.022,0.003,1); e[1].position=0.7; e[1].color=(0.085,0.15,0.012,1); L(n2.outputs['Fac'],cr.inputs[0])
        mx=N(nt,'ShaderNodeMix',data_type='RGBA'); L(mr.outputs[0],mx.inputs[0]); L(out,mx.inputs[6]); L(cr.outputs[0],mx.inputs[7]); out=mx.outputs[2]
    L(out,b.inputs['Base Color'])
    if rough is None: L(tx('Roughness',True).outputs['Color'],b.inputs['Roughness'])
    else: b.inputs['Roughness'].default_value=rough
    d=tx('Displacement',True); bp=N(nt,'ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=0.12
    L(d.outputs['Color'],bp.inputs['Height']); L(bp.outputs['Normal'],b.inputs['Normal'])
    if into: return b
    return m

def leafmat(name,c1,c2,trans=0.45,rough=0.42):
    m=mat(name); nt=m.node_tree; L=nt.links.new
    b=nt.nodes['Principled BSDF']; out=nt.nodes['Material Output']
    oi=N(nt,'ShaderNodeObjectInfo'); ge=N(nt,'ShaderNodeNewGeometry')
    nz=N(nt,'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=7; nz.inputs['Detail'].default_value=5; L(ge.outputs['Position'],nz.inputs['Vector'])
    ad=N(nt,'ShaderNodeMath',operation='ADD'); L(oi.outputs['Random'],ad.inputs[0]); L(nz.outputs['Fac'],ad.inputs[1])
    mr=N(nt,'ShaderNodeMapRange'); mr.inputs[1].default_value=0.45; mr.inputs[2].default_value=1.55; L(ad.outputs[0],mr.inputs[0])
    mx=N(nt,'ShaderNodeMix',data_type='RGBA'); mx.inputs[6].default_value=(*c1,1); mx.inputs[7].default_value=(*c2,1); L(mr.outputs[0],mx.inputs[0])
    # veins from UV
    uv=N(nt,'ShaderNodeUVMap'); sx=N(nt,'ShaderNodeSeparateXYZ'); L(uv.outputs[0],sx.inputs[0])
    a=N(nt,'ShaderNodeMath',operation='SUBTRACT'); L(sx.outputs['X'],a.inputs[0]); a.inputs[1].default_value=0.5
    ab=N(nt,'ShaderNodeMath',operation='ABSOLUTE'); L(a.outputs[0],ab.inputs[0])
    side=N(nt,'ShaderNodeMath',operation='MULTIPLY_ADD'); L(sx.outputs['Y'],side.inputs[0]); side.inputs[1].default_value=9; 
    sb=N(nt,'ShaderNodeMath',operation='MULTIPLY_ADD'); L(ab.outputs[0],sb.inputs[0]); sb.inputs[1].default_value=-7; L(side.outputs[0],sb.inputs[2]); side.inputs[2].default_value=0
    fr=N(nt,'ShaderNodeMath',operation='FRACT'); L(sb.outputs[0],fr.inputs[0])
    v1=N(nt,'ShaderNodeMapRange'); v1.inputs[1].default_value=0.0; v1.inputs[2].default_value=0.14; v1.inputs[3].default_value=1; v1.inputs[4].default_value=0; L(fr.outputs[0],v1.inputs[0])
    v2=N(nt,'ShaderNodeMapRange'); v2.inputs[1].default_value=0.012; v2.inputs[2].default_value=0.05; v2.inputs[3].default_value=1; v2.inputs[4].default_value=0; L(ab.outputs[0],v2.inputs[0])
    vm=N(nt,'ShaderNodeMath',operation='MAXIMUM'); L(v1.outputs[0],vm.inputs[0]); L(v2.outputs[0],vm.inputs[1])
    vs=N(nt,'ShaderNodeMath',operation='MULTIPLY'); L(vm.outputs[0],vs.inputs[0]); vs.inputs[1].default_value=0.42
    lt=N(nt,'ShaderNodeMix',data_type='RGBA'); L(vs.outputs[0],lt.inputs[0]); L(mx.outputs[2],lt.inputs[6]); lt.inputs[7].default_value=(min(c2[0]*2.2+.02,1),min(c2[1]*1.8+.03,1),c2[2]*1.4,1)
    col=lt.outputs[2]
    L(col,b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough
    bp=N(nt,'ShaderNodeBump'); bp.inputs['Strength'].default_value=0.35; bp.inputs['Distance'].default_value=0.012; L(vm.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    tr=N(nt,'ShaderNodeBsdfTranslucent')
    bc=N(nt,'ShaderNodeHueSaturation'); bc.inputs['Value'].default_value=1.9; bc.inputs['Saturation'].default_value=1.1; L(col,bc.inputs['Color']); L(bc.outputs[0],tr.inputs['Color'])
    ms=N(nt,'ShaderNodeMixShader'); ms.inputs[0].default_value=trans; L(b.outputs[0],ms.inputs[1]); L(tr.outputs[0],ms.inputs[2]); L(ms.outputs[0],out.inputs['Surface'])
    return m

cols={}
def coll(n):
    if n not in cols:
        c=bpy.data.collections.new(n); S.collection.children.link(c); cols[n]=c
    return cols[n]
def obj(name,me,layer,loc=(0,0,0),rot=None,scale=None,sw=None):
    o=bpy.data.objects.new(name,me); coll(layer).objects.link(o); o.location=loc
    if rot is not None: o.rotation_euler=rot
    if scale is not None: o.scale=scale
    o['sw']=float(sw or 0.0)
    return o
def meshfrom(name,V,F,m,UV=None,vsw=None,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],F)
    if UV:
        l=me.uv_layers.new()
        for p in me.polygons:
            for li in p.loop_indices: l.data[li].uv=UV[me.loops[li].vertex_index]
    if vsw:
        at=me.attributes.new('vsw','FLOAT','POINT')
        for i,v in enumerate(vsw): at.data[i].value=v
    if smooth:
        for p in me.polygons: p.use_smooth=True
    me.materials.append(m); return me

def ground_h(x,y):
    u=x/SX
    h=0.30+0.15*max(-1,min(y,6.5))+0.55*math.exp(-((u+4.4)/1.9)**2)*max(0,min(1,y/3+0.2))+0.62*math.exp(-((u-4.7)/1.7)**2)*max(0,min(1,y/3+0.25))
    h+=0.07*noise.noise(Vector((x*0.9,y*0.9,0.3)))+0.025*noise.noise(Vector((x*3.1,y*3.1,1.3)))
    return h
def sandness(x,y):
    c=1.1+0.55*math.sin(y*1.05+0.4)+0.12*y
    w=1.75-0.27*y+0.35*noise.noise(Vector((x*1.3,y*1.7,5)))
    return max(0,min(1,(w-abs(x/SX-c))*(SX if WIDE else 0.72)/0.16+0.5))

rockM=pbr('rock','Rock051',0.62,(0.17,0.18,0.23),0.55,1.0,0.7,0.95)
rockD=pbr('rockd','Rock030',0.75,(0.24,0.22,0.30),0.6,1.0,0.7,1.0)
woodM=pbr('wood','Bark012',0.95,(0.27,0.17,0.11),0.68,1.0,0.8,0.95,algae=0.62)
soilM=pbr('soil','Gravel040',0.8,(0.45,0.38,0.30),0.85,1.0,0.8,0.85,algae=0.2)
groundM=mat('ground2')
def _ground():
    nt=groundM.node_tree; L=nt.links.new
    a=pbr('','Gravel040',0.8,(0.085,0.085,0.12),0.7,1.0,0.7,0.85,0.0,into=groundM)
    b=pbr('','Gravel023',1.15,(0.17,0.155,0.205),0.75,0.8,0.6,0.9,0.0,into=groundM)
    at=N(nt,'ShaderNodeAttribute',attribute_name='sandf'); ge=N(nt,'ShaderNodeNewGeometry')
    nz=N(nt,'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=17; nz.inputs['Detail'].default_value=4; L(ge.outputs['Position'],nz.inputs['Vector'])
    ad=N(nt,'ShaderNodeMath',operation='MULTIPLY_ADD'); L(nz.outputs['Fac'],ad.inputs[0]); ad.inputs[1].default_value=2.4; L(at.outputs['Fac'],ad.inputs[2])
    mr=N(nt,'ShaderNodeMapRange'); mr.inputs[1].default_value=1.55; mr.inputs[2].default_value=1.85; L(ad.outputs[0],mr.inputs[0])
    ms=N(nt,'ShaderNodeMixShader'); L(mr.outputs[0],ms.inputs[0]); L(a.outputs[0],ms.inputs[1]); L(b.outputs[0],ms.inputs[2]); L(ms.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
_ground()
peb=[pbr(f'peb{i}',t,2.2,c,0.55,0.5,0.6,1.0) for i,(t,c) in enumerate([('Rock051',(0.25,0.25,0.32)),('Rock030',(0.5,0.42,0.55)),('Rock051',(0.1,0.1,0.13))])]

# ---------- substrate
def substrate():
    nx,ny=440,260; V=[];F=[];mi=[]
    for j in range(ny+1):
        y=-2.2+13.8*j/ny
        for i in range(nx+1):
            x=-9+18*i/nx; s=sandness(x,y)
            V.append((x,y,ground_h(x,y)-0.05*s+(1-s)*0.012*noise.noise(Vector((x*11,y*11,2)))))
    for j in range(ny):
        for i in range(nx):
            a=j*(nx+1)+i; F.append((a,a+1,a+nx+2,a+nx+1))
    me=meshfrom('ground',V,F,groundM)
    at=me.attributes.new('sandf','FLOAT','POINT')
    for i,v in enumerate(V):
        x,y,_=v; c=1.1+0.55*math.sin(y*1.05+0.4)+0.12*y; w=1.75-0.27*y+0.35*noise.noise(Vector((x*1.3,y*1.7,5)))
        at.data[i].value=max(0,min(1,(w-abs(x/SX-c))*(SX if WIDE else 0.72)/0.55+0.5))
    obj('ground',me,'hard')

def rockmesh(seed,sub,m,rough=1.0):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
    off=Vector((seed*3.17,seed*1.31,seed*7.7))
    planes=[]
    r=random.Random(seed)
    for k in range(11):
        n=Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized(); planes.append((n,r.uniform(0.6,0.95)))
    for v in bm.verts:
        p=v.co.copy()
        for n,d in planes:
            e=p.dot(n)-d
            if e>0: p-=n*e*0.92
        a=noise.fractal(p*1.15+off,1.0,2.1,5)
        rid=1-abs(noise.noise(p*2.4+off)); 
        strat=noise.noise(Vector((p.x*0.7,p.y*0.7,p.z*6.0+0.7*noise.noise(p*1.5+off)))+off)
        p*=1+rough*(0.17*a+0.11*(rid**3-0.35)+0.05*strat+0.025*noise.fractal(p*7+off,1,2,3))
        v.co=p
    me=bpy.data.meshes.new('rk'); bm.to_mesh(me); bm.free(); me.materials.append(m); return me

def rock(x,y,sx,sy,sz,seed,m=None,tilt=0.0,sink=0.35):
    me=rockmesh(seed,7 if max(sx,sz)>0.7 else 6,m or rockM)
    # bake scale into mesh so the texture keeps its size
    me.transform(Matrix.Diagonal((sx,sy,sz,1)))
    obj('rock',me,'hard',(x,y,ground_h(x,y)+sz*(1-sink*2)*0.5),Euler((random.uniform(-.15,.15),tilt,random.uniform(0,6.3))) if sx<0.4 else Euler((random.uniform(-.1,.1),tilt,random.uniform(-.4,.4))))

def tube(pts,r0,r1,m,layer,seed,sides=34,rough=0.36):
    # catmull-rom
    P=[Vector(p) for p in pts]; P=[P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]
    path=[]
    for i in range(1,len(P)-2):
        for k in range(24):
            t=k/24; a,b,c,d=P[i-1],P[i],P[i+1],P[i+2]
            path.append(0.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    path.append(P[-2]); n=len(path); V=[];F=[]; up=Vector((0,1,0.13)).normalized(); prev=None
    for i,p in enumerate(path):
        t=i/(n-1); tg=(path[min(i+1,n-1)]-path[max(i-1,0)]).normalized()
        a=tg.cross(up if prev is None else prev).normalized(); b=tg.cross(a).normalized(); prev=b if prev is None else (a.cross(tg)).normalized()
        a=tg.orthogonal() if a.length<0.5 else a
        rr=r0+(r1-r0)*t**0.8
        for s in range(sides):
            an=2*math.pi*s/sides; d=a*math.cos(an)+b*math.sin(an)
            q=Vector((math.cos(an)*3.1,math.sin(an)*3.1,t*n*0.03+seed*9))
            k=1+rough*noise.fractal(q*0.8,1,2,4)+0.16*(1-abs(noise.noise(Vector((q.x*2,q.y*2,q.z*0.35)))))**4
            k*=1+0.30*noise.noise(p*3.3)+0.12*noise.noise(p*8.7)
            V.append(p+d*rr*k)
    for i in range(n-1):
        for s in range(sides):
            a=i*sides+s; b=i*sides+(s+1)%sides; F.append((a,b,b+sides,a+sides))
    F.append(tuple(range(sides))[::-1]); F.append(tuple(range((n-1)*sides,n*sides)))
    obj('wood',meshfrom('wood',V,F,m,smooth=True),layer)
    return path

WOOD=[]
def limb(pts,r0,r1,seed,twigs=3):
    if not WIDE:
        pts=[(x*0.66,y,z*ZS) for x,y,z in pts]; r0*=0.9
    path=tube(pts,r0,r1,woodM,'hard',seed); WOOD.append((path,r0,r1))
    r=random.Random(seed)
    for k in range(twigs):
        i=int(len(path)*r.uniform(0.25,0.85)); p=path[i]; t=i/(len(path)-1); rr=r0+(r1-r0)*t**0.8
        d=(path[min(i+3,len(path)-1)]-path[max(i-3,0)]).normalized()
        s=Vector((r.uniform(-1,1),r.uniform(-.6,.6),r.uniform(0.1,1))).normalized()
        L=r.uniform(0.35,1.0)
        m1=p+(d*0.5+s).normalized()*L*0.55+Vector((r.uniform(-.1,.1),0,r.uniform(-.1,.1)))
        e=m1+(d*0.7+s*0.5+Vector((r.uniform(-.5,.5),0,r.uniform(-.4,.5)))).normalized()*L*0.55
        tube([p,m1,e],rr*0.5,0.008,woodM,'hard',seed*31+k,sides=12,rough=0.2)

# ---------- leaves
def bladeleaf(m,length=1.0,width=0.5,fold=0.25,curl=0.25,shape='oval',wav=0.0,nu=9,nv=22,seed=0):
    V=[];F=[];UV=[]
    for j in range(nv+1):
        t=j/nv
        if shape=='oval': w=math.sin(math.pi*min(t*0.96+0.02,1))**0.75*(1-0.25*t)
        elif shape=='lance': w=math.sin(math.pi*(t**0.8)*0.99+0.01)**0.9
        else: w=math.sin(math.pi*(t**0.7))**0.8
        w*=width*0.5
        for i in range(nu+1):
            u=i/nu; s=(u-0.5)*2
            x=s*w; y=t*length
            z=fold*abs(s)*w - curl*length*t*t + wav*width*math.sin(t*17+seed+s)*abs(s)**2
            V.append((x,y,z)); UV.append((u,t))
    for j in range(nv):
        for i in range(nu):
            a=j*(nu+1)+i; F.append((a,a+1,a+nu+2,a+nu+1))
    return meshfrom('leaf',V,F,m,UV)

greenA=leafmat('gA',(0.020,0.105,0.008),(0.115,0.30,0.018))
greenB=leafmat('gB',(0.065,0.20,0.010),(0.30,0.46,0.030),0.52)
greenD=leafmat('gD',(0.006,0.040,0.007),(0.030,0.115,0.014),0.25,0.3)
red=leafmat('red',(0.16,0.012,0.010),(0.46,0.085,0.018),0.5)
orange=leafmat('orange',(0.28,0.075,0.008),(0.40,0.30,0.025),0.55)
olive=leafmat('olive',(0.075,0.095,0.007),(0.22,0.20,0.020),0.4)
moss=leafmat('moss',(0.012,0.060,0.003),(0.085,0.22,0.010),0.35,0.55)
carpet=leafmat('carpet',(0.045,0.16,0.006),(0.22,0.42,0.022),0.45,0.35)
stemM=leafmat('stem',(0.06,0.09,0.012),(0.14,0.17,0.03),0.1)

def cache(fn,n):
    return [fn(k) for k in range(n)]

def stemplant(x,y,h,m,kind,layer,z=None):
    z=ground_h(x,y)-0.05 if z is None else z
    lean=Vector((random.uniform(-.25,.25),random.uniform(-.15,.15),0))
    ph=random.uniform(0,6); pts=[]
    n=14
    for i in range(n+1):
        t=i/n; pts.append(Vector((x,y,z))+lean*h*t*t+Vector((0.05*math.sin(t*5+ph),0.04*math.cos(t*4+ph),h*t)))
    V=[];F=[];sw=[]
    for i,p in enumerate(pts):
        r=0.016*(1-0.6*i/n)
        for s in range(5):
            a=s*1.2566; V.append(p+Vector((math.cos(a)*r,math.sin(a)*r,0))); sw.append(min(1,(p.z-z)/2.4))
    for i in range(n):
        for s in range(5):
            a=i*5+s;b=i*5+(s+1)%5;F.append((a,b,b+5,a+5))
    obj('stem',meshfrom('stem',V,F,stemM,vsw=sw),layer)
    meshes=KINDS[(kind,m.name)]
    spacing={'round':0.085,'needle':0.07,'big':0.15}[kind]
    d=0.15; node=0
    while d<h:
        t=d/h; i=min(int(t*n),n-1); p=pts[i].lerp(pts[i+1],t*n-i)
        k={'round':2,'needle':6,'big':2}[kind]
        for q in range(k):
            az=ph+node*1.57+q*2*math.pi/k+random.uniform(-.25,.25)
            el=random.uniform(0.05,0.6)+0.8*max(0,t-0.82)*4
            sc=(1-0.55*max(0,t-0.75)*4*0.7)*random.uniform(0.8,1.15)*(0.65+0.35*min(1,t*2.5))
            obj('lf',random.choice(meshes),layer,p,Euler((el,random.uniform(-.35,.35),az),'XYZ'),(sc,)*3,min(1,(p.z-z)/2.4))
        d+=spacing*random.uniform(0.8,1.2); node+=1

KINDS={}
def mkkinds():
    for m in (greenA,greenB,red,orange,olive,greenD):
        KINDS[('round',m.name)]=cache(lambda k:bladeleaf(m,0.17,0.12,0.3,random.uniform(0.1,.5),'oval',0.02,7,10,k),4)
        KINDS[('needle',m.name)]=cache(lambda k:bladeleaf(m,0.25,0.030,0.3,random.uniform(-.1,.55),'lance',0,3,10,k),4)
        KINDS[('big',m.name)]=cache(lambda k:bladeleaf(m,0.36,0.14,0.28,random.uniform(0.15,.6),'lance',0.05,7,18,k),4)

def vallis(x,y,count,hmin,hmax,m,layer,width=0.085,spread=0.25):
    for c in range(count):
        bx=x+random.gauss(0,spread); by=y+random.gauss(0,spread*0.6); z=ground_h(bx,by)-0.05
        h=random.uniform(hmin,hmax); lx=random.uniform(-.35,.35); ly=random.uniform(-.3,.2); ph=random.uniform(0,6); tw=random.uniform(-2.5,2.5)
        n=46; V=[];F=[];UV=[];sw=[]
        w0=width*random.uniform(0.7,1.25)
        for j in range(n+1):
            t=j/n
            bend=lx*h*t*t+0.07*math.sin(t*6+ph)*t
            over=max(0,t-0.78)
            cz=z+h*t-over*over*h*1.3
            c0=Vector((bx+bend+over*over*h*1.8*(1 if lx>0 else -1),by+ly*h*t*t,cz))
            a=tw*t+ph; ax=Vector((math.cos(a*0.6)*1,math.sin(a*0.6),0))
            w=w0*0.5*(1-t**6)*(0.6+0.4*min(1,t*6))
            nrm=Vector((-ax.y,ax.x,0))
            for i,s in enumerate((-1,-0.5,0,0.5,1)):
                V.append(c0+ax*w*s+nrm*w*0.35*abs(s)); UV.append(((s+1)/2,t*h*1.6)); sw.append(min(1,h*t/2.6))
        for j in range(n):
            for i in range(4):
                a=j*5+i;F.append((a,a+1,a+6,a+5))
        obj('val',meshfrom('val',V,F,m,UV,sw),layer)

def rosette(x,y,z,n,L,W,m,layer,sway=0.25,elmin=0.35,elmax=1.35):
    meshes=[bladeleaf(m,L,W,0.22,random.uniform(0.15,.5),'oval',0.035,11,26,k) for k in range(4)]
    for k in range(n):
        az=k*2.399+random.uniform(-.3,.3); el=random.uniform(elmin,elmax); sc=random.uniform(0.6,1.1)
        d=Vector((-math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el)))
        base=Vector((x,y,z))+Vector((d.x,d.y,0))*0.05
        pl=L*random.uniform(0.25,0.7)
        tip=base+d*pl
        tube([base,base+d*pl*0.5+Vector((0,0,0.03)),tip],0.016,0.010,stemM,layer,k,sides=5,rough=0)
        obj('rl',random.choice(meshes),layer,tip,Euler((el*0.55-0.1,random.uniform(-.5,.5),az),'XYZ'),(sc,)*3,sway*random.uniform(.3,.8))

def tuft(p,r,count,meshes,layer,sw=0.0,flat=0.6,sc=(0.6,1.2)):
    for i in range(count):
        while True:
            d=Vector((random.uniform(-1,1),random.uniform(-1,1),random.uniform(-1,1)))
            if d.length<1: break
        q=Vector(p)+Vector((d.x*r,d.y*r,d.z*r*flat))
        obj('t',random.choice(meshes),layer,q,Euler((random.uniform(-0.2,1.2),random.uniform(-.8,.8),random.uniform(0,6.3))),(random.uniform(*sc),)*3,sw)

# ====================================================================== Monster Aquarium: the abyss
import json
import numpy as np
from skimage import measure
GLOW={}
def socket_rgb(nt,c):
    n=N(nt,'ShaderNodeRGB'); n.outputs[0].default_value=(*c,1); return n.outputs[0]
def mth(nt,op,a,b=None):
    n=N(nt,'ShaderNodeMath',operation=op)
    for i,v in enumerate((a,b)):
        if v is None: continue
        if isinstance(v,(int,float)): n.inputs[i].default_value=v
        else: nt.links.new(v,n.inputs[i])
    return n.outputs[0]
def mixc(nt,f,a,b,bt='MIX'):
    n=N(nt,'ShaderNodeMix',data_type='RGBA',blend_type=bt)
    for i,v in ((0,f),(6,a),(7,b)):
        if isinstance(v,(int,float)): n.inputs[i].default_value=v
        elif isinstance(v,tuple): n.inputs[i].default_value=(*v,1)
        else: nt.links.new(v,n.inputs[i])
    return n.outputs[2]
def sstep(nt,v,a,b):
    n=N(nt,'ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); nt.links.new(v,n.inputs[0]); n.inputs[1].default_value=a; n.inputs[2].default_value=b; return n.outputs[0]
def setglow(m,sock):
    nt=m.node_tree; b=nt.nodes['Principled BSDF']
    nt.links.new(sock,b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=1.0; GLOW[m.name]=sock
def pos(nt):
    return N(nt,'ShaderNodeNewGeometry').outputs['Position']
def noisef(nt,scale,detail=4):
    n=N(nt,'ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; nt.links.new(pos(nt),n.inputs['Vector']); return n.outputs['Fac']
def vorf(nt,scale,feature='F1'):
    n=N(nt,'ShaderNodeTexVoronoi',feature=feature); n.inputs['Scale'].default_value=scale; nt.links.new(pos(nt),n.inputs['Vector']); return n.outputs['Distance']

def lichen(m,color,strength=1.4,patch=0.6,dots=26,thr=0.2):
    """patches of luminous dots on an existing rock material"""
    nt=m.node_tree
    d=mth(nt,'SUBTRACT',1.0,sstep(nt,vorf(nt,dots),thr*0.5,thr))
    f=mth(nt,'MULTIPLY',d,sstep(nt,noisef(nt,2.3,5),patch-0.04,patch+0.06))
    setglow(m,mixc(nt,f,(0,0,0),tuple(c*strength for c in color)))
    return m
basaltC=lichen(pbr('basC','Rock030',0.9,(0.2,0.22,0.28),0.5,1.0,0.6,1.0),(0.05,0.9,0.85),1.5,0.60)
basaltV=lichen(pbr('basV','Rock051',0.7,(0.18,0.16,0.24),0.5,1.0,0.6,1.0),(0.75,0.15,1.0),1.5,0.61)
bone=pbr('bone','Rock051',1.5,(1.05,0.93,0.72),0.55,0.8,0.55,1.35,algae=0.0)
def _bone():
    nt=bone.node_tree; b=nt.nodes['Principled BSDF']
    src=b.inputs['Base Color'].links[0].from_socket
    stain=mixc(nt,sstep(nt,noisef(nt,3.2,6),0.42,0.68),(0.20,0.12,0.075),(0.62,0.55,0.40))
    pores=mixc(nt,sstep(nt,vorf(nt,30,'DISTANCE_TO_EDGE'),0.0,0.07),(0.35,0.3,0.25),(1.0,1.0,1.0))
    c=mixc(nt,1.0,mixc(nt,0.6,src,stain),pores,'MULTIPLY')
    nt.links.new(c,b.inputs['Base Color'])
_bone()

def crystalmat(name,col,strength):
    m=mat(name); nt=m.node_tree; b=nt.nodes['Principled BSDF']
    uv=N(nt,'ShaderNodeUVMap'); sx=N(nt,'ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs[0],sx.inputs[0])
    h=sx.outputs['Y']
    b.inputs['Base Color'].default_value=(col[0]*0.18,col[1]*0.18,col[2]*0.18,1); b.inputs['Roughness'].default_value=0.06; b.inputs['Coat Weight'].default_value=1.0; b.inputs['Metallic'].default_value=0.35
    core=mth(nt,'ADD',0.04,mth(nt,'POWER',h,2.2))
    veins=mth(nt,'ADD',0.45,mth(nt,'MULTIPLY',sstep(nt,noisef(nt,9,3),0.35,0.7),1.1))
    lw=N(nt,'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value=0.3
    edge=mth(nt,'ADD',0.55,mth(nt,'MULTIPLY',lw.outputs['Facing'],0.9))
    f=mth(nt,'MULTIPLY',mth(nt,'MULTIPLY',core,veins),edge)
    c=mixc(nt,sstep(nt,h,0.75,1.0),tuple(x*strength*0.8 for x in col),tuple((0.4+x*0.6)*strength for x in col))
    setglow(m,mixc(nt,f,(0,0,0),c))
    return m
cryC=crystalmat('cryC',(0.02,0.72,1.0),1.5); cryM=crystalmat('cryM',(1.0,0.05,0.68),1.25); cryG=crystalmat('cryG',(0.1,1.0,0.55),1.1)

def grad_mat(name,c0,c1,tip,tipst=2.0,tipfrom=0.7,rough=0.38,sss=0.25,dots=None,trans=0.0):
    """colour runs along UV.y; the tips glow"""
    m=mat(name); nt=m.node_tree; b=nt.nodes['Principled BSDF']
    uv=N(nt,'ShaderNodeUVMap'); sx=N(nt,'ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs[0],sx.inputs[0]); v=sx.outputs['Y']
    c=mixc(nt,v,c0,c1); c=mixc(nt,sstep(nt,noisef(nt,22),0.35,0.7),mixc(nt,1.0,c,(0.55,0.5,0.55),'MULTIPLY'),c)
    nt.links.new(c,b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough; b.inputs['Coat Weight'].default_value=0.35
    bp=N(nt,'ShaderNodeBump'); bp.inputs['Strength'].default_value=0.6; bp.inputs['Distance'].default_value=0.012; nt.links.new(vorf(nt,55),bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
    g=mixc(nt,sstep(nt,v,tipfrom,1.0),(0,0,0),tuple(x*tipst for x in tip))
    if dots:
        dc,sc,st=dots
        d=mth(nt,'SUBTRACT',1.0,sstep(nt,vorf(nt,sc),0.1,0.2))
        g=mixc(nt,1.0,g,mixc(nt,d,(0,0,0),tuple(x*st for x in dc)),'ADD')
    setglow(m,g)
    return m
corR=grad_mat('corR',(0.10,0.006,0.02),(0.55,0.03,0.04),(1.0,0.45,0.08),2.0,0.78)
corV=grad_mat('corV',(0.045,0.012,0.12),(0.25,0.05,0.45),(0.15,0.95,1.0),1.8,0.76)
corP=grad_mat('corP',(0.20,0.01,0.10),(0.75,0.07,0.35),(1.0,0.55,0.95),1.5,0.8)
spong=grad_mat('spong',(0.035,0.02,0.09),(0.20,0.07,0.34),(0.35,0.55,1.0),1.8,0.9,0.55,dots=((0.2,0.85,1.0),24,0.9))
anemA=grad_mat('anemA',(0.10,0.005,0.07),(0.55,0.04,0.30),(1.0,0.35,0.8),2.2,0.82,0.25)
anemB=grad_mat('anemB',(0.004,0.06,0.07),(0.015,0.36,0.30),(0.35,1.0,0.75),2.0,0.8,0.25)
anemC=grad_mat('anemC',(0.12,0.025,0.002),(0.62,0.17,0.008),(1.0,0.75,0.2),2.2,0.82,0.25)
shroomS=grad_mat('shS',(0.10,0.13,0.17),(0.28,0.4,0.46),(0.1,0.8,1.0),0.5,0.6,0.5)
shroomC=grad_mat('shC',(0.008,0.07,0.12),(0.03,0.22,0.32),(0.15,0.9,1.0),2.2,0.8,0.28,dots=((0.45,1.0,0.9),30,1.8))
shroomV=grad_mat('shV',(0.06,0.012,0.12),(0.28,0.06,0.36),(0.9,0.35,1.0),2.0,0.8,0.28,dots=((1.0,0.65,1.0),30,1.6))
kelpP=leafmat('kelpP',(0.030,0.006,0.075),(0.20,0.035,0.30),0.55,0.35)
kelpT=leafmat('kelpT',(0.003,0.035,0.045),(0.012,0.20,0.19),0.55,0.35)
kelpD=leafmat('kelpD',(0.002,0.016,0.026),(0.006,0.07,0.09),0.35,0.35)
stoneF=pbr('ruin','Rock030',1.1,(0.62,0.66,0.75),0.8,1.0,0.5,1.0)
lamp=mat('lamp'); setglow(lamp,socket_rgb(lamp.node_tree,(0.35,1.3,1.5)))
ember=mat('ember'); setglow(ember,socket_rgb(ember.node_tree,(2.6,0.6,0.04)))

def ptlight(loc,color,energy,size=0.08):
    l=bpy.data.lights.new('p','POINT'); l.energy=energy; l.color=color; l.shadow_soft_size=size
    o=bpy.data.objects.new('p',l); S.collection.objects.link(o); o.location=loc; o.visible_camera=False

def stube(pts,r0,r1,m,layer,sides=9,n=24,sway=0.0,v0=0.0,v1=1.0,swz=None):
    """smooth tapered tube with UV along its length"""
    P=[Vector(p) for p in pts]; P=[P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]; segs=len(P)-3; path=[]
    for j in range(n+1):
        s=j/n*segs; i=min(int(s),segs-1); t=s-i; a,b,c,d=P[i],P[i+1],P[i+2],P[i+3]
        path.append(0.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    V=[];F=[];UV=[];sw=[];prev=None
    for i,p in enumerate(path):
        t=i/n; tg=(path[min(i+1,n)]-path[max(i-1,0)]).normalized()
        a=tg.orthogonal().normalized() if prev is None else (prev-tg*prev.dot(tg)).normalized(); prev=a; b=tg.cross(a)
        r=r0+(r1-r0)*t
        if i==n: r*=0.5
        for k in range(sides):
            an=2*math.pi*k/sides; V.append(p+(a*math.cos(an)+b*math.sin(an))*r); UV.append((k/sides,v0+(v1-v0)*t)); sw.append(sway*t**1.3)
    for i in range(n):
        for k in range(sides):
            q=i*sides+k; s=i*sides+(k+1)%sides; F.append((q,s,s+sides,q+sides))
    F.append(tuple(range(n*sides,(n+1)*sides)))
    obj('st',meshfrom('st',V,F,m,UV,sw if sway else None),layer)
    return path

def crystal(base,d,length,r,m,layer):
    base=Vector(base); d=Vector(d).normalized(); a=d.orthogonal().normalized(); b=d.cross(a)
    rot=random.uniform(0,1)
    rings=[(0,r*0.9),(0.72*length,r),(length,0.002)]
    V=[];F=[];UV=[]
    for h,rr in rings:
        for k in range(6):
            an=(k+rot)*math.pi/3
            V.append(base+d*(h+(random.uniform(-.04,.04)*length if 0<h<length else 0))+(a*math.cos(an)+b*math.sin(an))*rr*random.uniform(.85,1.15)); UV.append((k/6,h/length))
    for i in range(2):
        for k in range(6):
            q=i*6+k; s=i*6+(k+1)%6; F.append((q,s,s+6,q+6))
    obj('cry',meshfrom('cry',V,F,m,UV,smooth=False),layer)

def cluster(x,y,n,hmax,m,layer='hard',spread=0.28,light=None,z=None):
    z=ground_h(x,y)-0.08 if z is None else z
    for k in range(n):
        dx=random.gauss(0,spread*0.6); dy=random.gauss(0,spread*0.4)
        f=math.exp(-(dx/spread)**2*1.2)
        ln=hmax*(0.28+0.72*f*random.uniform(.7,1.0)) if k else hmax
        d=(dx*1.5+random.uniform(-.15,.15),dy*1.2+random.uniform(-.2,.1),1.0)
        crystal((x+dx,y+dy,z-0.05),d,ln,ln*random.uniform(.085,.13),m,layer)
    if light:
        col,e=light; ptlight((x,y-spread-0.12,z+hmax*0.45),col,e,0.15)

def branchcoral(x,y,h,m,layer,z=None,spreadx=1.0,r=0.045,sway=0.12,flat=0.35,seed=0):
    z=ground_h(x,y)-0.05 if z is None else z
    R=random.Random(seed*13+int(h*100))
    def grow(p,d,ln,rad,depth,v0):
        mid=p+d*ln*0.5+Vector((R.uniform(-.2,.2),R.uniform(-.1,.1),R.uniform(-.1,.2)))*ln
        end=p+(d*ln)+Vector((R.uniform(-.2,.2)*ln,R.uniform(-.1,.1)*ln,ln*0.25))
        v1=v0+(1-v0)/max(depth,1)
        stube([p,mid,end],rad,rad*0.68,m,layer,8,10,sway*(1-depth*0.2),v0,v1)
        if depth<=1: return
        for k in range(R.choice((2,2,3))):
            nd=(d*0.55+Vector((R.uniform(-1,1)*spreadx,R.uniform(-1,1)*flat,R.uniform(.35,1.0)))).normalized()
            grow(end,nd,ln*R.uniform(.68,.85),rad*0.68,depth-1,v1)
    for k in range(3):
        grow(Vector((x+R.uniform(-.08,.08),y,z)),Vector((R.uniform(-.6,.6),R.uniform(-.3,.2),1)).normalized(),h*0.36,r,4,0.0)

def anemone(x,y,rad,ln,m,layer,n=90,z=None):
    z=ground_h(x,y) if z is None else z
    stube([(x,y,z-0.08),(x,y,z+rad*0.5),(x,y,z+rad*0.85)],rad*0.9,rad*0.62,m,layer,18,8,0,0,0.25)
    for k in range(n):
        t=math.sqrt((k+0.5)/n); a=k*2.39996
        bx,by=math.cos(a)*rad*t*0.75,math.sin(a)*rad*t*0.55
        b=Vector((x+bx,y+by,z+rad*0.8-0.15*rad*t))
        L=ln*random.uniform(.65,1.15)
        out=Vector((bx/rad*1.5,by/rad*1.1,1.0-t*0.55)).normalized()
        p1=b+out*L*0.5+Vector((0,0,L*0.12)); p2=p1+(out+Vector((random.uniform(-.5,.5),random.uniform(-.3,.3),random.uniform(-.2,.9)))).normalized()*L*0.5
        stube([b,p1,p2],0.021*ln/0.4,0.008*ln/0.4,m,layer,6,10,0.34,0.15,1.0)

def dome(x,y,z,r,hh,m,layer,tilt=(0,0),sway=0.0):
    nr,na=14,36; V=[];F=[];UV=[]
    for i in range(nr+1):
        t=i/nr  # 0 top, 1 rim
        ph=t*math.pi*0.56
        for k in range(na):
            a=2*math.pi*k/na
            rr=r*math.sin(ph)/math.sin(math.pi*0.5)*(1+0.045*math.sin(a*9)*t**4)
            zz=hh*math.cos(ph)
            V.append(Vector((x+rr*math.cos(a)+tilt[0]*zz,y+rr*math.sin(a),z+zz+tilt[1]*rr*math.cos(a)))); UV.append((k/na,t))
    for i in range(nr):
        for k in range(na):
            q=i*na+k; s=i*na+(k+1)%na; F.append((q,q+na,s+na,s))
    obj('dm',meshfrom('dm',V,F,m,UV,[sway]*len(V) if sway else None),layer)

def mushrooms(x,y,n,h,m,layer,spread=0.3,z=None):
    for k in range(n):
        bx=x+random.gauss(0,spread); by=y+random.gauss(0,spread*0.5); bz=(ground_h(bx,by) if z is None else z)-0.04
        hh=h*random.uniform(.35,1.0); lean=random.uniform(-.25,.25)*hh
        top=Vector((bx+lean,by-0.05*hh,bz+hh))
        stube([(bx,by,bz),(bx+lean*0.3,by,bz+hh*0.55),top],0.028*hh/0.4,0.016*hh/0.4,shroomS,layer,8,12,0.03)
        r=hh*random.uniform(.28,.46)
        dome(top.x,top.y,top.z-r*0.22,r,r*0.62,m,layer,(lean/hh*0.4,random.uniform(-.15,.15)),0.03)

def sponge(x,y,n,h,layer,z=None):
    for k in range(n):
        bx=x+random.uniform(-.28,.28); by=y+random.uniform(-.14,.14); bz=(ground_h(bx,by) if z is None else z)-0.06
        hh=h*random.uniform(.45,1.0); R=hh*0.13; lean=random.uniform(-.22,.22)
        nz_,na=22,22; V=[];F=[];UV=[];off=random.uniform(0,50)
        prof=[(t,R*(0.72+0.2*math.sin(t*3)+0.48*t**5),0) for t in [i/16 for i in range(17)]]
        prof+=[(1.01,R*1.1,0),(0.99,R*0.84,1),(0.9,R*0.7,2),(0.7,R*0.55,2),(0.5,R*0.3,2)]
        for t,rr,inner in prof:
            for j in range(na):
                a=2*math.pi*j/na
                q=Vector((math.cos(a)*2+off,math.sin(a)*2,t*5))
                r2=rr*(1+0.16*noise.noise(q))
                V.append(Vector((bx+lean*hh*t*t+r2*math.cos(a),by+r2*math.sin(a),bz+hh*t)))
                UV.append((j/na,min(1,t) if inner<2 else 0.1))
        for i in range(len(prof)-1):
            for j in range(na):
                q=i*na+j; s=i*na+(j+1)%na; F.append((q,s,s+na,q+na))
        obj('sp',meshfrom('sp',V,F,spong,UV),layer)

def braincoral(x,y,r,c_base,c_glow,name,layer='hard',z=None):
    z=ground_h(x,y)+r*0.22 if z is None else z
    m=mat(name); nt=m.node_tree; b=nt.nodes['Principled BSDF']
    nz=N(nt,'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=5.5; nz.inputs['Detail'].default_value=1; nt.links.new(pos(nt),nz.inputs['Vector'])
    wav=mth(nt,'ABSOLUTE',mth(nt,'SINE',mth(nt,'MULTIPLY',nz.outputs['Fac'],62)))
    nt.links.new(mixc(nt,sstep(nt,wav,0.1,0.8),tuple(v*0.25 for v in c_base),c_base),b.inputs['Base Color']); b.inputs['Roughness'].default_value=0.4
    bp=N(nt,'ShaderNodeBump'); bp.inputs['Strength'].default_value=1.0; bp.inputs['Distance'].default_value=0.05; nt.links.new(wav,bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
    setglow(m,mixc(nt,mth(nt,'SUBTRACT',1.0,sstep(nt,wav,0.02,0.24)),(0,0,0),c_glow))
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=5,radius=r)
    for v in bm.verts:
        v.co*=1+0.12*noise.noise(v.co*3.1/r*0.6); v.co.z*=0.72
    me=bpy.data.meshes.new('bc'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=True
    me.materials.append(m); obj('bc',me,layer,(x,y,z))

def fan(x,y,h,m,layer,z=None,seed=1):
    z=ground_h(x,y)-0.04 if z is None else z
    R=random.Random(seed)
    def grow(p,ang,ln,rad,depth,v0):
        end=p+Vector((math.sin(ang)*ln,R.uniform(-.02,.02),math.cos(ang)*ln))
        mid=p.lerp(end,0.5)+Vector((R.uniform(-.15,.15)*ln,R.uniform(-.02,.02),0))
        v1=v0+(1-v0)/max(depth,1)
        stube([p,mid,end],rad,rad*0.7,m,layer,5,6,0.22*(1-depth/7),v0,v1)
        if depth<=1: return
        for da in (-R.uniform(.25,.62),R.uniform(.25,.62))+((R.uniform(-.15,.15),) if R.random()<0.5 else ()):
            grow(end,ang*0.85+da,ln*R.uniform(.66,.84),rad*0.7,depth-1,v1)
    base=Vector((x,y,z))
    stube([base,base+Vector((0,0,h*0.14))],0.04*h,0.032*h,m,layer,8,4,0,0,0.05)
    for a in (-0.7,0.0,0.7): grow(base+Vector((0,0,h*0.12)),a,h*0.30,0.024*h,5,0.05)

# ---------- the leviathan skeleton
def sd_ell(P,c,r):
    q=(P-np.array(c))/np.array(r); k=np.linalg.norm(q,axis=-1); return (k-1)*min(r)
def sd_cap(P,a,b,ra,rb):
    a=np.array(a,float); b=np.array(b,float); ab=b-a
    t=np.clip(((P-a)@ab)/(ab@ab),0,1); return np.linalg.norm(P-a-t[...,None]*ab,axis=-1)-(ra+(rb-ra)*t)
def smin(a,b,k):
    h=np.clip(0.5+0.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def skull(ox,oy,oz,sc):
    """skull of a gigantic deep sea fish: blunt tall head, huge round eye socket, jutting lower jaw full of needle fangs"""
    step=0.016
    xs=np.arange(-1.45,1.35,step); ys=np.arange(-0.65,0.66,step); zs=np.arange(-0.25,1.55,step)
    P=np.stack(np.meshgrid(xs,ys,zs,indexing='ij'),-1)
    M=P.copy(); M[...,1]=-np.abs(M[...,1])
    d=sd_ell(P,(0.40,0,0.72),(0.62,0.40,0.55))
    d=smin(d,sd_cap(P,(0.15,0,0.82),(-0.62,0,0.66),0.30,0.14),0.14)
    d=smin(d,sd_cap(M,(-0.62,-0.07,0.66),(-0.93,-0.07,0.50),0.11,0.06),0.07)     # upper lip bone
    d=smin(d,sd_cap(M,(-0.45,-0.25,0.95),(0.28,-0.38,1.10),0.06,0.075),0.08)     # brow
    d=smin(d,sd_cap(M,(0.72,-0.36,0.45),(-0.28,-0.27,0.46),0.09,0.055),0.07)     # cheek bar
    d=smin(d,sd_cap(P,(0.45,0,1.18),(1.18,0,1.36),0.075,0.025),0.1)              # occipital blade
    d=np.maximum(d,-sd_ell(M,(-0.02,-0.36,0.78),(0.29,0.3,0.27)))                # enormous eye socket
    d=np.maximum(d,-sd_ell(M,(0.52,-0.45,0.72),(0.15,0.2,0.22)))
    d=np.maximum(d,-sd_ell(M,(0.62,-0.42,0.30),(0.2,0.2,0.1)))
    d=np.maximum(d,-sd_ell(M,(-0.58,-0.17,0.72),(0.09,0.12,0.055)))
    d=np.maximum(d,-sd_cap(P,(-1.3,0,0.28),(0.2,0,0.34),0.17,0.2))               # palate
    ring=np.abs(np.linalg.norm((M-np.array((-0.02,-0.33,0.78)))[...,[0,2]],axis=-1)-0.285)-0.028
    d=smin(d,np.maximum(ring,np.abs(M[...,1]+0.34)-0.05),0.04)                   # bony eye ring
    low=sd_cap(M,(0.70,-0.33,0.34),(-0.25,-0.29,-0.02),0.125,0.1)
    low=smin(low,sd_cap(M,(-0.25,-0.29,-0.02),(-1.12,-0.06,0.14),0.1,0.075),0.05)
    low=smin(low,sd_cap(P,(-1.12,0,0.14),(-1.19,0,0.30),0.08,0.03),0.05)
    d=np.minimum(d,low)
    v,f,_,_=measure.marching_cubes(d,0.0,spacing=(step,)*3)
    v+=np.array([xs[0],ys[0],zs[0]])
    V=[]
    for p in v:
        q=Vector(p)
        n=noise.fractal(q*5.1,1.0,2.0,4); w=noise.noise(q*13)
        q+=Vector((n,n*0.6,n))*0.016+Vector((w,w,w))*0.005
        V.append(Vector((ox,oy,oz))+q*sc)
    obj('skull',meshfrom('skull',V,[tuple(int(i) for i in t[::-1]) for t in f],bone),'hard')
    T=lambda x,y,z:(ox+x*sc,oy+y*sc,oz+z*sc)
    for side in (-1,1):
        for k in range(14):                          # needle teeth, upper
            x=-0.94+k*0.082; ln=(0.16 if k%3==0 else 0.085)*(1.5 if k in (0,3) else 1)*(1-0.3*k/14)
            wy=side*(0.09+0.2*k/14); zr=0.46+0.0*k if k>2 else 0.47
            zr=0.45+max(0,-0.62-x)*0.12+(0.05 if x>-0.55 else 0)
            stube([T(x,wy,zr+0.07),T(x-0.02,wy*1.08,zr-ln*0.55),T(x+0.03,wy*1.12,zr-ln)],0.024*sc,0.002,bone,'hard',8,10)
        for k in range(12):                          # lower fangs reaching up
            x=-1.12+k*0.092; ln=(0.27 if k%3==1 else 0.12)*(1-0.35*k/12)+(0.12 if k==1 else 0)
            wy=side*(0.075+0.23*min(1,k/10)); zr=0.17-max(0,x+1.1)*0.18 if x<-0.25 else 0.02+(x+0.25)*0.38
            stube([T(x,wy,zr),T(x-0.05,wy*1.09,zr+ln*0.6),T(x+0.01,wy*1.12,zr+ln+0.06)],0.027*sc,0.002,bone,'hard',8,12)
        # gill cover: thin curved bony rays behind the head
        for k in range(6):
            a=k/5
            tube([T(0.72,side*0.38,0.62-a*0.2),T(1.05+0.05*a,side*0.45,0.72-a*0.5),T(1.2-0.15*a,side*0.4,0.74-a*0.85)],0.045*sc,0.004,bone,'hard',40+k*2+side,sides=10,rough=0.1)
    # an eerie glow still flickers deep inside the eye socket
    dome(*T(0.02,-0.19,0.74),0.026*sc,0.03*sc,ember,'hard')
    ptlight(T(0.02,-0.25,0.75),(1.0,0.28,0.08),0.35,0.02)

def skeleton(ox=3.25,oy=1.15,k=1.0):
    """k=1 at (3.25,1.15) is the 32:9 placement; other values move and scale the whole carcass"""
    wide=(ox,oy,k)==(3.25,1.15,1.0)
    z0w=0.655                                        # height of the 32:9 skull base
    z0=ground_h(ox+0.25*k,oy+0.05*k)-0.07
    def M(p):
        if wide: return Vector(p)
        return Vector((ox+(p[0]-3.25)*k,oy+(p[1]-1.15)*k,z0+(p[2]-z0w)*k))
    skull(ox,oy,z0,0.9*k)
    spine=[M(q) for q in [(4.2,1.7,1.72),(4.75,1.9,1.98),(5.35,2.0,1.96),(5.95,2.1,1.76),(6.6,2.2,1.55)]]
    path=tube(spine,0.095*k,0.06*k,bone,'hard',61,sides=18,rough=0.16)
    low=M((4.7,1.9,0.55)).z
    for n,i in enumerate(range(3,len(path)-2,6)):
        p=path[i]; h=p.z-low; w=(1.0-0.035*n)*k
        dome(p.x,p.y,p.z-0.05*k,0.085*k,0.1*k,bone,'hard')
        # long neural spines, as only a fish has them
        tube([p,p+Vector((0.09*k,0,0.30*w)),p+Vector((0.27*k,0,0.52*w))],0.032*k,0.002,bone,'hard',70+n,sides=8,rough=0.1)
        for side in (-1,1):
            tube([p,p+Vector((0.0,side*0.42*k,-0.03*k)),p+Vector((0.06*k,side*0.58*k,-h*0.45)),p+Vector((0.17*k,side*0.46*k,-h*0.82)),p+Vector((0.3*k,side*0.3*k,-h*0.95))],
                 0.038*k,0.004,bone,'hard',80+n*2+side,sides=10,rough=0.1)

def ruins():
    def column(x,y,h,r,broken=True):
        z=ground_h(x,min(y,6.5))-0.3
        n=40; m_=46; V=[];F=[];UV=[]
        for i in range(m_+1):
            t=i/m_
            for k in range(n):
                a=2*math.pi*k/n
                rr=r*(1-0.14*t)*(1-0.09*abs(math.sin(a*8))**0.5)
                if t<0.06 or abs(t-0.12)<0.015: rr=r*1.28
                if not broken and t>0.92: rr=r*1.35
                q=Vector((x+rr*math.cos(a),y+rr*math.sin(a),z+h*t))
                if broken and i==m_: q.z+=0.22*noise.noise(Vector((a*2,x,0)))
                q+=Vector((1,1,0))*0.03*noise.fractal(q*4,1,2,3)
                V.append(q); UV.append((k/n,t))
        for i in range(m_):
            for k in range(n):
                p_=i*n+k; s=i*n+(k+1)%n; F.append((p_,s,s+n,p_+n))
        F.append(tuple(range(m_*n,(m_+1)*n)))
        obj('col',meshfrom('col',V,F,stoneF,UV,smooth=False),'far')
    L=RUINS_WIDE if WIDE else RUINS_TALL
    for c in L['columns']: column(*c)
    # arch
    ax,ah=L['arch']
    zt=ground_h(ax,6.5)-0.3+ah
    for k in range(11):
        a=math.pi*(k+0.5)/11
        if k in (8,9): continue
        me=rockmesh(200+k,4,stoneF,0.25); me.transform(Matrix.Diagonal((0.17,0.2,0.13,1)))
        obj('ar',me,'far',(ax-0.58*math.cos(a),6.6,zt+0.52*math.sin(a)),Euler((0,a-math.pi/2,0)))
    # needle spires with faint lamps
    def spire(x,y,h,r):
        z=ground_h(x,6.5)-0.4
        tube([(x,y,z),(x+0.05,y,z+h*0.45),(x-0.04,y,z+h*0.75),(x+0.02,y,z+h)],r,0.015,stoneF,'far',int(abs(x*17)),sides=16,rough=0.42)
        for k in range(7):
            t=random.uniform(.15,.7); dome(x+random.uniform(-.4,.4)*r*(1-t),y-r*(1-t**0.8)*1.2,z+h*t,0.02,0.035,lamp,'far')
    for c in L['spires']: spire(*c)
    for (x,y,sx_,sz,seed) in L['rocks']:
        me=rockmesh(seed,5,stoneF,1.2); me.transform(Matrix.Diagonal((sx_,0.6,sz,1))); obj('fr',me,'far',(x,y,ground_h(x,6.5)))
    for c,m in zip(L['clusters'],(cryC,cryM,cryG)): cluster(*c[:4],m,'far',c[4])

RUINS_WIDE=dict(columns=[(-2.35,6.6,2.35,0.17,False),(-1.35,6.6,2.35,0.17,False),(-0.55,7.4,1.25,0.2),(1.85,7.8,2.7,0.16),(-3.7,7.8,1.7,0.2)],
    arch=(-1.85,2.35),
    spires=[(0.55,9.2,3.5,0.46),(1.05,9.6,2.5,0.36),(0.05,9.8,2.1,0.34),(-5.1,8.8,2.9,0.5),(4.1,9.4,3.0,0.5),(6.3,8.5,2.2,0.4),(-6.9,9.5,3.4,0.5)],
    rocks=[(-3.2,8.6,1.2,0.75,301),(2.8,8.2,1.0,0.65,302),(5.4,7.8,0.9,1.0,303),(-6.0,7.6,1.0,1.1,304),(-0.2,9.9,1.6,0.55,305)],
    clusters=[(-4.0,6.9,9,0.8,0.3),(3.3,7.0,7,0.65,0.25),(1.0,8.2,5,0.45,0.2)])
RUINS_TALL=dict(columns=[(-1.9,6.6,2.75,0.17,False),(-0.9,6.6,2.75,0.17,False),(-0.2,7.4,1.6,0.2),(1.35,7.8,3.2,0.16),(-3.05,7.8,2.2,0.2)],
    arch=(-1.4,2.75),
    spires=[(0.4,9.2,3.75,0.46),(0.95,9.6,2.75,0.36),(-0.15,9.8,2.3,0.34),(-3.7,8.8,3.8,0.5),(2.9,9.4,4.0,0.5),(4.5,8.5,2.9,0.4),(-5.0,9.5,4.5,0.5)],
    rocks=[(-2.2,8.6,1.2,1.0,301),(2.0,8.2,1.0,0.9,302),(3.8,7.8,0.9,1.35,303),(-4.3,7.6,1.0,1.45,304),(-0.1,9.9,1.5,0.75,305)],
    clusters=[(-2.7,6.9,9,0.95,0.28),(2.3,7.0,7,0.8,0.24),(0.65,8.2,5,0.55,0.2)])

def hexcolumns(x,y,n,hmin,hmax,r,m,seed):
    R=random.Random(seed)
    for k in range(n):
        cx=x+(k%4)*r*1.75+(r*0.87 if (k//4)%2 else 0); cy=y+(k//4)*r*1.5
        h=R.uniform(hmin,hmax)*(1-0.12*(k%4)); z=ground_h(cx,cy)-0.2
        V=[];F=[]
        levels=[0,h*R.uniform(.4,.6),h*R.uniform(.4,.6)+0.012,h]
        for i,zz in enumerate(levels):
            rr=r*(0.93 if i in (1,2) else 1.0)*(0.985 if i==2 else 1)
            for s in range(6):
                a=s*math.pi/3+math.pi/6
                q=Vector((cx+rr*math.cos(a),cy+rr*math.sin(a),z+zz+(R.uniform(-.04,.04) if i==3 else 0)))
                V.append(q)
        for i in range(3):
            for s in range(6):
                p_=i*6+s; t_=i*6+(s+1)%6; F.append((p_,t_,t_+6,p_+6))
        F.append(tuple(range(18,24)))
        obj('hx',meshfrom('hx',V,F,m,smooth=False),'hard')

def build_tall():
    """the 16:9 composition: frame 8 x 4.5 units - grotto left, carcass right, open water above the middle"""
    mkkinds(); substrate()
    g=ground_h
    # ---- left: basalt, crystal grotto
    hexcolumns(-4.3,1.95,14,0.85,2.3,0.17,basaltC,3)
    rock(-3.05,1.7,0.86,0.66,0.82,11,basaltV,0.22,0.22); rock(-2.08,1.5,0.52,0.48,0.46,12,basaltC,-0.3,0.2); rock(-3.78,0.75,0.46,0.4,0.42,13,rockD,0.15,0.2)
    rock(-1.55,0.7,0.30,0.28,0.22,14,rockM,0.1,0.25); rock(-2.8,0.25,0.30,0.26,0.19,15,rockD)
    top=g(-3.0,1.7)+0.55
    cluster(-2.95,1.35,17,1.55,cryC,'hard',0.33,((0.1,0.75,1.0),28),top-0.28)
    cluster(-2.2,0.95,10,0.78,cryM,'hard',0.22,((1.0,0.12,0.7),11),g(-2.2,0.95)+0.12)
    cluster(-3.7,0.4,8,0.55,cryM,'hard',0.18,((1.0,0.12,0.7),6),g(-3.7,0.4)+0.16)
    cluster(-1.42,0.35,6,0.31,cryC,'hard',0.12,((0.1,0.75,1.0),2.5))
    # ---- right: the skeleton of the leviathan
    skeleton(1.92,1.15,0.86)
    rock(3.92,1.35,0.55,0.5,0.5,21,basaltV,-0.2,0.25); rock(1.12,0.75,0.29,0.28,0.22,22,basaltC,0.2,0.2); rock(2.72,0.45,0.38,0.32,0.2,23,rockD,0.3,0.25); rock(4.12,0.2,0.42,0.36,0.34,24,rockM,0.05,0.25)
    cluster(3.86,0.55,9,0.68,cryG,'hard',0.2,((0.15,1.0,0.55),7))
    cluster(1.08,0.35,5,0.27,cryM,'hard',0.11,((1.0,0.12,0.7),2))
    ptlight((1.92+1.45*0.86,1.1,1.22),(0.2,0.8,1.0),6.0,0.2)
    # ---- middle distance
    rock(-0.3,4.35,0.68,0.45,0.44,31,basaltC,0.2,0.25); rock(0.52,3.9,0.34,0.3,0.25,32,basaltV); rock(-1.05,3.7,0.28,0.28,0.2,33,rockD)
    cluster(-0.12,4.0,9,0.72,cryG,'hard',0.23,((0.15,1.0,0.6),7),g(-0.12,4.0)+0.12)
    # pebbles
    pm=[rockmesh(100+i,3,peb[i%3],0.7) for i in range(9)]
    for i in range(2100):
        x=random.uniform(-5.2,5.2); y=random.uniform(-1.4,4.8); s=sandness(x,y); edge=0.05<s<0.95
        if s>0.9 and random.random()<0.88: continue
        r=random.lognormvariate(math.log(0.024),0.45)*(1.9 if edge else 1)
        if random.random()<0.004: r*=3.5
        obj('p',random.choice(pm),'hard',(x,y,g(x,y)-0.05*s+r*0.25),Euler((random.uniform(-.4,.4),random.uniform(-.4,.4),random.uniform(0,6.3))),(r*random.uniform(.8,1.5),r,r*random.uniform(.45,.8)))
    for i in range(2600):
        x=random.uniform(-2.2,3.4); y=random.uniform(-1.4,3.5); r=random.lognormvariate(math.log(0.0085),0.5)
        obj('g',random.choice(pm),'hard',(x,y,g(x,y)-0.05*sandness(x,y)+r*0.2),Euler((0,0,random.uniform(0,6.3))),(r*1.3,r,r*.7))
    moss=[grad_mat('mossC',(0.002,0.02,0.025),(0.008,0.09,0.10),(0.1,0.9,0.8),1.3,0.8),grad_mat('mossV',(0.015,0.003,0.03),(0.09,0.02,0.14),(0.85,0.25,1.0),1.3,0.8)]
    mm=[[bladeleaf(m,0.075,0.016,0.2,random.uniform(0,.5),'lance',0,2,5,k) for k in range(5)] for m in moss]
    for i in range(1100):
        x=random.uniform(-4.8,4.8); y=random.uniform(-1.2,3.0); v=noise.noise(Vector((x*1.1,y*1.3,21)))
        if v<0.12 or sandness(x,y)>0.25: continue
        z=g(x,y); k=0 if noise.noise(Vector((x*0.45,y*0.45,4)))>0 else 1
        for j in range(11):
            obj('c',random.choice(mm[k]),'hard',(x+random.gauss(0,.05),y+random.gauss(0,.05),z+random.uniform(-.01,.025)),Euler((random.uniform(.6,1.55),random.uniform(-.4,.4),random.uniform(0,6.3))),(random.uniform(.6,1.2),)*3,0.04)
    # ---- reef life
    branchcoral(-1.82,1.05,0.84,corR,'mid',seed=1); branchcoral(-3.66,1.3,0.74,corV,'mid',z=g(-3.42,1.3)+0.3,seed=2)
    branchcoral(1.0,1.9,0.64,corV,'mid',seed=3); branchcoral(3.45,0.95,0.68,corR,'mid',z=g(3.45,0.95)+0.15,seed=4)
    branchcoral(-1.0,3.45,0.64,corP,'mid',seed=5); branchcoral(0.66,3.65,0.52,corR,'mid',seed=6)
    fan(-1.3,2.5,1.15,corP,'mid',seed=7); fan(1.1,4.2,1.0,corV,'mid',seed=9); fan(-3.95,0.55,0.82,corR,'mid',z=g(-3.95,.55)+0.28,seed=4)
    anemone(-1.0,0.45,0.2,0.34,anemA,'mid',85); anemone(1.9,0.1,0.17,0.28,anemB,'mid',70); anemone(-2.65,-0.05,0.13,0.21,anemC,'mid',55)
    anemone(0.92,1.25,0.12,0.2,anemC,'mid',50); anemone(0.28,3.35,0.17,0.3,anemB,'mid',60,g(.28,3.35)+0.1); anemone(3.65,-0.2,0.18,0.31,anemA,'mid',60)
    sponge(-2.0,2.45,9,1.12,'mid'); sponge(1.75,3.0,7,0.98,'mid'); sponge(-3.85,-0.15,5,0.55,'mid'); sponge(3.0,0.1,4,0.4,'mid')
    mushrooms(-3.28,0.05,12,0.42,shroomC,'mid',0.2); mushrooms(0.75,2.45,9,0.42,shroomV,'mid',0.15)
    mushrooms(4.08,0.85,8,0.64,shroomC,'mid',0.14,g(3.92,1.35)+0.12); mushrooms(-0.56,0.15,6,0.17,shroomV,'mid',0.12); mushrooms(0.5,3.6,8,0.35,shroomC,'mid',0.14,g(.52,3.9)+0.08)
    braincoral(-0.38,1.5,0.17,(0.10,0.03,0.17),(0.2,0.9,1.0),'bcA','mid'); braincoral(2.45,-0.15,0.19,(0.16,0.025,0.05),(1.2,0.4,0.1),'bcB','mid'); braincoral(-1.5,1.75,0.23,(0.02,0.09,0.09),(0.8,0.25,1.0),'bcC','mid')
    # foreground tufts
    for (x,y,n,a,b,m) in [(-4.12,-0.3,36,0.35,1.25,kelpP),(-0.7,-0.45,13,0.12,0.3,kelpT),(1.55,-0.35,14,0.12,0.34,kelpP),(4.15,-0.45,34,0.35,1.3,kelpT),(0.8,2.2,18,0.2,0.55,kelpT),(-2.45,2.8,26,0.3,0.95,kelpP)]:
        vallis(x,y,n,a,b,m,'mid',0.045,0.18)
    # tall kelp forests at the edges
    for (x,y,n,a,b,m,w,sp) in [(-4.55,3.6,48,2.5,5.2,kelpT,0.12,0.32),(-3.55,4.6,34,2.2,4.3,kelpP,0.11,0.3),(-1.9,4.9,22,1.4,3.1,kelpT,0.09,0.26),(1.55,5.1,20,1.5,3.2,kelpP,0.09,0.25),(4.55,3.7,52,2.5,5.3,kelpP,0.12,0.34),(3.45,4.9,30,2.1,4.4,kelpT,0.1,0.3),(-2.65,5.4,20,1.3,2.9,kelpD,0.1,0.3),(2.45,5.6,20,1.3,3.1,kelpD,0.1,0.3)]:
        vallis(x,y,n,a,b,m,'back',w,sp)
    for (x,y,h,m) in [(-2.45,4.0,1.75,corV),(2.15,4.4,1.62,corP),(-1.27,5.0,1.3,corR),(3.05,3.9,1.55,corV)]:
        fan(x,y,h,m,'back',seed=int(h*31))
    # ---- far away
    ruins()
    for (x,y,n,a,b) in [(-5.0,7.4,26,2.1,4.3),(-3.1,7.0,14,1.3,2.9),(3.45,6.9,18,1.6,3.6),(5.15,7.6,26,2.3,4.4),(1.8,7.4,9,0.9,2.0)]:
        vallis(x,y,n,a,b,kelpD,'far',0.13,0.5)

def build():
    if not WIDE: return build_tall()
    mkkinds(); substrate()
    # ---- left: basalt, crystal grotto
    hexcolumns(-6.35,1.95,14,0.65,1.75,0.17,basaltC,3)
    rock(-4.55,1.7,0.95,0.7,0.8,11,basaltV,0.22,0.22); rock(-3.35,1.45,0.62,0.55,0.5,12,basaltC,-0.3,0.2); rock(-5.45,0.75,0.55,0.45,0.42,13,rockD,0.15,0.2)
    rock(-2.45,0.7,0.34,0.3,0.24,14,rockM,0.1,0.25); rock(-4.15,0.25,0.34,0.28,0.2,15,rockD)
    top=ground_h(-4.5,1.7)+0.52
    cluster(-4.45,1.35,17,1.38,cryC,'hard',0.36,((0.1,0.75,1.0),26),top-0.28)
    cluster(-3.45,0.95,10,0.72,cryM,'hard',0.24,((1.0,0.12,0.7),11),ground_h(-3.45,0.95)+0.12)
    cluster(-5.5,0.4,8,0.5,cryM,'hard',0.2,((1.0,0.12,0.7),6),ground_h(-5.5,0.4)+0.16)
    cluster(-2.25,0.35,6,0.3,cryC,'hard',0.13,((0.1,0.75,1.0),2.5))
    # ---- right: the skeleton of the leviathan
    skeleton()
    rock(5.75,1.35,0.7,0.6,0.55,21,basaltV,-0.2,0.25); rock(2.35,0.85,0.34,0.32,0.25,22,basaltC,0.2,0.2); rock(4.35,0.45,0.42,0.35,0.22,23,rockD,0.3,0.25); rock(6.2,0.2,0.5,0.4,0.4,24,rockM,0.05,0.25)
    cluster(5.72,0.55,9,0.62,cryG,'hard',0.22,((0.15,1.0,0.55),7))
    cluster(2.25,0.4,5,0.27,cryM,'hard',0.12,((1.0,0.12,0.7),2))
    ptlight((4.7,1.1,1.35),(0.2,0.8,1.0),7.0,0.2)
    # ---- middle distance: low, so the water stays open
    rock(-0.35,4.35,0.72,0.45,0.42,31,basaltC,0.2,0.25); rock(0.55,3.9,0.36,0.3,0.24,32,basaltV); rock(-1.35,3.7,0.3,0.3,0.2,33,rockD)
    cluster(-0.15,4.0,9,0.62,cryG,'hard',0.24,((0.15,1.0,0.6),7),ground_h(-0.15,4.0)+0.12)
    # pebbles
    pm=[rockmesh(100+i,3,peb[i%3],0.7) for i in range(9)]
    for i in range(2600):
        x=random.uniform(-7,7); y=random.uniform(-1.4,4.8); s=sandness(x,y); edge=0.05<s<0.95
        if s>0.9 and random.random()<0.88: continue
        r=random.lognormvariate(math.log(0.024),0.45)*(1.9 if edge else 1)
        if random.random()<0.004: r*=3.5
        obj('p',random.choice(pm),'hard',(x,y,ground_h(x,y)-0.05*s+r*0.25),Euler((random.uniform(-.4,.4),random.uniform(-.4,.4),random.uniform(0,6.3))),(r*random.uniform(.8,1.5),r,r*random.uniform(.45,.8)))
    for i in range(3500):
        x=random.uniform(-3,5); y=random.uniform(-1.4,3.5); r=random.lognormvariate(math.log(0.0085),0.5)
        obj('g',random.choice(pm),'hard',(x,y,ground_h(x,y)-0.05*sandness(x,y)+r*0.2),Euler((0,0,random.uniform(0,6.3))),(r*1.3,r,r*.7))
    # glow-moss carpet in patches
    moss=[grad_mat('mossC',(0.002,0.02,0.025),(0.008,0.09,0.10),(0.1,0.9,0.8),1.3,0.8),grad_mat('mossV',(0.015,0.003,0.03),(0.09,0.02,0.14),(0.85,0.25,1.0),1.3,0.8)]
    mm=[[bladeleaf(m,0.075,0.016,0.2,random.uniform(0,.5),'lance',0,2,5,k) for k in range(5)] for m in moss]
    for i in range(1500):
        x=random.uniform(-6.8,6.8); y=random.uniform(-1.2,3.0); v=noise.noise(Vector((x*1.1,y*1.3,21)))
        if v<0.12 or sandness(x,y)>0.25: continue
        z=ground_h(x,y); k=0 if noise.noise(Vector((x*0.45,y*0.45,4)))>0 else 1
        for j in range(11):
            obj('c',random.choice(mm[k]),'hard',(x+random.gauss(0,.05),y+random.gauss(0,.05),z+random.uniform(-.01,.025)),Euler((random.uniform(.6,1.55),random.uniform(-.4,.4),random.uniform(0,6.3))),(random.uniform(.6,1.2),)*3,0.04)
    # ---- reef life
    branchcoral(-2.75,1.05,0.8,corR,'mid',seed=1); branchcoral(-5.1,1.3,0.75,corV,'mid',z=ground_h(-5.1,1.3)+0.3,seed=2)
    branchcoral(2.1,1.9,0.66,corV,'mid',seed=3); branchcoral(5.15,0.95,0.7,corR,'mid',z=ground_h(5.15,0.95)+0.15,seed=4)
    branchcoral(-1.45,3.45,0.58,corP,'mid',seed=5); branchcoral(0.95,3.65,0.46,corR,'mid',seed=6)
    fan(-1.95,2.5,0.95,corP,'mid',seed=7); fan(1.75,4.2,0.82,corV,'mid',seed=9); fan(-5.95,0.55,0.8,corR,'mid',z=ground_h(-5.95,.55)+0.28,seed=4)
    anemone(-1.55,0.45,0.22,0.36,anemA,'mid',95); anemone(3.05,0.15,0.19,0.30,anemB,'mid',80); anemone(-3.95,-0.05,0.14,0.22,anemC,'mid',60)
    anemone(1.75,0.95,0.13,0.22,anemC,'mid',55); anemone(0.4,3.35,0.17,0.3,anemB,'mid',60,ground_h(.4,3.35)+0.1); anemone(5.45,-0.2,0.2,0.34,anemA,'mid',70)
    sponge(-3.0,2.45,9,0.95,'mid'); sponge(2.6,3.0,7,0.8,'mid'); sponge(-5.8,-0.15,5,0.55,'mid'); sponge(4.55,0.15,5,0.42,'mid')
    mushrooms(-4.95,0.05,14,0.42,shroomC,'mid',0.24); mushrooms(1.35,2.45,10,0.36,shroomV,'mid',0.17)
    mushrooms(6.0,0.85,9,0.65,shroomC,'mid',0.16,ground_h(5.75,1.35)+0.12); mushrooms(-0.85,0.15,6,0.17,shroomV,'mid',0.13); mushrooms(0.75,3.6,8,0.32,shroomC,'mid',0.15,ground_h(.55,3.9)+0.08)
    braincoral(-0.55,1.5,0.17,(0.10,0.03,0.17),(0.2,0.9,1.0),'bcA','mid') ; braincoral(3.85,-0.15,0.2,(0.16,0.025,0.05),(1.2,0.4,0.1),'bcB','mid'); braincoral(-2.2,1.75,0.24,(0.02,0.09,0.09),(0.8,0.25,1.0),'bcC','mid')
    # foreground tufts
    for (x,y,n,a,b,m) in [(-6.2,-0.3,46,0.35,1.05,kelpP),(-1.0,-0.45,16,0.12,0.3,kelpT),(2.35,-0.35,18,0.12,0.34,kelpP),(6.25,-0.45,44,0.35,1.1,kelpT),(1.2,2.2,22,0.2,0.5,kelpT),(-3.65,2.8,30,0.3,0.75,kelpP)]:
        vallis(x,y,n,a,b,m,'mid',0.045,0.2)
    # tall kelp forests at the edges
    for (x,y,n,a,b,m,w,sp) in [(-6.75,3.6,55,2.0,4.1,kelpT,0.12,0.38),(-5.35,4.6,40,1.8,3.4,kelpP,0.11,0.35),(-2.75,4.9,26,1.1,2.4,kelpT,0.09,0.3),(2.3,5.1,24,1.2,2.5,kelpP,0.09,0.28),(6.75,3.7,60,2.0,4.2,kelpP,0.12,0.4),(5.2,4.9,36,1.7,3.5,kelpT,0.1,0.35),(-4.0,5.4,22,1.0,2.2,kelpD,0.1,0.35),(3.7,5.6,22,1.0,2.4,kelpD,0.1,0.35)]:
        vallis(x,y,n,a,b,m,'back',w,sp)
    for (x,y,h,m) in [(-3.7,4.0,1.5,corV),(3.25,4.4,1.35,corP),(-1.9,5.0,1.0,corR),(4.6,3.9,1.2,corV)]:
        fan(x,y,h,m,'back',seed=int(h*31))
    # ---- far away
    ruins()
    for (x,y,n,a,b) in [(-7.2,7.4,30,1.6,3.3),(-4.5,7.0,16,1.0,2.2),(5.0,6.9,22,1.2,2.8),(7.4,7.6,30,1.8,3.4),(2.6,7.4,10,0.7,1.5)]:
        vallis(x,y,n,a,b,kelpD,'far',0.13,0.55)

build()
# ---------- camera & light
cam=bpy.data.cameras.new('c'); cam.sensor_width=36; cam.lens=36*CAMD/FW
cam.shift_y=(FH/2-CAMZ)/FW
co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); co.location=(0,-CAMD,CAMZ); co.rotation_euler=(math.pi/2,0,0); S.camera=co
def light(kind,loc,rot,energy,color,**kw):
    l=bpy.data.lights.new('l',kind); l.energy=energy; l.color=color
    for k,v in kw.items(): setattr(l,k,v)
    o=bpy.data.objects.new('l',l); S.collection.objects.link(o); o.location=loc; o.rotation_euler=rot; o.visible_camera=False; return o
LIGHTS=[light('SUN',(0,0,9),(math.radians(24),math.radians(-18),0),2.1,(0.55,0.78,1.0),angle=math.radians(6)),
 light('AREA',(-3.6,0.4,4.7),(math.radians(18),0,0),45,(0.45,0.7,1.0),shape='RECTANGLE',size=1.2,size_y=0.7),
 light('AREA',(0.7,0.9,4.7),(math.radians(14),0,0),105,(0.5,0.92,1.0),shape='RECTANGLE',size=1.6,size_y=0.9),
 light('AREA',(4.3,0.2,4.7),(math.radians(20),0,0),70,(0.8,0.78,1.0),shape='RECTANGLE',size=1.2,size_y=0.7),
 light('AREA',(0,-4,2.5),(math.radians(88),0,0),30,(0.4,0.5,0.95),shape='RECTANGLE',size=14,size_y=2),
 light('AREA',(-3,7.5,4.2),(math.radians(-52),0,0),130,(0.1,0.75,0.85),shape='RECTANGLE',size=7,size_y=1),
 light('AREA',(4,7.5,4.2),(math.radians(-52),0,0),120,(0.55,0.25,1.0),shape='RECTANGLE',size=6,size_y=1)]
if not WIDE:
    # same lighting recipe, pulled inwards and slightly higher for the taller frame
    areas=[((-2.45,0.4,5.1),50,(1.0,0.7)),((0.5,0.9,5.1),115,(1.4,0.9)),((2.9,0.2,5.1),78,(1.0,0.7)),((0,-4,2.8),24,(10,2.4)),((-2.0,7.5,4.8),120,(5.0,1.2)),((2.7,7.5,4.8),110,(4.4,1.2))]
    for o,(loc,e,(sx_,sy_)) in zip(LIGHTS[1:],areas):
        o.location=loc; o.data.energy=e; o.data.size=sx_; o.data.size_y=sy_
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(0.014,0.035,0.075,1); bg.inputs['Strength'].default_value=1.2

S.render.engine='CYCLES'; S.cycles.samples=SPP; S.cycles.use_denoising=True; S.cycles.use_adaptive_sampling=True; S.cycles.adaptive_threshold=0.03
S.cycles.max_bounces=5; S.cycles.transparent_max_bounces=8; S.cycles.diffuse_bounces=2; S.cycles.glossy_bounces=2; S.cycles.sample_clamp_indirect=6
S.cycles.use_light_tree=True
S.render.resolution_x=W; S.render.resolution_y=H; S.render.film_transparent=True
S.render.image_settings.file_format='PNG'; S.render.image_settings.color_mode='RGBA'
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=0.35
if PASS=='data':
    m=mat('data'); nt=m.node_tree; L=nt.links.new; nt.nodes.remove(nt.nodes['Principled BSDF'])
    cd=N(nt,'ShaderNodeCameraData'); mr=N(nt,'ShaderNodeMapRange'); mr.inputs[1].default_value=CAMD-3; mr.inputs[2].default_value=CAMD+13; L(cd.outputs['View Z Depth'],mr.inputs[0])
    a1=N(nt,'ShaderNodeAttribute',attribute_type='OBJECT',attribute_name='sw'); a2=N(nt,'ShaderNodeAttribute',attribute_type='GEOMETRY',attribute_name='vsw')
    ad=N(nt,'ShaderNodeMath',operation='ADD'); L(a1.outputs['Fac'],ad.inputs[0]); L(a2.outputs['Fac'],ad.inputs[1])
    ge=N(nt,'ShaderNodeNewGeometry'); sx=N(nt,'ShaderNodeSeparateXYZ'); L(ge.outputs['Normal'],sx.inputs[0])
    cl=N(nt,'ShaderNodeClamp'); L(sx.outputs['Z'],cl.inputs[0])
    cb=N(nt,'ShaderNodeCombineColor'); L(mr.outputs[0],cb.inputs[0]); L(ad.outputs[0],cb.inputs[1]); L(cl.outputs[0],cb.inputs[2])
    em=N(nt,'ShaderNodeEmission'); L(cb.outputs[0],em.inputs['Color']); L(em.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
    bpy.context.view_layer.material_override=m
    S.cycles.samples=12; S.cycles.use_denoising=False; S.cycles.use_adaptive_sampling=False; S.cycles.filter_width=1.2
    S.view_settings.view_transform='Raw'; S.view_settings.look='None'; S.view_settings.exposure=0; S.render.dither_intensity=0
if PASS=='glow':
    for m in bpy.data.materials:
        nt=m.node_tree
        if nt is None: continue
        out=next((n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'),None)
        if out is None: continue
        em=N(nt,'ShaderNodeEmission'); em.inputs['Color'].default_value=(0,0,0,1)
        if m.name in GLOW: nt.links.new(GLOW[m.name],em.inputs['Color'])
        nt.links.new(em.outputs[0],out.inputs['Surface'])
    for o in list(S.collection.objects):
        if o.type=='LIGHT': bpy.data.objects.remove(o)
    bg.inputs['Strength'].default_value=0.0
    S.cycles.samples=10; S.cycles.use_denoising=False; S.cycles.use_adaptive_sampling=False; S.cycles.max_bounces=0
    S.view_settings.view_transform='Standard'; S.view_settings.look='None'; S.view_settings.exposure=-0.35
import time
for lay in LAYERS:
    for n,c in cols.items():
        for o in c.objects:
            if lay=='all': o.hide_render=False; o.visible_camera=True
            else:
                o.hide_render=(PASS!='beauty' and n!=lay)
                o.visible_camera=(n==lay)
    S.render.filepath=os.path.join(os.environ.get('SCENEOUT') or os.path.join(HERE,'out' if WIDE else 'out16'),f'{lay}_{PASS}.png'); t=time.time()
    bpy.ops.render.render(write_still=True); print('DONE',lay,PASS,round(time.time()-t),flush=True)

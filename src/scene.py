import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler, noise
args=sys.argv[sys.argv.index('--')+1:]
W,H,SPP,LAYERS,PASS=int(args[0]),int(args[1]),int(args[2]),args[3].split(','),args[4]
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
import os
HERE=os.path.dirname(os.path.abspath(__file__))
S=bpy.context.scene
T='/tmp/tex/'
# layout: 32:9 is the original composition; for 16:9 the same scene is arranged on a narrower, taller stage
WIDE=W/H>2.5
SX=1.0 if WIDE else 0.62      # horizontal spacing of the arrangement
ZS=1.0 if WIDE else 1.17      # height of wood and planting
RS=1.0 if WIDE else 0.84      # size of rocks and large plants
NS=1.0 if WIDE else 0.74      # number of scattered objects
CAMD=18.0; CAMZ=2.05 if WIDE else 2.46; FW=12.0 if WIDE else 7.2; FH=FW*H/W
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

rockM=pbr('rock','Rock051',0.62,(0.70,0.64,0.55),0.74,1.0,0.8,0.95,algae=1.0)
rockD=pbr('rockd','Rock030',0.75,(1.0,0.9,0.76),0.72,1.0,0.9,1.15,algae=0.95)
woodM=pbr('wood','Bark012',0.95,(0.27,0.17,0.11),0.68,1.0,0.8,0.95,algae=0.62)
soilM=pbr('soil','Gravel040',0.8,(0.45,0.38,0.30),0.85,1.0,0.8,0.85,algae=0.2)
groundM=mat('ground2')
def _ground():
    nt=groundM.node_tree; L=nt.links.new
    a=pbr('','Gravel040',0.8,(0.45,0.37,0.29),0.85,1.0,0.8,0.85,0.25,into=groundM)
    b=pbr('','Gravel023',1.15,(0.56,0.43,0.28),0.9,0.8,0.85,0.85,0.0,into=groundM)
    at=N(nt,'ShaderNodeAttribute',attribute_name='sandf'); ge=N(nt,'ShaderNodeNewGeometry')
    nz=N(nt,'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=17; nz.inputs['Detail'].default_value=4; L(ge.outputs['Position'],nz.inputs['Vector'])
    ad=N(nt,'ShaderNodeMath',operation='MULTIPLY_ADD'); L(nz.outputs['Fac'],ad.inputs[0]); ad.inputs[1].default_value=2.4; L(at.outputs['Fac'],ad.inputs[2])
    mr=N(nt,'ShaderNodeMapRange'); mr.inputs[1].default_value=1.55; mr.inputs[2].default_value=1.85; L(ad.outputs[0],mr.inputs[0])
    ms=N(nt,'ShaderNodeMixShader'); L(mr.outputs[0],ms.inputs[0]); L(a.outputs[0],ms.inputs[1]); L(b.outputs[0],ms.inputs[2]); L(ms.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
_ground()
peb=[pbr(f'peb{i}',t,2.2,c,0.7,0.5,0.7,1.0,algae=0.15) for i,(t,c) in enumerate([('Rock051',(0.9,0.85,0.75)),('Rock030',(1.4,1.2,1.0)),('Rock051',(0.45,0.38,0.3))])]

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
    x*=SX; sx*=RS; sy*=RS; sz*=RS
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

def build():
    mkkinds(); substrate()
    # rock groups
    rock(-3.55,1.35,0.92,0.7,0.95,11,rockM,0.22,0.22); rock(-4.75,1.05,0.58,0.5,0.55,12,rockM,-0.3,0.2); rock(-2.55,0.85,0.46,0.4,0.34,13,rockD,0.15,0.2)
    rock(-5.7,2.2,0.8,0.6,0.7,14,rockD,0.1,0.25); rock(-1.95,0.55,0.2,0.2,0.15,15); rock(-4.1,0.35,0.3,0.25,0.2,16,rockD)
    rock(3.75,1.7,0.78,0.65,0.98,21,rockM,-0.28,0.2); rock(4.8,1.2,0.55,0.5,0.5,22,rockD,0.3,0.2); rock(2.95,1.15,0.38,0.35,0.3,23,rockM,-0.2,0.2)
    rock(5.75,2.4,0.7,0.6,0.75,24,rockM,0.05,0.25); rock(2.45,0.55,0.17,0.17,0.13,25,rockD); rock(5.35,0.25,0.34,0.3,0.22,26)
    rock(0.15,4.3,0.5,0.4,0.42,31,rockD,0.2,0.25); rock(-0.75,4.0,0.28,0.3,0.22,32,rockM)
    # pebbles
    pm=[rockmesh(100+i,3,peb[i%3],0.7) for i in range(9)]
    for i in range(num(3200)):
        x=random.uniform(-7,7)*(1 if WIDE else 0.66); y=random.uniform(-1.4,4.5); s=sandness(x,y)
        edge=0.05<s<0.95
        if s>0.9 and random.random()<0.86: continue
        r=random.lognormvariate(math.log(0.025),0.45)*(1.9 if edge else 1)
        if random.random()<0.004: r*=3.5
        obj('p',random.choice(pm),'hard',(x,y,ground_h(x,y)-0.05*s+r*0.25),Euler((random.uniform(-.4,.4),random.uniform(-.4,.4),random.uniform(0,6.3))),(r*random.uniform(.8,1.5),r,r*random.uniform(.45,.8)))
    for i in range(num(5000)):
        x=random.uniform(-3,5)*SX; y=random.uniform(-1.4,3.5)
        r=random.lognormvariate(math.log(0.0085),0.5)
        obj('g',random.choice(pm),'hard',(x,y,ground_h(x,y)-0.05*sandness(x,y)+r*0.2),Euler((0,0,random.uniform(0,6.3))),(r*1.3,r,r*.7))
    # driftwood: main root rising from the left group, smaller one on the right
    limb([(-4.35,2.0,0.75),(-3.35,1.55,1.55),(-2.35,1.35,1.78),(-1.35,1.6,2.28),(-0.55,2.0,2.42),(0.25,2.2,2.95)],0.30,0.025,3,4)
    limb([(-2.55,1.35,1.74),(-1.85,0.85,1.28),(-1.05,0.55,0.92),(-0.55,0.35,0.38)],0.15,0.02,5,2)
    limb([(-3.6,1.7,1.35),(-3.9,2.2,2.25),(-3.45,2.4,2.8),(-3.55,2.5,3.45)],0.17,0.02,8,3)
    limb([(-4.2,1.9,0.9),(-5.0,1.4,0.95),(-5.5,0.9,0.7),(-6.1,0.6,0.45)],0.18,0.03,9,2)
    limb([(4.5,2.3,0.9),(3.65,1.45,1.55),(2.85,1.25,1.65),(2.25,1.4,2.18),(1.75,1.7,2.28)],0.17,0.012,14,3)
    # moss on wood and rocks
    mm=cache(lambda k:bladeleaf(moss,0.05,0.019,0.2,0.3,'lance',0,2,4,k),6)
    for wi,(path,r0,r1) in enumerate(WOOD):
        for c in range([22,7,10,8,10][wi]):
            i=int(len(path)*random.uniform(0.05,0.72)); t=i/(len(path)-1); rr=r0+(r1-r0)*t**0.8
            p=path[i]+Vector((random.uniform(-.06,.06),random.uniform(-rr,rr*.2),rr*0.92))
            tuft(p,random.uniform(0.07,0.16),random.randint(160,340),mm,'hard',0,0.45)
    for (x,y,z) in [(-3.4,1.0,1.55),(-4.75,0.85,1.12),(3.7,1.35,1.82),(4.85,0.9,1.28),(-5.6,1.8,1.9),(5.65,2.0,2.0),(0.1,4.05,1.55)]:
        tuft((x*SX,y,z if WIDE else z-0.1),0.2*RS,260,mm,'hard',0,0.35)
    # carpet plants
    cm=cache(lambda k:bladeleaf(carpet,0.065,0.050,0.15,0.25,'oval',0,4,6,k),6)
    for i in range(num(2300)):
        x=random.uniform(-7,7)*(1 if WIDE else 0.66); y=random.uniform(-1.2,2.6)
        if sandness(x,y)>0.08: continue
        v=noise.noise(Vector((x*0.8,y*1.1,9)))
        if v<-0.14: continue
        z=ground_h(x,y)
        for k in range(14):
            obj('c',random.choice(cm),'hard',(x+random.gauss(0,.055),y+random.gauss(0,.055),z+random.uniform(0,.065)),Euler((random.uniform(-.1,.65),random.uniform(-.4,.4),random.uniform(0,6.3))),(random.uniform(.6,1.15),)*3)
    # epiphytes (broad dark leaves)
    for (x,y,z,n) in [(-3.0,1.05,1.45,15),(-4.35,1.6,1.4,12),(-1.2,1.35,2.18,7),(3.15,0.95,1.35,13),(4.35,1.6,1.45,10),(-0.8,0.55,0.55,8),(2.3,0.9,0.5,9),(-5.35,0.75,0.65,10)]:
        if not WIDE:
            z=z*ZS if (x,z)==(-1.2,2.18) else z-0.1
            x*=0.66 if x==-1.2 else SX
        rosette(x,y,z,n,0.40*RS,0.23*RS,greenD,'mid',0.16,0.1,1.2)
    # sword plants
    rosette(-6.0*SX,3.2,ground_h(-6*SX,3.2),30,0.95*RS,0.27*RS,greenA,'mid',0.55,0.6,1.45)
    rosette(2.35*SX,3.7,ground_h(2.35*SX,3.7),22,0.66*RS,0.17*RS,greenB,'mid',0.45,0.55,1.4)
    # foreground grass tufts
    for (x,y,n,a,b) in [(-5.9,0.0,55,0.25,0.75),(-2.2,0.1,30,0.15,0.4),(2.2,0.0,26,0.15,0.38),(5.8,-0.1,60,0.3,0.95),(-1.35,1.6,35,0.15,0.4),(3.0,2.1,35,0.2,0.5)]:
        vallis(x*SX,y,num(n),a,b,greenB,'mid',0.035,0.22 if WIDE else 0.17)
    # back planting: stem plant bushes
    def bush(x,y,n,h,m,kind,sx=0.4,sy=0.3,layer='back'):
        x*=SX; h*=ZS; n=num(n); sx*=1 if WIDE else 0.75
        for i in range(n):
            dx=random.gauss(0,sx); bx=x+dx; by=y+random.gauss(0,sy)
            stemplant(bx,by,h*random.uniform(0.72,1.12)*max(0.6,1-0.18*(dx/sx)**2),m,kind,layer)
    bush(-5.6,4.3,34,2.45,greenA,'big',0.45)
    bush(-4.3,3.7,36,1.9,red,'needle',0.36)
    bush(-3.0,4.4,34,2.35,greenB,'round',0.45)
    bush(-1.75,3.9,26,1.35,olive,'needle',0.33)
    bush(-6.8,2.8,18,1.6,greenB,'round',0.3)
    bush(-2.45,3.0,16,0.9,greenB,'needle',0.3)
    bush(1.45,4.7,18,1.05,greenA,'round',0.28)
    bush(3.0,4.3,34,2.15,orange,'needle',0.42)
    bush(4.45,3.8,32,1.75,greenB,'round',0.4)
    bush(5.4,4.7,34,2.6,greenA,'needle',0.45)
    bush(3.1,2.75,15,0.95,red,'round',0.25)
    bush(6.8,3.0,22,1.7,olive,'big',0.35)
    for (x,y,n,a,b,m,w,sp) in [(-6.7,4.6,60,2.2,4.2,greenA,0.09,0.35),(6.6,4.6,75,2.2,4.3,greenB,0.085,0.4),(2.0,5.2,16,1.2,2.2,greenA,0.06,0.22)]:
        vallis(x*SX,y,num(n),a*ZS,b*ZS,m,'back',w,sp if WIDE else sp*0.75)
    # distant soft planting
    for (x,y,n,h,m,k) in [(-7.2,7.4,40,3.0,greenA,'big'),(-4.6,6.8,40,2.8,olive,'round'),(-2.2,7.6,30,2.0,greenD,'big'),(2.9,7.2,34,2.5,greenA,'round'),(5.4,6.9,40,3.0,greenD,'big'),(7.6,7.5,30,3.1,olive,'needle'),(0.4,6.9,16,0.9,greenD,'round')]:
        bush(x,y,n,h,m,k,0.7,0.4,'far')

build()
# ---------- camera & light
cam=bpy.data.cameras.new('c'); cam.sensor_width=36; cam.lens=36*CAMD/FW
cam.shift_y=(FH/2-CAMZ)/FW
co=bpy.data.objects.new('c',cam); S.collection.objects.link(co); co.location=(0,-CAMD,CAMZ); co.rotation_euler=(math.pi/2,0,0); S.camera=co
def light(kind,loc,rot,energy,color,**kw):
    l=bpy.data.lights.new('l',kind); l.energy=energy; l.color=color
    for k,v in kw.items(): setattr(l,k,v)
    o=bpy.data.objects.new('l',l); S.collection.objects.link(o); o.location=loc; o.rotation_euler=rot; return o
light('SUN',(0,0,9),(math.radians(22),math.radians(-16),0),4.6,(1.0,0.95,0.85),angle=math.radians(7))
for x,e in [(-4.0,150),(0.6,95),(4.2,130)]:
    light('AREA',(x*SX,0.7,4.7 if WIDE else 5.2),(math.radians(16),0,0),e if WIDE else e*0.86,(0.93,0.98,1.0),shape='RECTANGLE',size=1.5 if WIDE else 1.15,size_y=0.8)
light('AREA',(0,-4,2.5),(math.radians(88),0,0),55,(0.55,0.75,0.9),shape='RECTANGLE',size=14,size_y=2)
light('AREA',(0,7.5,4.4),(math.radians(-50),0,0),190,(0.35,0.80,0.80),shape='RECTANGLE',size=15,size_y=1)
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(0.045,0.125,0.125,1); bg.inputs['Strength'].default_value=1.1

S.render.engine='CYCLES'; S.cycles.samples=SPP; S.cycles.use_denoising=True; S.cycles.use_adaptive_sampling=True; S.cycles.adaptive_threshold=0.03
S.cycles.max_bounces=6; S.cycles.transparent_max_bounces=8; S.cycles.diffuse_bounces=2; S.cycles.glossy_bounces=2
S.render.resolution_x=W; S.render.resolution_y=H; S.render.film_transparent=True
S.render.image_settings.file_format='PNG'; S.render.image_settings.color_mode='RGBA'
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=0.25
S.render.use_persistent_data=False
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
import time
for lay in LAYERS:
    for n,c in cols.items():
        for o in c.objects:
            if lay=='all': o.hide_render=False; o.visible_camera=True
            else:
                # other layers still cast shadows/light but are invisible to the camera
                o.hide_render=(PASS=='data' and n!=lay)
                o.visible_camera=(n==lay)
    S.render.filepath=f'{HERE}/out/{lay}_{PASS}.png'; t=time.time()
    bpy.ops.render.render(write_still=True); print('DONE',lay,PASS,round(time.time()-t),flush=True)

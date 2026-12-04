"""Original fantasy sea creatures, modelled procedurally and path traced as side views.
usage: python3 creatures.py -- NAME PIXELWIDTH SPP
writes out/NAME_PART.png, out/NAME_PART_glow.png and out/NAME.json"""
import bpy, math, random, sys, os, json
from mathutils import Vector, noise
args = sys.argv[sys.argv.index('--') + 1:]
NAME, PX, SPP = args[0], int(args[1]), int(args[2])
HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(sum(map(ord, NAME)))
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene

# ------------------------------------------------------------------ materials
GLOW = {}   # material name -> socket that carries the emitted colour
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def newmat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; return m
def math_(nt, op, a, b=None, c=None):
    n = N(nt, 'ShaderNodeMath', operation=op)
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]
def mix(nt, fac, a, b, blend='MIX'):
    n = N(nt, 'ShaderNodeMix', data_type='RGBA', blend_type=blend)
    for i, v in ((0, fac), (6, a), (7, b)):
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        elif isinstance(v, tuple): n.inputs[i].default_value = (*v, 1)
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[2]
def ramp(nt, fac, stops):
    n = N(nt, 'ShaderNodeValToRGB'); e = n.color_ramp.elements
    while len(e) < len(stops): e.new(0.5)
    for el, (p, c) in zip(e, stops):
        el.position = p; el.color = (*c, 1)
    nt.links.new(fac, n.inputs[0]); return n.outputs[0]
def smooth(nt, v, a, b):
    n = N(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
    nt.links.new(v, n.inputs[0]); n.inputs[1].default_value = a; n.inputs[2].default_value = b
    return n.outputs[0]

def skin(name, zr, stops, scale=60, bump=0.5, metal=0.35, rough=0.32, irid=None, mottle=0.35,
         spots=None, line=None, cracks=None, stripes=None, coat=0.4, edge=0.55):
    """scaled skin: vertical colour gradient, voronoi scales, optional glowing organs"""
    m = newmat(name); nt = m.node_tree; L = nt.links.new
    b = nt.nodes['Principled BSDF']
    ge = N(nt, 'ShaderNodeNewGeometry'); sx = N(nt, 'ShaderNodeSeparateXYZ'); L(ge.outputs['Position'], sx.inputs[0])
    x, z = sx.outputs['X'], sx.outputs['Z']
    nz = N(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9; nz.inputs['Detail'].default_value = 6
    L(ge.outputs['Position'], nz.inputs['Vector'])
    t = math_(nt, 'DIVIDE', math_(nt, 'SUBTRACT', z, zr[0]), zr[1] - zr[0])
    t = math_(nt, 'ADD', t, math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', nz.outputs['Fac'], 0.5), mottle))
    col = ramp(nt, t, stops)
    mp = N(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale * 0.6, scale * 1.25)
    L(ge.outputs['Position'], mp.inputs['Vector'])
    vo = N(nt, 'ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1; L(mp.outputs[0], vo.inputs['Vector'])
    ve = N(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); ve.inputs['Scale'].default_value = 1; L(mp.outputs[0], ve.inputs['Vector'])
    rim = smooth(nt, ve.outputs['Distance'], 0.0, 0.16)
    col = mix(nt, 1.0, col, mix(nt, rim, (edge, edge, edge * 1.05), (1.08, 1.08, 1.08)), 'MULTIPLY')
    sep = N(nt, 'ShaderNodeSeparateColor'); L(vo.outputs['Color'], sep.inputs[0])
    col = mix(nt, 1.0, col, ramp(nt, sep.outputs[0], [(0, (0.8, 0.8, 0.83)), (1, (1.18, 1.16, 1.14))]), 'MULTIPLY')
    if stripes:
        sc, fr, wob, strength = stripes
        s = math_(nt, 'ADD', math_(nt, 'MULTIPLY', x, fr), math_(nt, 'MULTIPLY', nz.outputs['Fac'], wob))
        s = math_(nt, 'SINE', math_(nt, 'ADD', s, math_(nt, 'MULTIPLY', z, fr * 0.35)))
        col = mix(nt, math_(nt, 'MULTIPLY', smooth(nt, s, 0.35, 0.8), strength), col, sc)
    if irid:
        lw = N(nt, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.45
        f = math_(nt, 'ADD', lw.outputs['Facing'], math_(nt, 'MULTIPLY', sep.outputs[1], 0.45))
        col = mix(nt, smooth(nt, f, 0.48, 1.08), col, irid)
    L(col, b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.12
    bp = N(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.35 / scale
    L(math_(nt, 'ADD', rim, math_(nt, 'MULTIPLY', vo.outputs['Distance'], -0.5)), bp.inputs['Height'])
    L(bp.outputs[0], b.inputs['Normal'])
    glow = None
    def add(g):
        nonlocal glow
        glow = g if glow is None else mix(nt, 1.0, glow, g, 'ADD')
    if spots:
        for (gc, sc2, thr, zlo, zhi, st) in spots:
            v2 = N(nt, 'ShaderNodeTexVoronoi'); v2.inputs['Scale'].default_value = sc2; L(ge.outputs['Position'], v2.inputs['Vector'])
            f = math_(nt, 'SUBTRACT', 1.0, smooth(nt, v2.outputs['Distance'], thr * 0.55, thr))
            f = math_(nt, 'MULTIPLY', f, math_(nt, 'MULTIPLY', smooth(nt, z, zlo - 0.01, zlo + 0.01), math_(nt, 'SUBTRACT', 1.0, smooth(nt, z, zhi - 0.01, zhi + 0.01))))
            add(mix(nt, f, (0, 0, 0), tuple(c * st for c in gc)))
    if line:
        for (gc, z0, slope, width, xa, xb, st, dash) in line:
            d = math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', z, math_(nt, 'ADD', z0, math_(nt, 'MULTIPLY', math_(nt, 'SINE', math_(nt, 'MULTIPLY', x, 7.0)), slope))))
            f = math_(nt, 'SUBTRACT', 1.0, smooth(nt, d, width * 0.4, width))
            f = math_(nt, 'MULTIPLY', f, math_(nt, 'MULTIPLY', smooth(nt, x, xa, xa + 0.05), math_(nt, 'SUBTRACT', 1.0, smooth(nt, x, xb - 0.05, xb))))
            if dash: f = math_(nt, 'MULTIPLY', f, smooth(nt, math_(nt, 'SINE', math_(nt, 'MULTIPLY', x, dash)), -0.35, 0.35))
            add(mix(nt, f, (0, 0, 0), tuple(c * st for c in gc)))
    if cracks:
        gc, sc3, width, st, zlo, zhi = cracks
        wn = N(nt, 'ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 14; L(ge.outputs['Position'], wn.inputs['Vector'])
        dist = N(nt, 'ShaderNodeVectorMath', operation='ADD'); L(ge.outputs['Position'], dist.inputs[0])
        sm = N(nt, 'ShaderNodeVectorMath', operation='SCALE'); L(wn.outputs['Color'], sm.inputs[0]); sm.inputs['Scale'].default_value = 0.05; L(sm.outputs[0], dist.inputs[1])
        mp3 = N(nt, 'ShaderNodeMapping'); mp3.inputs['Scale'].default_value = (sc3, sc3 * 0.6, sc3 * 1.5); L(dist.outputs[0], mp3.inputs['Vector'])
        v3 = N(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); v3.inputs['Scale'].default_value = 1; L(mp3.outputs[0], v3.inputs['Vector'])
        f = math_(nt, 'SUBTRACT', 1.0, smooth(nt, v3.outputs['Distance'], width * 0.3, width))
        patch = N(nt, 'ShaderNodeTexNoise'); patch.inputs['Scale'].default_value = 6.5; L(ge.outputs['Position'], patch.inputs['Vector'])
        f = math_(nt, 'MULTIPLY', f, smooth(nt, patch.outputs['Fac'], 0.46, 0.66))
        f = math_(nt, 'MULTIPLY', f, math_(nt, 'SUBTRACT', 1.0, smooth(nt, z, zhi - 0.02, zhi + 0.02)))
        add(mix(nt, f, (0, 0, 0), tuple(c * st for c in gc)))
    if glow is not None:
        L(glow, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0
        GLOW[m.name] = glow
    return m

def finmat(name, c0, c1, tipglow=None, rays=26, alpha=(0.95, 0.5), glowst=1.5, spotsg=None):
    m = newmat(name); nt = m.node_tree; L = nt.links.new
    b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    uv = N(nt, 'ShaderNodeUVMap'); sx = N(nt, 'ShaderNodeSeparateXYZ'); L(uv.outputs[0], sx.inputs[0])
    s, r = sx.outputs['X'], sx.outputs['Y']
    nz = N(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 24
    ge = N(nt, 'ShaderNodeNewGeometry'); L(ge.outputs['Position'], nz.inputs['Vector'])
    ray = math_(nt, 'ABSOLUTE', math_(nt, 'SINE', math_(nt, 'ADD', math_(nt, 'MULTIPLY', s, rays * math.pi), math_(nt, 'MULTIPLY', nz.outputs['Fac'], 1.2))))
    rayline = math_(nt, 'SUBTRACT', 1.0, smooth(nt, ray, 0.05, 0.42))
    col = mix(nt, smooth(nt, math_(nt, 'ADD', r, math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', nz.outputs['Fac'], .5), .5)), 0.15, 0.95), c0, c1)
    col = mix(nt, rayline, col, mix(nt, 1.0, col, (0.35, 0.32, 0.35), 'MULTIPLY'))
    L(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.3; b.inputs['Metallic'].default_value = 0.15
    glow = None
    if tipglow:
        f = math_(nt, 'MULTIPLY', smooth(nt, r, 0.62, 0.98), math_(nt, 'ADD', 0.35, math_(nt, 'MULTIPLY', rayline, 0.65)))
        glow = mix(nt, f, (0, 0, 0), tuple(c * glowst for c in tipglow))
    if spotsg:
        gc, sc, thr, st = spotsg
        v = N(nt, 'ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = sc; L(ge.outputs['Position'], v.inputs['Vector'])
        f = math_(nt, 'SUBTRACT', 1.0, smooth(nt, v.outputs['Distance'], thr * 0.5, thr))
        g = mix(nt, f, (0, 0, 0), tuple(c * st for c in gc))
        glow = g if glow is None else mix(nt, 1.0, glow, g, 'ADD')
    if glow is not None:
        L(glow, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0; GLOW[m.name] = glow
    tr = N(nt, 'ShaderNodeBsdfTranslucent'); bright = N(nt, 'ShaderNodeHueSaturation'); bright.inputs['Value'].default_value = 1.4; L(col, bright.inputs['Color']); L(bright.outputs[0], tr.inputs['Color'])
    m1 = N(nt, 'ShaderNodeMixShader'); m1.inputs[0].default_value = 0.4; L(b.outputs[0], m1.inputs[1]); L(tr.outputs[0], m1.inputs[2])
    tp = N(nt, 'ShaderNodeBsdfTransparent')
    a = math_(nt, 'ADD', alpha[0], math_(nt, 'MULTIPLY', smooth(nt, r, 0.2, 1.0), alpha[1] - alpha[0]))
    a = math_(nt, 'MINIMUM', 1.0, math_(nt, 'ADD', a, math_(nt, 'MULTIPLY', rayline, 0.35)))
    m2 = N(nt, 'ShaderNodeMixShader'); L(a, m2.inputs[0]); L(tp.outputs[0], m2.inputs[1]); L(m1.outputs[0], m2.inputs[2]); L(m2.outputs[0], out.inputs['Surface'])
    return m

def plain(name, col, rough=0.35, metal=0.0, emit=None, est=1.0, sss=0.0, coat=0.0, alpha=1.0):
    m = newmat(name); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Alpha'].default_value = alpha
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Scale'].default_value = 0.02
    if emit:
        rgb = N(nt, 'ShaderNodeRGB'); rgb.outputs[0].default_value = (*[c * est for c in emit], 1)
        nt.links.new(rgb.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0; GLOW[m.name] = rgb.outputs[0]
    return m

def eyemat(name, iris, centre, r, slit=1.0, glowst=1.2):
    m = newmat(name); nt = m.node_tree; L = nt.links.new; b = nt.nodes['Principled BSDF']
    ge = N(nt, 'ShaderNodeNewGeometry'); sx = N(nt, 'ShaderNodeSeparateXYZ'); L(ge.outputs['Position'], sx.inputs[0])
    dx = math_(nt, 'DIVIDE', math_(nt, 'SUBTRACT', sx.outputs['X'], centre[0]), r)
    dz = math_(nt, 'DIVIDE', math_(nt, 'SUBTRACT', sx.outputs['Z'], centre[1]), r)
    d = math_(nt, 'SQRT', math_(nt, 'ADD', math_(nt, 'MULTIPLY', dx, dx), math_(nt, 'MULTIPLY', dz, dz)))
    dp = math_(nt, 'SQRT', math_(nt, 'ADD', math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', dx, dx), slit * slit), math_(nt, 'MULTIPLY', dz, dz)))
    nz = N(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6 / r; L(ge.outputs['Position'], nz.inputs['Vector'])
    irisc = mix(nt, smooth(nt, nz.outputs['Fac'], 0.35, 0.68), tuple(c * 0.35 for c in iris), iris)
    col = mix(nt, smooth(nt, d, 0.70, 0.80), irisc, (0.012, 0.008, 0.01))
    pup = smooth(nt, dp, 0.30, 0.38)
    col = mix(nt, pup, (0.001, 0.001, 0.001), col)
    L(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.04; b.inputs['Coat Weight'].default_value = 1.0
    f = math_(nt, 'MULTIPLY', pup, math_(nt, 'SUBTRACT', 1.0, smooth(nt, d, 0.62, 0.78)))
    g = mix(nt, f, (0, 0, 0), mix(nt, 1.0, irisc, (glowst,) * 3, 'MULTIPLY'))
    L(g, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0; GLOW[m.name] = g
    return m

# ------------------------------------------------------------------ geometry
parts = {}
def coll(n):
    if n not in parts:
        c = bpy.data.collections.new(n); S.collection.children.link(c); parts[n] = c
    return parts[n]
def mesh(V, F, m, part, UV=None, smooth_=True):
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(v) for v in V], [], F)
    if UV:
        l = me.uv_layers.new()
        for p in me.polygons:
            for li in p.loop_indices: l.data[li].uv = UV[me.loops[li].vertex_index]
    if smooth_:
        for p in me.polygons: p.use_smooth = True
    me.materials.append(m)
    o = bpy.data.objects.new('o', me); coll(part).objects.link(o); return o
def cr(pts, t):
    """catmull-rom through (x, v...) rows, evaluated at x=t"""
    n = len(pts)
    if t <= pts[0][0]: return pts[0][1:]
    if t >= pts[-1][0]: return pts[-1][1:]
    i = max(k for k in range(n - 1) if pts[k][0] <= t)
    p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
    h = p2[0] - p1[0]; u = (t - p1[0]) / h; out = []
    for c in range(1, len(p1)):
        m1 = (p2[c] - p0[c]) / max(p2[0] - p0[0], 1e-6) * h
        m2 = (p3[c] - p1[c]) / max(p3[0] - p1[0], 1e-6) * h
        u2, u3 = u * u, u * u * u
        out.append((2*u3 - 3*u2 + 1) * p1[c] + (u3 - 2*u2 + u) * m1 + (-2*u3 + 3*u2) * p2[c] + (u3 - u2) * m2)
    return tuple(out)
def loft(prof, m, part, nx=170, nr=72, pw=0.9, lumps=0.0, lscale=14, yoff=0.0):
    """prof rows: (x, top, bottom, halfwidth)"""
    xa, xb = prof[0][0], prof[-1][0]; V = []; F = []; UV = []
    for i in range(nx + 1):
        x = xa + (xb - xa) * i / nx
        top, bot, hw = cr(prof, x)
        zc, rz = (top + bot) / 2, max((top - bot) / 2, 0.0004); hw = max(hw, 0.0003)
        for k in range(nr):
            a = 2 * math.pi * k / nr; ca, sa = math.cos(a), math.sin(a)
            p = Vector((x, yoff + hw * math.copysign(abs(sa) ** pw, sa), zc + rz * math.copysign(abs(ca) ** pw, ca)))
            if lumps:
                n = noise.fractal(p * lscale, 1.0, 2.0, 3)
                w = noise.noise(p * lscale * 2.6)
                d = Vector((0, sa * hw, ca * rz)).normalized()
                p += d * (lumps * (n + 0.5 * max(0, w) ** 2)) * min(1, 8 * min(i, nx - i) / nx)
            V.append(p); UV.append((i / nx, k / nr))
    for i in range(nx):
        for k in range(nr):
            a = i * nr + k; b = i * nr + (k + 1) % nr
            F.append((a, b, b + nr, a + nr))
    F.append(tuple(range(nr))); F.append(tuple(range(nx * nr, (nx + 1) * nr))[::-1])
    return mesh(V, F, m, part, UV)
def path3(pts, n):
    P = [Vector(p) for p in pts]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    segs = len(P) - 3; out = []
    for j in range(n + 1):
        s = j / n * segs; i = min(int(s), segs - 1); t = s - i
        a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]
        out.append(0.5 * ((2*b) + (-a+c)*t + (2*a-5*b+4*c-d)*t*t + (-a+3*b-3*c+d)*t**3))
    return out
def tube(pts, r0, r1, m, part, n=48, sides=10, ridge=0.0, power=1.0):
    p = path3(pts, n); V = []; F = []; UV = []; prev = None
    for i, q in enumerate(p):
        t = i / n; tg = (p[min(i + 1, n)] - p[max(i - 1, 0)]).normalized()
        a = tg.orthogonal().normalized() if prev is None else (prev - tg * prev.dot(tg)).normalized()
        prev = a; b = tg.cross(a)
        r = r0 + (r1 - r0) * t ** power
        r *= 1 + ridge * max(0, math.sin(t * 70)) * (1 - t)
        for s in range(sides):
            an = 2 * math.pi * s / sides
            V.append(q + (a * math.cos(an) + b * math.sin(an)) * r); UV.append((s / sides, t))
    for i in range(n):
        for s in range(sides):
            k = i * sides + s; l = i * sides + (s + 1) % sides
            F.append((k, l, l + sides, k + sides))
    F.append(tuple(range(sides))[::-1]); F.append(tuple(range(n * sides, (n + 1) * sides)))
    return mesh(V, F, m, part, UV)
def fin(base, tips, m, part, y=0.0, na=120, nr=26, wave=0.006, rays=12, scallop=0.12, yt=None, frag=0.0):
    """base/tips: lists of (x,z); membrane spanned between the two curves"""
    B = path3([(x, 0, z) for x, z in base], na); T = path3([(x, 0, z) for x, z in tips], na)
    V = []; F = []; UV = []; ph = random.uniform(0, 6)
    for i in range(na + 1):
        s = i / na
        sc = 1 - scallop * abs(math.sin(s * rays * math.pi)) ** 0.6
        sc *= 1 - frag * max(0, noise.noise(Vector((s * 17, ph, 0.3)))) * 1.6
        for j in range(nr + 1):
            r = j / nr
            p = B[i].lerp(T[i], r * sc)
            p.y = y + (0 if yt is None else (yt - y) * r) + wave * r * math.sin(s * rays * 2 * math.pi + ph) + wave * 2.2 * r * r * math.sin(s * 7 + r * 3 + ph)
            V.append(p.copy()); UV.append((s, r))
    for i in range(na):
        for j in range(nr):
            a = i * (nr + 1) + j; F.append((a, a + nr + 1, a + nr + 2, a + 1))
    return mesh(V, F, m, part, UV)
def eye(x, z, y, r, iris, name, part='body', slit=1.0, glowst=1.2, ring=None):
    V = []; F = []; n = 48
    for i in range(n // 2 + 1):
        th = math.pi * i / (n // 2)
        for k in range(n):
            ph = 2 * math.pi * k / n
            V.append(Vector((x + r * math.sin(th) * math.cos(ph), y + r * 0.62 * math.cos(th), z + r * math.sin(th) * math.sin(ph))))
    for i in range(n // 2):
        for k in range(n):
            a = i * n + k; b = i * n + (k + 1) % n; F.append((a, b, b + n, a + n))
    mesh(V, F, eyemat(name, iris, (x, z), r, slit, glowst), part)
    if ring:
        pts = [(x + math.cos(a) * r * 1.08, y - r * 0.12, z + math.sin(a) * r * 1.08) for a in [i * math.pi / 8 for i in range(17)]]
        tube(pts, r * 0.2, r * 0.2, ring, part, n=64, sides=10)
def tooth(base, tip, r, m, part, bend=0.25):
    b, t = Vector(base), Vector(tip); mid = b.lerp(t, 0.5) + Vector((abs(t.z - b.z) * bend, 0, 0))
    tube([b, mid, t], r, r * 0.04, m, part, n=10, sides=8, power=0.9)
def hw_at(prof, x): return cr(prof, x)[2]
def ivory(): return plain('ivory', (0.78, 0.72, 0.56), 0.22, 0.0, coat=0.6, sss=0.3)

def throat(m, x0, x1):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    ge = N(nt, 'ShaderNodeNewGeometry'); sx = N(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(ge.outputs['Position'], sx.inputs[0])
    nz = N(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 55; nz.inputs['Detail'].default_value = 4; nt.links.new(ge.outputs['Position'], nz.inputs['Vector'])
    base = tuple(b.inputs['Base Color'].default_value)[:3]
    f = smooth(nt, math_(nt, 'ADD', sx.outputs['X'], math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', nz.outputs['Fac'], .5), .05)), x0, x1)
    col = mix(nt, f, tuple(c * 0.05 for c in base), mix(nt, smooth(nt, nz.outputs['Fac'], .35, .7), tuple(c * .55 for c in base), tuple(c * 1.6 for c in base)))
    nt.links.new(col, b.inputs['Base Color'])
    if m.name in GLOW:
        g = mix(nt, 1.0, GLOW[m.name], mix(nt, f, (0.05, 0.05, 0.05), (1.0, 1.0, 1.0)), 'MULTIPLY')
        nt.links.new(g, b.inputs['Emission Color']); GLOW[m.name] = g
    bp = N(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .006
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
def jaws(upper, jawprof, jmat, hinge, gum, teeth_up, teeth_lo, tw, tooth_m, throatx):
    """lower jaw part, mouth cavity and teeth"""
    loft(jawprof, jmat, 'jaw', nx=90, nr=56, lumps=0.002, lscale=30)
    # mouth cavity: sits inside the closed jaw and shows when it swings down
    prof = []
    for k in range(11):
        u = k / 10
        x = hinge[0] - 0.025 + (throatx + 0.025 - hinge[0] + 0.025) * u
        top, bot, hw = cr(jawprof, min(max(x, jawprof[0][0]), jawprof[-1][0]))
        v = max(0.02, 1 - u ** 3.2)
        mz = top + 0.006 * u
        prof.append((x, mz + 0.022 * v, mz - (mz - bot) * 0.78 * v, max(0.002, hw * 0.55 * (1 - 0.5 * u) * v ** 0.5)))
    loft(prof, gum, 'body', nx=50, nr=32)
    throat(gum, hinge[0] - 0.02, hinge[0] + (throatx - hinge[0]) * 0.8)
    for (x, ln, rr) in teeth_up:
        top, bot, hw = cr(upper, x)
        for side in (-1, 1):
            tooth((x, side * hw * tw, bot + ln * 0.18), (x + ln * 0.12, side * hw * (tw + 0.12), bot - ln), rr, tooth_m, 'teeth', 0.22)
    for (x, ln, rr) in teeth_lo:
        top, bot, hw = cr(jawprof, x)
        for side in (-1, 1):
            tooth((x, side * hw * tw, top - ln * 0.15), (x - ln * 0.06, side * hw * (tw + 0.16), top + ln), rr, tooth_m, 'jaw', -0.2)

# ------------------------------------------------------------------ the creatures
def prism():
    """Prismenschwaermer: small iridescent schooling fish with streamer fins"""
    prof = [(0.30, .018, -.020, .006), (0.40, .045, -.040, .016), (0.55, .105, -.080, .038), (0.72, .125, -.100, .052),
            (0.86, .095, -.075, .042), (0.945, .052, -.040, .024), (0.985, .016, -.012, .006)]
    sk = skin('sk', (-.1, .12), [(0.0, (0.80, 0.55, 0.75)), (0.35, (0.82, 0.86, 0.9)), (0.55, (0.03, 0.62, 0.72)), (0.8, (0.05, 0.09, 0.55)), (1.0, (0.02, 0.02, 0.18))],
              scale=75, metal=0.55, rough=0.22, irid=(0.75, 0.08, 0.85),
              line=[((0.05, 0.95, 1.0), 0.012, 0.004, 0.011, 0.38, 0.84, 3.2, 0)], spots=[((1.0, 0.18, 0.85), 30, 0.16, -0.09, -0.02, 2.0)])
    loft(prof, sk, 'body')
    tail = finmat('tail', (0.04, 0.35, 0.75), (0.85, 0.08, 0.75), (1.0, 0.25, 0.9), rays=17, alpha=(0.9, 0.42))
    fin([(0.34, .022), (0.325, .0), (0.34, -.022)], [(0.0, .185), (0.17, .0), (0.02, -.165)], tail, 'body', na=160, rays=9, scallop=0.05, wave=0.008)
    fin([(0.74, .122), (0.62, .115), (0.46, .07)], [(0.36, .245), (0.34, .17), (0.34, .095)], tail, 'body', rays=8, scallop=0.2)
    fin([(0.70, -.098), (0.58, -.084), (0.42, -.043)], [(0.40, -.205), (0.37, -.14), (0.33, -.062)], tail, 'body', rays=8, scallop=0.2)
    fin([(0.79, -.035), (0.755, -.055)], [(0.60, -.07), (0.63, -.135)], finmat('pec', (0.4, 0.8, 0.9), (0.7, 0.9, 1.0), (0.1, 0.9, 1.0), rays=9, alpha=(0.55, 0.25)), 'body', y=-.056, yt=-.085, rays=5)
    for side in (-1, 1):
        tube([(0.70, side * .02, .115), (0.52, side * .03, .24), (0.22, side * .04, .27), (0.06, side * .05, .22)], .0035, .0006, plain('str', (0.6, 0.2, 0.7), emit=(0.8, 0.2, 1.0), est=1.4), 'body')
    for side in (-1, 1):
        eye(0.885, .022, side * .036, .034, (0.95, 0.72, 0.08), 'eye%d' % side, ring=plain('rg%d' % side, (0.05, 0.3, 0.4), 0.2, 0.7))
    tube([(0.985, -.036, -.006), (0.95, -.032, -.016), (0.925, -.034, -.022)], .003, .002, plain('lip', (0.05, 0.02, 0.1)), 'body', n=14)
    return dict(frame=(-0.015, 1.0, -0.215, 0.285))

def shrimp():
    """Glutgarnele: translucent ember shrimp"""
    def shell(nm, a, b):
        return skin(nm, (-.1, .12), [(0.0, (0.95, 0.55, 0.28)), (0.45, (0.85, 0.16, 0.025)), (1.0, (0.30, 0.012, 0.012))], scale=130, bump=0.25, metal=0.05, rough=0.16, coat=1.0,
                    stripes=((1.0, 0.55, 0.12), 95, 5, 0.6), spots=[((1.0, 0.5, 0.06), 26, 0.14, -0.1, 0.12, 2.6)])
    sh = shell('shell', 0, 0)
    spine = [(0.205, -.105), (0.27, -.055), (0.35, .0), (0.43, .035), (0.52, .045), (0.61, .035), (0.70, .018), (0.80, .018)]
    segs = 6
    for i in range(segs):
        x0 = 0.215 + i * 0.07; x1 = x0 + 0.096
        pr = []
        for k in range(6):
            x = x0 + (x1 - x0) * k / 5
            zc = cr(spine, x)[0]; r = 0.030 + 0.048 * min(1, (x - 0.18) / 0.42)
            f = [0.55, 0.88, 1.0, 1.04, 1.0, 0.9][k]
            pr.append((x, zc + r * f, zc - r * f * 0.82, r * 0.62 * f))
        loft(pr, sh, 'body', nx=30, nr=44)
    head = [(0.60, .10, -.05, .042), (0.68, .115, -.062, .056), (0.76, .098, -.045, .048), (0.83, .062, -.018, .028), (0.865, .045, .0, .008)]
    loft(head, sh, 'body', nx=60, nr=48)
    horn = plain('horn', (0.8, 0.2, 0.03), 0.2, emit=(1.0, 0.35, 0.03), est=0.35, coat=1.0)
    tube([(0.74, 0, .095), (0.86, 0, .118), (0.955, 0, .165)], .012, .001, horn, 'body')
    for k in range(7):
        x = 0.76 + k * 0.025
        tooth((x, 0, .096 + k * .008), (x + .016, 0, .128 + k * .009), .0045, horn, 'body', 0.2)
    ant = plain('ant', (0.9, 0.35, 0.08), 0.3, emit=(1.0, 0.45, 0.1), est=0.6)
    for side, lift in ((-1, .0), (1, .035)):
        tube([(0.85, side * .02, .05), (0.97, side * .05, .16 + lift), (0.78, side * .07, .27 + lift), (0.42, side * .09, .25 + lift), (0.12, side * .1, .17 + lift)], .0042, .0009, ant, 'body', n=90)
        tube([(0.855, side * .022, .035), (0.95, side * .04, .045 - lift), (0.995, side * .05, .095 - lift * 2)], .004, .0008, ant, 'body')
    leg = plain('leg', (0.75, 0.2, 0.05), 0.2, emit=(1.0, 0.3, 0.05), est=0.18, coat=1.0)
    for side in (-1, 1):
        for k in range(5):
            x = 0.60 + k * 0.045 + side * .006
            tube([(x, side * .03, -.045), (x + .035, side * .055, -.10), (x + .015, side * .065, -.145), (x + .065 + k * .008, side * .07, -.178 + k * .006)], .0075, .0015, leg, 'body', n=26, ridge=.15)
        for k in range(5):
            x = 0.30 + k * 0.065; zc = cr(spine, x)[0]
            fin([(x + .03, zc - .035), (x, zc - .04)], [(x - .01, zc - .125), (x - .045, zc - .105)], finmat('pl%d%d' % (side, k), (1.0, 0.4, 0.1), (1.0, 0.7, 0.35), (1.0, 0.45, 0.05), rays=8, alpha=(0.65, 0.35)), 'body', y=side * .025, yt=side * .05, na=40, nr=12, rays=4)
    fan = finmat('fan', (0.85, 0.12, 0.02), (1.0, 0.62, 0.16), (1.0, 0.55, 0.08), rays=14, alpha=(0.93, 0.6))
    fin([(0.232, -.075), (0.215, -.11)], [(0.045, -.05), (0.085, -.205)], fan, 'body', rays=6, na=80)
    for side in (-1, 1):
        eye(0.835, .062, side * .042, .031, (0.15, 0.95, 0.55), 'eye%d' % side, glowst=1.6, ring=plain('st%d' % side, (0.4, 0.04, 0.0), 0.2))
    return dict(frame=(0.02, 1.01, -0.215, 0.32))

def puffer():
    """Stachelkugel: golden armoured puffer; the spikes are a separate part"""
    prof = [(0.17, .025, -.030, .012), (0.24, .055, -.060, .035), (0.34, .185, -.170, .130), (0.50, .290, -.265, .220), (0.68, .295, -.260, .228),
            (0.83, .225, -.190, .180), (0.93, .105, -.100, .095), (0.975, .025, -.050, .040)]
    sk = skin('sk', (-.27, .29), [(0.0, (0.90, 0.80, 0.52)), (0.38, (0.92, 0.52, 0.025)), (0.62, (0.30, 0.30, 0.008)), (0.85, (0.015, 0.15, 0.11)), (1, (0.005, 0.04, 0.05))],
              scale=64, bump=0.6, metal=0.3, rough=0.32, mottle=0.55, edge=0.65, stripes=((0.025, 0.012, 0.004), 52, 14, 0.8), irid=(0.05, 0.75, 0.55),
              spots=[((0.15, 1.0, 0.65), 15, 0.17, 0.02, 0.3, 2.2)])
    loft(prof, sk, 'body', lumps=0.006, lscale=11, pw=1.0)
    fn = finmat('fn', (0.75, 0.5, 0.03), (0.15, 0.85, 0.55), (0.1, 1.0, 0.7), rays=12, alpha=(0.9, 0.45))
    fin([(0.20, .028), (0.185, 0), (0.20, -.032)], [(0.0, .14), (0.035, 0), (0.005, -.15)], fn, 'body', rays=7)
    fin([(0.46, .275), (0.34, .185)], [(0.27, .40), (0.17, .27)], fn, 'body', rays=6)
    fin([(0.44, -.235), (0.33, -.16)], [(0.28, -.36), (0.18, -.23)], fn, 'body', rays=6)
    fin([(0.605, .01), (0.585, -.10)], [(0.40, .07), (0.42, -.16)], fn, 'body', y=-.23, yt=-.285, rays=7)
    lip = plain('lip', (0.55, 0.12, 0.03), 0.25, coat=0.8, sss=0.4)
    tube([(0.925, -.07, .005), (0.985, -.04, -.012), (0.995, 0, -.018), (0.985, .04, -.012)], .021, .015, lip, 'body', n=30)
    tube([(0.915, -.075, -.065), (0.975, -.045, -.06), (0.99, 0, -.058), (0.975, .045, -.06)], .019, .014, lip, 'body', n=30)
    for side in (-1, 1):
        y = side * hw_at(prof, 0.80) * 0.80
        eye(0.80, .095, y, .070, (0.12, 0.85, 0.95), 'eye%d' % side, glowst=1.3, ring=plain('rg%d' % side, (0.85, 0.45, 0.02), 0.2, 0.8))
        tube([(0.72, y * 1.05, .15), (0.80, y * 1.14, .187), (0.885, y * .9, .155)], .018, .006, plain('brow%d' % side, (0.06, 0.1, 0.01), 0.4), 'body', n=30)
    spike = plain('spike', (0.80, 0.33, 0.018), 0.18, 0.4, coat=1.0)
    tipm = plain('spiketip', (0.2, 0.9, 0.6), 0.2, emit=(0.2, 1.0, 0.65), est=2.2)
    ga = 2.39996; count = 128
    for i in range(count):
        t = (i + .5) / count; x = 0.285 + 0.55 * t; a = i * ga
        top, bot, hw = cr(prof, x); zc, rz = (top + bot) / 2, (top - bot) / 2
        p = Vector((x, hw * math.sin(a), zc + rz * math.cos(a)))
        d = Vector(((x - 0.57) * 0.55, math.sin(a), math.cos(a))).normalized()
        if p.y < -0.1 and 0.72 < p.x and p.z > 0.0: continue
        ln = random.uniform(.055, .12)
        tube([p - d * .004, p + d * ln * .55 + Vector((-.012, 0, 0)), p + d * ln + Vector((-.034, 0, 0))], .0125, .0011, spike, 'spikes', n=12, sides=8)
        tube([p + d * ln * .86 + Vector((-.022, 0, 0)), p + d * ln * 1.03 + Vector((-.037, 0, 0))], .0036, .001, tipm, 'spikes', n=4, sides=6)
    return dict(frame=(-0.02, 1.05, -0.43, 0.45))

def squid():
    """Tintengeist: violet cuttle-spirit with luminous chromatophores"""
    mantle = [(0.045, .012, -.010, .006), (0.11, .058, -.048, .040), (0.24, .125, -.100, .090), (0.40, .155, -.120, .112), (0.53, .135, -.108, .100), (0.575, .105, -.090, .075)]
    head = [(0.545, .095, -.085, .070), (0.62, .115, -.095, .088), (0.70, .095, -.085, .072), (0.755, .058, -.062, .045)]
    sk = skin('sk', (-.12, .16), [(0.0, (0.78, 0.42, 0.55)), (0.4, (0.45, 0.045, 0.27)), (0.7, (0.14, 0.01, 0.26)), (1.0, (0.025, 0.004, 0.1))],
              scale=95, bump=0.18, metal=0.1, rough=0.27, mottle=0.6, coat=0.5, edge=0.75, irid=(0.08, 0.35, 0.95), stripes=((0.9, 0.2, 0.62), 60, 9, 0.3),
              spots=[((0.1, 0.75, 1.0), 21, 0.17, -0.02, 0.16, 2.6), ((1.0, 0.15, 0.6), 34, 0.15, -0.11, 0.04, 2.0)])
    loft(mantle, sk, 'body', lumps=0.0025, lscale=26); loft(head, sk, 'body')
    skirt = finmat('skirt', (0.35, 0.03, 0.55), (0.25, 0.55, 1.0), (0.15, 0.85, 1.0), rays=34, alpha=(0.85, 0.35))
    fin([(0.55, .125), (0.40, .15), (0.22, .115), (0.07, .025)], [(0.56, .185), (0.38, .255), (0.17, .20), (0.0, .075)], skirt, 'body', wave=.012, rays=11, scallop=.07, na=200)
    fin([(0.55, -.095), (0.40, -.112), (0.22, -.09), (0.07, -.022)], [(0.56, -.15), (0.38, -.205), (0.17, -.165), (0.0, -.07)], skirt, 'body', wave=.012, rays=11, scallop=.07, na=200)
    arm = skin('arm', (-.2, .1), [(0, (0.95, 0.6, 0.72)), (0.55, (0.55, 0.06, 0.4)), (1, (0.15, 0.01, 0.28))], scale=130, bump=0.2, metal=0.1, rough=0.22, spots=[((0.15, 0.8, 1.0), 55, 0.2, -0.3, 0.2, 2.4)])
    for i in range(10):
        y = (i % 5 - 2) * 0.022 + random.uniform(-.006, .006); z0 = .045 - i * 0.0115
        ex = random.uniform(.90, .995); ez = z0 * 1.5 - 0.055 + random.uniform(-.06, .06)
        long = i in (3, 7)
        tube([(0.73, y, z0), (0.81, y * 1.5, z0 * 1.05 - .005), (ex - .07, y * 1.9, (z0 + ez) / 2 - random.uniform(.0, .05)), (1.0 if long else ex, y * 2.2, ez - (.075 if long else 0)),
              (1.03 if long else ex + .018, y * 2.4, ez - (.05 if long else -.035))], .019 if not long else .012, .0018, arm, 'body', n=70, sides=10, ridge=0.05)
    for side in (-1, 1):
        eye(0.655, .022, side * .074, .053, (1.0, 0.62, 0.05), 'eye%d' % side, slit=0.42, glowst=1.5, ring=plain('rg%d' % side, (0.12, 0.01, 0.2), 0.25, 0.3))
    return dict(frame=(-0.015, 1.06, -0.30, 0.28))

def blade():
    """Klingenjaeger: sleek silver-blue hunter with blade crest and needle teeth"""
    upper = [(0.17, .030, -.032, .012), (0.27, .052, -.052, .026), (0.42, .098, -.082, .044), (0.58, .122, -.095, .056), (0.70, .112, -.080, .052),
             (0.745, .104, -.030, .047), (0.83, .080, -.020, .036), (0.92, .046, -.012, .020), (0.985, .014, -.006, .006)]
    sk = skin('sk', (-.09, .12), [(0.0, (0.82, 0.86, 0.9)), (0.42, (0.50, 0.62, 0.74)), (0.62, (0.05, 0.20, 0.36)), (0.85, (0.008, 0.035, 0.09)), (1, (0.004, 0.012, 0.03))],
              scale=80, bump=0.5, metal=0.8, rough=0.26, irid=(0.10, 0.55, 0.62), stripes=((0.006, 0.015, 0.04), 62, 6, 0.72),
              line=[((0.05, 0.75, 1.0), -.012, .006, .0065, 0.20, 0.72, 2.8, 140)])
    loft(upper, sk, 'body', pw=0.92)
    jaw = [(0.648, -.052, -.062, .006), (0.660, -.036, -.078, .031), (0.675, -.028, -.083, .043), (0.75, -.030, -.081, .040), (0.84, -.021, -.060, .031), (0.93, -.012, -.040, .019), (1.005, -.004, -.020, .006)]
    loft([(0.60, -.03, -.09, .046), (0.69, -.028, -.083, .043), (0.73, -.045, -.079, .036)], sk, 'body', nx=40)
    gum = plain('gum', (0.12, 0.005, 0.015), 0.35, sss=0.5, coat=0.5)
    jaws(upper, jaw, sk, (0.685, -.045), gum,
         [(0.775, .025, .0048), (0.80, .042, .0062), (0.822, .020, .0042), (0.85, .027, .0048), (0.877, .019, .004), (0.902, .034, .0055), (0.926, .018, .0038), (0.948, .026, .0045), (0.968, .014, .0032)],
         [(0.76, .022, .0045), (0.787, .028, .0052), (0.835, .038, .006), (0.863, .019, .0042), (0.89, .027, .0048), (0.916, .017, .0038), (0.94, .024, .0042), (0.962, .016, .0032), (0.985, .030, .0048)],
         0.84, ivory(), 0.955)
    red = finmat('sail', (0.015, 0.08, 0.22), (1.0, 0.16, 0.015), (1.0, 0.28, 0.02), rays=22, alpha=(0.96, 0.68), glowst=1.7)
    fin([(0.69, .108), (0.55, .116), (0.38, .086)], [(0.50, .30), (0.34, .215), (0.25, .12)], red, 'body', rays=11, scallop=.24, frag=.12)
    fin([(0.35, -.065), (0.25, -.045)], [(0.19, -.17), (0.135, -.075)], red, 'body', rays=5, scallop=.18)
    fin([(0.185, .030), (0.18, 0), (0.185, -.032)], [(-0.005, .19), (0.135, 0), (0.0, -.175)], finmat('tl', (0.012, 0.06, 0.18), (0.9, 0.14, 0.02), (1.0, 0.3, 0.02), rays=20, alpha=(0.97, 0.7)), 'body', na=170, rays=9, scallop=.07)
    pf = finmat('pf', (0.05, 0.22, 0.38), (0.35, 0.75, 0.95), (0.1, 0.8, 1.0), rays=11, alpha=(0.85, 0.4))
    fin([(0.655, -.040), (0.635, -.068)], [(0.48, -.075), (0.515, -.15)], pf, 'body', y=-.056, yt=-.095, rays=6)
    bladem = plain('blade', (0.42, 0.55, 0.68), 0.14, 1.0, coat=1.0)
    edge = plain('bedge', (0.45, 0.85, 1.0), 0.1, 0.6, emit=(0.25, 0.8, 1.0), est=0.9)
    for k, (x, ln, wd) in enumerate([(0.775, .082, .015), (0.725, .115, .018), (0.672, .092, .016)]):
        z = cr(upper, x)[0] - .012
        pts = [(x + .012, 0, z), (x - .028, 0, z + ln * .78), (x - .105, 0, z + ln)]
        tube(pts, wd, .0006, bladem, 'body', n=30, sides=10)
        tube([(pts[0][0] + .006, -wd * .8, z + .012), (pts[1][0] + .012, -wd * .45, pts[1][2] + .004), pts[2]], .0028, .0005, edge, 'body', n=30, sides=6)
    for side in (-1, 1):
        y = side * hw_at(upper, .75) * .95
        tube([(0.752, y, -.012), (0.69, y - .012 * -side, .002), (0.615, y + side * .018, .048)], .0095, .0004, bladem, 'body', n=30)
    for side in (-1, 1):
        y = side * hw_at(upper, .815) * .86
        eye(0.815, .032, y, .027, (1.0, 0.07, 0.015), 'eye%d' % side, slit=2.3, glowst=2.2, ring=plain('rg%d' % side, (0.02, 0.06, 0.12), 0.25, 0.8))
        for k in range(3):
            x = 0.735 - k * .022
            tube([(x, side * hw_at(upper, x) * 1.0, .055), (x - .022, side * hw_at(upper, x) * 1.05, .0), (x - .006, side * hw_at(upper, x) * .98, -.052)], .0022, .0015, plain('gill%d%d' % (side, k), (0.01, 0.025, 0.05), 0.4, 0.5), 'body', n=26)
    return dict(frame=(-0.02, 1.03, -0.20, 0.31), hinge=(0.688, -.047), maxopen=0.62)

def maw():
    """Laternenschlund: bulky violet angler with luminous lure and underbite"""
    upper = [(0.15, .038, -.040, .018), (0.24, .070, -.075, .042), (0.36, .185, -.170, .100), (0.50, .285, -.215, .155), (0.62, .300, -.160, .165),
             (0.72, .268, -.065, .150), (0.82, .190, -.040, .120), (0.89, .105, -.028, .082), (0.925, .035, -.018, .030)]
    sk = skin('sk', (-.3, .3), [(0.0, (0.32, 0.12, 0.22)), (0.35, (0.16, 0.035, 0.19)), (0.65, (0.045, 0.018, 0.14)), (1.0, (0.008, 0.012, 0.045))],
              scale=62, bump=0.7, metal=0.15, rough=0.46, mottle=0.75, coat=0.25, edge=0.62, irid=(0.015, 0.20, 0.30),
              spots=[((0.08, 1.0, 0.80), 17, 0.14, -0.10, 0.13, 3.0), ((0.55, 0.2, 1.0), 31, 0.13, 0.08, 0.3, 2.2)])
    loft(upper, sk, 'body', lumps=0.011, lscale=12)
    loft([(0.36, -.10, -.19, .09), (0.48, -.12, -.252, .132), (0.56, -.11, -.245, .125), (0.60, -.14, -.19, .06)], sk, 'body', lumps=.008)
    jaw = [(0.50, -.172, -.186, .006), (0.518, -.135, -.224, .070), (0.545, -.105, -.245, .118), (0.64, -.115, -.285, .145), (0.76, -.090, -.265, .135), (0.87, -.045, -.195, .105), (0.955, .005, -.115, .060), (0.995, .032, -.062, .028), (1.015, .026, -.014, .004)]
    gum = plain('gum', (0.16, 0.006, 0.04), 0.3, sss=0.6, coat=0.6, emit=(0.18, 0.0, 0.05), est=0.25)
    fang = plain('fang', (0.76, 0.8, 0.66), 0.15, coat=1.0, sss=0.4, emit=(0.25, 0.7, 0.55), est=0.12)
    jaws(upper, jaw, sk, (0.575, -.12), gum,
         [(0.685, .045, .0075), (0.72, .105, .012), (0.752, .050, .008), (0.79, .088, .0105), (0.822, .040, .007), (0.852, .095, .011), (0.882, .045, .007), (0.903, .070, .009)],
         [(0.68, .050, .008), (0.718, .082, .0105), (0.758, .140, .0135), (0.795, .055, .008), (0.832, .115, .012), (0.868, .062, .0085), (0.902, .160, .0145), (0.934, .070, .009), (0.962, .105, .0105), (0.985, .048, .007)],
         0.82, fang, 0.93)
    fr = finmat('fr', (0.07, 0.015, 0.14), (0.45, 0.07, 0.5), (0.12, 0.7, 0.75), rays=16, alpha=(0.93, 0.5), glowst=0.8)
    fin([(0.17, .045), (0.165, 0), (0.17, -.048)], [(-0.005, .185), (0.035, -.01), (0.005, -.19)], fr, 'body', rays=8, scallop=.28, frag=.22)
    fin([(0.50, .292), (0.37, .20), (0.23, .075)], [(0.36, .43), (0.22, .325), (0.10, .17)], fr, 'body', rays=9, scallop=.34, frag=.25)
    fin([(0.36, -.17), (0.24, -.08)], [(0.24, -.34), (0.10, -.19)], fr, 'body', rays=6, scallop=.3, frag=.2)
    fin([(0.52, -.06), (0.49, -.15)], [(0.29, -.07), (0.33, -.28)], fr, 'body', y=-.15, yt=-.225, rays=8, scallop=.3, frag=.15)
    for k, (x, ln) in enumerate([(0.56, .085), (0.50, .10), (0.44, .095), (0.375, .075), (0.31, .055)]):
        top = cr(upper, x)[0]
        tube([(x, 0, top - .012), (x - .02, 0, top + ln * .6), (x - .06, 0, top + ln)], .011, .001, plain('thorn%d' % k, (0.13, 0.06, 0.22), 0.25, 0.4, coat=1.0), 'body', n=24)
    stalk = [(0.75, 0, .245), (0.80, -.01, .42), (0.91, -.015, .465), (1.015, -.02, .39), (1.035, -.02, .305)]
    tube(stalk, .017, .0048, sk, 'body', n=90, sides=12, ridge=.18)
    orb = plain('orb', (0.65, 1.0, 0.85), 0.1, emit=(0.45, 1.0, 0.72), est=7.0)
    eye_c = (1.037, -.02, .272)
    loft([(1.003, .275, .269, .003), (1.015, .296, .248, .024), (1.037, .306, .238, .034), (1.059, .296, .248, .024), (1.071, .275, .269, .003)], orb, 'body', nx=40, nr=32, yoff=-.02)
    for k in range(7):
        a = -2.7 + k * 0.38
        tube([(1.037, -.02, .245), (1.037 + math.cos(a) * .035, -.025, .245 + math.sin(a) * .045), (1.037 + math.cos(a) * .045 - .02, -.028, .245 + math.sin(a) * .085)], .0035, .0007, plain('fil%d' % k, (0.4, 0.9, 0.8), emit=(0.3, 1.0, 0.7), est=2.4), 'body', n=20, sides=6)
    l = bpy.data.lights.new('lure', 'POINT'); l.energy = 1.4; l.color = (0.4, 1.0, 0.75); l.shadow_soft_size = .035
    o = bpy.data.objects.new('lure', l); S.collection.objects.link(o); o.location = (1.037, -.09, .272)
    for k in range(9):
        x = 0.63 + k * .036; top, bot, hw = cr(jaw, min(x, .99))
        tube([(x, -hw * .8, bot + .015), (x - .012, -hw * .85, bot - .03 - random.uniform(0, .02)), (x - .035, -hw * .8, bot - .055 - random.uniform(0, .04))], .006, .0008, sk, 'jaw', n=16, sides=8)
    for side in (-1, 1):
        y = side * hw_at(upper, .775) * .88
        eye(0.775, .125, y, .037, (0.95, 0.9, 0.12), 'eye%d' % side, slit=1.7, glowst=2.0, ring=sk)
        tube([(0.69, y * 1.08, .145), (0.765, y * 1.2, .182), (0.85, y * .9, .15)], .022, .007, sk, 'body', n=30, sides=12)
        for k in range(3):
            x = 0.56 - k * .033
            tube([(x, side * hw_at(upper, x) * .99, .09), (x - .035, side * hw_at(upper, x) * 1.06, -.02), (x - .01, side * hw_at(upper, x) * .95, -.12)], .006, .003, plain('gl%d%d' % (side, k), (0.03, 0.01, 0.06), 0.4), 'body', n=30)
    return dict(frame=(-0.02, 1.09, -0.37, 0.50), hinge=(0.578, -.122), maxopen=0.70)

def horror():
    """Albtraumfisch: top predator. A true fish body with huge eyes, several rows of teeth, spines and clashing colours"""
    upper = [(0.15, .040, -.040, .014), (0.24, .062, -.064, .030), (0.36, .135, -.128, .064), (0.49, .205, -.178, .096), (0.61, .238, -.170, .112),
             (0.71, .232, -.072, .112), (0.80, .208, -.048, .104), (0.885, .158, -.030, .086), (0.95, .095, -.018, .062), (0.99, .040, -.010, .026), (1.006, .016, .000, .006)]
    def psy(name, zr, scale, shift=0.0):
        m = skin(name, zr, [(0, (1.0, 0.8, 0.0)), (1, (1.0, 0.8, 0.0))], scale=scale, bump=0.75, metal=0.12, rough=0.34, mottle=0.2, coat=0.3, edge=0.5)
        nt = m.node_tree; L = nt.links.new; b = nt.nodes['Principled BSDF']
        ge = N(nt, 'ShaderNodeNewGeometry'); sx = N(nt, 'ShaderNodeSeparateXYZ'); L(ge.outputs['Position'], sx.inputs[0]); x, z = sx.outputs['X'], sx.outputs['Z']
        def nz(sc, off):
            mp = N(nt, 'ShaderNodeMapping'); mp.inputs['Location'].default_value = (off, off * .7, off * 1.3); L(ge.outputs['Position'], mp.inputs['Vector'])
            n = N(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = 2; L(mp.outputs[0], n.inputs['Vector'])
            return math_(nt, 'SUBTRACT', n.outputs['Fac'], 0.5)
        # warped, slanted warning bands
        u = math_(nt, 'ADD', math_(nt, 'MULTIPLY', x, 5.4), math_(nt, 'MULTIPLY', z, 2.6))
        u = math_(nt, 'ADD', u, math_(nt, 'MULTIPLY', nz(7.0, 0.0), 1.5))
        u = math_(nt, 'ADD', u, math_(nt, 'MULTIPLY', math_(nt, 'SINE', math_(nt, 'MULTIPLY', z, 38)), 0.16))
        f = math_(nt, 'FRACT', math_(nt, 'ADD', u, shift))
        K = (0.004, 0.002, 0.008)
        bands = [(0.0, (0.0, 0.42, 1.0)), (0.15, K), (0.185, (1.0, 0.23, 0.0)), (0.345, K), (0.38, (0.38, 1.0, 0.0)), (0.50, K), (0.535, (0.95, 0.0, 0.42)), (0.70, K),
                 (0.735, (1.0, 0.78, 0.0)), (0.84, K), (0.875, (0.38, 0.0, 0.95)), (0.975, K)]
        r = N(nt, 'ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; e = r.color_ramp.elements
        while len(e) < len(bands): e.new(0.5)
        for i, (p, c) in enumerate(bands): e[i].position = p; e[i].color = (*c, 1)
        L(f, r.inputs[0]); col = r.outputs[0]
        # blood red mask over the head, acid belly, poison-green dorsal ridge
        head = smooth(nt, math_(nt, 'ADD', x, math_(nt, 'MULTIPLY', nz(16, 3.1), 0.16)), 0.70, 0.725)
        hv = N(nt, 'ShaderNodeTexVoronoi'); hv.inputs['Scale'].default_value = 19; L(ge.outputs['Position'], hv.inputs['Vector'])
        hring = math_(nt, 'MULTIPLY', smooth(nt, hv.outputs['Distance'], 0.24, 0.27), math_(nt, 'SUBTRACT', 1.0, smooth(nt, hv.outputs['Distance'], 0.37, 0.40)))
        hdot = math_(nt, 'SUBTRACT', 1.0, smooth(nt, hv.outputs['Distance'], 0.14, 0.17))
        hc = mix(nt, hring, (0.72, 0.004, 0.012), (0.0, 0.75, 0.95)); hc = mix(nt, hdot, hc, (1.0, 0.72, 0.0))
        col = mix(nt, head, col, hc)
        belly = math_(nt, 'SUBTRACT', 1.0, smooth(nt, math_(nt, 'ADD', z, math_(nt, 'MULTIPLY', nz(21, 7.7), 0.07)), -0.105, -0.09))
        bv = N(nt, 'ShaderNodeTexVoronoi'); bv.inputs['Scale'].default_value = 27; L(ge.outputs['Position'], bv.inputs['Vector'])
        col = mix(nt, belly, col, mix(nt, math_(nt, 'SUBTRACT', 1.0, smooth(nt, bv.outputs['Distance'], 0.24, 0.28)), (0.55, 0.95, 0.0), (0.55, 0.0, 0.62)))
        # multiply the scale relief back in
        mp = N(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale * 0.6, scale * 1.25); L(ge.outputs['Position'], mp.inputs['Vector'])
        ve = N(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); ve.inputs['Scale'].default_value = 1; L(mp.outputs[0], ve.inputs['Vector'])
        col = mix(nt, 1.0, col, mix(nt, smooth(nt, ve.outputs['Distance'], 0.0, 0.15), (0.16, 0.16, 0.2), (0.74, 0.74, 0.74)), 'MULTIPLY')
        L(col, b.inputs['Base Color'])
        # blisters that shine in poison colours, and the bands glow faintly
        v2 = N(nt, 'ShaderNodeTexVoronoi'); v2.inputs['Scale'].default_value = 17; L(ge.outputs['Position'], v2.inputs['Vector'])
        d = math_(nt, 'SUBTRACT', 1.0, smooth(nt, v2.outputs['Distance'], 0.07, 0.12))
        sep = N(nt, 'ShaderNodeSeparateColor'); L(v2.outputs['Color'], sep.inputs[0])
        dc = ramp(nt, sep.outputs[0], [(0.0, (0.2, 1.0, 0.9)), (0.45, (0.8, 1.0, 0.1)), (0.75, (1.0, 0.2, 0.8)), (1.0, (0.3, 0.6, 1.0))])
        g = mix(nt, 1.0, mix(nt, d, (0, 0, 0), mix(nt, 1.0, dc, (2.2, 2.2, 2.2), 'MULTIPLY')), mix(nt, 1.0, col, (0.12, 0.12, 0.12), 'MULTIPLY'), 'ADD')
        L(g, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0; GLOW[m.name] = g
        return m
    sk = psy('sk', (-.3, .3), 54)
    loft(upper, sk, 'body', nx=220, nr=96, lumps=0.007, lscale=13)
    loft([(0.38, -.085, -.15, .066), (0.50, -.11, -.200, .098), (0.60, -.10, -.205, .102), (0.665, -.12, -.165, .055)], sk, 'body', lumps=.006)
    jaw = [(0.575, -.135, -.150, .006), (0.595, -.100, -.178, .064), (0.63, -.078, -.208, .100), (0.73, -.082, -.232, .102), (0.835, -.062, -.208, .090),
           (0.925, -.040, -.150, .064), (0.995, -.018, -.082, .034), (1.015, -.014, -.040, .006)]
    loft(jaw, sk, 'jaw', nx=110, nr=72, lumps=0.004, lscale=22)
    gum = plain('gum', (0.075, 0.0, 0.035), 0.25, sss=0.6, coat=0.7, emit=(0.28, 0.0, 0.1), est=0.18)
    prof = []
    for k in range(11):
        u = k / 10; x = 0.60 + 0.375 * u
        top, bot, hw = cr(jaw, min(x, 1.0)); v = max(0.02, 1 - u ** 3.2)
        prof.append((x, top + .024 * v + .006 * u, top - (top - bot) * .8 * v, max(.002, hw * .56 * (1 - .5 * u) * v ** .5)))
    loft(prof, gum, 'body', nx=70, nr=40); throat(gum, 0.61, 0.86)
    # three rows of teeth in each jaw: long glassy fangs outside, hooked yellow ones and red needles behind
    rows = [(ivory(), 0.96, .0, .0100, .072, .043),
            (plain('t2', (0.80, 0.50, 0.0), 0.18, coat=0.8, emit=(0.55, 0.32, 0.0), est=0.35), 0.70, .027, .0066, .043, .030),
            (plain('t3', (0.55, 0.004, 0.01), 0.15, coat=1.0, emit=(0.9, 0.02, 0.02), est=0.45), 0.42, .051, .0050, .030, .022)]
    ridge = plain('ridge', (0.09, 0.0, 0.05), 0.22, coat=0.8, sss=0.4)
    for side in (-1, 1):
        for tw, inset in ((0.70, .027), (0.42, .051)):
            xs = [0.65 + i * .04 for i in range(9)]
            tube([(x, side * cr(upper, x)[2] * tw, cr(upper, x)[1] - inset + .016) for x in xs[:8]], .0105, .004, ridge, 'body', n=60, sides=10)
            tube([(x, side * cr(jaw, min(x, 1.0))[2] * tw, cr(jaw, min(x, 1.0))[0] + inset * .6 - .016) for x in xs[:8]], .0105, .004, ridge, 'jaw', n=60, sides=10)
    R = random.Random(11)
    for ri, (tm, tw, inset, rr, ln, step) in enumerate(rows):
        x = 0.655 + ri * .011; k = 0
        while x < 0.978 - ri * .018:
            big = 1.0 if k % 3 == 0 else (0.62 if k % 3 == 1 else 0.42)
            if ri == 0 and x > 0.9: big *= 1.15
            L_ = ln * (0.55 + 0.6 * big) * R.uniform(.85, 1.15)
            top, bot, hw = cr(upper, x)
            for side in (-1, 1):
                z0 = bot - inset
                tooth((x, side * hw * tw, z0 + .014 + inset * .7), (x + L_ * .10, side * hw * (tw + .12), z0 - L_), rr * (0.65 + .5 * big), tm, 'teeth', 0.2)
            xl = x + step * .5
            if xl < 0.995 - ri * .018:
                top, bot, hw = cr(jaw, xl); z0 = top + inset * .55
                L2 = ln * (0.55 + 0.6 * big) * R.uniform(.85, 1.2)
                for side in (-1, 1):
                    tooth((xl, side * hw * tw, z0 - .012 - inset * .55), (xl - L2 * .05, side * hw * (tw + .14), z0 + L2), rr * (0.65 + .5 * big), tm, 'jaw', -0.2)
            x += step; k += 1
    # two enormous fangs at the chin
    for side in (-1, 1):
        tooth((0.972, side * .028, -.035), (0.99, side * .045, .105), .0135, ivory(), 'jaw', -0.3)
        tooth((0.955, side * .036, -.016), (0.985, side * .052, -.125), .012, ivory(), 'teeth', 0.3)
    def spinemat(nm, c0, c1, tip):
        m = plain(nm, c0, 0.18, 0.2, coat=1.0)
        nt = m.node_tree; b = nt.nodes['Principled BSDF']
        uv = N(nt, 'ShaderNodeUVMap'); sx = N(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs[0], sx.inputs[0]); v = sx.outputs['Y']
        band = smooth(nt, math_(nt, 'SINE', math_(nt, 'MULTIPLY', v, 24)), -0.15, 0.15)
        col = mix(nt, band, c0, c1); nt.links.new(col, b.inputs['Base Color'])
        g = mix(nt, smooth(nt, v, 0.68, 0.98), mix(nt, 1.0, col, (0.12, 0.12, 0.12), 'MULTIPLY'), tuple(c * 2.4 for c in tip))
        nt.links.new(g, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0; GLOW[m.name] = g
        return m
    sp = [spinemat('sp0', (0.95, 0.72, 0.0), (0.02, 0.0, 0.03), (1.0, 0.2, 0.0)),
          spinemat('sp1', (0.9, 0.0, 0.35), (1.0, 0.75, 0.75), (1.0, 0.15, 0.7)),
          spinemat('sp2', (0.25, 0.95, 0.0), (0.12, 0.0, 0.35), (0.55, 1.0, 0.05))]
    # long dorsal poison spines with torn membrane between them
    dors = []
    for k in range(13):
        x = 0.80 - k * 0.047
        top = cr(upper, x)[0]; ln = (0.185 - 0.0105 * abs(k - 4.0)) * (1.0 if k % 2 == 0 else 0.74)
        tip = (x - ln * 0.72, R.uniform(-.015, .015), top + ln * 0.86)
        tube([(x, 0, top - .02), (x - ln * .24, 0, top + ln * .55), tip], .0105, .0006, sp[k % 3], 'body', n=36, sides=9)
        dors.append((x, top, tip))
    fm = finmat('web', (0.55, 0.0, 0.30), (0.0, 0.85, 0.9), (0.0, 1.0, 0.85), rays=26, alpha=(0.88, 0.4), glowst=1.0, spotsg=((1.0, 0.85, 0.0), 26, 0.13, 1.4))
    fin([(x, t - .008) for x, t, _ in dors], [(tp[0] + .03, t + (tp[2] - t) * .66) for x, t, tp in dors], fm, 'body', na=300, rays=12, scallop=.55, frag=.3, wave=.008)
    # belly and rear spines
    for k in range(8):
        x = 0.54 - k * 0.043
        bot = min(cr(upper, x)[1], -.18 if 0.46 < x else cr(upper, x)[1]); ln = 0.105 - 0.006 * k + (0.02 if k % 2 == 0 else -0.012)
        tube([(x, 0, bot + .025), (x - ln * .35, 0, bot - ln * .52), (x - ln * .85, 0, bot - ln * .75)], .0085, .0006, sp[(k + 1) % 3], 'body', n=28, sides=8)
    fin([(0.40, -.135), (0.30, -.09), (0.22, -.05)], [(0.27, -.245), (0.17, -.17), (0.12, -.085)], fm, 'body', rays=7, scallop=.45, frag=.3)
    # spines all over the flanks
    count = 74; ga = 2.39996
    for i in range(count):
        t = (i + .5) / count; x = 0.215 + 0.50 * t; a = i * ga
        top, bot, hw = cr(upper, x); zc, rz = (top + bot) / 2, (top - bot) / 2
        ca, sa = math.cos(a), -abs(math.sin(a))
        p = Vector((x, hw * sa, zc + rz * ca))
        d = Vector((-0.75, sa * 0.9, ca * 0.9)).normalized()
        ln = R.uniform(.028, .068)
        tube([p - d * .006, p + d * ln * .5 + Vector((-.006, 0, 0)), p + d * ln + Vector((-.02, 0, 0))], .0075, .0005, sp[i % 3], 'body', n=12, sides=7)
    # tail: ragged, with bare rays sticking out
    tl = finmat('tl', (0.75, 0.02, 0.0), (1.0, 0.82, 0.0), (1.0, 0.5, 0.0), rays=18, alpha=(0.95, 0.55), glowst=1.0, spotsg=((0.2, 1.0, 0.4), 30, 0.12, 1.2))
    fin([(0.17, .040), (0.162, 0), (0.17, -.040)], [(-0.0, .20), (0.075, .005), (0.005, -.20)], tl, 'body', na=190, rays=9, scallop=.34, frag=.34, wave=.012)
    for k, z in enumerate([.215, .13, .045, -.05, -.13, -.215]):
        tube([(0.175, 0, z * .16), (0.09, 0, z * .62), (-0.012, 0, z * 1.06)], .0058, .0005, sp[k % 3], 'body', n=30, sides=8)
    pf = finmat('pf', (0.0, 0.2, 0.9), (0.45, 1.0, 0.0), (0.6, 1.0, 0.0), rays=10, alpha=(0.86, 0.45), glowst=1.1, spotsg=((1.0, 0.1, 0.6), 28, 0.14, 1.4))
    fin([(0.555, .005), (0.535, -.085)], [(0.34, .075), (0.36, -.185)], pf, 'body', y=-.112, yt=-.175, rays=7, scallop=.42, frag=.2)
    for k in range(5):
        s = k / 4
        tube([(0.553 - .018 * s, -.115, .005 - .09 * s), (0.45 - .01 * s, -.15, .035 - .16 * s), (0.318 + .02 * s, -.182, .088 - .295 * s)], .0048, .0005, sp[(k + 2) % 3], 'body', n=30, sides=8)
    # gill slashes and cheek spikes
    glm = plain('gill', (0.35, 0.0, 0.02), 0.3, emit=(1.0, 0.05, 0.02), est=0.8)
    for k in range(4):
        x = 0.665 - k * .028
        tube([(x, -hw_at(upper, x) * .99, .105 - k * .006), (x - .036, -hw_at(upper, x) * 1.07, .0), (x - .006, -hw_at(upper, x) * .97, -.095)], .0052, .002, glm, 'body', n=30)
    for side in (-1, 1):
        for k, (x0, z0, ex, ez) in enumerate([(0.70, -.005, 0.565, .035), (0.705, -.032, 0.585, -.045), (0.69, .028, 0.585, .10)]):
            y = side * hw_at(upper, x0)
            tube([(x0, y * .92, z0), ((x0 + ex) / 2, y * 1.28, (z0 + ez) / 2 + .006), (ex, y * 1.4, ez)], .0095, .0005, sp[k], 'body', n=26, sides=8)
        for k, (x0, ln) in enumerate([(0.955, .075), (0.915, .11), (0.87, .062)]):
            top = cr(upper, x0)[0]; y = side * hw_at(upper, x0) * .45
            tube([(x0, y, top - .018), (x0 - .004, y * 1.25, top + ln * .55), (x0 - ln * .55, y * 1.4, top + ln)], .0082, .0004, sp[(k + 1) % 3], 'body', n=24, sides=8)
    for k in range(7):
        x = 0.66 + k * .043; top, bot, hw = cr(jaw, min(x, .99))
        tube([(x, -hw * .75, bot + .018), (x - .016, -hw * .86, bot - .035), (x - .055, -hw * .82, bot - .055 - R.uniform(0, .02))], .0072, .0004, sp[k % 3], 'jaw', n=18, sides=8)
    # the eyes: one huge pair, two small pairs behind it
    def horroreye(nm, x, z, y, r, slit):
        V = []; F = []; n = 56
        for i in range(n // 2 + 1):
            th = math.pi * i / (n // 2)
            for k in range(n):
                ph = 2 * math.pi * k / n
                V.append(Vector((x + r * math.sin(th) * math.cos(ph), y + r * 0.66 * math.cos(th), z + r * math.sin(th) * math.sin(ph))))
        for i in range(n // 2):
            for k in range(n):
                a = i * n + k; b_ = i * n + (k + 1) % n; F.append((a, b_, b_ + n, a + n))
        m = newmat(nm); nt = m.node_tree; L = nt.links.new; b = nt.nodes['Principled BSDF']
        ge = N(nt, 'ShaderNodeNewGeometry'); sx = N(nt, 'ShaderNodeSeparateXYZ'); L(ge.outputs['Position'], sx.inputs[0])
        dx = math_(nt, 'DIVIDE', math_(nt, 'SUBTRACT', sx.outputs['X'], x), r); dz = math_(nt, 'DIVIDE', math_(nt, 'SUBTRACT', sx.outputs['Z'], z), r)
        d = math_(nt, 'SQRT', math_(nt, 'ADD', math_(nt, 'MULTIPLY', dx, dx), math_(nt, 'MULTIPLY', dz, dz)))
        dp = math_(nt, 'SQRT', math_(nt, 'ADD', math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', dx, dx), slit * slit), math_(nt, 'MULTIPLY', dz, dz)))
        nz_ = N(nt, 'ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value = 4.2 / r; nz_.inputs['Detail'].default_value = 5; L(ge.outputs['Position'], nz_.inputs['Vector'])
        iris = ramp(nt, math_(nt, 'ADD', d, math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', nz_.outputs['Fac'], .5), .35)),
                    [(0.10, (1.0, 1.0, 0.35)), (0.30, (0.85, 0.95, 0.0)), (0.46, (1.0, 0.28, 0.0)), (0.58, (0.75, 0.0, 0.0)), (0.66, (0.01, 0.0, 0.0))])
        veins = math_(nt, 'SUBTRACT', 1.0, smooth(nt, math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', nz_.outputs['Fac'], .5)), 0.004, 0.028))
        sclera = mix(nt, veins, (0.55, 0.68, 0.36), (0.5, 0.0, 0.012))
        col = mix(nt, smooth(nt, d, 0.66, 0.70), iris, sclera)
        pup = smooth(nt, dp, 0.30, 0.36); col = mix(nt, pup, (0.0, 0.0, 0.0), col)
        L(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.03; b.inputs['Coat Weight'].default_value = 1.0
        g = mix(nt, 1.0, col, mix(nt, smooth(nt, d, 0.62, 0.70), (1.15, 1.15, 1.15), (0.14, 0.14, 0.14)), 'MULTIPLY')
        L(g, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0; GLOW[m.name] = g
        mesh(V, F, m, 'body')
        lid = plain(nm + 'lid', (0.012, 0.0, 0.02), 0.3, coat=0.6)
        pts = [(x + math.cos(a) * r * 1.06, y - r * 0.10 * (1 if y < 0 else -1), z + math.sin(a) * r * 1.06) for a in [i * math.pi / 8 for i in range(17)]]
        tube(pts, r * 0.17, r * 0.17, lid, 'body', n=64, sides=10)
        return lid
    for side in (-1, 1):
        y = side * hw_at(upper, .815) * .90
        lid = horroreye('E%d' % side, 0.815, .082, y, .084, 3.4)
        tube([(0.715, y * 1.12, .15), (0.80, y * 1.38, .183), (0.915, y * .95, .135)], .022, .006, psy('brow%d' % side, (-.3, .3), 60, 0.4), 'body', n=34, sides=12)
        horroreye('F%d' % side, 0.712, .168, side * hw_at(upper, .712) * .90, .033, 2.6)
        horroreye('G%d' % side, 0.682, .095, side * hw_at(upper, .682) * .99, .021, 2.2)
    return dict(frame=(-0.035, 1.045, -0.325, 0.41), hinge=(0.598, -.128), maxopen=0.62)

meta = dict(horror=horror, prism=prism, shrimp=shrimp, puffer=puffer, squid=squid, blade=blade, maw=maw)[NAME]()

# ------------------------------------------------------------------ camera, light, render
fx0, fx1, fz0, fz1 = meta['frame']; fw, fh = fx1 - fx0, fz1 - fz0
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = max(fw, fh)
co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); co.location = ((fx0 + fx1) / 2, -6, (fz0 + fz1) / 2); co.rotation_euler = (math.pi / 2, 0, 0); S.camera = co
def sun(direction, energy, color, angle=12):
    l = bpy.data.lights.new('s', 'SUN'); l.energy = energy; l.color = color; l.angle = math.radians(angle)
    o = bpy.data.objects.new('s', l); S.collection.objects.link(o)
    o.rotation_euler = Vector(direction).normalized().to_track_quat('-Z', 'Y').to_euler()
sun((0.25, 0.55, -0.85), 3.6, (0.93, 0.98, 1.0), 8)      # key from above, front
sun((-0.2, 0.9, -0.12), 0.9, (0.75, 0.85, 1.0), 30)      # soft frontal fill
sun((0.1, 0.3, 0.95), 1.1, (0.1, 0.75, 0.75), 40)        # reflected light from below
sun((-0.35, -0.8, -0.45), 3.2, (0.35, 0.9, 1.0), 5)      # rim from behind
sun((0.75, -0.55, 0.2), 1.9, (0.75, 0.3, 1.0), 10)       # violet counter rim
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.04, 0.16, 0.19, 1); bg.inputs['Strength'].default_value = 1.0
# a few soft boxes so glossy scales have something to reflect
for loc, sx_, sy_, e, c in [((0.5, -1.2, 1.4), 1.6, 0.35, 4.5, (0.8, 0.95, 1.0)), ((1.6, -1.0, -0.2), 0.3, 0.9, 1.8, (0.2, 0.9, 0.85))]:
    l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.color = c; l.shape = 'RECTANGLE'; l.size = sx_; l.size_y = sy_
    o = bpy.data.objects.new('a', l); S.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0.5, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False
S.render.engine = 'CYCLES'; S.cycles.samples = SPP; S.cycles.use_denoising = True; S.cycles.use_adaptive_sampling = True; S.cycles.adaptive_threshold = 0.025
S.cycles.max_bounces = 6; S.cycles.transparent_max_bounces = 24; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 3
S.render.resolution_x = PX; S.render.resolution_y = int(round(PX * fh / fw))
if fh > fw: S.render.resolution_y = PX; S.render.resolution_x = int(round(PX * fw / fh))
S.render.film_transparent = True; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - High Contrast'; S.view_settings.exposure = -0.05
os.makedirs(f'{HERE}/out/c', exist_ok=True)
def render_parts(suffix):
    for p in parts:
        for n, c in parts.items():
            for o in c.objects:
                o.hide_render = (n != p)
        S.render.filepath = f'{HERE}/out/c/{NAME}_{p}{suffix}.png'
        bpy.ops.render.render(write_still=True)
render_parts('')
# glow pass: only the light the creature emits itself
for m in bpy.data.materials:
    nt = m.node_tree; out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if out is None: continue
    em = N(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (0, 0, 0, 1)
    if m.name in GLOW: nt.links.new(GLOW[m.name], em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
for o in list(S.collection.objects):
    if o.type == 'LIGHT': bpy.data.objects.remove(o)
bg.inputs['Strength'].default_value = 0.0
S.cycles.samples = 12; S.cycles.use_denoising = False; S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'; S.view_settings.exposure = -0.4
S.render.resolution_percentage = 50
render_parts('_glow')
meta['parts'] = list(parts)
json.dump(meta, open(f'{HERE}/out/c/{NAME}.json', 'w'))
print('DONE', NAME, meta)

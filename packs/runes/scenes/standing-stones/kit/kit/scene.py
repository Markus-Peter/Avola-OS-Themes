"""Runes wallpaper – standing stones, final arrangement (Markus, 2026-12-13): circle moved left, taller inner stones, the great oak, broadleaf trees, seasons.
python3 stones6.py <summer|winter|spring|autumn> <solar hour> <out.png> [w h samples] [float_height]
Same view and layout as round 5, with more structure: textured, weathered stones resting on the ground,
a henge ditch and bank, an avenue path, burial mounds, boulders, grass tufts and flowers, bushes, real pines
and birches, a richer village. At night only the rune stones that glow lift off the ground and float.
"""
import sys, os, math, random, time
D = os.path.dirname(os.path.abspath(__file__)) + os.sep          # the kit folder: textures and trees.py live here
sys.path.insert(0, D.rstrip(os.sep)); sys.path.append(os.path.join(D, 'pylib'))   # scipy / OpenCV installed by 1-setup.bat
A = ['scene.py'] + (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
import numpy as np
from scipy.ndimage import map_coordinates
import bpy, bmesh
from mathutils import Vector, Matrix

T0 = time.time()
def tick(m): print(f'[{time.time() - T0:6.1f}s] {m}', flush=True)
SEASON = A[1]; HOUR = float(A[2]); OUT = A[3]
RW, RH = (int(A[4]), int(A[5])) if len(A) > 5 else (1600, 900)
SAMPLES = int(A[6]) if len(A) > 6 else 32
FLOAT_H = float(A[7]) if len(A) > 7 else 1.6
WINTER = SEASON == 'winter'; SPRING = SEASON == 'spring'; AUTUMN = SEASON == 'autumn'; SUMMER = SEASON == 'summer'
CX, CY = -11.0, 2.0          # centre of the stone circle (moved left, round 13)
OX, OY = 22.0, 11.0          # the great oak
import trees
LAT = math.radians(48.2); DAY = {'spring': 80, 'summer': 172, 'autumn': 266, 'winter': 355}[SEASON]
PAL = ['#4C6EF5', '#F97316', '#22C55E', '#38BDF8', '#E11D48', '#F59E0B', '#2DD4BF']
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

dec = math.radians(23.44) * math.sin(2 * math.pi * (284 + DAY) / 365)
ha = math.radians(15 * (HOUR - 12))
el = math.asin(math.sin(LAT) * math.sin(dec) + math.cos(LAT) * math.cos(dec) * math.cos(ha))
az = math.atan2(math.sin(ha), math.cos(ha) * math.sin(LAT) - math.tan(dec) * math.cos(LAT)) + math.pi
eld = math.degrees(el)
sun_dir = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
night = max(0.0, min(1.0, (2 - eld) / 10)); glow_k = max(0.0, min(1.0, (3 - eld) / 9))
float_k = max(0.0, min(1.0, (glow_k - .35) / .55))        # only in the night do the rune stones lift off
ph = HOUR % 7; i0 = int(ph); f = ph - i0
GLOW = tuple(a * (1 - f) + b * f for a, b in zip(lin(PAL[i0]), lin(PAL[(i0 + 1) % 7])))
print(f'sun {eld:.1f}° night {night:.2f} glow {glow_k:.2f} float {float_k:.2f}')

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
def use_gpu():
    """Render on the graphics card: OptiX (NVIDIA RTX) first, then CUDA, HIP, oneAPI; otherwise stay on the CPU."""
    try: prefs = bpy.context.preferences.addons['cycles'].preferences
    except KeyError:
        bpy.ops.preferences.addon_enable(module='cycles'); prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try: prefs.compute_device_type = kind
        except TypeError: continue
        try: prefs.refresh_devices()
        except AttributeError: prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == kind]
        if devs:
            for d in prefs.devices: d.use = d.type == kind
            sc.cycles.device = 'GPU'; print('DEVICE', kind, '|', ', '.join(d.name for d in devs), flush=True); return kind
    print('DEVICE CPU (no graphics card found for Cycles)', flush=True)
if os.environ.get('RUNES_GPU', '1') == '1': use_gpu()
else: print('DEVICE CPU (asked for)', flush=True)
sc.cycles.device = sc.cycles.device; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x = RW; sc.render.resolution_y = RH; sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 24
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
twi = max(0.0, 1 - abs(eld + 1) / 9)
NIGHTV = int(os.environ.get('NIGHTV', '0'))     # brighter nights for the green seasons (2026-12-13): 0 = as first rendered, 4 = halfway to soft moon (Markus's pick 2026-12-13), 1 soft moon, 2 bright moon, 3 blue night
NL = {0: (1, .35, (.6, .7, 1), 0), 4: (1.6, .725, (.61, .7, 1), .15), 1: (2.2, 1.1, (.62, .7, 1), .3), 2: (3.6, 2.3, (.55, .68, 1), .6), 3: (5.5, 3.6, (.48, .64, 1), .9)}[0 if WINTER else NIGHTV]
sc.view_settings.exposure = -3.1 + 2.6 * night + 2.0 * twi - (0.5 if WINTER and night < .5 else 0) + NL[3] * night

# ---------------------------------------------------------------- terrain function
GRIDS = {}
def vnoise(x, y, scale, seed):
    if seed not in GRIDS: GRIDS[seed] = np.random.default_rng(seed).random((512, 512)).astype(np.float32)
    return map_coordinates(GRIDS[seed], [np.asarray(y, float) / scale % 500 + 4, np.asarray(x, float) / scale % 500 + 4], order=3, mode='wrap')
def fbm(x, y, scale, seed, oct=5):
    s = 0; a = 1; t = 0
    for o in range(oct): s = s + (vnoise(x, y, scale / 2 ** o, seed + o) - .5) * a; t += a; a *= .5
    return s / t
BARROWS = [(-70, 60, 9), (-48, 95, 7), (55, 75, 8), (80, 130, 10), (-120, 140, 9)]
AVENUE = np.array([(CX, CY - 14), (CX - 6, CY + 25), (-26, 62), (-32, 90)], float)   # path from the circle to the village
def seg_dist(x, y, pts):
    d = np.full(np.shape(x), 1e9)
    for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
        dx, dy = x2 - x1, y2 - y1; t = np.clip(((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.minimum(d, np.hypot(x - x1 - t * dx, y - y1 - t * dy))
    return d
def height(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    r = np.hypot(x - CX, y - CY)
    hills = fbm(x, y, 140, 1) * 14 + fbm(x, y, 40, 11, 4) * 2.5 + fbm(x, y, 9, 21, 3) * .35   # rolling land + small waves
    flat = np.exp(-(r / 70) ** 2)                                                       # calm plateau around the circle
    h = hills * (1 - flat * .85) + np.clip((y - 200) / 600, 0, 1) * 25
    h += -1.1 * np.exp(-((r - 36) / 2.2) ** 2) + .8 * np.exp(-((r - 40.5) / 2.6) ** 2)  # henge ditch and bank
    for bx, by, br in BARROWS: h += 2.4 * np.exp(-(np.hypot(x - bx, y - by) / br) ** 2)
    h -= .12 * np.exp(-(seg_dist(x, y, AVENUE) / 2.2) ** 2)                            # trodden path
    return h
_HX = np.arange(-500, 501, 1.0); _HY = np.arange(-120, 700, 1.0); _HG = None
def hz(x, y):
    fx = (x - _HX[0]); fy = (y - _HY[0])
    return float(map_coordinates(_HG, [[fy], [fx]], order=1, mode='nearest')[0])

# ---------------------------------------------------------------- materials
def nodes(m): m.use_nodes = True; return m.node_tree.nodes, m.node_tree.links
def snow_layer(n, l, surf, lo=.55, hi=.75):
    if not WINTER: return surf
    geo = n.new('ShaderNodeNewGeometry'); sep = n.new('ShaderNodeSeparateXYZ'); l.new(geo.outputs['Normal'], sep.inputs[0])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.5
    m = n.new('ShaderNodeMath'); m.operation = 'MULTIPLY_ADD'; m.inputs[1].default_value = .25
    l.new(nz.outputs['Fac'], m.inputs[0]); l.new(sep.outputs['Z'], m.inputs[2])
    r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = lo; r.color_ramp.elements[1].position = hi; l.new(m.outputs[0], r.inputs['Fac'])
    s = n.new('ShaderNodeBsdfPrincipled'); s.inputs['Base Color'].default_value = (.85, .88, .95, 1); s.inputs['Roughness'].default_value = .55
    mx = n.new('ShaderNodeMixShader'); l.new(r.outputs['Color'], mx.inputs['Fac']); l.new(surf, mx.inputs[1]); l.new(s.outputs[0], mx.inputs[2])
    return mx.outputs[0]
def textured(name, c0, c1, scale=6, rough=.9, bump=.4, snow=True, lo=.55, hi=.75):
    m = bpy.data.materials.new(name); n, l = nodes(m); b = n['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 10
    r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*c0, 1); r.color_ramp.elements[1].color = (*c1, 1)
    l.new(t.outputs['Fac'], r.inputs['Fac']); l.new(r.outputs['Color'], b.inputs['Base Color'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; l.new(t.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    l.new(snow_layer(n, l, b.outputs[0], lo, hi) if snow else b.outputs[0], n['Material Output'].inputs['Surface']); return m
def stone_mat(name, base, seed):
    """Weathered stone: mottled colour, dark cracks, lichen patches, rain streaks, strong bump."""
    m = bpy.data.materials.new(name); n, l = nodes(m); b = n['Principled BSDF']; b.inputs['Roughness'].default_value = .92
    tc = n.new('ShaderNodeTexCoord')
    mot = n.new('ShaderNodeTexNoise'); mot.inputs['Scale'].default_value = 2.2; mot.inputs['Detail'].default_value = 12
    r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*[c * .55 for c in base], 1); r.color_ramp.elements[1].color = (*[min(1, c * 1.35) for c in base], 1)
    l.new(mot.outputs['Fac'], r.inputs['Fac'])
    # rain streaks: noise stretched along z
    mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (6, 6, .6); l.new(tc.outputs['Object'], mp.inputs['Vector'])
    stk = n.new('ShaderNodeTexNoise'); stk.inputs['Scale'].default_value = 3; l.new(mp.outputs['Vector'], stk.inputs['Vector'])
    sm = n.new('ShaderNodeMix'); sm.data_type = 'RGBA'; sm.blend_type = 'MULTIPLY'; sm.inputs[0].default_value = .45
    l.new(r.outputs['Color'], sm.inputs[6]); l.new(stk.outputs['Color'], sm.inputs[7])
    # cracks: Voronoi distance to edge
    vor = n.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'; vor.inputs['Scale'].default_value = 3.2
    try: vor.inputs['Randomness'].default_value = 1
    except Exception: pass
    cr = n.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .0; cr.color_ramp.elements[1].position = .018
    cr.color_ramp.elements[0].color = (.5, .5, .5, 1); cr.color_ramp.elements[1].color = (1, 1, 1, 1); l.new(vor.outputs['Distance'], cr.inputs['Fac'])
    cmask = n.new('ShaderNodeTexNoise'); cmask.inputs['Scale'].default_value = 1.3
    cmr = n.new('ShaderNodeMapRange'); cmr.inputs['From Min'].default_value = .5; cmr.inputs['From Max'].default_value = .62; l.new(cmask.outputs['Fac'], cmr.inputs['Value'])
    cm = n.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.blend_type = 'MULTIPLY'; l.new(cmr.outputs['Result'], cm.inputs[0])
    l.new(sm.outputs[2], cm.inputs[6]); l.new(cr.outputs['Color'], cm.inputs[7])
    # lichen: yellow-green and rust patches
    li = n.new('ShaderNodeTexNoise'); li.inputs['Scale'].default_value = 7; li.inputs['Detail'].default_value = 8
    lr = n.new('ShaderNodeValToRGB'); lr.color_ramp.elements[0].position = .6; lr.color_ramp.elements[1].position = .66; l.new(li.outputs['Fac'], lr.inputs['Fac'])
    lm = n.new('ShaderNodeMix'); lm.data_type = 'RGBA'; l.new(lr.outputs['Color'], lm.inputs[0]); l.new(cm.outputs[2], lm.inputs[6])
    lm.inputs[7].default_value = (.36, .36, .14, 1) if not WINTER else (.3, .3, .22, 1)
    li2 = n.new('ShaderNodeTexNoise'); li2.inputs['Scale'].default_value = 11
    lr2 = n.new('ShaderNodeValToRGB'); lr2.color_ramp.elements[0].position = .68; lr2.color_ramp.elements[1].position = .72; l.new(li2.outputs['Fac'], lr2.inputs['Fac'])
    lm2 = n.new('ShaderNodeMix'); lm2.data_type = 'RGBA'; l.new(lr2.outputs['Color'], lm2.inputs[0]); l.new(lm.outputs[2], lm2.inputs[6])
    lm2.inputs[7].default_value = (.42, .22, .08, 1)
    l.new(lm2.outputs[2], b.inputs['Base Color'])
    # bump from mottling + cracks + fine grain
    fine = n.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 40
    a1 = n.new('ShaderNodeMath'); a1.operation = 'ADD'; l.new(mot.outputs['Fac'], a1.inputs[0]); l.new(fine.outputs['Fac'], a1.inputs[1])
    cmix = n.new('ShaderNodeMix'); l.new(cmr.outputs['Result'], cmix.inputs[0]); cmix.inputs[2].default_value = 1; l.new(cr.outputs['Color'], cmix.inputs[3])
    a2 = n.new('ShaderNodeMath'); a2.operation = 'MULTIPLY'; l.new(a1.outputs[0], a2.inputs[0]); l.new(cmix.outputs[0], a2.inputs[1])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; bp.inputs['Distance'].default_value = .08
    l.new(a2.outputs[0], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    l.new(snow_layer(n, l, b.outputs[0], .72, .85), n['Material Output'].inputs['Surface']); return m
def ground_mat():
    m = bpy.data.materials.new('ground'); n, l = nodes(m); b = n['Principled BSDF']; b.inputs['Roughness'].default_value = 1
    big = n.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = .03; big.inputs['Detail'].default_value = 8
    mid = n.new('ShaderNodeTexNoise'); mid.inputs['Scale'].default_value = .25; mid.inputs['Detail'].default_value = 6
    sm = n.new('ShaderNodeTexNoise'); sm.inputs['Scale'].default_value = 3
    a = n.new('ShaderNodeMath'); a.operation = 'ADD'; l.new(big.outputs['Fac'], a.inputs[0]); l.new(mid.outputs['Fac'], a.inputs[1])
    a2 = n.new('ShaderNodeMath'); a2.operation = 'MULTIPLY_ADD'; a2.inputs[1].default_value = .3; l.new(sm.outputs['Fac'], a2.inputs[0]); l.new(a.outputs[0], a2.inputs[2])
    a3 = n.new('ShaderNodeMath'); a3.operation = 'MULTIPLY'; a3.inputs[1].default_value = .43; l.new(a2.outputs[0], a3.inputs[0])
    r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    if WINTER:
        e[0].color = (.62, .66, .75, 1); e[1].color = (.9, .92, .97, 1)
    else:
        C = {'spring': ((.08, .16, .03), (.17, .30, .06), (.24, .34, .08), (.32, .42, .10)),
             'summer': ((.05, .08, .025), (.11, .15, .045), (.2, .18, .07), (.24, .25, .09)),
             'autumn': ((.06, .08, .025), (.12, .14, .045), (.24, .19, .07), (.28, .24, .10))}[SEASON]
        e[0].position = .3; e[0].color = (*C[0], 1); e[1].position = .75; e[1].color = (*C[3], 1)
        e3 = e.new(.5); e3.color = (*C[1], 1); e4 = e.new(.62); e4.color = (*C[2], 1)   # dry patches
    l.new(a3.outputs[0], r.inputs['Fac'])
    # the trodden avenue and the ground around the stones: dirt
    attr = n.new('ShaderNodeAttribute'); attr.attribute_name = 'dirt'
    dm = n.new('ShaderNodeMix'); dm.data_type = 'RGBA'; l.new(attr.outputs['Fac'], dm.inputs[0]); l.new(r.outputs['Color'], dm.inputs[6])
    dm.inputs[7].default_value = (.13, .1, .07, 1) if not WINTER else (.55, .55, .58, 1)
    l.new(dm.outputs[2], b.inputs['Base Color'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; l.new(sm.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    out = b.outputs[0]
    if WINTER:   # wind-blown drifts: some grass shows through the snow in hollows
        b.inputs['Roughness'].default_value = .65
    l.new(out, n['Material Output'].inputs['Surface']); return m
def emit(col, s):
    m = bpy.data.materials.new('emit'); n, l = nodes(m); n.remove(n['Principled BSDF'])
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*col, 1); e.inputs['Strength'].default_value = s
    l.new(e.outputs[0], n['Material Output'].inputs['Surface']); return m
def decal_mat(img, strength):
    m = bpy.data.materials.new('decal'); n, l = nodes(m); n.remove(n['Principled BSDF'])
    t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img)
    tr = n.new('ShaderNodeBsdfTransparent'); d = n.new('ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value = (.015, .015, .02, 1)
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*GLOW, 1); e.inputs['Strength'].default_value = strength * glow_k
    ad = n.new('ShaderNodeAddShader'); l.new(d.outputs[0], ad.inputs[0]); l.new(e.outputs[0], ad.inputs[1])
    mx = n.new('ShaderNodeMixShader'); l.new(t.outputs['Alpha'], mx.inputs['Fac']); l.new(tr.outputs[0], mx.inputs[1]); l.new(ad.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], n['Material Output'].inputs['Surface']); return m

SARSEN = stone_mat('sarsen', (.30, .28, .245), 1); BLUE = stone_mat('bluestone', (.20, .215, .235), 2)
G = ground_mat()
BARK = textured('bark', (.04, .03, .02), (.14, .1, .07), 9, .95, 1.0, lo=.75, hi=.9)
PINE = textured('pine', (.012, .03, .02), (.05, .09, .05), 8, .85, .8, lo=.45, hi=.65)
BIRCHB = textured('birchbark', (.55, .54, .5), (.8, .78, .72), 14, .8, .3, snow=False)
BIRCHL = textured('birchleaf', (.10, .20, .04), (.32, .42, .10), 2, .8, .4, lo=.5, hi=.7)
WOOD = textured('wood', (.035, .03, .028), (.12, .1, .085), 7, .95, .6)
TURF = textured('turf', (.16, .09, .03), (.42, .26, .09), 3, 1, .8, lo=.3, hi=.5)
ROCKM = stone_mat('rock', (.2, .2, .19), 3)
BUSH = textured('juniper', (.01, .03, .015), (.05, .08, .04), 6, .9, .9, lo=.5, hi=.7)
WIN = emit((1.0, .42, .12), 40 * night)
tick('materials')

# ---------------------------------------------------------------- terrain
_HG = height(*np.meshgrid(_HX, _HY))
def grid_mesh(name, x0, x1, y0, y1, nx, ny, mat, dirt=False):
    xs = np.linspace(x0, x1, nx); ys = np.linspace(y0, y1, ny); X, Y = np.meshgrid(xs, ys)
    Z = height(X, Y)
    verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    idx = np.arange(nx * ny).reshape(ny, nx)
    faces = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], 1)
    me = bpy.data.meshes.new(name); me.from_pydata(verts.tolist(), [], faces.tolist()); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if dirt:
        av = np.exp(-(seg_dist(X, Y, AVENUE) / 2.6) ** 2)
        ring = np.exp(-(np.hypot(X - CX, Y - CY) / 17) ** 6) * .55          # worn ground inside the circle
        dv = np.clip(np.maximum(av, ring) + fbm(X, Y, 3, 41, 3) * .6, 0, 1).ravel()
        at = me.attributes.new('dirt', 'FLOAT', 'POINT'); at.data.foreach_set('value', dv.astype(np.float32))
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.data.materials.append(mat); return ob
gnd = grid_mesh('ground', -500, 500, -120, 700, 500, 410, G, dirt=True)
# a denser patch near the camera for the small waves
near = grid_mesh('groundnear', -90, 90, -60, 80, 360, 280, G, dirt=True); gnd.location.z = -.05
tick('terrain')
# far mountains: ridged noise, snow
def far_h(X, Y):
    r = 1 - np.abs(fbm(X, Y, 600, 31, 6))
    return (r ** 3) * 330 * np.clip((Y - 2600) / 900, 0, 1) + np.clip((Y - 700) / 900, 0, 1) * (30 + fbm(X, Y, 250, 33) * 50) - 2
mt_me_x = np.linspace(-5000, 5000, 380); mt_me_y = np.linspace(650, 6500, 240); MX, MY = np.meshgrid(mt_me_x, mt_me_y)
MZ = far_h(MX, MY)
verts = np.stack([MX.ravel(), MY.ravel(), MZ.ravel()], 1); idx = np.arange(MX.size).reshape(MX.shape)
faces = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], 1)
me = bpy.data.meshes.new('mtn'); me.from_pydata(verts.tolist(), [], faces.tolist()); me.update(); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
mt = bpy.data.objects.new('mtn', me); sc.collection.objects.link(mt)
mm = bpy.data.materials.new('mtnm'); n, l = nodes(mm); b = n['Principled BSDF']; b.inputs['Roughness'].default_value = .95
t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = .01; t.inputs['Detail'].default_value = 12
r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (.04, .045, .05, 1); r.color_ramp.elements[1].color = (.16, .16, .17, 1)
l.new(t.outputs['Fac'], r.inputs['Fac']); l.new(r.outputs['Color'], b.inputs['Base Color'])
geo = n.new('ShaderNodeNewGeometry'); sp = n.new('ShaderNodeSeparateXYZ'); l.new(geo.outputs['Position'], sp.inputs[0])
nr = n.new('ShaderNodeSeparateXYZ'); l.new(geo.outputs['Normal'], nr.inputs[0])
hzr = n.new('ShaderNodeMapRange'); hzr.inputs['From Min'].default_value = 0 if WINTER else 300; hzr.inputs['From Max'].default_value = 150 if WINTER else 520
l.new(sp.outputs['Z'], hzr.inputs['Value'])
s1 = n.new('ShaderNodeMath'); s1.operation = 'ADD'; l.new(hzr.outputs['Result'], s1.inputs[0]); l.new(nr.outputs['Z'], s1.inputs[1])
sr_ = n.new('ShaderNodeValToRGB'); sr_.color_ramp.elements[0].position = 1.25; sr_.color_ramp.elements[1].position = 1.45
s2 = n.new('ShaderNodeMath'); s2.operation = 'MULTIPLY'; s2.inputs[1].default_value = .7; l.new(s1.outputs[0], s2.inputs[0]); l.new(s2.outputs[0], sr_.inputs['Fac'])
snow = n.new('ShaderNodeBsdfPrincipled'); snow.inputs['Base Color'].default_value = (.82, .85, .92, 1)
mx_ = n.new('ShaderNodeMixShader'); l.new(sr_.outputs['Color'], mx_.inputs['Fac']); l.new(b.outputs[0], mx_.inputs[1]); l.new(snow.outputs[0], mx_.inputs[2])
cd = n.new('ShaderNodeCameraData'); hz2 = n.new('ShaderNodeMapRange'); hz2.inputs['From Min'].default_value = 900; hz2.inputs['From Max'].default_value = 5000
l.new(cd.outputs['View Distance'], hz2.inputs['Value'])
hzs = n.new('ShaderNodeBsdfDiffuse'); hzs.inputs['Color'].default_value = (.4, .46, .58, 1)
hm_ = n.new('ShaderNodeMath'); hm_.operation = 'MULTIPLY'; hm_.inputs[1].default_value = .3 * (1 - night); l.new(hz2.outputs['Result'], hm_.inputs[0])
mx2 = n.new('ShaderNodeMixShader'); l.new(hm_.outputs[0], mx2.inputs['Fac']); l.new(mx_.outputs[0], mx2.inputs[1]); l.new(hzs.outputs[0], mx2.inputs[2])
l.new(mx2.outputs[0], n['Material Output'].inputs['Surface']); mt.data.materials.append(mm)
tick('mountains')

# ---------------------------------------------------------------- stones: real weathered blocks that sit on the ground
def add_obj(name, bm, mat):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.data.materials.append(mat); return ob
STONES = []
def block(name, loc_xy, size, yaw, mat, seed, lie=False, tilt=(0, 0), sink=.45, base_z=None):
    """A rough stone block whose bottom sits on (or just in) the ground. Returns the object and its top height."""
    rnd = random.Random(seed)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bmesh.ops.bevel(bm, geom=bm.verts[:] + bm.edges[:], offset=min(size) * .16, segments=3, affect='EDGES')
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=4, use_grid_fill=True)
    ph = [rnd.uniform(0, 6) for _ in range(6)]
    for v in bm.verts:
        c = v.co
        big = math.sin(c.x * .9 + ph[0]) * math.cos(c.y * .8 + ph[1]) * math.sin(c.z * .55 + ph[2])
        mid = math.sin(c.x * 2.7 + ph[3]) * math.sin(c.y * 2.3 + ph[4]) * math.cos(c.z * 2.1 + ph[5])
        taper = 1 - .1 * max(0, c.z / size[2] + .5) if not lie else 1         # uprights narrow a little to the top
        v.co.x *= taper; v.co.y *= taper
        v.co += v.normal * (big * min(size) * .07 + mid * min(size) * .03 + rnd.uniform(-.012, .012))
    ob = add_obj(name, bm, mat)
    x, y = loc_xy[0] + CX, loc_xy[1] + CY; g = hz(x, y) if base_z is None else base_z
    ob.location = (x, y, g + size[2] / 2 - sink); ob.rotation_euler = (tilt[0], tilt[1], yaw)
    sub = ob.modifiers.new('s', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
    return ob, g + size[2] - sink
random.seed(9)
R, N = 15, 18
outer = {}; UPR = []   # uprights that get glowing runes (round 14)
for i in range(N):
    a = 2 * math.pi * i / N; x, y = R * math.cos(a), R * math.sin(a)
    if y < -11 and abs(x) < 5: continue
    if i in (6, 13):   # fallen uprights lying flat in the grass
        block(f'fallen{i}', (x * 1.05, y * 1.05), (1.4, 4.5, 1.1), a + random.uniform(.3, .7), SARSEN, 100 + i, lie=True, sink=.35)
        continue
    h = 4.4 + random.uniform(-.35, .3)
    ob, top = block(f'sarsen{i}', (x, y), (1.2, 2.2, h), a, SARSEN, i, tilt=(random.uniform(-.025, .025), random.uniform(-.03, .03)))
    UPR.append((x, y, a, h, .6, (.55,), 'outer'))
    outer[i] = (x, y, top, ob)
for i in range(N):   # lintels rest on the two uprights: their underside sits a little into both tops – no gaps
    j = (i + 1) % N
    if i in outer and j in outer and i % 3 != 2:
        (x1, y1, t1, _), (x2, y2, t2, _) = outer[i], outer[j]
        top = min(t1, t2) - .12; L = math.hypot(x2 - x1, y2 - y1) + 1.2
        block(f'lintel{i}', ((x1 + x2) / 2, (y1 + y2) / 2), (L, 1.15, .8), math.atan2(y2 - y1, x2 - x1), SARSEN, 200 + i, lie=True, sink=0, base_z=top)
block('fallenlintel', (-9, 4), (5.2, 1.15, .85), .7, SARSEN, 300, lie=True, sink=.3)
# inner horseshoe of trilithons (no runes: they stay on the ground)
for k, (deg, h) in enumerate([(-62, 7.6), (-28, 9.2), (28, 9.2), (62, 7.6)]):     # taller inner trilithons (round 13)
    a = math.radians(90 + deg); x, y = 9.2 * math.cos(a), 9.2 * math.sin(a); tops = []
    for side in (-1, 1):
        px, py = x + side * 1.6 * math.cos(a + math.pi / 2), y + side * 1.6 * math.sin(a + math.pi / 2)
        _, t = block(f'tri{k}{side}', (px, py), (1.6, 1.9, h), a, SARSEN, 400 + k * 2 + side); tops.append(t)
        UPR.append((px, py, a, h, .8, (.3, .5, .7), 'tri'))
    block(f'trilintel{k}', (x, y), (5.2, 1.5, 1.05), a + math.pi / 2, SARSEN, 500 + k, lie=True, sink=0, base_z=min(tops) - .12)
# altar stone lying flat in front of the great stone
block('altar', (0, 1.5), (4.3, 1.3, .7), .06, BLUE, 600, lie=True, sink=.3)
tick('circle')

# ---------------------------------------------------------------- rune stones: the great Yggdrasil stone and the bluestones.
# Only these glow – and at night only these lift off the ground and float.
def decal(img, x, y, z, size, strength, yaw=0.0):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y, z), rotation=(math.pi / 2, 0, yaw)); p = bpy.context.object
    p.scale = (size, size, 1); p.data.materials.append(decal_mat(img, strength)); return p
RUNESTONES = [  # x, y, width, depth, height, rune, decal size, decal height fraction
    (0, 6.6, 3.3, 1.8, 11.0, 'logo', 2.7, .56),
    (-5.6, 2.4, 1.0, .8, 2.6, 'raido', 1.0, .55), (5.4, 2.0, 1.0, .8, 2.4, 'fehu', .95, .55),
    (-3.2, -1.8, .9, .7, 2.1, 'gebo', .85, .55), (3.4, -2.2, .9, .7, 2.2, 'ansuz', .85, .55),
    (-9.8, -6.0, .9, .7, 2.0, 'dagaz', .8, .55), (10.2, -5.4, .9, .7, 2.1, 'berkano', .8, .55),
]
lift_lights = []
for k, (x, y, wdt, dpt, h, rn, ds, dz) in enumerate(RUNESTONES):
    lift = FLOAT_H * float_k * (1.0 if k == 0 else random.uniform(.7, 1.15))
    wob = (random.uniform(-.06, .06) * float_k, random.uniform(-.06, .06) * float_k)
    ob, top = block(f'rune{k}', (x, y), (wdt, dpt, h), random.uniform(-.08, .08), BLUE if k else BLUE, 700 + k, tilt=wob)
    ob.location.z += lift
    x, y = x + CX, y + CY; g = hz(x, y)
    img = D + ('logo.png' if rn == 'logo' else f'rune-{rn}.png')
    decal(img, x, y - dpt / 2 - .06, g - .45 + h * dz + lift, ds, 30 if k == 0 else 22, 0)
    if glow_k > 0:
        lift_lights.append((x, y - dpt / 2 - 1.2, g - .45 + h * dz + lift, 1400 if k == 0 else 260))
        if float_k > 0:  # glow spilling onto the ground under a floating stone
            lift_lights.append((x, y, g + .4, 120 if k == 0 else 50))
# more glowing runes carved into the uprights (Markus's dots): three stacked on the inner trilithons, one on the outer stones
# Only runes without a right-wing history (Markus 2026-12-13): never algiz, tiwaz, othala, sowilo, hagalaz.
RUNEIMG = ['fehu', 'raido', 'gebo', 'dagaz', 'ansuz', 'berkano', 'wunjo', 'laguz']; ri = 0
for (x, y, a, h, half, fr, kind) in UPR:
    if kind == 'outer' and y < -8: continue          # front stones show their back to us
    wx, wy = x + CX, y + CY; g = hz(wx, wy); nx, ny = -math.cos(a), -math.sin(a)   # inner face, towards the centre
    for f in fr:
        px, py, pz = wx + nx * (half + .14), wy + ny * (half + .14), g - .45 + h * f
        decal(D + f'rune-{RUNEIMG[ri % len(RUNEIMG)]}.png', px, py, pz, .78 if kind == 'outer' else .8, 22, a - math.pi / 2); ri += 1
        if glow_k > 0: lift_lights.append((px + nx * .9, py + ny * .9, pz, 110))
tick('runes')

# ---------------------------------------------------------------- vegetation: pines, birches, bushes, grass, flowers
def pine_mesh():
    bm = bmesh.new()
    q = Vector((0, 0, .25)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=.05, radius2=.04, depth=.25, matrix=Matrix.Translation((0, 0, .125)) @ q)
    rr = random.Random(3)
    for k in range(11):
        z0 = .1 + k * .078; r = .36 * (1 - k / 12) ** .9
        bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=r, radius2=.015, depth=.24, matrix=Matrix.Translation((0, 0, z0 + .12)))
    for v in bm.verts:
        if v.co.z > .15: j = rr.uniform(.75, 1.2); v.co.x *= j; v.co.y *= j; v.co.z += rr.uniform(-.012, .012)
    me = bpy.data.meshes.new('pine'); bm.to_mesh(me); bm.free(); me.materials.append(PINE); return me
def birch_meshes():
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=7, radius1=.035, radius2=.015, depth=1, matrix=Matrix.Translation((0, 0, .5)))
    me = bpy.data.meshes.new('birch_t'); bm.to_mesh(me); bm.free(); me.materials.append(BIRCHB)
    bl = bmesh.new()
    for c in ((0, 0, .8), (.12, .05, .66), (-.1, -.06, .62), (.03, .1, .55)): bmesh.ops.create_icosphere(bl, subdivisions=2, radius=.16, matrix=Matrix.Translation(c))
    for v in bl.verts: v.co += v.normal * math.sin(v.co.x * 40 + v.co.y * 30) * .02
    ml = bpy.data.meshes.new('birch_l'); bl.to_mesh(ml); bl.free(); ml.materials.append(BIRCHL if not WINTER else BARK); return me, ml
PM = pine_mesh()
def place(me, x, y, s, sink=.3):
    ob = bpy.data.objects.new('t', me); sc.collection.objects.link(ob)
    ob.location = (x, y, hz(x, y) - sink); ob.scale = (s, s, s); ob.rotation_euler = (0, 0, random.uniform(0, 6.28)); return ob
def top_layer(n, l, surf, col, lo, hi, rough=.9, scale=2.5):
    geo = n.new('ShaderNodeNewGeometry'); sep = n.new('ShaderNodeSeparateXYZ'); l.new(geo.outputs['Normal'], sep.inputs[0])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale
    m = n.new('ShaderNodeMath'); m.operation = 'MULTIPLY_ADD'; m.inputs[1].default_value = .3
    l.new(nz.outputs['Fac'], m.inputs[0]); l.new(sep.outputs['Z'], m.inputs[2])
    r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = lo; r.color_ramp.elements[1].position = hi; l.new(m.outputs[0], r.inputs['Fac'])
    b = n.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    mx = n.new('ShaderNodeMixShader'); l.new(r.outputs['Color'], mx.inputs['Fac']); l.new(surf, mx.inputs[1]); l.new(b.outputs[0], mx.inputs[2])
    return mx.outputs[0]
def bark_mat(name, c0, c1, moss=False, snow_lo=.32, scale=9, gen=None):
    m = bpy.data.materials.new(name); n, l = nodes(m); b = n['Principled BSDF']; b.inputs['Roughness'].default_value = .95
    tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (4, 4, .7); l.new(tc.outputs['Object'], mp.inputs['Vector'])
    t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 12; l.new(mp.outputs['Vector'], t.inputs['Vector'])
    r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*c0, 1); r.color_ramp.elements[1].color = (*c1, 1); l.new(t.outputs['Fac'], r.inputs['Fac'])
    col = r.outputs['Color']
    if gen:   # Scots pine: grey-brown below, orange in the crown
        sp = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Generated'], sp.inputs[0])
        gr = n.new('ShaderNodeMapRange'); gr.inputs['From Min'].default_value = .45; gr.inputs['From Max'].default_value = .7; l.new(sp.outputs['Z'], gr.inputs['Value'])
        mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; l.new(gr.outputs['Result'], mx.inputs[0]); l.new(col, mx.inputs[6]); mx.inputs[7].default_value = (*gen, 1); col = mx.outputs[2]
    l.new(col, b.inputs['Base Color'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; l.new(t.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    out = b.outputs[0]
    if moss and not WINTER: out = top_layer(n, l, out, (.09, .16, .03) if not AUTUMN else (.1, .14, .04), .45, .62, 1, 3)
    if WINTER: out = top_layer(n, l, out, (.86, .89, .96), snow_lo, snow_lo + .16, .55, 4)
    l.new(out, n['Material Output'].inputs['Surface']); return m
def leaf_mat(name, c0, c1, c2=None, tex='leaf-round.png'):
    m = bpy.data.materials.new(name); n, l = nodes(m); b = n['Principled BSDF']; b.inputs['Roughness'].default_value = .75
    t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 3.5; t.inputs['Detail'].default_value = 6
    oi = n.new('ShaderNodeObjectInfo'); ad = n.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = .35
    l.new(oi.outputs['Random'], ad.inputs[0]); l.new(t.outputs['Fac'], ad.inputs[2])
    r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .35; e[0].color = (*c0, 1); e[1].position = 1.0; e[1].color = (*c1, 1)
    if c2: e2 = e.new(.7); e2.color = (*c2, 1)
    l.new(ad.outputs[0], r.inputs['Fac'])
    ti = n.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(D + tex); ti.interpolation = 'Cubic'
    lum = n.new('ShaderNodeMath'); lum.operation = 'MULTIPLY'; lum.inputs[1].default_value = 1.45; l.new(ti.outputs['Color'], lum.inputs[0])
    cm = n.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.blend_type = 'MULTIPLY'; cm.inputs[0].default_value = 1
    l.new(r.outputs['Color'], cm.inputs[6]); l.new(lum.outputs[0], cm.inputs[7]); l.new(cm.outputs[2], b.inputs['Base Color'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; l.new(ti.outputs['Color'], bp.inputs['Height']); l.new(bp.outputs['Normal'], b.inputs['Normal'])
    tl = n.new('ShaderNodeBsdfTranslucent'); l.new(cm.outputs[2], tl.inputs['Color'])
    sh = n.new('ShaderNodeMixShader'); sh.inputs['Fac'].default_value = .3; l.new(b.outputs[0], sh.inputs[1]); l.new(tl.outputs[0], sh.inputs[2])
    tr = n.new('ShaderNodeBsdfTransparent'); al = n.new('ShaderNodeMixShader'); l.new(ti.outputs['Alpha'], al.inputs['Fac'])
    l.new(tr.outputs[0], al.inputs[1]); l.new(sh.outputs[0], al.inputs[2]); l.new(al.outputs[0], n['Material Output'].inputs['Surface'])
    return m
LEAF = {'spring': ((.14, .32, .04), (.46, .64, .14), (.30, .50, .09)),
        'summer': ((.05, .12, .025), (.26, .4, .09), (.13, .25, .05)),
        'autumn': ((.5, .33, .03), (.88, .7, .12), (.75, .55, .06)),
        'winter': ((.2, .2, .2), (.3, .3, .3), None)}[SEASON]
LEAFM = leaf_mat('leaves', *LEAF); LEAFOAK = leaf_mat('oakleaves', *LEAF, tex='leaf-oak.png')
BIRCHLM = leaf_mat('birchleaves', *({'autumn': ((.7, .5, .03), (.95, .78, .12), None)}.get(SEASON, LEAF)))
BARKD = bark_mat('barkd', (.05, .045, .04), (.17, .15, .13))
OAKB = bark_mat('oakbark', (.04, .035, .03), (.16, .13, .1), moss=True, snow_lo=.28, scale=5)
BIRCHB2 = bark_mat('birchbark2', (.12, .11, .1), (.82, .8, .74), scale=14)
SCOTSB = bark_mat('scotsbark', (.07, .055, .045), (.2, .16, .12), gen=(.55, .26, .1))
DEADW = bark_mat('deadwood', (.3, .29, .27), (.55, .53, .5), snow_lo=.4, scale=16)
LEAF_D = {'spring': 1.0, 'summer': 1.0, 'autumn': .3, 'winter': 0.0}[SEASON]
BLT = []
for i in range(5):
    me = trees.broadleaf(f'bl{i}', 100 + i, LEAF_D, .8 if AUTUMN else 1.0, birch=(i == 4))
    for mm in ((BIRCHB2 if i == 4 else BARKD), (BIRCHLM if i == 4 else LEAFM), DEADW): me.materials.append(mm)
    BLT.append(me)
SPT = []
for i in range(3):
    me = trees.scots_pine(f'sp{i}', 200 + i)
    for mm in (SCOTSB, PINE, DEADW): me.materials.append(mm)
    SPT.append(me)
import os
OAKV = os.environ.get('OAKV', 'B')   # B picked 2026-12-13
OAK_LIMBS = {   # world azimuth° (180 = left in the picture), elevation°, length, radius
  'A': [(190, 12, 15, .86), (172, 24, 13.5, .8), (208, 40, 11, .72), (148, 30, 10.5, .68), (232, 16, 10, .66),
        (10, 34, 7.5, .6), (340, 20, 7, .55), (60, 50, 7.5, .58), (100, 72, 9, .66), (285, 64, 7, .55)],     # long low sweep into the picture
  'B': [(190, 30, 14.5, .86), (170, 44, 12.5, .8), (210, 56, 11, .72), (150, 36, 10.5, .68), (228, 22, 11.5, .7),
        (15, 46, 7.5, .6), (330, 30, 7, .55), (95, 76, 10, .68), (60, 58, 7, .56)]}[OAKV]                       # rising fan into the picture
OAK = trees.oak2('oak', 3, LEAF_D * (.95 if not AUTUMN else .75), .85 if AUTUMN else 1.0, limbs=OAK_LIMBS, lean=(-.6, -.1))
for mm in (OAKB, LEAFOAK, DEADW): OAK.materials.append(mm)
oak = bpy.data.objects.new('oak', OAK); sc.collection.objects.link(oak)
oak.location = (OX, OY, hz(OX, OY) - .2); oak.rotation_euler = (0, 0, 0); oak.scale = (.95, .95, .95)
tick('tree templates')
random.seed(19)
def free(x, y, r_circle=48):
    return math.hypot(x - CX, y - CY) > r_circle and math.hypot(x - OX, y - OY) > 24 and not (-140 < x < 70 and y < 175)
for k in range(380):   # forest on the slopes: spruce, Scots pine and broadleaf, keeping the view to the circle and village free
    x = random.uniform(-420, 420); y = random.uniform(30, 600)
    if not free(x, y): continue
    u = random.random()
    if u < .4: place(PM, x, y, random.uniform(9, 18))
    elif u < .6: place(random.choice(SPT), x, y, random.uniform(.85, 1.15), .2)
    else: place(random.choice(BLT), x, y, random.uniform(.85, 1.3), .2)
for gx, gy, nn in ((-150, 60, 9), (-95, 45, 5), (75, 70, 8), (115, 45, 6), (-60, 185, 7), (45, 190, 7)):   # groups of broadleaf trees in the middle ground
    for k in range(nn):
        x = gx + random.gauss(0, 12); y = gy + random.gauss(0, 9)
        if math.hypot(x - CX, y - CY) < 45 or math.hypot(x - OX, y - OY) < 22: continue
        place(random.choice(BLT if random.random() < .75 else SPT), x, y, random.uniform(.9, 1.25), .2)
# juniper bushes and boulders scattered over the near ground
BB = bmesh.new(); bmesh.ops.create_icosphere(BB, subdivisions=3, radius=1)
for v in BB.verts: v.co += v.normal * (math.sin(v.co.x * 9) * math.cos(v.co.y * 8.3) * .14 + math.sin(v.co.z * 11) * .1 + random.uniform(-.05, .05)); v.co.z = v.co.z * .8 + .2
BM = bpy.data.meshes.new('bush'); BB.to_mesh(BM); BB.free(); BM.materials.append(BUSH); BM.polygons.foreach_set('use_smooth', np.ones(len(BM.polygons), bool))
RB = bmesh.new(); bmesh.ops.create_icosphere(RB, subdivisions=3, radius=1)
for v in RB.verts: v.co += v.normal * (math.sin(v.co.x * 3.1) * math.cos(v.co.y * 2.7) * .2 + math.sin(v.co.z * 4.3) * .08)
RM = bpy.data.meshes.new('rock'); RB.to_mesh(RM); RB.free(); RM.materials.append(ROCKM); RM.polygons.foreach_set('use_smooth', np.ones(len(RM.polygons), bool))
random.seed(23)
for k in range(320):
    x = random.uniform(-110, 110); y = random.uniform(-30, 160)
    if math.hypot(x - CX, y - CY) < 20 or math.hypot(x - OX, y - OY) < 9 or seg_dist(np.array([x]), np.array([y]), AVENUE)[0] < 4: continue
    if random.random() < .55:
        s = random.uniform(.5, 1.3); ob = place(BM, x, y, s, .2); ob.scale = (s * 1.2, s, s * 1.1)
    else:
        s = random.uniform(.4, 1.9); ob = place(RM, x, y, s, s * .4); ob.scale = (s * 1.3, s, s * .7)
# grass tufts and (in summer) flowers: particle instances on the near ground
def tuft_obj(dry=False):
    bm = bmesh.new(); rr = random.Random(5 + dry)
    for k in range(9):
        a = rr.uniform(0, 6.28); lean = rr.uniform(.05, .22); hgt = rr.uniform(.22, .42)
        p0 = Vector((math.cos(a) * .03, 0, math.sin(a) * .03)); tip = Vector((math.cos(a) * lean, hgt, math.sin(a) * lean))
        side = Vector((-math.sin(a), 0, math.cos(a))) * .012
        v1 = bm.verts.new(p0 - side); v2 = bm.verts.new(p0 + side); v3 = bm.verts.new(tip); bm.faces.new((v1, v2, v3))
    me = bpy.data.meshes.new('tuft'); bm.to_mesh(me); bm.free()
    GC = {'spring': ((.10, .22, .03), (.36, .52, .12)), 'summer': ((.04, .09, .02), (.22, .28, .065)),
          'autumn': ((.05, .09, .02), (.26, .29, .075)), 'winter': ((.3, .26, .14), (.5, .43, .26))}[SEASON]
    if dry: GC = ((.32, .25, .09), (.62, .52, .24))
    me.materials.append(textured('grass', *GC, 20, .8, .2, snow=False))
    ob = bpy.data.objects.new('tuft', me); sc.collection.objects.link(ob); ob.location = (0, 0, -100); return ob
def dots_mat(name, cols):
    m = bpy.data.materials.new(name); n, l = nodes(m); b = n['Principled BSDF']; b.inputs['Roughness'].default_value = .6
    oi = n.new('ShaderNodeObjectInfo'); r = n.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; e = r.color_ramp.elements
    e[0].position = 0; e[0].color = (*cols[0], 1); e[1].position = 1 / len(cols); e[1].color = (*cols[1], 1)
    for i, c in enumerate(cols[2:]): x = e.new((i + 2) / len(cols)); x.color = (*c, 1)
    l.new(oi.outputs['Random'], r.inputs['Fac']); l.new(r.outputs['Color'], b.inputs['Base Color']); return m
def flower_obj():
    """small colour dots in the grass"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=.065 if SPRING else .075, matrix=Matrix.Translation((0, .2 if SPRING else .3, 0)))
    me = bpy.data.meshes.new('flower'); bm.to_mesh(me); bm.free()
    cols = [(.95, .95, .9), (.95, .82, .1), (.75, .6, .95), (.95, .95, .9), (.9, .55, .7)] if SPRING else [(.85, .08, .05), (.2, .35, .9), (.95, .95, .9), (.95, .8, .1), (.7, .3, .8)]
    me.materials.append(dots_mat('dots', cols))
    ob = bpy.data.objects.new('flower', me); sc.collection.objects.link(ob); ob.location = (0, 0, -100); return ob
def leaf_obj():
    """a fallen leaf lying flat in the grass (Y is up for particle instances)"""
    bm = bmesh.new(); rr = random.Random(8)
    for k in range(2):
        cx, cz = rr.uniform(-.12, .12), rr.uniform(-.12, .12); a = rr.uniform(0, 6.28); ca, sa = math.cos(a), math.sin(a)
        q = [(0, .09), (.045, 0), (0, -.07), (-.045, 0)]
        vs = [bm.verts.new((cx + px * ca - pz * sa, .04 + k * .01, cz + px * sa + pz * ca)) for px, pz in q]; bm.faces.new(vs)
    me = bpy.data.meshes.new('leaf'); bm.to_mesh(me); bm.free()
    me.materials.append(dots_mat('fallen', [(.85, .62, .06), (.75, .4, .04), (.55, .25, .05), (.9, .72, .12), (.4, .22, .07)]))
    ob = bpy.data.objects.new('leaf', me); sc.collection.objects.link(ob); ob.location = (0, 0, -100); return ob
def scatter(emitter, inst, count, size, rand_size, name, group='dens'):
    ps = emitter.modifiers.new(name, 'PARTICLE_SYSTEM'); st = ps.particle_system.settings
    st.type = 'HAIR'; st.count = count; st.hair_length = 1; st.render_type = 'OBJECT'; st.instance_object = inst
    st.particle_size = size; st.size_random = rand_size; st.use_rotations = True; st.rotation_mode = 'NOR'
    st.phase_factor_random = 2.0; st.use_advanced_hair = True; st.distribution = 'RAND'
    ps.particle_system.seed = len(name); ps.particle_system.vertex_group_density = group
emitter = grid_mesh('grassfield', -170, 170, -40, 175, 340, 215, G)
emitter.show_instancer_for_render = False
vg = emitter.vertex_groups.new(name='dens'); EV = np.zeros(len(emitter.data.vertices) * 3); emitter.data.vertices.foreach_get('co', EV); EV = EV.reshape(-1, 3)
edge = np.minimum.reduce([(EV[:, 0] + 170) / 40, (170 - EV[:, 0]) / 40, (175 - EV[:, 1]) / 30, np.ones(len(EV))])
wts = np.clip(edge + (fbm(EV[:, 0], EV[:, 1], 12, 51, 3)) * 1.2, 0, 1) * np.clip(.35 + .65 * (1 - np.exp(-(seg_dist(EV[:, 0], EV[:, 1], AVENUE) / 2.5) ** 2)), 0, 1)
for i, w in enumerate(wts):
    if w > 0: vg.add([i], float(w), 'REPLACE')
scatter(emitter, tuft_obj(), 230000 if not WINTER else 80000, 2.2 if not WINTER else 1.5, .55, 'grass')
if SUMMER or AUTUMN: scatter(emitter, tuft_obj(True), 26000, 2.2, .5, 'drygrass')        # about 10 % dried yellow grass
if SPRING: scatter(emitter, flower_obj(), 75000, 1.0, .45, 'flowers')
if SUMMER: scatter(emitter, flower_obj(), 45000, 1.0, .45, 'flowers')
if AUTUMN:   # yellow leaves blown by the wind, gathered in drifts
    vg2 = emitter.vertex_groups.new(name='drift')
    dw = np.clip((fbm(EV[:, 0] + 40, EV[:, 1] * 1.6, 9, 71, 3) + .05) * 4, 0, 1) * .8 + .2 * np.exp(-(np.hypot(EV[:, 0] - OX, EV[:, 1] - OY) / 20) ** 2) + .15
    for i, w in enumerate(np.clip(dw, 0, 1) * wts): 
        if w > 0: vg2.add([i], float(w), 'REPLACE')
    scatter(emitter, leaf_obj(), 120000, 1.0, .5, 'leaves', 'drift')
tick('vegetation')

# ---------------------------------------------------------------- the village: longhouses, fences, haystacks
def rough_box(name, loc, size, yaw, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(0, 0, yaw)); o = bpy.context.object; o.scale = size; o.data.materials.append(mat); return o
random.seed(41); houses = []
for k in range(24):
    for _ in range(60):
        x = random.uniform(-95, 30); y = random.uniform(85, 150)
        if all(math.hypot(x - a, y - b) > 18 for a, b, *_ in houses): break
    else: continue
    yaw = random.uniform(-.5, .5); L = random.uniform(13, 22); Wd = random.uniform(5.5, 7); houses.append((x, y, yaw, L, Wd))
    z = hz(x, y)
    rough_box('wall', (x, y, z + 1.0), (L, Wd, 2.4), yaw, WOOD)
    hl, hw, rh = L / 2 + .6, Wd / 2 + .7, Wd * .75
    verts = [(-hl, -hw, 0), (hl, -hw, 0), (hl, hw, 0), (-hl, hw, 0), (-hl * .94, 0, rh), (hl * .94, 0, rh)]
    me = bpy.data.meshes.new('roof'); me.from_pydata(verts, [], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)]); me.update()
    rf = bpy.data.objects.new('roof', me); sc.collection.objects.link(rf); rf.location = (x, y, z + 2.1); rf.rotation_euler = (0, 0, yaw)
    rf.modifiers.new('s', 'SOLIDIFY').thickness = .45; rf.data.materials.append(TURF)
    # door
    rough_box('door', (x + (Wd / 2 + .03) * math.sin(yaw), y - (Wd / 2 + .03) * math.cos(yaw), z + .9), (1.2, .06, 1.9), yaw, textured('door', (.02, .015, .01), (.07, .05, .03), 30, .9, .5, snow=False))
    # windows / hearth glow with a bedtime per window
    for w in (-1, 1):
        dx = w * L * .3; bed = random.uniform(21.0, 27.5); hr = HOUR if HOUR >= 12 else HOUR + 24
        if night > .3 and hr < bed:
            cx = x + dx * math.cos(yaw) + (Wd / 2 + .05) * math.sin(yaw); cy = y + dx * math.sin(yaw) - (Wd / 2 + .05) * math.cos(yaw)
            bpy.ops.mesh.primitive_plane_add(size=.8, location=(cx, cy, z + 1.2), rotation=(math.pi / 2, 0, yaw)); bpy.context.object.data.materials.append(WIN)
            bpy.ops.object.light_add(type='POINT', location=(cx + .8 * math.sin(yaw), cy - .8 * math.cos(yaw), z + 1.3))
            lp = bpy.context.object; lp.data.energy = 300; lp.data.color = (1, .5, .2); lp.data.shadow_soft_size = .5
# wattle fences between the houses, haystacks and woodpiles
FENCE = textured('fence', (.05, .04, .03), (.16, .13, .1), 12, .95, .6)
for (x, y, yaw, L, Wd) in houses[:14]:
    fx, fy = x + (Wd + 4) * math.sin(yaw), y - (Wd + 4) * math.cos(yaw)
    for p in range(7):
        px = fx + (p - 3) * 2.4 * math.cos(yaw); py = fy + (p - 3) * 2.4 * math.sin(yaw)
        bpy.ops.mesh.primitive_cylinder_add(radius=.08, depth=1.4, location=(px, py, hz(px, py) + .6)); bpy.context.object.data.materials.append(FENCE)
    rough_box('rail', (fx, fy, hz(fx, fy) + .9), (15, .08, .1), yaw, FENCE); rough_box('rail', (fx, fy, hz(fx, fy) + .45), (15, .08, .1), yaw, FENCE)
HAY = textured('hay', (.12, .09, .03), (.3, .22, .08), 15, 1, .6)
for k in range(6):
    x = random.uniform(-80, 20); y = random.uniform(75, 85)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.6, location=(x, y, hz(x, y) + .6)); o = bpy.context.object; o.scale = (1, 1, 1.25); o.data.materials.append(HAY)
tick('village')

# ---------------------------------------------------------------- camera (same view as round 5)
bpy.ops.object.camera_add(location=(7, -37, 11)); cam = bpy.context.object
target = Vector((-3, 16, 2.5)); cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 24; cam.data.clip_end = 20000; sc.camera = cam

# ---------------------------------------------------------------- sky, sun, moon
world = bpy.data.worlds.new('w'); sc.world = world; wn, wl = nodes(world); bg = wn['Background']
sky = wn.new('ShaderNodeTexSky')
for t_ in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING', 'PREETHAM'):
    try: sky.sky_type = t_; break
    except Exception: pass
for attr, val in (('sun_elevation', max(el, math.radians(-4))), ('sun_rotation', math.pi - az), ('altitude', 300), ('air_density', 1.2), ('dust_density', 1.5)):
    try: setattr(sky, attr, val)
    except Exception: pass
tc = wn.new('ShaderNodeTexCoord'); sep = wn.new('ShaderNodeSeparateXYZ'); wl.new(tc.outputs['Generated'], sep.inputs[0])
nramp = wn.new('ShaderNodeValToRGB'); nramp.color_ramp.elements[0].color = (.006 * NL[0], .009 * NL[0], .025 * NL[0], 1); nramp.color_ramp.elements[1].color = (.012 * NL[0], .02 * NL[0], .06 * NL[0], 1)
wl.new(sep.outputs['Z'], nramp.inputs['Fac'])
st_ = wn.new('ShaderNodeTexVoronoi'); st_.inputs['Scale'].default_value = 120
sr = wn.new('ShaderNodeValToRGB'); sr.color_ramp.elements[0].position = 0.0; sr.color_ramp.elements[1].position = .12
sr.color_ramp.elements[0].color = (9, 9, 10, 1); sr.color_ramp.elements[1].color = (0, 0, 0, 1)
wl.new(tc.outputs['Generated'], st_.inputs['Vector']); wl.new(st_.outputs['Distance'], sr.inputs['Fac'])
ssel = wn.new('ShaderNodeSeparateColor'); wl.new(st_.outputs['Color'], ssel.inputs[0])
sth = wn.new('ShaderNodeMath'); sth.operation = 'GREATER_THAN'; sth.inputs[1].default_value = .8; wl.new(ssel.outputs[0], sth.inputs[0])
up_ = wn.new('ShaderNodeMath'); up_.operation = 'GREATER_THAN'; up_.inputs[1].default_value = .03; wl.new(sep.outputs['Z'], up_.inputs[0])
sm1 = wn.new('ShaderNodeMath'); sm1.operation = 'MULTIPLY'; wl.new(sth.outputs[0], sm1.inputs[0]); wl.new(up_.outputs[0], sm1.inputs[1])
smix = wn.new('ShaderNodeMix'); smix.data_type = 'RGBA'; smix.blend_type = 'MULTIPLY'; wl.new(sm1.outputs[0], smix.inputs[0]); smix.inputs[6].default_value = (1, 1, 1, 1)
wl.new(sr.outputs['Color'], smix.inputs[7]); smix2 = wn.new('ShaderNodeMix'); smix2.data_type = 'RGBA'; wl.new(sm1.outputs[0], smix2.inputs[0]); smix2.inputs[6].default_value = (0, 0, 0, 1); wl.new(sr.outputs['Color'], smix2.inputs[7])
add = wn.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs[0].default_value = 1
wl.new(nramp.outputs['Color'], add.inputs[6]); wl.new(smix2.outputs[2], add.inputs[7])
mix = wn.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs[0].default_value = night
dim = wn.new('ShaderNodeMix'); dim.data_type = 'RGBA'; dim.blend_type = 'MULTIPLY'; dim.inputs[0].default_value = 1; dim.inputs[7].default_value = (.35, .35, .35, 1)
wl.new(sky.outputs[0], dim.inputs[6]); wl.new(dim.outputs[2], mix.inputs[6]); wl.new(add.outputs[2], mix.inputs[7])
wl.new(mix.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = 1
# aurora on winter nights: green curtains with a violet top edge in a band above the horizon
if WINTER and night > 0:
    an = wn.new('ShaderNodeTexNoise'); an.inputs['Scale'].default_value = 3; an.inputs['Detail'].default_value = 4
    aw = wn.new('ShaderNodeTexWave'); aw.inputs['Scale'].default_value = 1.2; aw.inputs['Distortion'].default_value = 8; aw.wave_type = 'BANDS'
    wl.new(tc.outputs['Generated'], an.inputs['Vector']); wl.new(tc.outputs['Generated'], aw.inputs['Vector'])
    band = wn.new('ShaderNodeMapRange'); band.inputs['From Min'].default_value = .07; band.inputs['From Max'].default_value = .42; wl.new(sep.outputs['Z'], band.inputs['Value'])
    tri = wn.new('ShaderNodeMath'); tri.operation = 'PINGPONG'; tri.inputs[1].default_value = .5; wl.new(band.outputs['Result'], tri.inputs[0])
    m1 = wn.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; wl.new(tri.outputs[0], m1.inputs[0]); wl.new(aw.outputs['Fac'], m1.inputs[1])
    m2 = wn.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; wl.new(m1.outputs[0], m2.inputs[0]); wl.new(an.outputs['Fac'], m2.inputs[1])
    m3 = wn.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = 2.6 * night; wl.new(m2.outputs[0], m3.inputs[0])
    ac = wn.new('ShaderNodeValToRGB'); ac.color_ramp.elements[0].color = (.12, 1.0, .42, 1); ac.color_ramp.elements[0].position = .35
    ac.color_ramp.elements[1].color = (.55, .2, 1.0, 1); ac.color_ramp.elements[1].position = .85; wl.new(band.outputs['Result'], ac.inputs['Fac'])
    acol = wn.new('ShaderNodeMix'); acol.data_type = 'RGBA'; acol.blend_type = 'MULTIPLY'; acol.inputs[0].default_value = 1
    wl.new(ac.outputs['Color'], acol.inputs[6]); wl.new(m3.outputs[0], acol.inputs[7])
    asum = wn.new('ShaderNodeMix'); asum.data_type = 'RGBA'; asum.blend_type = 'ADD'; asum.inputs[0].default_value = 1
    wl.new(add.outputs[2], asum.inputs[6]); wl.new(acol.outputs[2], asum.inputs[7]); wl.new(asum.outputs[2], mix.inputs[7])
if eld > -4:
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object
    s.rotation_euler = (-sun_dir).to_track_quat('-Z', 'Y').to_euler()
    warm = max(0, min(1, (12 - eld) / 12)); s.data.color = (1, 1 - .25 * warm, 1 - .55 * warm); s.data.angle = math.radians(1)
    s.data.energy = 4.0 * max(0, min(1, (eld + 2) / 8))
if night > 0:
    bpy.ops.object.light_add(type='SUN'); m = bpy.context.object
    m.rotation_euler = (math.radians(50), 0, math.radians(200)); m.data.energy = NL[1] * night; m.data.color = NL[2]
for (x, y, z, e) in lift_lights:
    bpy.ops.object.light_add(type='POINT', location=(x, y, z)); p = bpy.context.object
    p.data.energy = e * glow_k; p.data.color = GLOW; p.data.shadow_soft_size = .8
tick('world')
BORDER = os.environ.get('BORDER')
if BORDER:
    bx0, bx1, by0, by1 = map(float, BORDER.split(',')); sc.render.use_border = True; sc.render.use_crop_to_border = False
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = bx0, bx1, by0, by1
if os.environ.get('OAKBOX'):
    from bpy_extras.object_utils import world_to_camera_view
    dg = bpy.context.evaluated_depsgraph_get(); ev = oak.evaluated_get(dg); M = ev.matrix_world
    import numpy as _np
    vs = _np.array([tuple(world_to_camera_view(sc, cam, M @ Vector(c)))[:2] for c in ev.bound_box])
    print('OAKBOX', vs[:, 0].min(), vs[:, 0].max(), vs[:, 1].min(), vs[:, 1].max()); sys.exit(0)
sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
tick('rendered')

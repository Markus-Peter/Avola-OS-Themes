"""Branching trees for the Runes scenes: a big spreading oak, broadleaf trees (bare in winter), Scots pines with dead stubs.
Each builder returns one mesh (bark + leaves as material slots) that can be instanced many times."""
import math, random
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion

def _mesh_from_curves(name, branches, res):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 1.0; cu.bevel_resolution = res; cu.use_fill_caps = True
    for pts, rad in branches:
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        co = np.c_[np.asarray(pts, np.float32), np.ones(len(pts), np.float32)].ravel()
        sp.points.foreach_set('co', co); sp.points.foreach_set('radius', np.asarray(rad, np.float32))
    ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    return me

def _join(name, parts):
    """parts: list of (mesh, material_index). Returns one mesh with material indices set."""
    bm = bmesh.new()
    for me, mi in parts:
        if me is None: continue
        if not me.uv_layers: me.uv_layers.new(name='UVMap')
        n0 = len(bm.faces); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]: f.material_index = mi
        bpy.data.meshes.remove(me)
    out = bpy.data.meshes.new(name); bm.to_mesh(out); bm.free()
    out.polygons.foreach_set('use_smooth', np.ones(len(out.polygons), bool)); return out

def _clusters(name, pts, rng, rmin, rmax, squash=1.0, sub=1):
    if not pts: return None
    bm = bmesh.new()
    for p, s in pts:
        r = rng.uniform(rmin, rmax) * s
        m = Matrix.Translation(p) @ Matrix.Diagonal((r * rng.uniform(.8, 1.25), r * rng.uniform(.8, 1.25), r * squash, 1))
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1, matrix=m)
    for v in bm.verts: v.co += Vector((rng.gauss(0, .09), rng.gauss(0, .09), rng.gauss(0, .07))) * rmax
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me

def _leafcards(name, pts, rng, rmin, rmax, per, card, squash=.75):
    """Thousands of small leaf-sprig cards (alpha-textured quads) around each cluster point: real leaf detail, gaps, light through."""
    if not pts: return None
    R = np.random.default_rng(rng.randint(0, 1 << 30))
    C = []
    for p, s in pts:
        r = rng.uniform(rmin, rmax) * s; n = max(4, int(per * (r / rmax) ** 2))
        C.append(np.repeat([[p.x, p.y, p.z, r, s]], n, 0))
    C = np.concatenate(C); M = len(C); r = C[:, 3]
    d = R.normal(size=(M, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    pos = C[:, :3] + d * (r * np.sqrt(R.uniform(.25, 1.0, M)))[:, None] * np.array([1, 1, squash])
    nrm = d * .6 + np.array([0, 0, .55]) + R.normal(0, .35, (M, 3)); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    a = R.normal(size=(M, 3)); t1 = np.cross(nrm, a); t1 /= np.linalg.norm(t1, axis=1, keepdims=True); t2 = np.cross(nrm, t1)
    c = (card * C[:, 4] * R.uniform(.75, 1.25, M))[:, None] / 2
    V = np.stack([pos - t1 * c - t2 * c, pos + t1 * c - t2 * c, pos + t1 * c + t2 * c, pos - t1 * c + t2 * c], 1).reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.vertices.add(4 * M); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(4 * M); me.loops.foreach_set('vertex_index', np.arange(4 * M, dtype=np.int32))
    me.polygons.add(M); me.polygons.foreach_set('loop_start', np.arange(0, 4 * M, 4, dtype=np.int32)); me.polygons.foreach_set('loop_total', np.full(M, 4, np.int32))
    me.update(); uv = me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', np.tile(np.array([0, 0, 1, 0, 1, 1, 0, 1], np.float32), M))
    return me

def _perp(d):
    a = Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))
    return d.cross(a).normalized()

def _grow(rng, p0, d0, L, r0, depth, big, small, leaves, up=.3, wander=.1, droop=0.0, kids=(2, 4), ang=(28, 55), ratio=(.55, .75), phase=0.0):
    n = max(3, int(L / .55)); p = p0.copy(); d = d0.normalized(); pts = []; rad = []
    for i in range(n + 1):
        t = i / n; pts.append(p.copy()); rad.append(max(.012, r0 * (1 - .7 * t)))
        d = (d + Vector((rng.gauss(0, wander), rng.gauss(0, wander), rng.gauss(0, wander))) + Vector((0, 0, up - droop * t)) / n).normalized()
        p = p + d * (L / n)
    (big if r0 > .07 else small).append((pts, rad))
    if depth == 0:
        leaves.append((p.copy(), 1.0))
        for f in (.8, .6, .4, .2): leaves.append((pts[int(n * f)] + Vector((0, 0, .15)), .9 - f * .4))
        return
    k = rng.randint(*kids); ga = phase
    for j in range(k):
        t = 1.0 if j == 0 else rng.uniform(.35, .92)
        idx = min(n, int(t * n)); q = pts[idx]
        pd = (pts[min(idx + 1, n)] - pts[max(idx - 1, 0)]).normalized()
        ga += 2.39996
        axis = Quaternion(pd, ga) @ _perp(pd)
        cd = Quaternion(axis, math.radians(rng.uniform(*ang)) * (.6 if j == 0 else 1)) @ pd
        _grow(rng, q, cd, L * rng.uniform(*ratio), rad[idx] * .68, depth - 1, big, small, leaves, up, wander, droop, kids, ang, ratio, ga)

def broadleaf(name, seed, leaf_density, leaf_scale=1.0, birch=False):
    """Upright broadleaf tree (like a painted winter tree): trunk, 3–5 main limbs, three levels of branching. Height ~ 11–14 m."""
    rng = random.Random(seed); big, small, leaves = [], [], []
    H = rng.uniform(4.5, 6.5) if not birch else rng.uniform(6, 8)
    r0 = .38 if not birch else .2
    trunk = [Vector((rng.gauss(0, .1) * t, rng.gauss(0, .1) * t, -.4 + H * t)) for t in np.linspace(0, 1, 8)]
    big.append((trunk, [r0 * (1.5 if i == 0 else 1.15 if i == 1 else 1 - .25 * i / 7) for i in range(8)]))
    top = trunk[-1]; k = rng.randint(3, 5) if not birch else rng.randint(4, 6)
    for j in range(k):
        az = 2 * math.pi * j / k + rng.uniform(-.3, .3); el = math.radians(rng.uniform(40, 65) if not birch else rng.uniform(60, 78))
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        start = trunk[rng.randint(5, 7)] if j else top
        _grow(rng, start, d, rng.uniform(5.5, 7.5) if not birch else rng.uniform(6, 8), r0 * .7, 3, big, small, leaves,
              up=.25 if not birch else .1, wander=.12, droop=0 if not birch else .9, kids=(2, 4), ang=(25, 50), ratio=(.55, .72), phase=az)
    parts = [(_mesh_from_curves(name + 'b', big, 2), 0), (_mesh_from_curves(name + 's', small, 0), 0)]
    keep = [(p, s * leaf_scale) for p, s in leaves if rng.random() < leaf_density]
    parts.append((_leafcards(name + 'l', keep, rng, .5, .9, 30, .45, .8), 1))
    return _join(name, parts)

def oak(name, seed, leaf_density, leaf_scale=1.0):
    """The great spreading oak: a short massive trunk, long low limbs that sag down to the ground and rise again."""
    rng = random.Random(seed); big, small, leaves = [], [], []
    h0 = 3.6
    trunk = [Vector((0, 0, -.6)), Vector((0, 0, .3)), Vector((.1, 0, 1.4)), Vector((.2, .1, 2.6)), Vector((.15, .2, h0))]
    big.append((trunk, [2.1, 1.55, 1.25, 1.12, 1.05]))
    for j in range(7):   # root flare
        az = 2 * math.pi * j / 7 + rng.uniform(-.2, .2); dd = Vector((math.cos(az), math.sin(az), 0))
        big.append(([Vector((0, 0, .9)) + dd * .5, Vector((0, 0, .2)) + dd * 1.6, Vector((0, 0, -.3)) + dd * 2.8], [.55, .35, .12]))
    limbs = [(10, 15, 1.6, 3.8, .78), (65, 12, 6.0, 1.4, .7), (120, 16, 2.4, 4.2, .76), (175, 11, 6.5, 1.0, .64),
             (230, 14, 2.2, 3.8, .74), (290, 13, 5.0, 2.4, .7), (330, 9, 9.0, .5, .58)]   # azimuth°, reach, end height, dip, radius
    for az, reach, hend, dip, r0 in limbs:
        a = math.radians(az + rng.uniform(-8, 8)); n = 28; pts = []; rad = []
        side = Vector((-math.sin(a), math.cos(a), 0)); fw = Vector((math.cos(a), math.sin(a), 0)); ph = rng.uniform(0, 6)
        for i in range(n + 1):
            t = i / n
            z = h0 - .3 + (hend - h0) * t ** 1.6 - dip * math.sin(math.pi * min(1, t * 1.15)) ** 1.3
            z = max(z, .35 + .3 * t)
            p = fw * (.6 + reach * t) + side * (math.sin(t * 5 + ph) * 1.2 * t) + Vector((0, 0, z))
            pts.append(p); rad.append(r0 * (1 - .78 * t) ** 1.05 + .05)
        big.append((pts, rad))
        for t in np.arange(.22, .98, rng.uniform(.09, .13)):   # side branches reaching up and out
            idx = int(t * n); q = pts[idx]; pd = (pts[min(idx + 1, n)] - pts[idx - 1]).normalized()
            s = rng.choice((-1, 1)); dside = (side * s * rng.uniform(.5, 1.1) + fw * .6 + Vector((0, 0, rng.uniform(.5, 1.2)))).normalized()
            _grow(rng, q, dside, rng.uniform(4.5, 7.5) * (1.15 - .4 * t), rad[idx] * .55, 3, big, small, leaves,
                  up=.7, wander=.13, kids=(2, 3), ang=(30, 60), ratio=(.55, .72), phase=t * 10)
    for j in range(4):   # limbs climbing from the trunk give the crown its height
        az = 2 * math.pi * j / 4 + rng.uniform(-.4, .4); d = Vector((math.cos(az) * .7, math.sin(az) * .7, 1))
        _grow(rng, trunk[-1], d, rng.uniform(8, 10), .55, 3, big, small, leaves, up=.15, wander=.12, kids=(2, 4), ang=(35, 60), ratio=(.55, .7), phase=az)
    parts = [(_mesh_from_curves(name + 'b', big, 3), 0), (_mesh_from_curves(name + 's', small, 0), 0)]
    keep = [(p, s * leaf_scale) for p, s in leaves if rng.random() < leaf_density and p.z > 6.6]   # an open hall under the crown
    parts.append((_clusters(name + 'l', keep, rng, .42, .78, .7, 1), 1))
    return _join(name, parts)

def scots_pine(name, seed):
    """Tall Scots pine: bare trunk with dead grey branch stubs, a flat-topped crown of needle pads."""
    rng = random.Random(seed); big, small, dead, pads = [], [], [], []
    H = rng.uniform(14, 19); ph = rng.uniform(0, 6)
    trunk = [Vector((math.sin(t * 3 + ph) * .35 * t, math.cos(t * 2.3 + ph) * .3 * t, -.4 + H * t)) for t in np.linspace(0, 1, 14)]
    big.append((trunk, [.32 * (1 - .75 * i / 13) + .03 for i in range(14)]))
    for k in range(rng.randint(6, 11)):   # dead stubs on the lower 2/3
        t = rng.uniform(.18, .62); p = trunk[int(t * 13)]; az = rng.uniform(0, 6.28)
        d = Vector((math.cos(az), math.sin(az), rng.uniform(-.35, .15))).normalized(); L = rng.uniform(.5, 2.0)
        pts = [p, p + d * L * .5 + Vector((0, 0, rng.uniform(-.1, .1))), p + d * L]
        dead.append((pts, [.05, .03, .012]))
        if L > 1.3: fd = (d + Vector((rng.gauss(0, .5), rng.gauss(0, .5), .2))).normalized(); dead.append(([pts[1], pts[1] + fd * .6], [.02, .01]))
    for k in range(rng.randint(6, 9)):   # living crown branches with needle pads
        t = rng.uniform(.68, .97); p = trunk[int(t * 13)]; az = rng.uniform(0, 6.28)
        d = Vector((math.cos(az), math.sin(az), rng.uniform(.15, .6))).normalized(); L = rng.uniform(1.2, 3.4) * (1.2 - t * .4)
        q = p + d * L; small.append(([p, p + d * L * .5, q], [.09, .06, .03]))
        pads.append((q, 1.0))
        if rng.random() < .6: pads.append((p + d * L * .55 + Vector((0, 0, .3)), .7))
    pads.append((trunk[-1] + Vector((0, 0, .4)), 1.1))
    parts = [(_mesh_from_curves(name + 'b', big, 2), 0), (_mesh_from_curves(name + 's', small, 0), 0),
             (_mesh_from_curves(name + 'd', dead, 0), 2)]
    clump = []
    for p, s in pads:
        for k in range(rng.randint(4, 7)):
            clump.append((p + Vector((rng.gauss(0, .7), rng.gauss(0, .7), rng.gauss(0, .2))) * s, s))
    parts.append((_clusters(name + 'p', clump, rng, .55, .95, .55, 1), 1))
    return _join(name, parts)

def _crooked(rng, p0, d0, L, r0, r1, elbows=4, up=.0, droop=.0, step=.45, turn=(18, 38), taper=.8):
    """A gnarled limb: straight-ish runs broken by elbows, tapering from r0 to r1."""
    n = max(4, int(L / step)); p = p0.copy(); d = d0.normalized(); pts = [p.copy()]; rad = [r0]
    ev = sorted(rng.sample(range(1, n), min(elbows, n - 1)))
    for i in range(1, n + 1):
        if i in ev:
            ax = Quaternion(d, rng.uniform(0, 6.28)) @ _perp(d)
            d = (Quaternion(ax, math.radians(rng.uniform(*turn))) @ d).normalized()
        d = (d + Vector((rng.gauss(0, .04), rng.gauss(0, .04), rng.gauss(0, .03))) + Vector((0, 0, up - droop * i / n)) / n).normalized()
        p = p + d * (L / n); pts.append(p.copy()); t = i / n
        rad.append(r0 + (r1 - r0) * t ** taper)
    return pts, rad

def oak2(name, seed, leaf_density, leaf_scale=1.0, limbs=None, lean=(.5, .0)):
    """Ancient oak after Markus's references: a massive gnarled trunk with a root flare, splitting at 4–5 m into
    thick twisting limbs that climb and reach out, crooked secondary branches, a broad domed crown with gaps."""
    rng = random.Random(seed); big, small, leaves, knots = [], [], [], []
    # trunk: slight lean and twist, bulging
    tr = []; trr = []
    for i, t in enumerate(np.linspace(0, 1, 12)):
        tr.append(Vector((lean[0] * t ** 1.5 + .12 * math.sin(t * 7), lean[1] * t ** 1.5 + .25 * math.sin(t * 4 + 1), -.6 + 5.0 * t)))
        trr.append(1.45 - .35 * t + .12 * math.sin(t * 11) + (.75 * (1 - t / .18) if t < .18 else 0))
    big.append((tr, trr))
    for k in range(9):   # knots / burls on the trunk
        t = rng.uniform(.25, .85); q = tr[int(t * 11)]; az = rng.uniform(0, 6.28)
        knots.append((q + Vector((math.cos(az), math.sin(az), 0)) * trr[int(t * 11)] * .78, rng.uniform(.16, .3)))
    for j in range(8):   # surface roots snaking out over the ground
        az = 2 * math.pi * j / 8 + rng.uniform(-.25, .25)
        pts, rad = _crooked(rng, Vector((math.cos(az) * .9, math.sin(az) * .9, .7)), Vector((math.cos(az), math.sin(az), -.55)), rng.uniform(2.5, 4.5), .55, .08, 3, droop=.3, step=.35, turn=(12, 25))
        for p in pts: p.z = max(p.z, -.15 + .1 * math.sin(p.x * 3))
        big.append((pts, rad))
    top = tr[-1]
    # main limbs: thick, twisting, climbing and reaching out; two long low ones
    limbs = limbs or [(15, 38, 12, .72), (80, 55, 10, .68), (140, 30, 12.5, .7), (200, 62, 9, .62), (255, 22, 13, .66), (315, 48, 11, .64),
             (175, 12, 12, .6), (350, 14, 11, .58)]   # azimuth°, elevation°, length, radius
    for az, el, L, r0 in limbs:
        a = math.radians(az + rng.uniform(-10, 10)); e = math.radians(el + rng.uniform(-6, 6))
        start = tr[rng.randint(8, 11)] if el > 20 else tr[rng.randint(6, 8)]
        d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        pts, rad = _crooked(rng, start, d, L, r0 * 1.15, .16, rng.randint(3, 5), up=.25 if el > 20 else .05, droop=.0 if el > 20 else .35, taper=1.7)
        for p in pts: p.z = max(p.z, .5 + .1 * p.length / 6)
        big.append((pts, rad)); n = len(pts) - 1
        for t in np.arange(.25, .97, rng.uniform(.09, .12)):   # crooked secondary branches
            idx = int(t * n); q = pts[idx]; pd = (pts[min(idx + 1, n)] - pts[idx - 1]).normalized()
            ax = Quaternion(pd, rng.uniform(0, 6.28)) @ _perp(pd)
            cd = (Quaternion(ax, math.radians(rng.uniform(30, 55))) @ pd + Vector((0, 0, .45))).normalized()
            p2, r2 = _crooked(rng, q, cd, rng.uniform(3.5, 6) * (1.1 - .4 * t), rad[idx] * .55, .05, 3, up=.3, step=.35, taper=1.2)
            (big if r2[0] > .07 else small).append((p2, r2)); m = len(p2) - 1
            for u in (.3, .5, .7, .85, 1.0):   # twigs carrying the leaf clumps
                q2 = p2[int(u * m)]; pd2 = (p2[int(u * m)] - p2[max(0, int(u * m) - 1)]).normalized()
                _grow(rng, q2, (pd2 + Vector((rng.gauss(0, .6), rng.gauss(0, .6), .5))).normalized(), rng.uniform(1.2, 2.4), .05, 1, big, small, leaves,
                      up=.35, wander=.18, kids=(2, 3), ang=(30, 60), ratio=(.5, .7))
        leaves.append((pts[-1], 1.2))
    parts = [(_mesh_from_curves(name + 'b', big, 3), 0), (_mesh_from_curves(name + 's', small, 0), 0)]
    kb = bmesh.new()
    for p, r in knots: bmesh.ops.create_icosphere(kb, subdivisions=2, radius=r, matrix=Matrix.Translation(p))
    km = bpy.data.meshes.new(name + 'k'); kb.to_mesh(km); kb.free(); parts.append((km, 0))
    # domed crown: keep clumps in the upper/outer part, leave gaps so the limbs show
    keep = []
    for p, s in leaves:
        rr = math.hypot(p.x, p.y)
        if (p.z > 5.0 or (rr > 6.5 and p.z > 1.8)) and rng.random() < leaf_density: keep.append((p, s * leaf_scale))
    parts.append((_leafcards(name + 'l', keep, rng, .45, .8, 56, .44, .72), 1))
    return _join(name, parts)

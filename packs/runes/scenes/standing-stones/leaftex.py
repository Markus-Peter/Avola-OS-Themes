"""Leaf sprig textures (RGBA, greyscale lightness + alpha) for leaf cards. Colour comes from the season in the shader."""
import math, random, cairocffi as cairo, numpy as np, cv2
def leaf_path(cr, L, W, lobes):
    pts = []
    for i in range(121):
        t = i / 120                                  # 0 = stalk, 1 = tip
        w = W * math.sin(math.pi * t ** .85) ** .9
        if lobes: w *= 1 + .28 * math.sin(t * math.pi * (2 * lobes)) * (t > .1)   # oak lobes
        pts.append((t * L, w))
    cr.move_to(0, 0)
    for x, y in pts: cr.line_to(x, y)
    for x, y in reversed(pts): cr.line_to(x, -y)
    cr.close_path()
def sprig(fn, lobes, seed, n=7, S=1024):
    rng = random.Random(seed)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); cr = cairo.Context(surf)
    cx, cy = S * .5, S * .92
    # stem from the bottom to the middle
    cr.set_source_rgba(.25, .22, .15, 1); cr.set_line_width(S * .012); cr.move_to(cx, cy); cr.curve_to(cx - S * .03, S * .7, cx + S * .02, S * .45, cx, S * .25); cr.stroke()
    for k in range(n):
        t = .15 + .8 * k / (n - 1); y = cy - (cy - S * .25) * t; side = -1 if k % 2 else 1
        ang = -math.pi / 2 + side * rng.uniform(.5, 1.0) * (1.2 - t * .6)
        if k == n - 1: ang = -math.pi / 2 + rng.uniform(-.15, .15)
        L = S * rng.uniform(.3, .4) * (1.1 - .3 * abs(t - .6)); W = L * (.3 if lobes else .26)
        cr.save(); cr.translate(cx, y); cr.rotate(ang)
        g = cairo.LinearGradient(0, -W, 0, W); v = rng.uniform(.75, 1.0)
        g.add_color_stop_rgba(0, .55 * v, .55 * v, .55 * v, 1); g.add_color_stop_rgba(.5, .8 * v, .8 * v, .8 * v, 1); g.add_color_stop_rgba(1, .5 * v, .5 * v, .5 * v, 1)
        leaf_path(cr, L, W, lobes); cr.set_source(g); cr.fill_preserve()
        cr.set_source_rgba(.25, .25, .25, .9); cr.set_line_width(S * .003); cr.stroke()
        leaf_path(cr, L, W, lobes); cr.clip()
        cr.set_source_rgba(.95, .95, .95, .7); cr.set_line_width(S * .004); cr.move_to(0, 0); cr.line_to(L * .95, 0); cr.stroke()   # midrib
        cr.set_line_width(S * .0022)
        for j in range(1, 6):   # side veins
            x = L * j / 6.5
            for sg in (-1, 1): cr.move_to(x, 0); cr.line_to(x + L * .1, sg * W * .75); cr.stroke()
        cr.restore()
    buf = np.ndarray((S, S, 4), np.uint8, surf.get_data()).copy()   # BGRA premultiplied
    a = buf[..., 3:4].astype(np.float32) / 255
    rgb = np.where(a > 0, buf[..., :3] / np.maximum(a, 1e-3), 0).clip(0, 255)
    out = np.dstack([rgb, buf[..., 3:4]]).astype(np.uint8)
    cv2.imwrite(fn, cv2.resize(out, (512, 512), interpolation=cv2.INTER_AREA))
import os
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kit', 'kit')
sprig(os.path.join(HERE, 'leaf-oak.png'), 4, 1)
sprig(os.path.join(HERE, 'leaf-round.png'), 0, 2)
print('ok')

"""Runes Plasma style (Runes Dark / Runes Light) – builds the real desktoptheme folders.

Picks (group 1): granite stone; panel = carved border (a groove cut along the edge that glows in the accent colour);
pop-ups = the same granite with an accent glow along the top edge; separators = carved lines; task-manager halo.
The stone is a raster (rendered at 2x for HiDPI) embedded in the SVG frame elements; the glow is vector and uses
ColorScheme-Highlight, so it follows the user's accent colour. QtSvg (KSvg) has no filters, so the glow is made of
stacked strokes.

python3 build_style.py <out_dir> <strength> [version]   – strength: texture contrast, 1.0 = as picked
"""
import sys, os, json, base64, shutil
import numpy as np, cv2

S = 2                       # raster pixels per SVG unit
B, R = 12, 10               # border size and corner radius (units) for panel and pop-ups
P = 160                     # centre tile (units); the texture repeats every P units
GROOVE = 5.5                # groove distance from the edge (units)
STONE = {'dark': ((52, 54, 61), 16, 26), 'light': ((217, 219, 224), 12, 22)}   # base RGB, texture amplitude, fleck strength
import os
HERE = os.path.dirname(os.path.abspath(__file__))
TASKS_SVG = os.path.join(HERE, '..', '..', 'icons', 'kde-test', 'plasma', 'desktoptheme', 'runes-test', 'widgets', 'tasks.svg')

def periodic_noise(n, cells, seed):
    """n x n noise that tiles seamlessly."""
    g = np.random.default_rng(seed).standard_normal((cells, cells)).astype(np.float32)
    big = cv2.resize(np.tile(g, (3, 3)), (3 * n, 3 * n), interpolation=cv2.INTER_CUBIC)
    return big[n:2 * n, n:2 * n]

def granite(n, dark, strength, seed=7):
    """Seamless granite tile, n x n raster px (P units), returned as float RGB 0..255."""
    base, amp, fl = STONE['dark' if dark else 'light']
    feat = [(P / 60, 1), (P / 20, .5), (P / 6, .25), (P / 2.5, .12)]
    nz = sum(periodic_noise(n, max(2, int(round(c))), seed + i) * a for i, (c, a) in enumerate(feat)) / sum(a for _, a in feat)
    fine = (periodic_noise(n, int(P / 1.8), seed + 20) + periodic_noise(n, int(P / 4), seed + 21) * .6) / 1.6
    rng = np.random.default_rng(seed + 11)
    def speck(th, sig, val):
        m = (rng.random((n, n)) > th).astype(np.float32)
        return cv2.GaussianBlur(np.tile(m, (3, 3)), (0, 0), sig * S)[n:2 * n, n:2 * n] * val * S * S * .5
    tex = nz * amp * .7 * 1.3 + fine * 3 + speck(.975, .8, 60) - speck(.982, .9, 55) + speck(.995, .7, fl * (1 if dark else -1))
    tex = tex * strength
    col = np.array(base, np.float32)[None, None, :] + tex[..., None]
    if not dark: col = col + np.array([0, 1, 4], np.float32)            # palette's cool tint (RGB)
    return col, nz

def rrect(h, w, r):
    m = np.zeros((h, w), np.uint8)
    cv2.rectangle(m, (r, 0), (w - 1 - r, h - 1), 255, -1); cv2.rectangle(m, (0, r), (w - 1, h - 1 - r), 255, -1)
    for cx, cy in ((r, r), (w - 1 - r, r), (r, h - 1 - r), (w - 1 - r, h - 1 - r)): cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m

def slab(dark, strength, groove, seed=7):
    """The whole frame as one RGBA raster: (P+2B) units square, bevelled granite, optional carved groove."""
    n, b = P * S, B * S; N = n + 2 * b
    tile, nz = granite(n, dark, strength, seed)
    col = np.tile(tile, (3, 3, 1))[n - b:2 * n + b, n - b:2 * n + b]           # the centre region is exactly one tile
    nzt = np.tile(nz, (3, 3))[n - b:2 * n + b, n - b:2 * n + b]
    mask = rrect(N, N, R * S); m = mask.astype(np.float32) / 255
    inside = cv2.distanceTransform((mask > 127).astype(np.uint8), cv2.DIST_L2, 5) / S       # units from the edge
    hgt = np.clip(inside / 4, 0, 1) ** .7 + nzt * .05
    gx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3) * S; gy = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3) * S
    shade = np.clip(.62 + (-gx * .8 - gy * 1.2) / 8 * 1.6 / S, 0, 1.25)
    col = col * (.55 + .55 * shade[..., None])
    if groove:
        ring = np.exp(-((inside - GROOVE) / 1.1) ** 2) * m
        col = col * (1 - ring[..., None] * .6)
        lip = np.exp(-((inside - (GROOVE + 1.3)) / .8) ** 2) * m
        col = col + lip[..., None] * (28 if dark else 40)
    rgba = np.dstack([np.clip(col, 0, 255)[..., ::-1], mask]).astype(np.uint8)   # BGRA for cv2
    return rgba

def png64(a):
    ok, buf = cv2.imencode('.png', a, [cv2.IMWRITE_PNG_COMPRESSION, 9]); return base64.b64encode(buf.tobytes()).decode()

STYLE = '''<style type="text/css" id="current-color-scheme">
.ColorScheme-Text{color:#232629;} .ColorScheme-Background{color:#eff0f1;} .ColorScheme-Highlight{color:#3daee9;}
.ColorScheme-NegativeText{color:#da4453;}
</style>'''
GLOW = [(.9, .85), (2.6, .32), (5.0, .12)]          # stroke width (units), opacity – a vector "glow"

def _g(shape, o):
    return f'<{shape[0]} {shape[1]} class="ColorScheme-Highlight" style="fill:currentColor;fill-opacity:{o};stroke:none"/>'

def glow_h(x0, x1, y):      # filled shapes only: strokes would widen the element's bounds and open seams between tiles
    return ''.join(_g(('rect', f'x="{x0}" y="{y - t / 2}" width="{x1 - x0}" height="{t}"'), o) for t, o in GLOW)

def glow_v(x, y0, y1):
    return ''.join(_g(('rect', f'x="{x - t / 2}" y="{y0}" width="{t}" height="{y1 - y0}"'), o) for t, o in GLOW)

def glow_corner(X, Y, W, H, kind):
    """Quarter ring of the groove plus straight stubs, drawn for the top-left corner and mirrored for the others."""
    gv = GROOVE; r = R - GROOVE; out = []
    for t, o in GLOW:
        ro, ri = r + t / 2, max(0.01, r - t / 2)
        d = (f'M {gv - t / 2},{R} A {ro},{ro} 0 0 1 {R},{gv - t / 2} L {R},{gv + t / 2} '
             f'A {ri},{ri} 0 0 0 {gv + t / 2},{R} Z')
        out.append(_g(('path', f'd="{d}"'), o))
        out.append(_g(('rect', f'x="{gv - t / 2}" y="{R}" width="{t}" height="{H - R}"'), o))
        out.append(_g(('rect', f'x="{R}" y="{gv - t / 2}" width="{W - R}" height="{t}"'), o))
    m = {'topleft': f'translate({X},{Y})', 'topright': f'matrix(-1,0,0,1,{X + W},{Y})',
         'bottomleft': f'matrix(1,0,0,-1,{X},{Y + H})', 'bottomright': f'matrix(-1,0,0,-1,{X + W},{Y + H})'}[kind]
    return f'<g transform="{m}">' + ''.join(out) + '</g>'

def frame_svg(rgba, prefix='', glow='groove', hints=None, ox=0, oy=0):
    """Nine frame elements cut from the slab raster, laid out spaced apart in the document."""
    b, n = B * S, P * S; parts = []
    cuts = {'topleft': (0, 0, b, b), 'top': (b, 0, n, b), 'topright': (b + n, 0, b, b),
            'left': (0, b, b, n), 'center': (b, b, n, n), 'right': (b + n, b, b, n),
            'bottomleft': (0, b + n, b, b), 'bottom': (b, b + n, n, b), 'bottomright': (b + n, b + n, b, b)}
    gap = 20
    for name, (x, y, w, h) in cuts.items():
        X = ox + x / S + (gap if x else 0) + (gap if x > b else 0); Y = oy + y / S + (gap if y else 0) + (gap if y > b else 0)
        W, H = w / S, h / S
        crop = rgba[y:y + h, x:x + w]
        under = ''
        if 'left' not in name and 'right' not in name or name in ('left', 'right'):
            if name in ('top', 'bottom', 'left', 'right', 'center'):     # solid stone-coloured underlay: tile seams never show what's behind
                c = crop[..., :3].reshape(-1, 3).mean(0)[::-1]
                under = f'<rect x="{X}" y="{Y}" width="{W}" height="{H}" style="fill:#{int(c[0]):02x}{int(c[1]):02x}{int(c[2]):02x}"/>'
        img = under + f'<image x="{X}" y="{Y}" width="{W}" height="{H}" preserveAspectRatio="none" xlink:href="data:image/png;base64,{png64(crop)}"/>'
        g = ''
        if glow == 'groove' and name != 'center':
            gv = GROOVE
            if name == 'top': g = glow_h(X, X + W, Y + gv)
            elif name == 'bottom': g = glow_h(X, X + W, Y + H - gv)
            elif name == 'left': g = glow_v(X + gv, Y, Y + H)
            elif name == 'right': g = glow_v(X + W - gv, Y, Y + H)
            else: g = glow_corner(X, Y, W, H, name)
        elif glow == 'top':          # pop-ups: an accent glow just inside the top edge
            gy = 2.6
            if name == 'top': g = glow_h(X, X + W, Y + gy)
            elif name == 'topleft': g = glow_h(X + R, X + W, Y + gy)
            elif name == 'topright': g = glow_h(X, X + W - R, Y + gy)
        parts.append(f'<g id="{prefix}{name}">{img}{g}</g>')
    y0 = oy + (2 * b + n) / S + 3 * gap
    parts.append(f'<rect id="{prefix}hint-tile-center" x="{ox}" y="{y0}" width="2" height="2" style="fill:none"/>')
    for k, v in (hints or {}).items():
        w, h = (v, 2) if k in ('left', 'right') else (2, v)
        parts.append(f'<rect id="{prefix}hint-{k}-margin" x="{ox + 10}" y="{y0}" width="{w}" height="{h}" style="fill:none"/>')
    return '\n'.join(parts)

def doc(body, w=600, h=600):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'
            f'<defs>{STYLE}</defs>\n{body}\n</svg>\n')

def line_svg(dark):
    lo, hi = ('#14151a', '#5a5d66') if dark else ('#9a9da6', '#ffffff')
    return doc(f'''<g id="horizontal-line"><rect x="0" y="0" width="32" height="1" style="fill:{lo}"/><rect x="0" y="1" width="32" height="1" style="fill:{hi};fill-opacity:.55"/></g>
<g id="vertical-line"><rect x="40" y="0" width="1" height="32" style="fill:{lo}"/><rect x="41" y="0" width="1" height="32" style="fill:{hi};fill-opacity:.55"/></g>''', 80, 40)

def build(out, strength, version='0.1.0'):
    for dark in (True, False):
        mode = 'dark' if dark else 'light'; name = f'Runes {mode.title()}'; tid = f'runes-{mode}'
        d = os.path.join(out, tid); shutil.rmtree(d, ignore_errors=True)
        os.makedirs(f'{d}/widgets'); os.makedirs(f'{d}/dialogs')
        panel = slab(dark, strength, groove=True)
        popup = slab(dark, strength, groove=False, seed=9)
        open(f'{d}/widgets/panel-background.svg', 'w').write(doc(frame_svg(panel, '', 'groove', {'top': 4, 'bottom': 4, 'left': 8, 'right': 8})))
        open(f'{d}/dialogs/background.svg', 'w').write(doc(frame_svg(popup, '', 'top', {'top': 10, 'bottom': 10, 'left': 10, 'right': 10})))
        open(f'{d}/widgets/background.svg', 'w').write(doc(frame_svg(popup, '', None, {'top': 10, 'bottom': 10, 'left': 10, 'right': 10})))
        open(f'{d}/widgets/tooltip.svg', 'w').write(doc(frame_svg(popup, '', None, {'top': 6, 'bottom': 6, 'left': 8, 'right': 8})))
        open(f'{d}/widgets/line.svg', 'w').write(line_svg(dark))
        shutil.copy(TASKS_SVG, f'{d}/widgets/tasks.svg')
        json.dump({'KPlugin': {'Id': tid, 'Name': name,
                   'Description': f'Granite stone with a carved, glowing border – part of the Runes theme for Gladsheim-KDE ({mode}). Everything not drawn here comes from Breeze.',
                   'Authors': [{'Name': 'Markus'}], 'Version': version, 'License': 'LicenseRef-TBD', 'Website': 'https://github.com/Markus-Peter/themes'},
                   'X-Plasma-API-Minimum-Version': '6.0'}, open(f'{d}/metadata.json', 'w'), indent=2)
        print(tid, sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs) // 1024, 'KB')

if __name__ == '__main__':
    build(sys.argv[1], float(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else '0.1.0')

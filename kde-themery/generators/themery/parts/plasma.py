"""Part: Plasma style (panel, pop-ups, tooltips, separators, task-manager halo).

Levels (theme.json parts.plasma):
  std1  – a KDE built-in style (Breeze: id "default"), nothing to build
  std2  – style "smooth": pure vector, colours from the colour scheme (one style for every palette,
          dark and light): bevelled panel with a carved groove that glows in the accent colour,
          pop-ups with an accent glow along the top edge, carved separator lines
  runes – style "stone": the same shapes on a raster stone texture (granite), one style per mode

The glow always uses ColorScheme-Highlight, so it follows the user's accent colour. QtSvg (KSvg) has
no filters, so glows are stacked translucent shapes. Frame elements are laid out apart in the SVG so
their bounds never touch.

Output: <out>/plasma/<id>/ (metadata.json, widgets/, dialogs/) → ~/.local/share/plasma/desktoptheme/<id>
Switch: plasma-apply-desktoptheme <id>
"""
import base64
import json
import shutil

import cv2
import numpy as np

from .. import spec as S

KIND = "plasma-desktoptheme"
STYLE = '''<style type="text/css" id="current-color-scheme">
.ColorScheme-Text{color:#232629;} .ColorScheme-Background{color:#eff0f1;} .ColorScheme-Highlight{color:#3daee9;}
.ColorScheme-NegativeText{color:#da4453;}
</style>'''
GLOW = [(.9, .85), (2.6, .32), (5.0, .12)]          # stroke width (units), opacity – a vector "glow"
GAP = 20


def doc(body, w=600, h=600):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'
            f'<defs>{STYLE}</defs>\n{body}\n</svg>\n')


def _shape(tag, attrs, cls=None, fill=None, o=1.0):
    st = f'fill:currentColor;fill-opacity:{o};stroke:none' if cls else f'fill:{fill};fill-opacity:{o};stroke:none'
    c = f' class="{cls}"' if cls else ''
    return f'<{tag} {attrs}{c} style="{st}"/>'


def band_h(x0, x1, y, t, **kw):
    return _shape('rect', f'x="{x0:.3f}" y="{y - t / 2:.3f}" width="{x1 - x0:.3f}" height="{t:.3f}"', **kw)


def band_v(x, y0, y1, t, **kw):
    return _shape('rect', f'x="{x - t / 2:.3f}" y="{y0:.3f}" width="{t:.3f}" height="{y1 - y0:.3f}"', **kw)


def corner_band(R, B, at, t, **kw):
    """In top-left corner coordinates: a band at distance `at` from the outer edge – quarter ring
    around the corner centre (R,R) plus straight stubs to the element's inner edges."""
    rr = R - at; ro, ri = rr + t / 2, max(0.01, rr - t / 2)
    d = (f'M {R - ro:.3f},{R} A {ro:.3f},{ro:.3f} 0 0 1 {R},{R - ro:.3f} L {R},{R - ri:.3f} '
         f'A {ri:.3f},{ri:.3f} 0 0 0 {R - ri:.3f},{R} Z')
    return (_shape('path', f'd="{d}"', **kw) + band_v(at, R, B, t, **kw) + band_h(R, B, at, t, **kw))


def mirror(kind, X, Y, W, H):
    return {'topleft': f'translate({X},{Y})', 'topright': f'matrix(-1,0,0,1,{X + W},{Y})',
            'bottomleft': f'matrix(1,0,0,-1,{X},{Y + H})', 'bottomright': f'matrix(-1,0,0,-1,{X + W},{Y + H})'}[kind]


def layout(B, C):
    """element → (x, y, w, h) in units, spaced apart by GAP. B = border, C = centre/edge length."""
    xs = {0: 0, 1: B + GAP, 2: B + C + 2 * GAP}; ys = xs
    ws = {0: B, 1: C, 2: B}
    names = {(0, 0): 'topleft', (1, 0): 'top', (2, 0): 'topright', (0, 1): 'left', (1, 1): 'center', (2, 1): 'right',
             (0, 2): 'bottomleft', (1, 2): 'bottom', (2, 2): 'bottomright'}
    return {n: (xs[i], ys[j], ws[i], ws[j]) for (i, j), n in names.items()}


def hints_svg(y0, hints, tile_center=False):
    out = [f'<rect id="hint-tile-center" x="0" y="{y0}" width="2" height="2" style="fill:none"/>'] if tile_center else []
    for k, v in (hints or {}).items():
        w, h = (v, 2) if k in ('left', 'right') else (2, v)
        out.append(f'<rect id="hint-{k}-margin" x="10" y="{y0}" width="{w}" height="{h}" style="fill:none"/>')
    return out


def glow_set(name, X, Y, W, H, fr, glow):
    """Accent glow for one element: 'groove' (all round at fr['groove']) or 'top' (just inside the top edge)."""
    R, B = fr['radius'], fr['border']
    g = ''
    if glow == 'groove' and name != 'center':
        gv = fr['groove']
        for t, o in GLOW:
            kw = dict(cls='ColorScheme-Highlight', o=o)
            if name == 'top': g += band_h(X, X + W, Y + gv, t, **kw)
            elif name == 'bottom': g += band_h(X, X + W, Y + H - gv, t, **kw)
            elif name == 'left': g += band_v(X + gv, Y, Y + H, t, **kw)
            elif name == 'right': g += band_v(X + W - gv, Y, Y + H, t, **kw)
            elif name in ('topleft', 'topright', 'bottomleft', 'bottomright'):
                g += f'<g transform="{mirror(name, X, Y, W, H)}">{corner_band(R, B, gv, t, **kw)}</g>'
    elif glow == 'top':
        gy = 2.6
        for t, o in GLOW:
            kw = dict(cls='ColorScheme-Highlight', o=o)
            if name == 'top': g += band_h(X, X + W, Y + gy, t, **kw)
            elif name == 'topleft': g += band_h(X + R, X + W, Y + gy, t, **kw)
            elif name == 'topright': g += band_h(X, X + W - R, Y + gy, t, **kw)
    return g


# ------------------------------------------------------------------ std2: smooth vector frame
def smooth_frame(fr, glow, hints, groove):
    R, B, C = fr['radius'], fr['border'], 24
    parts = []
    for name, (X, Y, W, H) in layout(B, C).items():
        body = ''
        corner = name in ('topleft', 'topright', 'bottomleft', 'bottomright')
        if corner:
            d = f'M {B},{B} L 0,{B} L 0,{R} A {R},{R} 0 0 1 {R},0 L {B},0 Z'
            body += f'<g transform="{mirror(name, X, Y, W, H)}">' + _shape('path', f'd="{d}"', cls='ColorScheme-Background')
            lit = name.startswith('top')
            body += corner_band(R, B, .5, 1, fill='#ffffff' if lit else '#000000', o=.08 if lit else .22)
            if groove:
                body += corner_band(R, B, fr['groove'], 1.2, fill='#000000', o=.32)
                body += corner_band(R, B, fr['groove'] + 1.2, .8, fill='#ffffff', o=.10)
            body += '</g>'
        else:
            body += _shape('rect', f'x="{X}" y="{Y}" width="{W}" height="{H}"', cls='ColorScheme-Background')
            edge = {'top': ('h', Y + .5, '#ffffff', .08), 'bottom': ('h', Y + H - .5, '#000000', .22),
                    'left': ('v', X + .5, '#ffffff', .08), 'right': ('v', X + W - .5, '#000000', .22)}.get(name)
            if edge:
                o_, pos, col, op = edge
                body += band_h(X, X + W, pos, 1, fill=col, o=op) if o_ == 'h' else band_v(pos, Y, Y + H, 1, fill=col, o=op)
                if groove:
                    gv = fr['groove']
                    inner = {'top': Y + gv, 'bottom': Y + H - gv, 'left': X + gv, 'right': X + W - gv}[name]
                    lip = {'top': inner + 1.2, 'bottom': inner - 1.2, 'left': inner + 1.2, 'right': inner - 1.2}[name]
                    if o_ == 'h':
                        body += band_h(X, X + W, inner, 1.2, fill='#000000', o=.32) + band_h(X, X + W, lip, .8, fill='#ffffff', o=.10)
                    else:
                        body += band_v(inner, Y, Y + H, 1.2, fill='#000000', o=.32) + band_v(lip, Y, Y + H, .8, fill='#ffffff', o=.10)
        body += glow_set(name, X, Y, W, H, fr, glow)
        parts.append(f'<g id="{name}">{body}</g>')
    parts += hints_svg(B * 2 + C + 3 * GAP + 10, hints)
    return doc('\n'.join(parts), 200, 220)


def smooth_line():
    return doc('<g id="horizontal-line">' + _shape('rect', 'x="0" y="0" width="32" height="1"', cls='ColorScheme-Text', o=.28)
               + _shape('rect', 'x="0" y="1" width="32" height="1"', fill='#ffffff', o=.10) + '</g>'
               '<g id="vertical-line">' + _shape('rect', 'x="40" y="0" width="1" height="32"', cls='ColorScheme-Text', o=.28)
               + _shape('rect', 'x="41" y="0" width="1" height="32"', fill='#ffffff', o=.10) + '</g>', 80, 40)


# ------------------------------------------------------------------ runes: stone raster frame
SR = 2       # raster pixels per SVG unit
P = 160      # stone tile (units)


def periodic_noise(n, cells, seed):
    g = np.random.default_rng(seed).standard_normal((cells, cells)).astype(np.float32)
    big = cv2.resize(np.tile(g, (3, 3)), (3 * n, 3 * n), interpolation=cv2.INTER_CUBIC)
    return big[n:2 * n, n:2 * n]


def granite(n, stone, dark, strength, seed=7):
    base, amp, fl = stone['base'], stone['amp'], stone['fleck']
    feat = [(P / 60, 1), (P / 20, .5), (P / 6, .25), (P / 2.5, .12)]
    nz = sum(periodic_noise(n, max(2, int(round(c))), seed + i) * a for i, (c, a) in enumerate(feat)) / sum(a for _, a in feat)
    fine = (periodic_noise(n, int(P / 1.8), seed + 20) + periodic_noise(n, int(P / 4), seed + 21) * .6) / 1.6
    rng = np.random.default_rng(seed + 11)

    def speck(th, sig, val):
        m = (rng.random((n, n)) > th).astype(np.float32)
        return cv2.GaussianBlur(np.tile(m, (3, 3)), (0, 0), sig * SR)[n:2 * n, n:2 * n] * val * SR * SR * .5
    tex = nz * amp * .7 * 1.3 + fine * 3 + speck(.975, .8, 60) - speck(.982, .9, 55) + speck(.995, .7, fl * (1 if dark else -1))
    col = np.array(base, np.float32)[None, None, :] + (tex * strength)[..., None]
    col = col + np.array(stone.get('tint', [0, 0, 0]), np.float32)
    return col, nz


def rrect(h, w, r):
    m = np.zeros((h, w), np.uint8)
    cv2.rectangle(m, (r, 0), (w - 1 - r, h - 1), 255, -1); cv2.rectangle(m, (0, r), (w - 1, h - 1 - r), 255, -1)
    for cx, cy in ((r, r), (w - 1 - r, r), (r, h - 1 - r), (w - 1 - r, h - 1 - r)):
        cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m


def slab(fr, stone, dark, strength, groove, seed=7):
    B, R = fr['border'], fr['radius']
    n, b = P * SR, B * SR; N = n + 2 * b
    tile, nz = granite(n, stone, dark, strength, seed)
    col = np.tile(tile, (3, 3, 1))[n - b:2 * n + b, n - b:2 * n + b]
    nzt = np.tile(nz, (3, 3))[n - b:2 * n + b, n - b:2 * n + b]
    mask = rrect(N, N, R * SR); m = mask.astype(np.float32) / 255
    inside = cv2.distanceTransform((mask > 127).astype(np.uint8), cv2.DIST_L2, 5) / SR
    hgt = np.clip(inside / 4, 0, 1) ** .7 + nzt * .05
    gx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3) * SR; gy = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3) * SR
    shade = np.clip(.62 + (-gx * .8 - gy * 1.2) / 8 * 1.6 / SR, 0, 1.25)
    col = col * (.55 + .55 * shade[..., None])
    if groove:
        ring = np.exp(-((inside - fr['groove']) / 1.1) ** 2) * m
        col = col * (1 - ring[..., None] * .6)
        lip = np.exp(-((inside - (fr['groove'] + 1.3)) / .8) ** 2) * m
        col = col + lip[..., None] * (28 if dark else 40)
    return np.dstack([np.clip(col, 0, 255)[..., ::-1], mask]).astype(np.uint8)


def png64(a):
    ok, buf = cv2.imencode('.png', a, [cv2.IMWRITE_PNG_COMPRESSION, 9]); return base64.b64encode(buf.tobytes()).decode()


def stone_frame(rgba, fr, glow, hints):
    b, n = fr['border'] * SR, P * SR; parts = []
    cuts = {'topleft': (0, 0, b, b), 'top': (b, 0, n, b), 'topright': (b + n, 0, b, b),
            'left': (0, b, b, n), 'center': (b, b, n, n), 'right': (b + n, b, b, n),
            'bottomleft': (0, b + n, b, b), 'bottom': (b, b + n, n, b), 'bottomright': (b + n, b + n, b, b)}
    for name, (x, y, w, h) in cuts.items():
        X = x / SR + (GAP if x else 0) + (GAP if x > b else 0); Y = y / SR + (GAP if y else 0) + (GAP if y > b else 0)
        W, H = w / SR, h / SR
        crop = rgba[y:y + h, x:x + w]
        under = ''
        if name in ('top', 'bottom', 'left', 'right', 'center'):      # solid underlay: tile seams never show what's behind
            c = crop[..., :3].reshape(-1, 3).mean(0)[::-1]
            under = f'<rect x="{X}" y="{Y}" width="{W}" height="{H}" style="fill:#{int(c[0]):02x}{int(c[1]):02x}{int(c[2]):02x}"/>'
        img = under + f'<image x="{X}" y="{Y}" width="{W}" height="{H}" preserveAspectRatio="none" xlink:href="data:image/png;base64,{png64(crop)}"/>'
        parts.append(f'<g id="{name}">{img}{glow_set(name, X, Y, W, H, fr, glow)}</g>')
    parts += hints_svg((2 * b + n) / SR + 3 * GAP, hints, tile_center=True)
    return doc('\n'.join(parts))


def stone_line(dark):
    lo, hi = ('#14151a', '#5a5d66') if dark else ('#9a9da6', '#ffffff')
    return doc(f'''<g id="horizontal-line"><rect x="0" y="0" width="32" height="1" style="fill:{lo}"/><rect x="0" y="1" width="32" height="1" style="fill:{hi};fill-opacity:.55"/></g>
<g id="vertical-line"><rect x="40" y="0" width="1" height="32" style="fill:{lo}"/><rect x="41" y="0" width="1" height="32" style="fill:{hi};fill-opacity:.55"/></g>''', 80, 40)


# ------------------------------------------------------------------ build
HINTS = {'panel': {'top': 4, 'bottom': 4, 'left': 8, 'right': 8}, 'dialog': {'top': 10, 'bottom': 10, 'left': 10, 'right': 10},
         'tooltip': {'top': 6, 'bottom': 6, 'left': 8, 'right': 8}}


def metadata(tid, name, desc, version):
    return json.dumps({'KPlugin': {'Id': tid, 'Name': name, 'Description': desc,
                                   'Authors': [{'Name': 'Markus'}], 'Version': version, 'License': 'LicenseRef-TBD',
                                   'Website': 'https://github.com/Markus-Peter/themes'},
                       'X-Plasma-API-Minimum-Version': '6.0'}, indent=2)


def write_theme(d, files, meta):
    shutil.rmtree(d, ignore_errors=True)
    for rel, txt in files.items():
        p = d / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(txt)
    (d / 'metadata.json').write_text(meta)
    kb = sum(f.stat().st_size for f in d.rglob('*') if f.is_file()) // 1024
    print(f"[plasma] {d.name}: {kb} KB", flush=True)


def build(spec, out, only=None, preview=False):
    cfg = spec['parts']['plasma']; fr = cfg['frame']; version = cfg.get('version', '0.1.0')
    tasks = (S.ROOT / cfg['tasks_svg']).read_text()
    built = []
    for lv in spec['levels']:
        e = cfg.get(lv)
        if not e or e.get('builtin'):
            continue
        if e['style'] == 'smooth':
            if only and e['id'] not in only:
                continue
            files = {'widgets/panel-background.svg': smooth_frame(fr, 'groove', HINTS['panel'], groove=True),
                     'dialogs/background.svg': smooth_frame(fr, 'top', HINTS['dialog'], groove=False),
                     'widgets/background.svg': smooth_frame(fr, None, HINTS['dialog'], groove=False),
                     'widgets/tooltip.svg': smooth_frame(fr, None, HINTS['tooltip'], groove=False),
                     'widgets/line.svg': smooth_line(), 'widgets/tasks.svg': tasks}
            write_theme(out / 'plasma' / e['id'], files, metadata(e['id'], e['name'], e['description'], version))
            built.append(e['id'])
        elif e['style'] == 'stone':
            for mode, ids in e['ids'].items():
                if only and ids['id'] not in only:
                    continue
                dark = mode == 'dark'; stone = e['stone'][mode]; st = e.get('strength', 1.0)
                panel = slab(fr, stone, dark, st, groove=True)
                popup = slab(fr, stone, dark, st, groove=False, seed=9)
                files = {'widgets/panel-background.svg': stone_frame(panel, fr, 'groove', HINTS['panel']),
                         'dialogs/background.svg': stone_frame(popup, fr, 'top', HINTS['dialog']),
                         'widgets/background.svg': stone_frame(popup, fr, None, HINTS['dialog']),
                         'widgets/tooltip.svg': stone_frame(popup, fr, None, HINTS['tooltip']),
                         'widgets/line.svg': stone_line(dark), 'widgets/tasks.svg': tasks}
                write_theme(out / 'plasma' / ids['id'], files, metadata(ids['id'], ids['name'], e['description'].format(mode=mode), version))
                built.append(ids['id'])
    if preview:
        from ..preview import plasma as P_
        P_.sheets(spec, out)
    rec = {'kind': KIND}
    for lv in spec['levels']:
        e = cfg.get(lv)
        if not e:
            continue
        if e.get('style') == 'stone':
            rec[lv] = {'per': 'mode', 'ids': {m: v['id'] for m, v in e['ids'].items()},
                       'names': {m: v['name'] for m, v in e['ids'].items()}}
        else:
            rec[lv] = {'per': 'none', 'id': e['id'], 'name': e['name']}
    path = spec['_dir'] / 'pack.json'; pj = json.loads(path.read_text())
    pj.setdefault('parts', {})['plasma-style'] = rec
    path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + '\n')

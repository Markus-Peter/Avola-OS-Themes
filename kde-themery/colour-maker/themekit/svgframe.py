"""9-slice frames for KSvg (Plasma styles, Aurorae): elements topleft … bottomright, spaced apart, plus hints."""
STYLE = '''<style type="text/css" id="current-color-scheme">
.ColorScheme-Text{color:#232629;} .ColorScheme-Background{color:#eff0f1;} .ColorScheme-Highlight{color:#3daee9;}
.ColorScheme-NegativeText{color:#da4453;} .ColorScheme-ViewBackground{color:#fcfcfc;}
</style>'''
GAP = 20


def doc(body, w=600, h=600, style=True):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">\n<defs>{STYLE if style else ""}</defs>\n{body}\n</svg>\n')


def fill(cls=None, colour=None, o=1.0):
    return (f' class="{cls}" style="fill:currentColor;fill-opacity:{o:.3f};stroke:none"' if cls
            else f' style="fill:{colour};fill-opacity:{o:.3f};stroke:none"')


def rect(x, y, w, h, **kw):
    return f'<rect x="{x:.3f}" y="{y:.3f}" width="{max(w, .001):.3f}" height="{max(h, .001):.3f}"{fill(**kw)}/>'


def layout(B, C):
    xs = {0: 0, 1: B + GAP, 2: B + C + 2 * GAP}
    ws = {0: B, 1: C, 2: B}
    names = {(0, 0): 'topleft', (1, 0): 'top', (2, 0): 'topright', (0, 1): 'left', (1, 1): 'center', (2, 1): 'right',
             (0, 2): 'bottomleft', (1, 2): 'bottom', (2, 2): 'bottomright'}
    return {n: (xs[i], xs[j], ws[i], ws[j]) for (i, j), n in names.items()}


def mirror(kind, X, Y, W, H):
    return {'topleft': f'translate({X},{Y})', 'topright': f'matrix(-1,0,0,1,{X + W},{Y})',
            'bottomleft': f'matrix(1,0,0,-1,{X},{Y + H})', 'bottomright': f'matrix(-1,0,0,-1,{X + W},{Y + H})'}[kind]


def corner_fill(R, B, **kw):
    """Top-left corner piece (B×B) filled inside a quarter circle of radius R."""
    d = f'M {B},{B} L 0,{B} L 0,{R} A {R},{R} 0 0 1 {R},0 L {B},0 Z'
    return f'<path d="{d}"{fill(**kw)}/>'


def corner_band(R, B, at, t, **kw):
    """In top-left corner coordinates: a band at distance `at` from the outer edge (quarter ring + stubs)."""
    rr = R - at
    ro, ri = rr + t / 2, max(0.01, rr - t / 2)
    d = (f'M {R - ro:.3f},{R} A {ro:.3f},{ro:.3f} 0 0 1 {R},{R - ro:.3f} L {R},{R - ri:.3f} '
         f'A {ri:.3f},{ri:.3f} 0 0 0 {R - ri:.3f},{R} Z')
    return f'<path d="{d}"{fill(**kw)}/>' + rect(at - t / 2, R, t, B - R, **kw) + rect(R, at - t / 2, B - R, t, **kw)


def hints(y0, h, tile_center=False, prefix=''):
    out = [f'<rect id="{prefix}hint-tile-center" x="0" y="{y0}" width="2" height="2" style="fill:none"/>'] if tile_center else []
    for k, v in (h or {}).items():
        w, hh = (v, 2) if k in ('left', 'right') else (2, v)
        out.append(f'<rect id="{prefix}hint-{k}-margin" x="10" y="{y0}" width="{w}" height="{hh}" style="fill:none"/>')
    return out


def frame(R, B, layers, prefix='', C=24, x0=0, y0=0):
    """Generic 9-slice frame. layers: list of (kind, kw) drawn in order –
    ('fill', kw) body; ('band', at, t, kw) a line at distance `at` from the edge; ('top', at, t, kw) top edge only."""
    out = []
    for name, (X, Y, W, H) in layout(B, C).items():
        X += x0
        Y += y0
        body = ''
        corner = name in ('topleft', 'topright', 'bottomleft', 'bottomright')
        for layer in layers:
            kind = layer[0]
            if kind == 'fill':
                kw = layer[1]
                body += (f'<g transform="{mirror(name, X, Y, W, H)}">{corner_fill(R, B, **kw)}</g>' if corner
                         else rect(X, Y, W, H, **kw))
            elif kind in ('band', 'top'):
                _, at, t, kw = layer
                if kind == 'top' and not name.startswith('top'):
                    continue
                if corner:
                    if kind == 'top':
                        body += (rect(X + R, Y + at - t / 2, W - R, t, **kw) if name == 'topleft'
                                 else rect(X, Y + at - t / 2, W - R, t, **kw))
                    else:
                        body += f'<g transform="{mirror(name, X, Y, W, H)}">{corner_band(R, B, at, t, **kw)}</g>'
                elif name == 'top':
                    body += rect(X, Y + at - t / 2, W, t, **kw)
                elif kind == 'band':
                    body += {'bottom': lambda: rect(X, Y + H - at - t / 2, W, t, **kw),
                             'left': lambda: rect(X + at - t / 2, Y, t, H, **kw),
                             'right': lambda: rect(X + W - at - t / 2, Y, t, H, **kw)}.get(name, lambda: '')()
        out.append(f'<g id="{prefix}{name}">{body}</g>')
    return out

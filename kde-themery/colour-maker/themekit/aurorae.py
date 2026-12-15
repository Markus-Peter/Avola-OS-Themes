"""Window border (Aurorae SVG theme), all vector – slim frame, title bar in the window colour, square buttons
(minimise, maximise, close) on the right, accent hairline + glow on the active window. Standard library only."""
from .roles import hx, mix

BUTTONS = ('close', 'minimize', 'maximize', 'restore', 'keepabove', 'keepbelow', 'alldesktops', 'shade')
STATES = ('active', 'inactive', 'hover', 'hover-inactive', 'pressed', 'pressed-inactive', 'deactivated', 'deactivated-inactive')
DEFAULT = {'padding': 18, 'radius_top': 10, 'radius_bottom': 8, 'title_height': 30, 'title_edge': 4, 'button_w': 34,
           'button_h': 28, 'line': 1.0}
C = 24     # length of the stretched middle pieces


def _f(c, o):
    return f'style="fill:{c};fill-opacity:{o:.3f};stroke:none"'


def _rect(x, y, w, h, c, o):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(w, .01):.2f}" height="{max(h, .01):.2f}" {_f(c, o)}/>'


def _qring(cx, cy, ro, ri, c, o):
    """quarter ring (top-left quadrant) around (cx, cy) between radii ri..ro."""
    if ri <= .01:
        d = f'M {cx - ro:.2f},{cy:.2f} A {ro:.2f},{ro:.2f} 0 0 1 {cx:.2f},{cy - ro:.2f} L {cx:.2f},{cy:.2f} Z'
    else:
        d = (f'M {cx - ro:.2f},{cy:.2f} A {ro:.2f},{ro:.2f} 0 0 1 {cx:.2f},{cy - ro:.2f} L {cx:.2f},{cy - ri:.2f} '
             f'A {ri:.2f},{ri:.2f} 0 0 0 {cx - ri:.2f},{cy:.2f} Z')
    return f'<path d="{d}" {_f(c, o)}/>'


def _rings(r, active):
    """(distance outside the window edge, thickness, colour, opacity) – accent glow (active) + soft shadow."""
    out = []
    g, k = r['glow'], r['glowStrength']
    if active and g > 0:
        for i in range(1, 15):
            out.append((i - .5, 1.0, r["accent"], k * .3 * (1 - i / 15) ** 1.5))
    sh = .5 if active else .32
    if g < 0:
        sh += r['glowStrength'] * .4
    for i in range(1, 17):
        out.append((i - .5, 1.0, '#000000', sh * .09 * (1 - i / 17) ** 2))
    return out


def _piece(kind, w, h, P, R, r, active, title):
    """One piece in top-left orientation (corners) or plain orientation (edges). title: draw title separator."""
    win = r['window']
    edge = r['accent'] if active else r['border']
    eo = .85 if active else 1.0
    body = ''
    if kind == 'corner':
        cx = cy = P + R
        for d, t, c, o in _rings(r, active):
            body += _qring(cx, cy, R + d + t / 2, R + d - t / 2, c, o)
            body += _rect(P - d - t / 2, cy, t, h - cy, c, o) + _rect(cx, P - d - t / 2, w - cx, t, c, o)
        body += _qring(cx, cy, R, 0, win, 1) + _rect(P, cy, w - P, h - cy, win, 1) + _rect(cx, P, w - cx, R, win, 1)
        body += _qring(cx, cy, R + .5, R - .5, edge, eo) + _rect(P - .5, cy, 1, h - cy, edge, eo) + _rect(cx, P - .5, w - cx, 1, edge, eo)
        if title:
            body += _rect(P, title - .5, w - P, 1, r['hairline'], 1)
    elif kind == 'top':
        for d, t, c, o in _rings(r, active):
            body += _rect(0, P - d - t / 2, w, t, c, o)
        body += _rect(0, P, w, h - P, win, 1) + _rect(0, P - .5, w, 1, edge, eo)
        if title:
            body += _rect(0, title - .5, w, 1, r['hairline'], 1)
    elif kind == 'left':
        for d, t, c, o in _rings(r, active):
            body += _rect(P - d - t / 2, 0, t, h, c, o)
        body += _rect(P, 0, w - P, h, win, 1) + _rect(P - .5, 0, 1, h, edge, eo)
    elif kind == 'center':
        body += _rect(0, 0, w, h, win, 1)
    return body


def decoration_svg(st, r):
    P, rt, rb = st['padding'], st['radius_top'], st['radius_bottom']
    ta = st['title_height'] + 2 * st['title_edge']
    lw, th, bh = P + rt + 2, P + ta, P + rb + 2
    parts, y0 = [], 0
    for prefix, active in (('decoration', True), ('decoration-inactive', False)):
        x = 0
        sizes = {'topleft': (lw, th), 'top': (C, th), 'topright': (lw, th), 'left': (lw, C), 'center': (C, C),
                 'right': (lw, C), 'bottomleft': (lw, bh), 'bottom': (C, bh), 'bottomright': (lw, bh)}
        for name, (w, h) in sizes.items():
            if name in ('topleft', 'topright'):
                b = _piece('corner', w, h, P, rt, r, active, th)
            elif name in ('bottomleft', 'bottomright'):
                b = _piece('corner', w, h, P, rb, r, active, None)
            elif name in ('top', 'bottom'):
                b = _piece('top', w, h, P, 0, r, active, th if name == 'top' else None)
            elif name in ('left', 'right'):
                b = _piece('left', w, h, P, 0, r, active, None)
            else:
                b = _piece('center', w, h, P, 0, r, active, None)
            mir = {'topright': f'matrix(-1,0,0,1,{x + w},{y0})', 'bottomleft': f'matrix(1,0,0,-1,{x},{y0 + h})',
                   'bottomright': f'matrix(-1,0,0,-1,{x + w},{y0 + h})', 'right': f'matrix(-1,0,0,1,{x + w},{y0})',
                   'bottom': f'matrix(1,0,0,-1,{x},{y0 + h})'}.get(name, f'translate({x},{y0})')
            parts.append(f'<g id="{prefix}-{name}"><g transform="{mir}">{b}</g></g>')
            x += w + 20
        y0 += max(th, bh, C) + 30
    for prefix, active in (('decoration-maximized', True), ('decoration-maximized-inactive', False)):
        b = _rect(0, y0, C, ta, r['window'], 1) + _rect(0, y0 + ta - .5, C, 1, r['hairline'], 1)
        parts.append(f'<g id="{prefix}-center">{b}</g>')
        parts.append(f'<rect id="{prefix}-hint-tile-center" x="{C + 20}" y="{y0}" width="2" height="2" style="fill:none"/>')
        y0 += ta + 30
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{y0 + 10}" viewBox="0 0 1200 {y0 + 10}">\n'
            + '\n'.join(parts) + '\n</svg>\n')


GLYPH = {'close': 'M8.5 8.5 L17.5 17.5 M17.5 8.5 L8.5 17.5', 'minimize': 'M8 13 H18',
         'maximize': 'M8.5 8.5 H17.5 V17.5 H8.5 Z', 'restore': 'M10.5 6.5 H19.5 V15.5 M6.5 10.5 H15.5 V19.5 H6.5 Z',
         'keepabove': 'M8 15 L13 10 L18 15', 'keepbelow': 'M8 11 L13 16 L18 11',
         'alldesktops': 'M13 8 V18 M8 13 H18', 'shade': 'M8 10 H18 M8 13 H18'}


def button_svg(kind, st, r):
    bw, bh = st['button_w'], st['button_h']
    parts = []
    for i, state in enumerate(STATES):
        x = i * (bw + 10)
        inactive = state.endswith('inactive') or state == 'inactive'
        base = state.replace('-inactive', '')
        acc = r['accent']
        glyph, bg, bgo = (r['dim'] if inactive else r['text']), None, 0
        if kind == 'close' and not inactive and base in ('active', 'hover', 'pressed'):
            bg, bgo, glyph = acc, 1 if base != 'pressed' else .8, r['onAccent']
        elif base == 'hover':
            bg, bgo = (r['text'], .10)
        elif base == 'pressed':
            bg, bgo, glyph = acc, .25, acc
        if base == 'deactivated':
            glyph = mix(r['dim'], r['window'], .5)
        s = 26 / 26
        ox, oy = x + (bw - 26) / 2, (bh - 26) / 2
        body = f'<rect x="{x}" y="0" width="{bw}" height="{bh}" style="fill:none;stroke:none"/>'
        if bg:
            body += f'<rect x="{ox + 1:.2f}" y="{oy + 1:.2f}" width="24" height="24" rx="5" style="fill:{bg};fill-opacity:{bgo}"/>'
        body += (f'<path transform="translate({ox:.2f},{oy:.2f})" d="{GLYPH[kind]}" style="fill:none;stroke:{glyph};'
                 f'stroke-width:{1.5 if kind != "close" else 1.6};stroke-linecap:round;stroke-linejoin:round"/>')
        parts.append(f'<g id="{state}-center">{body}</g>')
    w = len(STATES) * (bw + 10)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{bh}" viewBox="0 0 {w} {bh}">\n' + '\n'.join(parts) + '\n</svg>\n'


def _rgba(h, a=255):
    return ','.join(str(v) for v in hx(h)) + f',{a}'


def rc(st, r):
    P, ta = st['padding'], st['title_height']
    return ("[General]\n"
            f"ActiveTextColor={_rgba(r['text'])}\nInactiveTextColor={_rgba(r['dim'])}\n"
            "TitleAlignment=Center\nTitleVerticalAlignment=Center\nAnimation=120\nUseTextShadow=false\n"
            "HaloActive=false\nHaloInactive=false\nShadow=true\nLeftButtons=M\nRightButtons=IAX\n\n"
            "[Layout]\n"
            "BorderLeft=1\nBorderRight=1\nBorderBottom=1\nBorderTop=0\n"
            f"TitleEdgeTop={st['title_edge']}\nTitleEdgeBottom={st['title_edge']}\nTitleEdgeLeft=6\nTitleEdgeRight=4\n"
            f"TitleEdgeTopMaximized={st['title_edge']}\nTitleEdgeBottomMaximized={st['title_edge']}\n"
            "TitleEdgeLeftMaximized=4\nTitleEdgeRightMaximized=2\n"
            f"TitleBorderLeft=6\nTitleBorderRight=6\nTitleHeight={ta}\n"
            f"ButtonWidth={st['button_w']}\nButtonHeight={st['button_h']}\nButtonSpacing=2\n"
            "ButtonMarginTop=0\nExplicitButtonSpacer=10\n"
            f"PaddingTop={P}\nPaddingBottom={P}\nPaddingLeft={P}\nPaddingRight={P}\n")


def files(name, style, r, title='Window border'):
    st = dict(DEFAULT, **(style or {}))
    out = {f'{name}/decoration.svg': decoration_svg(st, r), f'{name}/{name}rc': rc(st, r),
           f'{name}/metadata.desktop': (f"[Desktop Entry]\nName={title}\nComment=Made with KDE-Themery\n"
                                        f"X-KDE-PluginInfo-Name={name}\nX-KDE-PluginInfo-Author=Markus\n"
                                        "X-KDE-PluginInfo-Version=1.0\nX-KDE-PluginInfo-License=LicenseRef-TBD\n")}
    for b in BUTTONS:
        out[f'{name}/{b}.svg'] = button_svg(b, st, r)
    return out

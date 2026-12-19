"""Plasma style (bars, dock, pop-ups, tooltips, separators, task halo) – colours live from the colour scheme,
glow/shadow and transparency baked from the style settings and the sliders.

Glow (colour-maker 3, Markus 19 Dec 2026): light bleeding out of the panels' edge, the same for every theme and the
same as Avola's own panels (shell `avola-glow`): dense in the accent colour right at the edge, thinning out to nothing,
reaching intensity × 7.5 mm (45 px at scale 1). Drawn as the frame's shadow-* pieces, so it lies outside the panel.
glow < 0: the same falloff in black (a shadow). glow 0: flat."""
import json
from .svgframe import doc, frame, hints, rect

HINTS = {'panel': {'top': 4, 'bottom': 4, 'left': 8, 'right': 8}, 'dialog': {'top': 10, 'bottom': 10, 'left': 10, 'right': 10},
         'tooltip': {'top': 6, 'bottom': 6, 'left': 8, 'right': 8}}


# Light bleeding: opacity along the way out (0 = the panel's edge, 1 = the end of the reach) – as the shell's avola-glow
FALLOFF = [(0.0, 1.0), (0.06, 0.78), (0.16, 0.52), (0.3, 0.30), (0.5, 0.14), (0.72, 0.05), (1.0, 0.0)]
MAX_MM, PX_PER_MM = 7.5, 6


def reach_px(intensity):
    return max(2, round(MAX_MM * PX_PER_MM * max(0, min(100, intensity)) / 100))


def _stops(peak, cls, inner=0.0):
    out = []
    if inner > 0:
        out.append(f'<stop offset="0" stop-opacity="0" {cls}/>')
        out.append(f'<stop offset="{inner - 0.0001:.4f}" stop-opacity="0" {cls}/>')
    for t, a in FALLOFF:
        out.append(f'<stop offset="{inner + (1 - inner) * t:.4f}" stop-opacity="{peak * a:.3f}" {cls}/>')
    return ''.join(out)


def bleed(R, S, glow, y0, prefix='shadow'):
    """The shadow-* pieces (Plasma draws them outside the frame) and their hints, from y0 down.
    R: the frame's corner radius, S: the reach in px. Returns (defs, parts, bottom)."""
    if not glow or S <= 0:
        return [], [], y0
    g = max(-100, min(100, glow)) / 100
    if g > 0:
        peak, cls = .35 + .65 * g, 'class="ColorScheme-Highlight" style="stop-color:currentColor"'
    else:
        peak, cls = .15 + .55 * -g, 'stop-color="#000000"'
    T, C = S + R, 32
    defs, parts = [], []
    x = 0
    for name, (x1, y1, x2, y2), (w, h), (rx, ry, rw, rh) in (
            ('top', (0, S, 0, 0), (C, T), (0, 0, C, S)), ('bottom', (0, R, 0, T), (C, T), (0, R, C, S)),
            ('left', (S, 0, 0, 0), (T, C), (0, 0, S, C)), ('right', (R, 0, T, 0), (T, C), (R, 0, S, C))):
        gid = f'g-{prefix}-{name}'
        defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">'
                    + _stops(peak, cls) + '</linearGradient>')
        parts.append(f'<g id="{prefix}-{name}" transform="translate({x},{y0})">'
                     f'<rect x="0" y="0" width="{w}" height="{h}" style="fill:#000000;fill-opacity:0.004"/>'
                     f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" style="fill:url(#{gid})"/></g>')
        x += max(w, T) + 6
    x = 0
    for name, (cx, cy) in (('topleft', (T, T)), ('topright', (0, T)), ('bottomleft', (T, 0)), ('bottomright', (0, 0))):
        gid = f'g-{prefix}-{name}'
        defs.append(f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{T}">'
                    + _stops(peak, cls, R / T) + '</radialGradient>')
        parts.append(f'<g id="{prefix}-{name}" transform="translate({x},{y0 + T + 6})">'
                     f'<rect x="0" y="0" width="{T}" height="{T}" style="fill:#000000;fill-opacity:0.004"/>'
                     f'<rect x="0" y="0" width="{T}" height="{T}" style="fill:url(#{gid})"/></g>')
        x += T + 6
    hy = y0 + 2 * T + 14
    for i, (name, w, h) in enumerate((('top', 2, S), ('bottom', 2, S), ('left', S, 2), ('right', S, 2))):
        parts.append(f'<rect id="{prefix}-hint-{name}-margin" x="{i * (S + 4)}" y="{hy}" width="{w}" height="{h}" style="fill:none"/>')
    return defs, parts, hy + S + 4


def _glow_layers(r, where, strength_scale=1.0):
    """Stacked semi-transparent bands = a vector glow (QtSvg has no blur). where: 'all' or 'top'."""
    g = r['glow']
    k = abs(g) / 50 * strength_scale            # 1.0 at the default (50)
    if not k:
        return []
    if g >= 0:
        cls = dict(cls='ColorScheme-Highlight')
        bands = [(1.0, .9, .85), (2.2, 2.4, .30), (3.6, 4.4, .12)]
    else:
        cls = dict(colour='#000000')
        bands = [(1.0, 1.2, .55), (2.4, 3.0, .22)]
    kind = 'top' if where == 'top' else 'band'
    return [(kind, at, t, dict(**cls, o=min(1, o * k))) for at, t, o in bands]


def frame_svg(st, r, alpha, glow_where, hint, edge=True, fade=1.0, bleed_glow=None, reach=0, radius=None):
    """fade (0 … 1): outline strength – the panels' see-through fades it with the background.
    bleed_glow/reach: the light bleeding outside the frame (see bleed()); None = the old inner bands (glow_where)."""
    R = st.get('radius', 12) if radius is None else max(0, int(radius))
    B = max(R, 14)
    layers = [('fill', dict(cls='ColorScheme-Background', o=alpha))]
    if edge and fade > 0:
        layers.append(('band', .5, st.get('line', 1.0), dict(cls='ColorScheme-Text', o=.16 * fade)))
    if bleed_glow is None and fade > 0:
        layers += _glow_layers(r, glow_where, fade)
    parts = frame(R, B, layers)
    hy = B * 2 + 24 + 3 * 20 + 10
    parts += hints(hy, hint)
    defs, sp, bottom = bleed(R, reach, bleed_glow, hy + 20) if bleed_glow is not None else ([], [], hy)
    w = max(200, 2 * B + 24 + 40, 4 * (reach + R + 6) + 40)
    body = ('<defs>' + ''.join(defs) + '</defs>' if defs else '') + '\n'.join(parts + sp)
    return doc(body, w, max(220, bottom + 10))


def line_svg():
    return doc('<g id="horizontal-line">' + rect(0, 0, 32, 1, cls='ColorScheme-Text', o=.16) + '</g>'
               '<g id="vertical-line">' + rect(40, 0, 1, 32, cls='ColorScheme-Text', o=.16) + '</g>', 80, 40)


def files(st, r, transparency=20, tasks_svg=None, panels=None, intensity=None, radius=None):
    """transparency = see-through of pop-ups, menus and cards in % (0 solid … 100): 1 - t/200 opacity (at least .6).
    panels = see-through of the top bar and the dock in % (0 … 100, no minimum: 100 = no background at all; the
    outline and the glow fade with it). panels=None → the old rule: bars follow transparency (at least .35).
    widgets/ is what Plasma uses for Translucent panels; solid/widgets/panel-background.svg (fully opaque) for Opaque."""
    if panels is None:
        a_bar, fade = max(.35, 1 - transparency / 100), 1.0
    else:
        p = min(100, max(0, panels))
        a_bar = fade = 1 - p / 100
    a_pop = max(.6, 1 - transparency / 200)
    # colour-maker 3: the panels' glow bleeds outwards (intensity → reach); pop-ups get a soft black shadow
    g, S = r['glow'], reach_px(st.get('intensity_default', 35) if intensity is None else intensity)
    out = {
        'widgets/panel-background.svg': frame_svg(st, r, a_bar, 'all', HINTS['panel'], fade=fade, bleed_glow=g, reach=S, radius=radius),
        'solid/widgets/panel-background.svg': frame_svg(st, r, 1.0, 'all', HINTS['panel'], bleed_glow=g, reach=S, radius=radius),
        'dialogs/background.svg': frame_svg(st, r, a_pop, 'top', HINTS['dialog'], bleed_glow=-40, reach=14),
        'widgets/background.svg': frame_svg(st, r, a_pop, None, HINTS['dialog']),
        'widgets/tooltip.svg': frame_svg(st, r, 1.0, None, HINTS['tooltip']),
        'widgets/line.svg': line_svg(),
    }
    if tasks_svg:
        out['widgets/tasks.svg'] = tasks_svg
    return out


def metadata(tid, name, version='1.0'):
    return json.dumps({'KPlugin': {'Id': tid, 'Name': name, 'Description': f'{name} – Plasma style made with KDE-Themery',
                                   'Authors': [{'Name': 'Markus'}], 'Version': version, 'License': 'LicenseRef-TBD',
                                   'Website': 'https://github.com/Markus-Peter/themes'},
                       'X-Plasma-API-Minimum-Version': '6.0'}, indent=2)

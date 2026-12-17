"""Plasma style (bars, dock, pop-ups, tooltips, separators, task halo) – colours live from the colour scheme,
glow/shadow and transparency baked from the style settings and the sliders."""
import json
from .svgframe import doc, frame, hints, rect

HINTS = {'panel': {'top': 4, 'bottom': 4, 'left': 8, 'right': 8}, 'dialog': {'top': 10, 'bottom': 10, 'left': 10, 'right': 10},
         'tooltip': {'top': 6, 'bottom': 6, 'left': 8, 'right': 8}}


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


def frame_svg(st, r, alpha, glow_where, hint, edge=True, fade=1.0):
    """fade (0 … 1): outline and glow strength – the panels' see-through fades them with the background."""
    R, B = st.get('radius', 12), max(st.get('radius', 12), 14)
    layers = [('fill', dict(cls='ColorScheme-Background', o=alpha))]
    if edge and fade > 0:
        layers.append(('band', .5, st.get('line', 1.0), dict(cls='ColorScheme-Text', o=.16 * fade)))
    if fade > 0:
        layers += _glow_layers(r, glow_where, fade)
    parts = frame(R, B, layers)
    parts += hints(B * 2 + 24 + 3 * 20 + 10, hint)
    return doc('\n'.join(parts), 200, 220)


def line_svg():
    return doc('<g id="horizontal-line">' + rect(0, 0, 32, 1, cls='ColorScheme-Text', o=.16) + '</g>'
               '<g id="vertical-line">' + rect(40, 0, 1, 32, cls='ColorScheme-Text', o=.16) + '</g>', 80, 40)


def files(st, r, transparency=20, tasks_svg=None, panels=None):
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
    out = {
        'widgets/panel-background.svg': frame_svg(st, r, a_bar, 'all', HINTS['panel'], fade=fade),
        'solid/widgets/panel-background.svg': frame_svg(st, r, 1.0, 'all', HINTS['panel']),
        'dialogs/background.svg': frame_svg(st, r, a_pop, 'top', HINTS['dialog']),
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

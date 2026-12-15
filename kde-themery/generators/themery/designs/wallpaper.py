"""Wallpaper designs as SVG – one design, any preset colours. Ported from the Supernova review page.

draw(kind, surface, accent, light, nebula=0.0, bright=10) -> SVG text in a 1600×900 box.
Rendered with rsvg-convert (it knows feTurbulence and blur, which KDE's QtSvg does not)."""
import math

from themekit.roles import hx, mix, toh


class Rnd:
    def __init__(self, seed):
        self.s = seed

    def __call__(self):
        self.s = (self.s * 16807) % 2147483647
        return self.s / 2147483647


def partner(h):
    """The neighbouring hue for the second nebula cloud (warm accents step back, others step forward)."""
    r, g, b = (v / 255 for v in hx(h))
    M, m = max(r, g, b), min(r, g, b); l = (M + m) / 2
    if M == m:
        return h
    d = M - m; sat = d / (2 - M - m) if l > .5 else d / (M + m)
    H = ((g - b) / d + (6 if g < b else 0)) if M == r else ((b - r) / d + 2) if M == g else ((r - g) / d + 4)
    H *= 60; H = (H - 40 + 360 if H < 60 else H + 40) % 360
    C = (1 - abs(2 * l - 1)) * sat; X = C * (1 - abs((H / 60) % 2 - 1)); o = l - C / 2
    a, bb, c = [(C, X, 0), (X, C, 0), (0, C, X), (0, X, C), (X, 0, C), (C, 0, X)][int(H // 60) % 6]
    return toh([(a + o) * 255, (bb + o) * 255, (c + o) * 255])


def _nebula(acc, light, k):
    if not k:
        return ''
    def one(c, seed, fx, fy, amp, ox):
        r, g, b = (f'{v / 255:.3f}' for v in hx(c))
        return (f'<filter id="n{seed}" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" '
                f'baseFrequency="{fx} {fy}" numOctaves="5" seed="{seed}"/><feColorMatrix type="matrix" '
                f'values="0 0 0 0 {r}  0 0 0 0 {g}  0 0 0 0 {b}  {amp} 0 0 0 {ox}"/></filter>')
    a1, o1 = (2.2, -1.05) if light else (2.6, -1.12)
    return (f'<defs>{one(acc, 7, .0018, .0032, a1, o1)}{one(partner(acc), 23, .0026, .0021, a1, o1 - .04)}'
            '<radialGradient id="nm" cx="66%" cy="48%" r="62%"><stop offset="0" stop-color="#fff" stop-opacity="1"/>'
            '<stop offset=".55" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
            '</radialGradient><mask id="m"><rect width="1600" height="900" fill="url(#nm)"/></mask></defs>'
            f'<g mask="url(#m)" opacity="{k * (.55 if light else .75):.2f}"><rect width="1600" height="900" filter="url(#n7)"/>'
            '<rect width="1600" height="900" filter="url(#n23)" opacity=".8"/></g>')


def _stars(rnd, n, col, light):
    g = ''
    for _ in range(n):
        x, y, r, o = rnd() * 1600, rnd() * 900, .5 + rnd() * 1.3, (.15 + rnd() * .55) * (.6 if light else 1)
        g += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{col}" opacity="{o:.2f}"/>'
    return g


BRIGHT = [(180, 140), (420, 620), (690, 90), (1440, 170), (1510, 700), (300, 380), (880, 760), (1290, 560), (1560, 420), (90, 820)]


def _bright(col, light, n):
    g = ''
    for i, (x, y) in enumerate(BRIGHT[:n]):
        r = 1.6 + (i % 3) * .5
        g += (f'<circle cx="{x}" cy="{y}" r="{r * 3.2}" fill="{col}" opacity="{.12 if light else .18}" filter="url(#s)"/>'
              f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}" opacity="{.7 if light else .95}"/>')
        if i % 3 == 0:
            g += (f'<path d="M{x - r * 5} {y}H{x + r * 5}M{x} {y - r * 5}V{y + r * 5}" stroke="{col}" stroke-width=".8" '
                  f'opacity="{.35 if light else .5}"/>')
    return g


def draw(kind, surface, accent, light, nebula=0.0, bright=10, view=(0, 0, 1600, 900)):
    """surface: the preset's surface colour (dark) or the desktop colour (light)."""
    rnd = Rnd(29)
    bg = surface if light else mix(surface, '#000000', .45)
    line = '#00000030' if light else '#FFFFFF30'
    acc = mix(accent, '#000000', .1) if light else accent
    core = mix(accent, '#FFFFFF', .35) if light else mix(accent, '#FFFFFF', .75)
    sc = '#1A1C22' if light else '#FFFFFF'
    cx, cy = 1060, 430
    defs = (f'<defs><radialGradient id="r" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="{core}" '
            f'stop-opacity="{.55 if light else .9}"/><stop offset=".12" stop-color="{acc}" stop-opacity="{.32 if light else .55}"/>'
            f'<stop offset=".45" stop-color="{acc}" stop-opacity="{.1 if light else .16}"/><stop offset="1" stop-color="{acc}" '
            'stop-opacity="0"/></radialGradient><filter id="b"><feGaussianBlur stdDeviation="7"/></filter>'
            '<filter id="s"><feGaussianBlur stdDeviation="2"/></filter></defs>')
    g = _nebula(acc, light, nebula) + _stars(rnd, 140, sc, light) + _bright(sc, light, bright)
    g += f'<circle cx="{cx}" cy="{cy}" r="460" fill="url(#r)"/>'
    if kind == 'shockwave':
        for i, r in enumerate((70, 140, 230, 340, 470, 620)):
            o, e, hi = 1 - i / 7, 1 + i * .035, i == 2
            if hi:
                g += f'<ellipse cx="{cx}" cy="{cy}" rx="{r * e}" ry="{r}" fill="none" stroke="{acc}" stroke-width="12" opacity=".35" filter="url(#b)"/>'
            g += (f'<ellipse cx="{cx}" cy="{cy}" rx="{r * e}" ry="{r}" fill="none" stroke="{acc if hi or i < 2 else line}" '
                  f'stroke-width="{2.2 if hi else 1.3}" opacity="{1 if hi else o:.2f}"{" stroke-dasharray=\"3 9\"" if i > 3 else ""}/>')
        g += (f'<circle cx="{cx}" cy="{cy}" r="9" fill="{core}" filter="url(#s)"/>'
              f'<circle cx="{cx}" cy="{cy}" r="3.5" fill="{acc if light else "#FFFFFF"}"/>')
    elif kind == 'hills':
        return _hills(surface, accent, light, view)
    else:
        raise ValueError(f'unknown wallpaper kind {kind!r}')
    x, y, w, h = view
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w}" height="{h}">{defs}'
            f'<rect width="1600" height="900" fill="{bg}"/>{g}</svg>')


def _ridge(rnd, base, amp, waves):
    """A soft hill line across 1600 px: a sum of a few sines, as a closed path down to the bottom."""
    ph = [rnd() * 6.28 for _ in waves]
    pts = []
    for i in range(0, 161):
        x = i * 10
        y = base + sum(a * amp * math.sin(x / 1600 * 6.28 * f + p) for (f, a), p in zip(waves, ph))
        pts.append(f'{x},{y:.1f}')
    return 'M0,900 L' + ' L'.join(pts) + ' L1600,900 Z'


def _hills(surface, accent, light, view):
    """Layered hills under a low sun (light) or moon (dark), mist between the layers. Calm and natural."""
    rnd = Rnd(11)
    if light:
        top, horizon = surface, mix(surface, accent, .22)
        far, near = mix(surface, accent, .30), mix(accent, '#2A2A26', .35)
        sun, mist = mix(accent, '#FFFFFF', .25), '#FFFFFF'
    else:
        top, horizon = mix(surface, '#000000', .45), mix(surface, accent, .28)
        far, near = mix(surface, accent, .30), mix(surface, '#000000', .35)
        sun, mist = mix(accent, '#FFFFFF', .7), mix(accent, '#FFFFFF', .5)
    g = (f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/>'
         f'<stop offset=".62" stop-color="{horizon}"/><stop offset="1" stop-color="{horizon}"/></linearGradient>'
         f'<radialGradient id="sun" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="{sun}" stop-opacity=".55"/>'
         f'<stop offset=".25" stop-color="{sun}" stop-opacity=".18"/><stop offset="1" stop-color="{sun}" stop-opacity="0"/></radialGradient>'
         f'<linearGradient id="mist" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{mist}" stop-opacity="0"/>'
         f'<stop offset=".5" stop-color="{mist}" stop-opacity="{.22 if light else .10}"/><stop offset="1" stop-color="{mist}" stop-opacity="0"/>'
         '</linearGradient><filter id="soft"><feGaussianBlur stdDeviation="1.2"/></filter></defs>'
         '<rect width="1600" height="900" fill="url(#sky)"/>')
    if not light:
        g += _stars(rnd, 90, '#FFFFFF', False).replace('opacity="', 'opacity=".6" data-o="')
    g += f'<circle cx="1060" cy="360" r="420" fill="url(#sun)"/><circle cx="1060" cy="360" r="46" fill="{sun}" opacity="{.6 if light else .9}"/>'
    layers = [(470, 60, ((1, .5), (2.3, .3), (5, .12))), (545, 55, ((1.4, .5), (3, .3), (7, .1))),
              (620, 50, ((.8, .5), (2.7, .35), (6, .12))), (705, 45, ((1.2, .5), (3.6, .3), (8, .1))),
              (790, 40, ((1.6, .5), (4, .3), (9, .1)))]
    for i, (base, amp, waves) in enumerate(layers):
        col = mix(far, near, i / (len(layers) - 1))
        g += f'<path d="{_ridge(rnd, base, amp, waves)}" fill="{col}" filter="url(#soft)"/>'
        if i < len(layers) - 1:
            g += f'<rect x="0" y="{base - 70}" width="1600" height="200" fill="url(#mist)"/>'
    x, y, w, h = view
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w}" height="{h}">{g}</svg>')

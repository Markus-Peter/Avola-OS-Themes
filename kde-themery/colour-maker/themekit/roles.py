"""Colour roles: one preset (six colours) -> every role a part needs. Rules: claude/gladsheim-colour-roles-spec.md."""


def hx(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def toh(a):
    return '#' + ''.join('%02X' % max(0, min(255, round(v))) for v in a)


def lum(h):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in hx(h))
    return .2126 * r + .7152 * g + .0722 * b


def contrast(a, b):
    x, y = lum(a), lum(b)
    return (max(x, y) + .05) / (min(x, y) + .05)


def mix(a, b, t):
    return toh([u + (v - u) * t for u, v in zip(hx(a), hx(b))])


def fit(c, bg, minimum=3.0):
    """Lighten (dark bg) or darken (light bg) in small steps until c reaches `minimum` contrast against bg."""
    toward = '#000000' if lum(bg) > .35 else '#FFFFFF'
    for _ in range(40):
        if contrast(c, bg) >= minimum:
            break
        c = mix(c, toward, .06)
    return c


def rgba(h, a):
    r, g, b = hx(h)
    return 'rgba(%d,%d,%d,%.3f)' % (r, g, b, a)


def roles(p, glow=50):
    """p: {s,t,l,a,w,e} (surface/window, text, line, accent, warning, error); glow: -100 (shadow) .. 100 (glow)."""
    S, T, L = p['s'].upper(), p['t'].upper(), p['l'].upper()
    light = lum(S) > .35
    r = {'light': light, 'window': S, 'text': T, 'border': L}
    if light:
        r.update(desktop=mix(S, L, .6), field=mix(S, L, .25), bar=S, card=S)
    else:
        r.update(desktop=mix(S, '#000000', .38), field=mix(S, '#000000', .2), bar=mix(S, '#FFFFFF', .05),
                 card=mix(S, '#FFFFFF', .07))
    for k in ('desktop', 'bar', 'card', 'field'):       # a theme colour may set these itself (Supernova Black, Markus 23 Dec)
        if p.get(k):
            r[k] = p[k].upper()
    r['dim'] = mix(T, S, .45 if light else .42)
    r['hairline'] = mix(L, S, .45)
    a = p['a'].upper()
    if light and a == '#FFFFFF':
        a = '#1A1A1C'
    r['accent'] = fit(a, S, 3)
    r['accentText'] = fit(a, S, 4.5)
    r['onAccent'] = '#0A0A0A' if contrast('#000000', r['accent']) > contrast('#FFFFFF', r['accent']) else '#FFFFFF'
    r['warning'] = fit(p.get('w', '#F6C453'), S, 3)
    r['error'] = fit(p.get('e', '#E07A5F'), S, 3)
    r['positive'] = fit('#7FB38A', S, 3)
    g = max(-100, min(100, glow))
    r['glow'] = g
    # glow colour + strength (0..1); negative = a soft dark shadow instead
    if g >= 0:
        r['glowColour'], r['glowStrength'] = r['accent'], g / 100 * (.45 if light else .72)
    else:
        r['glowColour'], r['glowStrength'] = '#000000', -g / 100 * (.35 if light else .85)
    r['selection'] = mix(r['field'], r['accent'], .22)
    r['hover'] = mix(r['field'], r['accent'], .10)
    return r

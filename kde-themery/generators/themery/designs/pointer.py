"""Pointer designs as SVG (24-unit grid, viewBox -1 -1 26 26). Ported from the Supernova review page.

style 'line': a body in the window colour, an accent outline, and (contrast='outside') a thin line around the
outside – black on dark, white on light (contrast_colour 'match') or the other way round ('invert')."""
import math

ARROW = 'M5 2.8v16.4l4.1-3.9 2.7 6.1 2.6-1.1-2.7-6h5.7z'
# arrow shapes (theme.json style.pointer.shape) – Markus 20 Dec 2026 asked for options
ARROWS = {
    'classic': ARROW,                                                   # with the tail (today's)
    'slim': 'M5 2.8v15.6l4.6-4.2h6.6z',                                 # a clean triangle, no tail
    'round': 'M5.6 3.4c-.4-.3-.9 0-.9.5v14.4c0 .5.6.8 1 .4l3.7-3.4 6.1-.2c.5 0 .7-.6.3-.9z',   # soft corners
    'wing': 'M5 2.8 L6.4 19.6 L9.6 14.6 L16.2 14 Z',                    # narrow, swept like a wing / comet
}
HAND = ('M9.5 13.5V4.6a1.5 1.5 0 0 1 3 0V10a1.5 1.5 0 0 1 3 0v.6a1.5 1.5 0 0 1 3 0v.8a1.4 1.4 0 0 1 2.8 0V15c0 3.5-2.4 6.2-6 '
        '6.2h-1.6c-2.1 0-3.5-.8-4.7-2.4L5 14.9a1.5 1.5 0 0 1 2.3-1.9z')
IBEAM = 'M9 3.5h2.2c.5 0 .8.3.8.8v15.4c0 .5-.3.8-.8.8H9M15 3.5h-2.2c-.5 0-.8.3-.8.8v15.4c0 .5.3.8.8.8H15M10.5 12h3'
NOTALLOWED = 'M12 4.5a7.5 7.5 0 1 1 0 15a7.5 7.5 0 1 1 0-15zM6.8 17.2L17.2 6.8'
MOVE = 'M12 2.5l3.2 3.7h-2.1v4.7h4.7V8.8l3.7 3.2-3.7 3.2v-2.1h-4.7v4.7h2.1L12 21.5l-3.2-3.7h2.1v-4.7H6.2v2.1L2.5 12l3.7-3.2v2.1h4.7V6.2H8.8z'
RESIZE = 'M4 4h7l-2.6 2.6 9 9L20 13v7h-7l2.6-2.6-9-9L4 11z'
CROSS = 'M12 3v6.5M12 14.5V21M3 12h6.5M14.5 12H21'

# CSS name -> (kind, hot spot on the 24 grid, X11 alias names)
POINTERS = {
    'default': ('normal', (5, 2.8), ['left_ptr', 'arrow', 'top_left_arrow', 'left_arrow']),
    'pointer': ('link', (11, 3.2), ['hand1', 'hand2', 'pointing_hand', 'openhand', 'grab', 'grabbing', 'closedhand', 'dnd-move', 'dnd-none',
                                     '9d800788f1b08800ae810202380a0822', 'e29285e634086352946a0e7090d73106']),
    'text': ('text', (12, 12), ['xterm', 'ibeam', 'vertical-text']),
    'wait': ('wait', (12, 12), ['watch']),
    'progress': ('progress', (4.1, 2.3), ['left_ptr_watch', 'half-busy', '3ecb610c1bf2410f44200f48c40d3599', '00000000000000020006000e7e9ffc3f']),
    'not-allowed': ('not-allowed', (12, 12), ['crossed_circle', 'forbidden', 'no-drop', 'circle', 'dnd-no-drop', 'X_cursor', 'pirate']),
    'all-scroll': ('move', (12, 12), ['fleur', 'move', 'size_all']),
    'nwse-resize': ('resize', (12, 12), ['size_fdiag', 'bd_double_arrow', 'nw-resize', 'se-resize', 'top_left_corner', 'bottom_right_corner',
                                         'c7088f0f3e6c8088236ef8e1e3e70000']),
    'nesw-resize': ('resize-m', (12, 12), ['size_bdiag', 'fd_double_arrow', 'ne-resize', 'sw-resize', 'top_right_corner', 'bottom_left_corner',
                                           'fcf1c3c7cd4491d801f1e1c78f100000']),
    'ew-resize': ('resize-h', (12, 12), ['size_hor', 'sb_h_double_arrow', 'h_double_arrow', 'e-resize', 'w-resize', 'left_side', 'right_side',
                                         'col-resize', 'split_h', '028006030e0e7ebffc7f7070c0600140']),
    'ns-resize': ('resize-v', (12, 12), ['size_ver', 'sb_v_double_arrow', 'v_double_arrow', 'n-resize', 's-resize', 'top_side', 'bottom_side',
                                         'row-resize', 'split_v', '00008160000006810000408080010102']),
    'crosshair': ('cross', (12, 12), ['cross', 'tcross', 'cell', 'color-picker']),
    'help': ('help', (4.1, 2.3), ['question_arrow', 'whats_this', 'left_ptr_help', 'd9ce0ab605698f320427677b458ad60b', '5c6cd98b3f3ebcb1f9c7f1c204630408']),
    'copy': ('copy', (4.1, 2.3), ['dnd-copy', '1081e37283d90000800003c07f3ef6bf', '6407b0e94181790501fd1e167b474872']),
    'alias': ('alias', (4.1, 2.3), ['dnd-link', 'link', '3085a0e285430894940527032f8b26df', '640fb0e74195791501fd1ed57b41487f']),
}
ANIMATED = {'wait', 'progress'}

# Space sets (Markus 20 Dec 2026: "remember Supernova, space-connected shapes"). Each arrow is a list of parts:
# ('shape', path) body + accent outline · ('stroke', path) accent lines · ('dot', cx, cy, r) accent dot ·
# ('spark', cx, cy, r) four-point star. The tip stays at (5, 2.8), the hot spot of every arrow.
SPACE_ARROWS = {
    'starship': [('shape', 'M5.00 2.80L7.95 10.91L6.86 19.62L9.91 15.90L12.62 18.61L14.88 17.31L13.89 13.60L18.64 12.82L10.55 9.41Z'), ('stroke', 'M7.00 6.26L11.75 14.49')],
    'dart': [('shape', 'M5.00 2.80L9.77 20.26L11.30 13.71L17.73 15.66Z'), ('stroke', 'M6.75 5.83L11.30 13.71')],
    'comet': [('stroke', 'M9.2 7.3L19.6 15.8M8.2 8.9l8.2 9.8M10.6 6.6l9.6 5'), ('dot', 7.1, 5.3, 2.7)],
    'rocket': [('shape', 'M5 2.8c3.6.4 6.6 2.6 8.4 5.9l2.4 2.4-2.1.6-1.6 1.6-.6 2.1-2.4-2.4C5.8 11.2 4.4 6.4 5 2.8z'),
               ('shape', 'M12.4 12.6l4.4 1.2-1.8 1.8zM12.6 12.4l1.2 4.4 1.8-1.8z'), ('dot', 8.2, 6.2, 1.1)],
    'wing': [('shape', 'M5 2.8 L6.4 19.6 L9.6 14.6 L16.2 14 Z')],
    'constellation': [('stroke', 'M5 2.8L9.6 16.4M5 2.8l11.4 9.6M9.6 16.4l6.8-4'), ('spark', 5, 2.8, 2.4), ('spark', 9.6, 16.4, 2.0),
                      ('spark', 16.4, 12.4, 2.0)],
}
EARTH_BUSY = ('ripple', 'snowflake', 'leaf', 'firefly')

# Earth sets (Midgard, Markus 20 Dec 2026): tip at (5, 2.8) like every arrow.
SPACE_ARROWS.update({
    'leaf': [('shape', 'M5.00 2.80L4.49 4.10L4.29 5.23L4.21 6.28L4.25 7.27L4.39 8.20L4.62 9.08L4.94 9.91L5.33 10.69L5.80 11.43L6.34 12.13L6.93 12.80L7.58 13.44L8.27 14.05L9.00 14.64L9.76 15.21L10.54 15.77L11.34 16.32L12.14 16.86L12.95 17.41L13.75 17.96L13.68 16.99L13.61 16.02L13.54 15.05L13.46 14.08L13.37 13.12L13.25 12.18L13.10 11.26L12.92 10.35L12.69 9.47L12.41 8.62L12.07 7.81L11.67 7.03L11.19 6.30L10.63 5.61L9.98 4.97L9.25 4.39L8.41 3.86L7.46 3.40L6.38 3.01Z'), ('stroke', 'M5.60 3.84L14.40 19.89M8.00 8.00L7.59 11.69M10.00 11.46L9.48 14.76M8.00 8.00L11.41 9.49M10.00 11.46L13.12 12.66')],
    'feather': [('shape', 'M5.00 2.80L5.29 6.10L7.09 10.83L9.34 14.73L11.29 16.49L12.63 16.41L12.97 16.21L13.37 15.29L12.72 12.78L10.65 8.78L7.54 4.80Z'), ('stroke', 'M5.30 3.32L15.00 20.12M8.50 8.86L8.02 12.03M10.50 12.33L9.95 15.18M9.50 10.59L11.97 11.48')],
    'flint': [('shape', 'M5.00 2.80L5.85 8.08L6.98 12.63L7.77 16.79L9.67 13.50L13.30 19.37L15.20 18.27L11.93 12.20L15.73 12.19L12.52 9.43L9.15 6.18Z'), ('stroke', 'M6.25 4.97L10.50 12.33M5.85 8.08L8.75 9.30M6.98 12.63L10.25 11.89')],
    'pebble': [('shape', ARROWS['round'])],
})
SPACE_BUSY = ('ringed', 'comet', 'moon', 'pulsar', 'orbits', 'eclipse', 'shockwave', 'forming') + EARTH_BUSY


def svg(kind, accent, dark, body=None, contrast='outside', contrast_colour='match', line=2.0, phase=0.0, shape='classic',
        fill=False, sparkle=False, busy='ring', ct=None, track=None):
    """ct / track: fixed colours for the contrast line and the faint ring track (the pointer template renders with
    key colours: accent #FF0000, body #00FF00, contrast #0000FF, track black – see parts.kit_extras.pointer_template)."""
    arrow = ARROWS.get(shape, ARROW)
    sname = shape
    A = '#4A4E57' if accent.upper() == '#FFFFFF' and not dark and ct is None else accent
    body = body or ('#18181B' if dark else '#FFFFFF')
    t = 1.1
    ct = ct or (('#000000' if dark else '#FFFFFF') if contrast_colour == 'match' else ('#FFFFFF' if dark else '#000000'))
    out = contrast in ('outside', 'both')
    track = track or ('#ffffff26' if dark else '#0000001c')

    def ring(cx, cy, r, w):
        dash = 2 * math.pi * r * .3
        return ((f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{ct}" stroke-width="{w + 2 * t}"/>' if out else '')
                + f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{body}" stroke-width="{w}"/>'
                + f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{track}" stroke-width="{w}"/>'
                + f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{A}" stroke-width="{w}" stroke-linecap="round" '
                  f'stroke-dasharray="{dash:.2f} 99" transform="rotate({-60 + phase * 360:.1f} {cx} {cy})"/>')

    def shape(d, tf=''):
        g = (f'<path d="{d}" fill="none" stroke="{ct}" stroke-width="{line + 2 * t}" stroke-linejoin="round"/>' if out else '')
        g += f'<path d="{d}" fill="{A if fill else body}"/><path d="{d}" fill="none" stroke="{A}" stroke-width="{line}" stroke-linejoin="round"/>'
        return f'<g transform="{tf}">{g}</g>' if tf else g

    def star(cx, cy, r):           # a small four-point sparkle (the Supernova touch)
        p = f'M{cx} {cy - r}Q{cx + r * .18} {cy - r * .18} {cx + r} {cy}Q{cx + r * .18} {cy + r * .18} {cx} {cy + r}Q{cx - r * .18} {cy + r * .18} {cx - r} {cy}Q{cx - r * .18} {cy - r * .18} {cx} {cy - r}Z'
        return (f'<path d="{p}" fill="{ct}" stroke="{ct}" stroke-width="{2 * t}" stroke-linejoin="round"/>' if out else '') + f'<path d="{p}" fill="{A}"/>'

    def strokes(d, cap='round'):
        return ((f'<path d="{d}" fill="none" stroke="{ct}" stroke-width="{line + 2 * t + .6}" stroke-linecap="{cap}" stroke-linejoin="round"/>'
                 if out else '')
                + f'<path d="{d}" fill="none" stroke="{A}" stroke-width="{line}" stroke-linecap="{cap}" stroke-linejoin="round"/>')

    def badge(sym):
        cx, cy, r = 17.6, 17.6, 4.6
        g = (f'<circle cx="{cx}" cy="{cy}" r="{r + t}" fill="{ct}"/>' if out else '')
        g += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{body}" stroke="{A}" stroke-width="1.4"/>'
        p = {'+': f'M{cx - 2.2} {cy}H{cx + 2.2}M{cx} {cy - 2.2}V{cy + 2.2}',
             '↗': f'M{cx - 1.9} {cy + 1.9}L{cx + 1.9} {cy - 1.9}M{cx - .6} {cy - 1.9}H{cx + 1.9}V{cy + .6}',
             '?': f'M{cx - 1.6} {cy - 1.1}a1.6 1.6 0 1 1 2.2 1.5c-.5.2-.6.5-.6 1M{cx} {cy + 2.4}v.05'}[sym]
        return g + f'<path d="{p}" fill="none" stroke="{A}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>'

    def spark(cx, cy, r):
        q = r * .2
        p = (f'M{cx} {cy - r}Q{cx + q} {cy - q} {cx + r} {cy}Q{cx + q} {cy + q} {cx} {cy + r}'
             f'Q{cx - q} {cy + q} {cx - r} {cy}Q{cx - q} {cy - q} {cx} {cy - r}Z')
        return (f'<path d="{p}" fill="{ct}" stroke="{ct}" stroke-width="{2 * t}" stroke-linejoin="round"/>' if out else '') + f'<path d="{p}" fill="{A}"/>'

    def dot(cx, cy, r, colour=None):
        return ((f'<circle cx="{cx}" cy="{cy}" r="{r + t}" fill="{ct}"/>' if out else '')
                + f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r}" fill="{colour or A}"/>')

    def space_arrow(tf=''):
        g = ''
        for part in SPACE_ARROWS[sname]:
            g += {'shape': lambda: shape_d(part[1]), 'stroke': lambda: strokes(part[1]),
                  'dot': lambda: dot(*part[1:]), 'spark': lambda: spark(*part[1:])}[part[0]]()
        return f'<g transform="{tf}">{g}</g>' if tf else g

    def shape_d(d):
        return shape(d)

    def busy_g(cx, cy, r, w):
        if busy == 'ring' or busy not in SPACE_BUSY:
            return ring(cx, cy, r, w)
        a = phase * 2 * math.pi - math.pi / 2
        if busy == 'ringed':            # a planet with a tilted ring, a moon going round
            g = dot(cx, cy, r * .5, body) + f'<circle cx="{cx}" cy="{cy}" r="{r * .5}" fill="none" stroke="{A}" stroke-width="{w * .55}"/>'
            g += (f'<ellipse cx="{cx}" cy="{cy}" rx="{r * 1.05}" ry="{r * .38}" fill="none" stroke="{ct}" stroke-width="{w * .5 + 2 * t}" transform="rotate(-20 {cx} {cy})" opacity=".9"/>' if out else '')
            g += f'<ellipse cx="{cx}" cy="{cy}" rx="{r * 1.05}" ry="{r * .38}" fill="none" stroke="{A}" stroke-width="{w * .5}" transform="rotate(-20 {cx} {cy})"/>'
            mx, my = r * 1.05 * math.cos(a), r * .38 * math.sin(a); rot = math.radians(-20)
            return g + dot(cx + mx * math.cos(rot) - my * math.sin(rot), cy + mx * math.sin(rot) + my * math.cos(rot), w * .55)
        if busy == 'comet':             # a faint orbit, a comet with a tail going round
            g = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{track}" stroke-width="{w * .6}"/>'
            tail = 2 * math.pi * r * .32
            g += (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{ct}" stroke-width="{w + 2 * t}" stroke-linecap="round" '
                  f'stroke-dasharray="{tail:.2f} 99" transform="rotate({math.degrees(a) - 115:.1f} {cx} {cy})"/>' if out else '')
            g += (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{A}" stroke-width="{w * .7}" stroke-linecap="round" opacity=".6" '
                  f'stroke-dasharray="{tail:.2f} 99" transform="rotate({math.degrees(a) - 115:.1f} {cx} {cy})"/>')
            return g + dot(cx + r * math.cos(a), cy + r * math.sin(a), w * .8)
        if busy == 'moon':              # a moon whose lit side turns (phases)
            g = dot(cx, cy, r, body) + f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{A}" stroke-width="{w * .45}"/>'
            k = math.cos(phase * 2 * math.pi)
            sweep = 1 if k > 0 else 0
            g += (f'<path d="M{cx} {cy - r}A{r} {r} 0 0 1 {cx} {cy + r}A{abs(k) * r:.2f} {r} 0 0 {sweep} {cx} {cy - r}Z" fill="{A}"/>')
            return g + f'<circle cx="{cx - r * .35}" cy="{cy - r * .3}" r="{r * .14}" fill="{body}" opacity=".5"/>'
        if busy == 'pulsar':            # a bright core, two beams turning
            g = ''
            for s_ in (1, -1):
                x2, y2 = cx + s_ * r * 1.1 * math.cos(a), cy + s_ * r * 1.1 * math.sin(a)
                g += (f'<path d="M{cx} {cy}L{x2:.2f} {y2:.2f}" stroke="{ct}" stroke-width="{w * .7 + 2 * t}" stroke-linecap="round"/>' if out else '')
                g += f'<path d="M{cx} {cy}L{x2:.2f} {y2:.2f}" stroke="{A}" stroke-width="{w * .7}" stroke-linecap="round"/>'
            g += f'<circle cx="{cx}" cy="{cy}" r="{r * .55}" fill="none" stroke="{track}" stroke-width="{w * .4}"/>'
            return g + dot(cx, cy, w * .9)
        if busy == 'eclipse':           # a dark disc, a bright corona flaring round it (like the Eclipse wallpaper)
            g = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{track}" stroke-width="{w * .5}"/>'
            arc = 2 * math.pi * r * .22
            g += (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{ct}" stroke-width="{w * 1.1 + 2 * t}" stroke-linecap="round" '
                  f'stroke-dasharray="{arc:.2f} 99" transform="rotate({math.degrees(a) - 40:.1f} {cx} {cy})"/>' if out else '')
            g += (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{A}" stroke-width="{w * 1.1}" stroke-linecap="round" '
                  f'stroke-dasharray="{arc:.2f} 99" transform="rotate({math.degrees(a) - 40:.1f} {cx} {cy})"/>')
            return g + dot(cx, cy, r * .72, body)
        if busy == 'shockwave':         # rings running outwards from a star (like the Shockwave wallpaper)
            g = ''
            for i in range(2):            # two thin rings running out and fading, a bright star in the middle
                f_ = (phase + i / 2) % 1
                rr = r * (.35 + .75 * f_); sw = w * (.5 - .22 * f_)
                g += (f'<circle cx="{cx}" cy="{cy}" r="{rr:.2f}" fill="none" stroke="{ct}" stroke-width="{sw + 2 * t:.2f}" opacity="{(1 - f_) * .8:.2f}"/>' if out else '')
                g += f'<circle cx="{cx}" cy="{cy}" r="{rr:.2f}" fill="none" stroke="{A}" stroke-width="{sw:.2f}" opacity="{1 - f_ * .9:.2f}"/>'
            return g + dot(cx, cy, w * .6)
        if busy == 'ripple':            # rings spreading on still water (flattened)
            g = ''
            for i in range(3):
                f_ = (phase + i / 3) % 1; rx, ry = r * (.25 + .85 * f_), r * (.25 + .85 * f_) * .55
                g += (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx:.2f}" ry="{ry:.2f}" fill="none" stroke="{ct}" stroke-width="{w * .45 + 2 * t:.2f}" opacity="{(1 - f_) * .8:.2f}"/>' if out else '')
                g += f'<ellipse cx="{cx}" cy="{cy}" rx="{rx:.2f}" ry="{ry:.2f}" fill="none" stroke="{A}" stroke-width="{w * .45:.2f}" opacity="{1 - f_ * .9:.2f}"/>'
            return g + dot(cx, cy + r * .05, w * .45)
        if busy == 'snowflake':         # a six-armed flake turning slowly
            g = ''; rot = phase * 60
            for k in range(6):
                b = math.radians(k * 60 + rot); x2, y2 = cx + r * math.cos(b), cy + r * math.sin(b)
                bx, by = cx + r * .55 * math.cos(b), cy + r * .55 * math.sin(b)
                d = f'M{cx} {cy}L{x2:.2f} {y2:.2f}'
                for sgn in (1, -1):
                    c2 = math.radians(k * 60 + rot + sgn * 40)
                    d += f'M{bx:.2f} {by:.2f}L{bx + r * .3 * math.cos(c2):.2f} {by + r * .3 * math.sin(c2):.2f}'
                g += (f'<path d="{d}" stroke="{ct}" stroke-width="{w * .45 + 2 * t:.2f}" stroke-linecap="round" fill="none"/>' if out else '')
                g += f'<path d="{d}" stroke="{A}" stroke-width="{w * .45:.2f}" stroke-linecap="round" fill="none"/>'
            return g
        if busy == 'leaf':              # a leaf circling down round a faint ring
            g = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{track}" stroke-width="{w * .5}"/>'
            lx, ly = cx + r * math.cos(a), cy + r * math.sin(a); ang = math.degrees(a) + 90
            lp = f'M{-w * 1.6:.2f} 0Q0 {-w * 1.1:.2f} {w * 1.6:.2f} 0Q0 {w * 1.1:.2f} {-w * 1.6:.2f} 0Z'
            tr = f'translate({lx:.2f} {ly:.2f}) rotate({ang:.1f})'
            return g + (f'<path d="{lp}" transform="{tr}" fill="{ct}" stroke="{ct}" stroke-width="{2 * t}"/>' if out else '') + f'<path d="{lp}" transform="{tr}" fill="{A}"/>'
        if busy == 'firefly':           # a firefly looping a figure eight, glowing on and off
            x_ = cx + r * math.sin(a * 1); y_ = cy + r * .55 * math.sin(a * 2)
            gl = .35 + .65 * (.5 + .5 * math.sin(phase * 4 * math.pi))
            return (f'<circle cx="{x_:.2f}" cy="{y_:.2f}" r="{w * 1.5:.2f}" fill="{A}" opacity="{gl * .3:.2f}"/>' + dot(x_, y_, w * .6 * (.7 + .3 * gl)))
        if busy == 'forming':           # a planet forming: dust bits spiralling in to a growing core
            g = dot(cx, cy, r * (.25 + .25 * phase))
            for i in range(7):
                b = a + i * .9; rr = r * (1 - i * .09)
                g += f'<circle cx="{cx + rr * math.cos(b):.2f}" cy="{cy + rr * math.sin(b):.2f}" r="{w * (.5 - i * .04):.2f}" fill="{A}" opacity="{1 - i * .11:.2f}"/>'
            return g
        # orbits: three moons on one orbit, one bright
        g = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{track}" stroke-width="{w * .5}"/>'
        for i, (sz, op) in enumerate(((1, 1), (.7, .55), (.5, .3))):
            b = a - i * .55
            g += dot(cx + r * math.cos(b), cy + r * math.sin(b), w * .75 * sz) if i == 0 else \
                f'<circle cx="{cx + r * math.cos(b):.2f}" cy="{cy + r * math.sin(b):.2f}" r="{w * .75 * sz}" fill="{A}" opacity="{op}"/>'
        return g

    small = 'translate(0 0) scale(.82)'
    k = {
        'normal': lambda: (space_arrow() if sname in SPACE_ARROWS else shape(arrow)) + (star(17.3, 4.6, 3.2) if sparkle else ''),
        'link': lambda: shape(HAND),
        'text': lambda: strokes(IBEAM),
        'wait': lambda: busy_g(12, 12, 7.5, 2.4),
        'progress': lambda: (space_arrow(small) if sname in SPACE_ARROWS else shape(arrow, small)) + busy_g(17.5, 17.5, 3.8, 1.8),
        'not-allowed': lambda: strokes(NOTALLOWED),
        'move': lambda: shape(MOVE),
        'resize': lambda: shape(RESIZE),
        'resize-m': lambda: shape(RESIZE, 'matrix(-1 0 0 1 24 0)'),
        'resize-h': lambda: shape(RESIZE, 'rotate(-45 12 12)'),
        'resize-v': lambda: shape(RESIZE, 'rotate(45 12 12)'),
        'cross': lambda: strokes(CROSS) + f'<circle cx="12" cy="12" r="1" fill="{A}"/>',
        'help': lambda: (space_arrow(small) if sname in SPACE_ARROWS else shape(arrow, small)) + badge('?'),
        'copy': lambda: (space_arrow(small) if sname in SPACE_ARROWS else shape(arrow, small)) + badge('+'),
        'alias': lambda: (space_arrow(small) if sname in SPACE_ARROWS else shape(arrow, small)) + badge('↗'),
    }[kind]()
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 26 26" width="26" height="26">{k}</svg>'


def hot_px(hot, px):
    """hot spot on the 24 grid → pixels for a px-sized image of the -1..25 box."""
    return round((hot[0] + 1) * px / 26), round((hot[1] + 1) * px / 26)

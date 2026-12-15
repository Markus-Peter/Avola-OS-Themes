"""Pointer designs as SVG (24-unit grid, viewBox -1 -1 26 26). Ported from the Supernova review page.

style 'line': a body in the window colour, an accent outline, and (contrast='outside') a thin line around the
outside – black on dark, white on light (contrast_colour 'match') or the other way round ('invert')."""
import math

ARROW = 'M5 2.8v16.4l4.1-3.9 2.7 6.1 2.6-1.1-2.7-6h5.7z'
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


def svg(kind, accent, dark, body=None, contrast='outside', contrast_colour='match', line=2.0, phase=0.0):
    A = '#4A4E57' if accent.upper() == '#FFFFFF' and not dark else accent
    body = body or ('#18181B' if dark else '#FFFFFF')
    t = 1.1
    ct = ('#000000' if dark else '#FFFFFF') if contrast_colour == 'match' else ('#FFFFFF' if dark else '#000000')
    out = contrast in ('outside', 'both')
    track = '#ffffff26' if dark else '#0000001c'

    def ring(cx, cy, r, w):
        dash = 2 * math.pi * r * .3
        return ((f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{ct}" stroke-width="{w + 2 * t}"/>' if out else '')
                + f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{body}" stroke-width="{w}"/>'
                + f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{track}" stroke-width="{w}"/>'
                + f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{A}" stroke-width="{w}" stroke-linecap="round" '
                  f'stroke-dasharray="{dash:.2f} 99" transform="rotate({-60 + phase * 360:.1f} {cx} {cy})"/>')

    def shape(d, tf=''):
        g = (f'<path d="{d}" fill="none" stroke="{ct}" stroke-width="{line + 2 * t}" stroke-linejoin="round"/>' if out else '')
        g += f'<path d="{d}" fill="{body}"/><path d="{d}" fill="none" stroke="{A}" stroke-width="{line}" stroke-linejoin="round"/>'
        return f'<g transform="{tf}">{g}</g>' if tf else g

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

    small = 'translate(0 0) scale(.82)'
    k = {
        'normal': lambda: shape(ARROW),
        'link': lambda: shape(HAND),
        'text': lambda: strokes(IBEAM),
        'wait': lambda: ring(12, 12, 7.5, 2.4),
        'progress': lambda: shape(ARROW, small) + ring(17.5, 17.5, 3.8, 1.8),
        'not-allowed': lambda: strokes(NOTALLOWED),
        'move': lambda: shape(MOVE),
        'resize': lambda: shape(RESIZE),
        'resize-m': lambda: shape(RESIZE, 'matrix(-1 0 0 1 24 0)'),
        'resize-h': lambda: shape(RESIZE, 'rotate(-45 12 12)'),
        'resize-v': lambda: shape(RESIZE, 'rotate(45 12 12)'),
        'cross': lambda: strokes(CROSS) + f'<circle cx="12" cy="12" r="1" fill="{A}"/>',
        'help': lambda: shape(ARROW, small) + badge('?'),
        'copy': lambda: shape(ARROW, small) + badge('+'),
        'alias': lambda: shape(ARROW, small) + badge('↗'),
    }[kind]()
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 26 26" width="26" height="26">{k}</svg>'


def hot_px(hot, px):
    """hot spot on the 24 grid → pixels for a px-sized image of the -1..25 box."""
    return round((hot[0] + 1) * px / 26), round((hot[1] + 1) * px / 26)

"""Part: app controls (Qt/KDE apps) as Kvantum themes.

Levels (theme.json parts.kvantum):
  std1  – Breeze widget style (KDE built in): nothing to build
  std2  – style "smooth": controls in the palette colours, carved look (bevel, inset fields), the accent
          glows on hover/focus/selection (buttons, fields, tabs, check marks, sliders, scrollbars)
  runes – style "stone": the same with granite surfaces (buttons, tabs, menus, tool bars, tooltips)

Kvantum does not read the KDE colour scheme: colours come from the generated scheme (dist/kde/<Id>.colors),
the accent is baked in, so there is one theme per palette × mode. Every frame is nine vector pieces
(Kvantum naming: <element>-<state>[-top|-bottom|-left|-right|-topleft|…], the centre is the interior).
Granite is embedded once per SVG and reused with <use>; corners take its average colour (QtSvg has
no clipping).

Output: <out>/kvantum/<id>/<id>.kvconfig + <id>.svg → /usr/share/Kvantum/<id>/
Switch: kvantummanager --set <id>  +  kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle kvantum
        (std1: widgetStyle Breeze)
"""
import base64
import json
import shutil

import cv2
import numpy as np

from .. import spec as S
from . import colours as CO
from . import plasma as PL

KIND = "kvantum-theme"
STATES = ('normal', 'focused', 'pressed', 'toggled', 'disabled')
GT = 64          # granite tile px


def hexc(c):
    return '#%02x%02x%02x' % tuple(int(v) for v in c[:3])


def mix(a, b, t):
    a, b = CO.rgb(a), CO.rgb(b)
    return hexc(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))


class Svg:
    """Collects elements laid out on a grid so their bounds never touch."""
    def __init__(self):
        self.parts, self.x, self.y, self.rowh, self.defs = [], 0, 0, 0, ''

    def place(self, w, h):
        if self.x + w > 1600:
            self.x = 0; self.y += self.rowh + 10; self.rowh = 0
        x, y = self.x, self.y; self.x += w + 10; self.rowh = max(self.rowh, h)
        return x, y

    def add(self, eid, body):
        self.parts.append(f'<g id="{eid}">{body}</g>')

    def text(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1600" height="{self.y + self.rowh + 20}">\n'
                f'<defs>{self.defs}</defs>\n' + '\n'.join(self.parts) + '\n</svg>\n')


def R(x, y, w, h, fill, o=1.0):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(w, .01):.2f}" height="{max(h, .01):.2f}" style="fill:{fill};fill-opacity:{o:.3f};stroke:none"/>'


def P_(d, fill, o=1.0):
    return f'<path d="{d}" style="fill:{fill};fill-opacity:{o:.3f};stroke:none"/>'


def G(x, y, w, h):
    return f'<use xlink:href="#granite" transform="translate({x:.2f},{y:.2f}) scale({w / GT:.4f},{h / GT:.4f})"/>'


def quarter(cx, cy, ro, ri, a0):
    """ring sector between radii ri..ro, 90° starting at angle a0 (0=right, 90=down) – as a path."""
    import math
    def pt(r, a):
        return cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
    x1, y1 = pt(ro, a0); x2, y2 = pt(ro, a0 + 90); x3, y3 = pt(ri, a0 + 90); x4, y4 = pt(ri, a0)
    if ri <= 0.01:
        return f'M {cx:.2f},{cy:.2f} L {x1:.2f},{y1:.2f} A {ro:.2f},{ro:.2f} 0 0 1 {x2:.2f},{y2:.2f} Z'
    return (f'M {x1:.2f},{y1:.2f} A {ro:.2f},{ro:.2f} 0 0 1 {x2:.2f},{y2:.2f} L {x3:.2f},{y3:.2f} '
            f'A {ri:.2f},{ri:.2f} 0 0 0 {x4:.2f},{y4:.2f} Z')


def frame(svg, eid, look, f=4, C=24, interior=True):
    """Nine pieces of a rounded box. look: fill (colour or 'granite' + 'avg'), fill_o, outline (colour, o),
    top (colour, o) = upper inner edge, bottom (colour, o) = lower inner edge, glow (colour, strength),
    radius (≤ f)."""
    r = min(look.get('radius', f), f)
    fill, fo = look.get('fill'), look.get('fill_o', 1.0)
    avg = look.get('avg', fill)
    bands = []   # (distance from outer edge, width, colour, opacity, sides)
    if look.get('glow'):
        col, s = look['glow']
        for d_, w, o in ((1.0, 2.0, .45), (.6, 1.2, .9)):
            bands.append((d_, w, col, o * s, 'all'))
    if look.get('outline'):
        bands.append((.5, 1.0, look['outline'][0], look['outline'][1], 'all'))
    if look.get('top'):
        bands.append((1.5, 1.0, look['top'][0], look['top'][1], 'top'))
    if look.get('bottom'):
        bands.append((1.5, 1.0, look['bottom'][0], look['bottom'][1], 'bottom'))

    def surface(x, y, w, h):
        if fill is None:
            return ''
        return G(x, y, w, h) + (R(x, y, w, h, look['tint'][0], look['tint'][1]) if look.get('tint') else '') if fill == 'granite' else R(x, y, w, h, fill, fo)

    pieces = {}
    W = {'left': f, 'center': C, 'right': f}; H = {'top': f, 'center': C, 'bottom': f}
    for vy in ('top', 'center', 'bottom'):
        for vx in ('left', 'center', 'right'):
            w, h = W[vx], H[vy]; x, y = svg.place(w, h); body = ''
            corner = vx != 'center' and vy != 'center'
            if corner:
                a0 = {('left', 'top'): 180, ('right', 'top'): 270, ('right', 'bottom'): 0, ('left', 'bottom'): 90}[(vx, vy)]
                cx = x + (r if vx == 'left' else w - r); cy = y + (r if vy == 'top' else h - r)
                if fill is not None:          # the quarter disc plus the two strips beside it (when r < f)
                    c = avg if fill == 'granite' else fill; oo = 1 if fill == 'granite' else fo
                    body += P_(quarter(cx, cy, r, 0, a0), c, oo)
                    sx = x + r if vx == 'left' else x            # strip beside the quarter, full height
                    body += R(sx, y, w - r, h, c, oo) if w > r else ''
                    qx = x if vx == 'left' else x + w - r        # strip below/above the quarter
                    qy = y + r if vy == 'top' else y
                    body += R(qx, qy, r, h - r, c, oo) if h > r else ''
                for d_, bw, col, o, sides in bands:
                    if sides != 'all' and sides != vy:
                        continue
                    if sides != 'all':
                        continue          # top/bottom inner-edge lines stay on the straight edges
                    body += P_(quarter(cx, cy, r - d_ + bw / 2, max(0, r - d_ - bw / 2), a0), col, o)
            else:
                body += surface(x, y, w, h)
                for d_, bw, col, o, sides in bands:
                    if vx == 'center' and vy == 'center':
                        break
                    if sides != 'all' and sides != vy:
                        continue
                    if vy == 'top' and vx == 'center': body += R(x, y + d_ - bw / 2, w, bw, col, o)
                    elif vy == 'bottom' and vx == 'center': body += R(x, y + h - d_ - bw / 2, w, bw, col, o)
                    elif vx == 'left' and sides == 'all': body += R(x + d_ - bw / 2, y, bw, h, col, o)
                    elif vx == 'right' and sides == 'all': body += R(x + w - d_ - bw / 2, y, bw, h, col, o)
            name = {('center', 'center'): '', ('center', 'top'): '-top', ('center', 'bottom'): '-bottom', ('left', 'center'): '-left',
                    ('right', 'center'): '-right', ('left', 'top'): '-topleft', ('right', 'top'): '-topright',
                    ('left', 'bottom'): '-bottomleft', ('right', 'bottom'): '-bottomright'}[(vx, vy)]
            if name == '' and not interior:
                continue
            pieces[name] = body
    for name, body in pieces.items():
        svg.add(eid + name, body)


def stroke_path(points, col, w, o=1.0):
    d = 'M ' + ' L '.join(f'{x:.2f},{y:.2f}' for x, y in points)
    return f'<path d="{d}" style="fill:none;stroke:{col};stroke-width:{w};stroke-opacity:{o:.3f};stroke-linecap:round;stroke-linejoin:round"/>'


def glyph_el(svg, eid, kind, col, glow=None, size=10):
    x, y = svg.place(size, size); c = size / 2; s = size * .28
    pts = {'down': [(c - s, c - s / 2), (c, c + s / 2), (c + s, c - s / 2)], 'up': [(c - s, c + s / 2), (c, c - s / 2), (c + s, c + s / 2)],
           'left': [(c + s / 2, c - s), (c - s / 2, c), (c + s / 2, c + s)], 'right': [(c - s / 2, c - s), (c + s / 2, c), (c - s / 2, c + s)],
           'plus': None, 'minus': None, 'check': [(c - s, c), (c - s / 3, c + s * .7), (c + s, c - s * .7)],
           'close': None}[kind]
    body = R(x, y, size, size, '#000000', 0)
    def L(points, w, cc, o):
        return stroke_path([(x + px, y + py) for px, py in points], cc, w, o)
    if kind == 'plus': segs = [[(c - s, c), (c + s, c)], [(c, c - s), (c, c + s)]]
    elif kind == 'minus': segs = [[(c - s, c), (c + s, c)]]
    elif kind == 'close': segs = [[(c - s, c - s), (c + s, c + s)], [(c - s, c + s), (c + s, c - s)]]
    else: segs = [pts]
    for seg in segs:
        if glow: body += L(seg, size * .26, glow, .35)
        body += L(seg, size * .12, col, 1.0)
    svg.add(eid, body)


def granite_def(stone, dark, strength):
    col, _ = PL.granite(GT, stone, dark, strength, seed=5)
    a = np.clip(col, 0, 255).astype(np.uint8)[..., ::-1]
    ok, buf = cv2.imencode('.png', a, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    avg = hexc(np.clip(col, 0, 255).reshape(-1, 3).mean(0))
    return (f'<image id="granite" x="0" y="0" width="{GT}" height="{GT}" preserveAspectRatio="none" '
            f'xlink:href="data:image/png;base64,{base64.b64encode(buf.tobytes()).decode()}"/>'), avg


def scheme(cid):
    _, d = CO.parse((S.DIST / 'kde' / f'{cid}.colors').read_text())
    g = lambda sec, k: hexc(CO.rgb(d[sec][k]))
    return {'window': g('Colors:Window', 'BackgroundNormal'), 'window_alt': g('Colors:Window', 'BackgroundAlternate'),
            'view': g('Colors:View', 'BackgroundNormal'), 'view_alt': g('Colors:View', 'BackgroundAlternate'),
            'button': g('Colors:Button', 'BackgroundNormal'), 'text': g('Colors:Window', 'ForegroundNormal'),
            'view_text': g('Colors:View', 'ForegroundNormal'), 'inactive': g('Colors:Window', 'ForegroundInactive'),
            'sel': g('Colors:Selection', 'BackgroundNormal'), 'sel_text': g('Colors:Selection', 'ForegroundNormal'),
            'tooltip': g('Colors:Tooltip', 'BackgroundNormal'), 'tooltip_text': g('Colors:Tooltip', 'ForegroundNormal'),
            'link': g('Colors:View', 'ForegroundLink'), 'visited': g('Colors:View', 'ForegroundVisited'),
            'negative': g('Colors:View', 'ForegroundNegative')}


def build_svg(style, dark, sc, acc, gran):
    svg = Svg(); stone = style == 'stone'
    hi, sh = ('#ffffff', .07 if dark else .55), ('#000000', .45 if dark else .18)
    line = ('#000000', .55 if dark else .22)
    if stone:
        svg.defs, avg = gran
        surf = {'fill': 'granite', 'avg': avg}
    else:
        surf = {'fill': sc['button']}
    tint_hover = (acc, .10); tint_press = ('#000000', .18)
    # ---- buttons (push buttons, tool buttons, combo boxes, spin boxes, header sections)
    for st in STATES:
        lk = dict(surf, outline=line, top=hi, bottom=sh, radius=4)
        if st == 'focused': lk['glow'] = (acc, .8); lk['tint'] = tint_hover
        if st == 'pressed': lk.update(top=('#000000', .35), bottom=('#ffffff', .06 if dark else .4), glow=(acc, 1.0), tint=tint_press)
        if st == 'toggled': lk.update(glow=(acc, 1.0), tint=(acc, .22), top=('#000000', .3))
        if st == 'disabled': lk.update(top=None, bottom=None, tint=(sc['window'], .45)); lk['fill_o'] = .6
        if not stone and st in ('focused', 'pressed', 'toggled'):
            lk['fill'] = mix(sc['button'], acc, {'focused': .08, 'pressed': .14, 'toggled': .22}[st]); lk.pop('tint', None)
        frame(svg, f'button-{st}', lk, f=4)
        frame(svg, f'header-{st}', dict(lk, radius=0), f=3)
    # ---- tabs (selected = toggled: accent groove glowing along the top)
    for st in STATES:
        lk = dict(surf, outline=line, top=hi, radius=4)
        if not stone: lk['fill'] = sc['window_alt'] if st == 'normal' else sc['window']
        if st == 'normal': lk['tint'] = ('#000000', .12) if stone else None
        if st == 'focused': lk['glow'] = (acc, .5)
        if st == 'toggled': lk.update(top=(acc, 1.0), glow=(acc, .7))
        if st == 'disabled': lk['fill_o'] = .6
        frame(svg, f'tab-{st}', lk, f=4)
    frame(svg, 'tabframe-normal', dict(fill=sc['window'], outline=line, top=hi, radius=4), f=4)
    # ---- text fields + views: carved in (dark upper inner edge), accent glow on focus
    for st in ('normal', 'focused', 'disabled'):
        lk = dict(fill=sc['view'], outline=line, top=('#000000', .45 if dark else .2), bottom=('#ffffff', .06 if dark else .5), radius=4)
        if st == 'focused': lk['glow'] = (acc, 1.0)
        if st == 'disabled': lk['fill_o'] = .55
        frame(svg, f'lineedit-{st}', lk, f=4)
    # ---- check boxes and radio buttons: carved boxes, glowing accent mark
    for kind in ('checkbox', 'radio'):
        for mark in ('', '-checked', '-tristate'):
            if kind == 'radio' and mark == '-tristate':
                continue
            for st in ('normal', 'focused', 'pressed', 'disabled'):
                x, y = svg.place(16, 16); r = 3.5 if kind == 'checkbox' else 8
                body = (f'<rect x="{x + .5}" y="{y + .5}" width="15" height="15" rx="{r}" style="fill:{sc["view"]};stroke:{line[0]};stroke-opacity:{line[1]};stroke-width:1"/>'
                        + R(x + 2, y + 1.5, 12, 1, '#000000', .35 if dark else .18))
                if st in ('focused', 'pressed'):
                    body += f'<rect x="{x + 1}" y="{y + 1}" width="14" height="14" rx="{r}" style="fill:none;stroke:{acc};stroke-opacity:.7;stroke-width:1.2"/>'
                o = .45 if st == 'disabled' else 1.0
                if mark == '-checked' and kind == 'checkbox':
                    pts = [(x + 4, y + 8.3), (x + 7, y + 11.2), (x + 12.2, y + 5)]
                    body += stroke_path(pts, acc, 4.2, .3 * o) + stroke_path(pts, mix(acc, '#ffffff', .25), 2.0, o)
                elif mark == '-checked':
                    body += f'<circle cx="{x + 8}" cy="{y + 8}" r="5" style="fill:{acc};fill-opacity:{.3 * o}"/><circle cx="{x + 8}" cy="{y + 8}" r="3.2" style="fill:{mix(acc, "#ffffff", .25)};fill-opacity:{o}"/>'
                elif mark == '-tristate':
                    body += stroke_path([(x + 4.5, y + 8), (x + 11.5, y + 8)], acc, 2.2, o)
                svg.add(f'{kind}{mark}-{st}', body)
    # ---- scroll bars: slim carved pill, accent on hover/drag
    for st in ('normal', 'focused', 'pressed', 'disabled'):
        c = {'normal': mix(sc['window'], sc['text'], .35), 'focused': acc, 'pressed': mix(acc, '#ffffff', .2), 'disabled': mix(sc['window'], sc['text'], .15)}[st]
        frame(svg, f'scrollbarslider-{st}', dict(fill=c, radius=3, glow=(acc, .6) if st == 'pressed' else None), f=3, C=12, interior=True)
    # ---- sliders: carved groove, accent fill (toggled), round handle with a glow on hover
    frame(svg, 'slider-normal', dict(fill=sc['view'], outline=line, top=('#000000', .4 if dark else .2), radius=3), f=3, C=12)
    frame(svg, 'slider-toggled', dict(fill=acc, glow=(acc, .5), radius=3), f=3, C=12)
    frame(svg, 'slider-disabled', dict(fill=sc['window_alt'], outline=line, radius=3), f=3, C=12)
    for st in ('normal', 'focused', 'pressed', 'disabled'):
        x, y = svg.place(18, 18); fillc = sc['button'] if not stone else surf['avg']
        body = ''
        if st in ('focused', 'pressed'): body += f'<circle cx="{x + 9}" cy="{y + 9}" r="9" style="fill:{acc};fill-opacity:.35"/>'
        if stone: body += f'<circle cx="{x + 9}" cy="{y + 9}" r="7" style="fill:{fillc}"/>'
        else: body += f'<circle cx="{x + 9}" cy="{y + 9}" r="7" style="fill:{fillc}"/>'
        body += f'<circle cx="{x + 9}" cy="{y + 9}" r="6.5" style="fill:none;stroke:{acc if st != "disabled" else line[0]};stroke-width:1.5;stroke-opacity:{1 if st != "disabled" else line[1]}"/>'
        svg.add(f'slidercursor-{st}', body)
    # ---- progress bars
    frame(svg, 'progress-normal', dict(fill=sc['view'], outline=line, top=('#000000', .4 if dark else .2), radius=4), f=4)
    frame(svg, 'progress-pattern-normal', dict(fill=acc, glow=(mix(acc, '#ffffff', .3), .6), radius=4), f=4)
    frame(svg, 'progress-pattern-disabled', dict(fill=mix(acc, sc['window'], .6), radius=4), f=4)
    # ---- menus, menu items, menu bar items, tooltips, tool bars, generic frames, group boxes
    menu = dict(surf, outline=line, top=(acc, .9), radius=5) if stone else dict(fill=sc['window'], outline=line, top=(acc, .9), radius=5)
    frame(svg, 'menu-normal', menu, f=5)
    for st in ('focused', 'pressed', 'toggled'):
        frame(svg, f'menuitem-{st}', dict(fill=sc['sel'], glow=(mix(acc, '#ffffff', .3), .5), radius=4), f=4)
        frame(svg, f'menubaritem-{st}', dict(fill=sc['sel'], fill_o=.85, radius=4), f=4)
    frame(svg, 'tooltip-normal', dict(surf if stone else dict(fill=sc['tooltip']), outline=line, top=(acc, .8), radius=5), f=5)
    frame(svg, 'toolbar-normal', dict(surf if stone else dict(fill=sc['window']), bottom=('#000000', .3 if dark else .12), radius=0), f=2)
    frame(svg, 'common-normal', dict(fill=None, outline=line, radius=4), f=4, interior=False)
    frame(svg, 'group-normal', dict(fill=None, outline=line, top=hi, radius=5), f=5, interior=False)
    # ---- item views: hover tint, selection = accent with a soft glow
    frame(svg, 'itemview-focused', dict(fill=acc, fill_o=.16, radius=4), f=4)
    for st in ('pressed', 'toggled'):
        frame(svg, f'itemview-{st}', dict(fill=sc['sel'], glow=(mix(acc, '#ffffff', .35), .5), radius=4), f=4)
    # ---- arrows and small glyphs
    for kind in ('up', 'down', 'left', 'right', 'plus', 'minus'):
        name = f'arrow-{kind}'
        for st, col, gl in (('normal', sc['text'], None), ('focused', acc, acc), ('pressed', mix(acc, '#ffffff', .2), acc),
                            ('toggled', sc['sel_text'], None), ('disabled', sc['inactive'], None)):
            glyph_el(svg, f'{name}-{st}', kind, col, gl)
    for st, col, gl in (('normal', sc['text'], None), ('focused', acc, acc), ('pressed', mix(acc, '#ffffff', .2), acc)):
        glyph_el(svg, f'tab-close-{st}', 'close', col, gl)
    return svg.text()


def kvconfig(name, sc, acc, dark, comment):
    gtxt = sc['text']
    return f"""[%General]
author=Markus (KDE-Themery)
comment={comment}
x11drag=menubar_and_primary_toolbar
alt_mnemonic=true
left_tabs=false
attach_active_tab=true
embedded_tabs=false
group_toolbar_buttons=false
spread_progressbar=true
composite=true
menu_shadow_depth=0
tooltip_shadow_depth=0
scroll_width=10
scroll_arrows=false
scroll_min_extent=40
transient_scrollbar=true
transient_groove=true
slider_width=6
slider_handle_width=18
slider_handle_length=18
check_size=16
textless_progressbar=false
progressbar_thickness=8
menubar_mouse_tracking=true
toolbutton_style=0
translucent_windows=false
blurring=false
popup_blurring=false
animate_states=true
inline_spin_indicators=true
combo_as_lineedit=true
combo_menu=true
small_icon_size=16
large_icon_size=32
button_icon_size=16
toolbar_icon_size=22
no_inactiveness=false
respect_DE=true

[GeneralColors]
window.color={sc['window']}
base.color={sc['view']}
alt.base.color={sc['view_alt']}
button.color={sc['button']}
light.color={mix(sc['window'], '#ffffff', .15)}
mid.light.color={mix(sc['window'], '#ffffff', .07)}
dark.color={mix(sc['window'], '#000000', .35)}
mid.color={mix(sc['window'], '#000000', .15)}
shadow.color=#000000
highlight.color={sc['sel']}
inactive.highlight.color={mix(sc['sel'], sc['window'], .4)}
text.color={sc['view_text']}
window.text.color={gtxt}
button.text.color={gtxt}
disabled.text.color={sc['inactive']}
tooltip.base.color={sc['tooltip']}
tooltip.text.color={sc['tooltip_text']}
highlight.text.color={sc['sel_text']}
link.color={sc['link']}
link.visited.color={sc['visited']}
progress.indicator.text.color={gtxt}
progress.inactive.indicator.text.color={gtxt}

[Hacks]
transparent_dolphin_view=false
respect_darkness=true
iconless_pushbutton=false
iconless_menu=false
single_top_toolbar=true
no_selection_tint=true

[PanelButtonCommand]
frame=true
frame.element=button
frame.top=4
frame.bottom=4
frame.left=4
frame.right=4
interior=true
interior.element=button
indicator.size=10
indicator.element=arrow
text.normal.color={gtxt}
text.focus.color={gtxt}
text.press.color={gtxt}
text.toggle.color={gtxt}
text.margin.top=3
text.margin.bottom=3
text.margin.left=6
text.margin.right=6
text.iconspacing=4
frame.expansion=8

[PanelButtonTool]
inherits=PanelButtonCommand

[ToolbarButton]
inherits=PanelButtonCommand
frame.expansion=8

[IndicatorSpinBox]
inherits=PanelButtonCommand
indicator.element=arrow
indicator.size=10

[RadioButton]
inherits=PanelButtonCommand
frame=false
interior.element=radio

[CheckBox]
inherits=PanelButtonCommand
frame=false
interior.element=checkbox

[GenericFrame]
frame=true
interior=false
frame.element=common
frame.top=4
frame.bottom=4
frame.left=4
frame.right=4

[LineEdit]
inherits=PanelButtonCommand
frame.element=lineedit
interior.element=lineedit
text.normal.color={sc['view_text']}
text.focus.color={sc['view_text']}

[DropDownButton]
inherits=PanelButtonCommand
indicator.element=arrow-down

[IndicatorArrow]
indicator.element=arrow
indicator.size=10

[ToolboxTab]
inherits=PanelButtonCommand

[Tab]
inherits=PanelButtonCommand
frame.element=tab
interior.element=tab
indicator.element=tab-close
indicator.size=12
text.toggle.color={gtxt}
min_width=4font
min_height=1.6font
frame.expansion=0

[TabFrame]
frame=true
interior=false
frame.element=tabframe
frame.top=4
frame.bottom=4
frame.left=4
frame.right=4

[TreeExpander]
frame=false
interior=false
indicator.size=10
indicator.element=arrow

[HeaderSection]
inherits=PanelButtonCommand
frame.element=header
interior.element=header
frame.top=3
frame.bottom=3
frame.left=3
frame.right=3
frame.expansion=0

[Toolbar]
frame=true
interior=true
frame.element=toolbar
interior.element=toolbar
frame.top=2
frame.bottom=2
frame.left=2
frame.right=2
text.normal.color={gtxt}
frame.expansion=0

[Slider]
frame=true
interior=true
frame.element=slider
interior.element=slider
frame.top=3
frame.bottom=3
frame.left=3
frame.right=3

[SliderCursor]
frame=false
interior=true
interior.element=slidercursor

[Progressbar]
frame=true
interior=true
frame.element=progress
interior.element=progress
frame.top=4
frame.bottom=4
frame.left=4
frame.right=4
text.normal.color={gtxt}
text.bold=false
frame.expansion=8

[ProgressbarContents]
frame=true
interior=true
frame.element=progress-pattern
interior.element=progress-pattern
frame.top=4
frame.bottom=4
frame.left=4
frame.right=4

[ItemView]
frame=true
interior=true
frame.element=itemview
interior.element=itemview
frame.top=4
frame.bottom=4
frame.left=4
frame.right=4
text.normal.color={sc['view_text']}
text.focus.color={sc['view_text']}
text.press.color={sc['sel_text']}
text.toggle.color={sc['sel_text']}
frame.expansion=8

[Splitter]
indicator.size=32

[Scrollbar]
inherits=PanelButtonCommand
indicator.element=arrow
indicator.size=10

[ScrollbarSlider]
frame=true
interior=true
frame.element=scrollbarslider
interior.element=scrollbarslider
frame.top=3
frame.bottom=3
frame.left=3
frame.right=3
frame.expansion=0

[ScrollbarGroove]
frame=false
interior=false

[MenuItem]
frame=true
interior=true
frame.element=menuitem
interior.element=menuitem
indicator.element=arrow
frame.top=4
frame.bottom=4
frame.left=4
frame.right=4
text.normal.color={gtxt}
text.focus.color={sc['sel_text']}
text.margin.top=2
text.margin.bottom=2
text.margin.left=6
text.margin.right=6
frame.expansion=8

[MenuBar]
frame=false
interior=false

[MenuBarItem]
frame=true
interior=true
frame.element=menubaritem
interior.element=menubaritem
frame.top=4
frame.bottom=4
frame.left=4
frame.right=4
text.normal.color={gtxt}
text.focus.color={sc['sel_text']}
frame.expansion=8

[TitleBar]
frame=false
interior=false
text.normal.color={sc['inactive']}
text.focus.color={gtxt}

[ComboBox]
inherits=PanelButtonCommand

[Menu]
frame=true
interior=true
frame.element=menu
interior.element=menu
frame.top=5
frame.bottom=5
frame.left=5
frame.right=5
text.normal.color={gtxt}
frame.expansion=0

[GroupBox]
frame=true
interior=false
frame.element=group
frame.top=5
frame.bottom=5
frame.left=5
frame.right=5
text.normal.color={gtxt}

[TabBarFrame]
frame=false
interior=false

[ToolTip]
frame=true
interior=true
frame.element=tooltip
interior.element=tooltip
frame.top=5
frame.bottom=5
frame.left=5
frame.right=5
text.normal.color={sc['tooltip_text']}
frame.expansion=0

[StatusBar]
frame=false
interior=false

[Window]
interior=false
frame=false

[Dock]
frame=false
interior=false

[DockTitle]
frame=false
interior=false
text.normal.color={gtxt}
text.bold=true
"""


def build(spec, out, only=None, preview=False):
    cfg = spec['parts']['kvantum']
    pr = spec['parts']['plasma']['runes']; stone_cfg, strength = pr['stone'], pr.get('strength', 1.0)
    grans, made = {}, {}
    for lv in spec['levels']:
        e = cfg.get(lv)
        if not e or e.get('builtin'):
            continue
        for slug, mode, cid, pname in S.palettes():
            tid = e['id'].format(palette=slug, mode=mode)
            if only and tid not in only:
                continue
            dark = mode == 'dark'
            acc = json.loads((S.ROOT / 'palettes' / f'{slug}.json').read_text())[mode]['accent']
            sc = scheme(cid)
            if e['style'] == 'stone' and mode not in grans:
                grans[mode] = granite_def(stone_cfg[mode], dark, strength)
            d = out / 'kvantum' / tid; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
            (d / f'{tid}.svg').write_text(build_svg(e['style'], dark, sc, acc, grans.get(mode)))
            (d / f'{tid}.kvconfig').write_text(kvconfig(tid, sc, acc, dark, e['comment']))
            made.setdefault(lv, {})[cid] = tid
            kb = sum(f.stat().st_size for f in d.rglob('*') if f.is_file()) // 1024
            print(f"[kvantum] {tid}: {kb} KB", flush=True)
    if preview:
        from ..preview import kvantum as P_
        P_.sheets(spec, out)
    rec = {'kind': KIND, 'about': 'kvantummanager --set <id> + kdeglobals [KDE] widgetStyle=kvantum; std1: widgetStyle=Breeze'}
    path = spec['_dir'] / 'pack.json'; pj = json.loads(path.read_text()); old = pj.get('parts', {}).get('kvantum', {})
    for lv in spec['levels']:
        e = cfg.get(lv)
        if not e:
            continue
        rec[lv] = ({'per': 'none', 'widgetStyle': 'Breeze'} if e.get('builtin') else
                   {'per': 'palette', 'id_pattern': e['id'], 'ids': {**old.get(lv, {}).get('ids', {}), **made.get(lv, {})}})
    pj.setdefault('parts', {})['kvantum'] = rec
    path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + '\n')

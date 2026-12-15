"""App controls (Kvantum) in three styles – hairline, soft, glow – from the colour roles. Standard library only.
Kvantum does not read the KDE colour scheme, so the colour-maker writes one theme per preset (or own mix)."""
import math

from .roles import mix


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



def sc_from(r):
    return {'window': r['window'], 'window_alt': r['card'], 'view': r['field'], 'view_alt': mix(r['field'], r['text'], .03),
            'button': r['field'], 'text': r['text'], 'view_text': r['text'], 'inactive': r['dim'],
            'sel': r['selection'] if False else r['accent'], 'sel_text': r['onAccent'], 'tint_text': r['text'], 'tooltip': r['card'],
            'tooltip_text': r['text'], 'link': r['accentText'], 'visited': mix(r['accentText'], r['text'], .35),
            'negative': r['error'], 'border': r['border'], 'hairline': r['hairline'], 'dim': r['dim']}


def build_svg(style, r):
    """style: 'hairline' | 'soft' | 'glow'."""
    svg = Svg(); sc = sc_from(r); acc = r['accent']; dark = not r['light']
    k = max(0, r['glow']) / 50                                    # glow amount from the slider (1 at default)
    gl = (lambda s: (acc, min(1, s * k))) if style == 'glow' and k else (lambda s: None)
    line = (r['border'], 1.0)
    soft = style == 'soft'
    for st in ('normal', 'focused', 'pressed', 'toggled', 'disabled'):
        if soft:
            lk = dict(fill=sc['button'], radius=4)
            if st == 'focused': lk['fill'] = mix(sc['button'], r['text'], .10)
            if st == 'pressed': lk['fill'] = mix(acc, '#000000', .2)
            if st == 'toggled': lk['fill'] = acc
        else:
            lk = dict(fill=None if style == 'hairline' else sc['button'], fill_o=1, outline=line, radius=4)
            if style == 'hairline': lk['fill'] = sc['window']; lk['fill_o'] = 0.0
            if st == 'focused': lk.update(outline=(mix(r['border'], acc, .6), 1), glow=gl(.6))
            if st == 'pressed': lk.update(fill=mix(sc['button'], acc, .25), fill_o=1, outline=(acc, 1), glow=gl(1))
            if st == 'toggled': lk.update(fill=mix(sc['button'], acc, .18), fill_o=1, outline=(acc, 1), glow=gl(.8))
        if st == 'disabled': lk['fill_o'] = .5 * lk.get('fill_o', 1)
        frame(svg, f'button-{st}', lk, f=4)
        frame(svg, f'header-{st}', dict(lk, radius=0, glow=None), f=3)
    for st in ('normal', 'focused', 'pressed', 'toggled', 'disabled'):
        lk = dict(fill=sc['window'], radius=3)
        if st == 'toggled': lk.update(bottom=(acc, 1.0), glow=None)
        if st == 'focused': lk.update(bottom=(mix(acc, sc['window'], .5), 1.0))
        frame(svg, f'tab-{st}', lk, f=4)
    frame(svg, 'tabframe-normal', dict(fill=sc['window'], outline=(r['hairline'], 1), radius=4), f=4)
    for st in ('normal', 'focused', 'disabled'):
        lk = dict(fill=sc['view'], outline=(r['border'], 0 if soft and st == 'normal' else 1), radius=5)
        if st == 'focused': lk.update(outline=(acc, 1), glow=gl(1) or ((acc, .35) if not soft else None))
        if st == 'disabled': lk['fill_o'] = .55
        frame(svg, f'lineedit-{st}', lk, f=5)
    for kind in ('checkbox', 'radio'):
        for mark in ('', '-checked', '-tristate'):
            if kind == 'radio' and mark == '-tristate':
                continue
            for st in ('normal', 'focused', 'pressed', 'disabled'):
                x, y = svg.place(16, 16); rr = 4 if kind == 'checkbox' else 8
                on = mark != ''
                o = .45 if st == 'disabled' else 1.0
                fillc = acc if (on and soft) else (sc['view'] if soft else 'none')
                strk = acc if on or st in ('focused', 'pressed') else r['dim']
                body = f'<rect x="{x + .75}" y="{y + .75}" width="14.5" height="14.5" rx="{rr}" style="fill:{fillc};fill-opacity:{o};stroke:{strk};stroke-opacity:{o};stroke-width:1.3"/>'
                if on and style == 'glow' and k:
                    body = f'<rect x="{x}" y="{y}" width="16" height="16" rx="{rr + 1}" style="fill:{acc};fill-opacity:{.18 * min(1, k)}"/>' + body
                mc = r['onAccent'] if soft else acc
                if mark == '-checked' and kind == 'checkbox':
                    body += stroke_path([(x + 4.2, y + 8.3), (x + 7, y + 11), (x + 12, y + 5.2)], mc, 1.8, o)
                elif mark == '-checked':
                    body += f'<circle cx="{x + 8}" cy="{y + 8}" r="3.4" style="fill:{mc};fill-opacity:{o}"/>'
                elif mark == '-tristate':
                    body += stroke_path([(x + 4.5, y + 8), (x + 11.5, y + 8)], mc, 1.8, o)
                svg.add(f'{kind}{mark}-{st}', body)
    # slim pill scroll bar: thin rounded bar, no track; accent while dragged
    for st in ('normal', 'focused', 'pressed', 'disabled'):
        c = {'normal': mix(sc['window'], r['text'], .38), 'focused': mix(sc['window'], r['text'], .55),
             'pressed': acc, 'disabled': mix(sc['window'], r['text'], .15)}[st]
        frame(svg, f'scrollbarslider-{st}', dict(fill=c, radius=2), f=2, C=12)
    # hairline slider + ring handle
    frame(svg, 'slider-normal', dict(fill=r['hairline'], radius=1), f=1, C=12)
    frame(svg, 'slider-toggled', dict(fill=acc, radius=1, glow=gl(.5)), f=1, C=12)
    frame(svg, 'slider-disabled', dict(fill=r['hairline'], fill_o=.5, radius=1), f=1, C=12)
    for st in ('normal', 'focused', 'pressed', 'disabled'):
        x, y = svg.place(18, 18); body = ''
        if st in ('focused', 'pressed') and style == 'glow' and k:
            body += f'<circle cx="{x + 9}" cy="{y + 9}" r="9" style="fill:{acc};fill-opacity:{.3 * min(1, k):.2f}"/>'
        col = acc if st != 'disabled' else r['dim']
        body += f'<circle cx="{x + 9}" cy="{y + 9}" r="6.6" style="fill:{sc["window"]};stroke:{col};stroke-width:1.6"/>'
        svg.add(f'slidercursor-{st}', body)
    frame(svg, 'progress-normal', dict(fill=r['hairline'], radius=2), f=2)
    frame(svg, 'progress-pattern-normal', dict(fill=acc, radius=2, glow=gl(.5)), f=2)
    frame(svg, 'progress-pattern-disabled', dict(fill=mix(acc, sc['window'], .6), radius=2), f=2)
    menu = dict(fill=r['card'], outline=(r['border'], 1), top=(acc, .8 * min(1, k)) if style == 'glow' and k else None, radius=8)
    frame(svg, 'menu-normal', menu, f=8)
    for st in ('focused', 'pressed', 'toggled'):
        frame(svg, f'menuitem-{st}', dict(fill=mix(r['card'], acc, .18), radius=5), f=5)
        frame(svg, f'menubaritem-{st}', dict(fill=mix(r['card'], acc, .18), radius=5), f=5)
    frame(svg, 'tooltip-normal', dict(fill=r['card'], outline=(r['border'], 1), radius=6), f=6)
    frame(svg, 'toolbar-normal', dict(fill=sc['window'], bottom=(r['hairline'], 1), radius=0), f=2)
    frame(svg, 'common-normal', dict(fill=None, outline=(r['border'], 1), radius=5), f=5, interior=False)
    frame(svg, 'group-normal', dict(fill=None, outline=(r['hairline'], 1), radius=6), f=6, interior=False)
    frame(svg, 'itemview-focused', dict(fill=r['hover'], radius=5), f=5)
    for st in ('pressed', 'toggled'):
        frame(svg, f'itemview-{st}', dict(fill=r['selection'], outline=(mix(r['selection'], acc, .5), 1) if style != 'soft' else None, radius=5), f=5)
    for kind in ('up', 'down', 'left', 'right', 'plus', 'minus'):
        for st, col in (('normal', r['dim']), ('focused', acc), ('pressed', acc), ('toggled', r['onAccent']), ('disabled', mix(r['dim'], sc['window'], .5))):
            glyph_el(svg, f'arrow-{kind}-{st}', kind, col, None)
    for st, col in (('normal', r['dim']), ('focused', acc), ('pressed', acc)):
        glyph_el(svg, f'tab-close-{st}', 'close', col, None)
    return svg.text()


def kvconfig(name, r, comment, style='glow'):
    sc = sc_from(r); acc = r['accent']; dark = not r['light']
    gtxt = sc['text']
    ptxt = r['onAccent'] if style == 'soft' else gtxt          # text on a pressed / toggled button (soft = accent fill)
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
scroll_width=7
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
text.press.color={ptxt}
text.toggle.color={ptxt}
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
text.press.color={sc['tint_text']}
text.toggle.color={sc['tint_text']}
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
text.focus.color={sc['tint_text']}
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
text.focus.color={sc['tint_text']}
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




def files(name, style, r):
    """-> {relative path: text} for one Kvantum theme folder named `name`."""
    return {f'{name}/{name}.kvconfig': kvconfig(name, r, f'{name} – made with KDE-Themery', style),
            f'{name}/{name}.svg': build_svg(style, r)}

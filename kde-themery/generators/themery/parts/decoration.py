"""Part: window decorations (title bar, title-bar buttons, frame and shadow) as Aurorae SVG themes.

Levels (theme.json parts.decoration):
  std1  – Breeze (KDE built in): nothing to build
  std2  – style "smooth": title bar in the window colour with a glowing groove along its top edge,
          thin glowing glyph buttons, accent hairline + accent-tinted glow around the active window
  runes – style "stone": granite title bar with a carved groove glowing along its foot, carved stone
          buttons with lit glyphs, granite rim with a glowing groove

Button behaviour (Markus): symbols shine in the accent colour (close too), hover → brighter + glow,
pressed → the squircle halo of the dock, inactive windows dimmer.

The accent and window colours are baked in, so there is one theme per palette × mode and level
(Aurorae keeps the title text colour in its rc file anyway). The frame is drawn as a raster model at
2× and cut into the nine FrameSvg pieces; edges are tiled by KSvg. Side and bottom pieces are wider
than the border so rounded corners fit – the extra part lies under the window and is never seen.

Output: <out>/aurorae/<id>/ → /usr/share/aurorae/themes/<id>/
Switch: kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.kwin.aurorae
        kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme __aurorae__svg__<id>
        then: qdbus6 org.kde.KWin /KWin reconfigure
"""
import base64
import json
import math
import os
import shutil

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (QBrush, QColor, QGuiApplication, QImage, QLinearGradient, QPainter,  # noqa: E402
                           QPainterPath, QPen, QPixmap, QRadialGradient)

from .. import spec as S  # noqa: E402
from . import plasma as PL  # noqa: E402

_app = QGuiApplication.instance() or QGuiApplication([])
KIND = "aurorae-theme"
SC = 2            # raster px per unit (frame)
BSC = 3           # raster px per unit (buttons)
T = 160           # tile length of the frame edges (units)
BUTTONS = ('close', 'minimize', 'maximize', 'restore', 'keepabove', 'keepbelow', 'alldesktops', 'shade')
STATES = ('active', 'inactive', 'hover', 'hover-inactive', 'pressed', 'pressed-inactive', 'deactivated', 'deactivated-inactive')


def C(h, a=255):
    c = QColor(h); c.setAlpha(int(max(0, min(255, a)))); return c


def mixc(a, b, t):
    a, b = QColor(a), QColor(b)
    return QColor(round(a.red() + (b.red() - a.red()) * t), round(a.green() + (b.green() - a.green()) * t),
                  round(a.blue() + (b.blue() - a.blue()) * t)).name()


def granite_pixmap(stone, dark, strength, seed=7):
    n = T * SC
    col, _ = PL.granite(n, stone, dark, strength, seed)
    a = np.ascontiguousarray(np.clip(col, 0, 255).astype(np.uint8))
    im = QImage(a.data, n, n, 3 * n, QImage.Format_RGB888).copy()
    return QPixmap.fromImage(im)


def png64(img):
    ba = QByteArray(); buf = QBuffer(ba); buf.open(QIODevice.WriteOnly); img.save(buf, 'PNG'); buf.close()
    return base64.b64encode(bytes(ba)).decode()


# ------------------------------------------------------------------ the frame model
class Geo:
    def __init__(self, g):
        self.pt, self.pb, self.pl, self.pr = g['padding']                 # shadow padding (top, bottom, left, right)
        self.b = g['border']; self.tb = g['title_area']; self.rt, self.rb = g['radius_top'], g['radius_bottom']
        self.lw = self.pl + max(self.b, self.rt + 2)                      # piece widths/heights (extra is hidden under the window)
        self.rw = self.pr + max(self.b, self.rt + 2)
        self.th = self.pt + self.tb
        self.bh = self.pb + max(self.b, self.rb + 2)
        self.W = self.lw + T + self.rw; self.H = self.th + T + self.bh
        self.win = QRectF(self.pl, self.pt, self.W - self.pl - self.pr, self.H - self.pt - self.pb)   # visible window outline


def win_path(r, rt, rb):
    p = QPainterPath(); x0, y0, x1, y1 = r.left(), r.top(), r.right(), r.bottom()
    p.moveTo(x0, y0 + rt); p.arcTo(QRectF(x0, y0, 2 * rt, 2 * rt), 180, -90)
    p.lineTo(x1 - rt, y0); p.arcTo(QRectF(x1 - 2 * rt, y0, 2 * rt, 2 * rt), 90, -90)
    p.lineTo(x1, y1 - rb); p.arcTo(QRectF(x1 - 2 * rb, y1 - 2 * rb, 2 * rb, 2 * rb), 0, -90)
    p.lineTo(x0 + rb, y1); p.arcTo(QRectF(x0, y1 - 2 * rb, 2 * rb, 2 * rb), 270, -90)
    p.closeSubpath(); return p


def shadow(q, geo, accent, active, accent_glow):
    r = geo.win
    if accent_glow and active:
        for i in range(20, 0, -1):
            q.setPen(Qt.NoPen); q.setBrush(C(accent, 255 * .045 * (1 - i / 21) ** 1.4))
            q.drawPath(win_path(r.adjusted(-i, -i, i, i), geo.rt + i, geo.rb + i))
    big = 18 if active else 12
    for i in range(big, 0, -1):
        q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, int((10 if active else 6) / i * (big / 6))))
        q.drawPath(win_path(r.adjusted(-i, -i + 5, i, i + 5), geo.rt + i, geo.rb + i))


def glow_line(q, x0, x1, y, accent, strength, widths=((8, 30), (4, 80), (1.6, 240))):
    for w, a in widths:
        q.setPen(QPen(C(accent, a * strength), w, Qt.SolidLine, Qt.FlatCap)); q.drawLine(QPointF(x0, y), QPointF(x1, y))


def model(style, geo, pal, dark, active, gran=None, maximized=False):
    """The whole decoration of a model window (title bar on top), as a QImage at SC px/unit."""
    W, H = (geo.W, geo.H) if not maximized else (T, geo.tb)
    im = QImage(round(W * SC), round(H * SC), QImage.Format_ARGB32_Premultiplied); im.fill(0)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform); q.scale(SC, SC)
    acc = pal['accent']; wbg = pal['bg_color'] if dark else pal['primary_container_bg']
    if maximized:
        win = QRectF(0, 0, T, geo.tb); outline = QPainterPath(); outline.addRect(win); tb = win
    else:
        win = geo.win; outline = win_path(win, geo.rt, geo.rb); tb = QRectF(win.left(), win.top(), win.width(), geo.tb)
        shadow(q, geo, acc, active, accent_glow=(style == 'smooth'))
    q.setPen(Qt.NoPen); q.setBrush(C(wbg)); q.drawPath(outline)
    q.save(); q.setClipPath(outline)
    if style == 'smooth':
        bar = wbg
        q.setBrush(C(bar)); q.drawRect(tb)
        y = tb.top() + 2.2
        if active: glow_line(q, tb.left(), tb.right(), y, acc, 1.0)
        else:
            q.setPen(QPen(C(pal['neutral_tint'], 90), 1.2)); q.drawLine(QPointF(tb.left(), y), QPointF(tb.right(), y))
        q.setPen(QPen(QColor(0, 0, 0, 60 if dark else 40), 1)); q.drawLine(QPointF(tb.left(), tb.bottom() - .5), QPointF(tb.right(), tb.bottom() - .5))
    else:
        if not maximized:          # granite everywhere the frame shows: title bar and rim
            q.drawTiledPixmap(QRectF(win.left(), win.top(), win.width(), win.height()), gran, QPointF(0, 0))
        else:
            q.drawTiledPixmap(tb, gran, QPointF(0, 0))
        g = QLinearGradient(tb.topLeft(), tb.bottomLeft())
        g.setColorAt(0, QColor(255, 255, 255, 34 if dark else 60)); g.setColorAt(.5, QColor(0, 0, 0, 0)); g.setColorAt(1, QColor(0, 0, 0, 50 if dark else 30))
        q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawRect(tb)
        if not active: q.setBrush(C(pal['bg_color'], 90)); q.drawRect(tb)
        y = tb.bottom() - 4.5; x0, x1 = (tb.left(), tb.right()) if maximized else (tb.left() + 10, tb.right() - 10)
        q.setPen(QPen(QColor(0, 0, 0, 150), 2.2)); q.drawLine(QPointF(x0, y), QPointF(x1, y))
        if active: glow_line(q, x0, x1, y, acc, 1.0, ((7, 40), (3.5, 90), (1.3, 230)))
        q.setPen(QPen(QColor(255, 255, 255, 40 if dark else 120), 1)); q.drawLine(QPointF(x0, y + 2), QPointF(x1, y + 2))
    q.restore()
    if not maximized:
        if style == 'smooth':      # hairline: accent on the active window
            q.setPen(QPen(C(acc, 210) if active else (QColor(0, 0, 0, 100) if dark else C(pal['neutral_tint'], 100)), 1.2))
            q.setBrush(Qt.NoBrush); q.drawPath(outline)
        else:                      # granite rim: groove 2.5 inside the outer edge, glowing on the active window
            inner = win.adjusted(geo.b, geo.tb, -geo.b, -geo.b)
            q.setPen(QPen(QColor(0, 0, 0, 140), 1)); q.setBrush(Qt.NoBrush); q.drawPath(outline)
            gp = win_path(win.adjusted(2.5, 2.5, -2.5, -2.5), geo.rt - 2.5, geo.rb - 2.5)
            if active:
                for w, a in ((4, 50), (2, 110), (1, 230)): q.setPen(QPen(C(acc, a), w)); q.drawPath(gp)
            else:
                q.setPen(QPen(QColor(0, 0, 0, 120), 1.2)); q.drawPath(gp)
            q.setPen(Qt.NoPen); q.setBrush(C(wbg)); q.drawRect(inner)      # the window content area
    q.end(); return im


def cut(im, geo):
    """→ {piece: QImage} in units (x, y, w, h)."""
    lw, rw, th, bh = geo.lw, geo.rw, geo.th, geo.bh
    xs = {'l': (0, lw), 'c': (lw, T), 'r': (lw + T, rw)}; ys = {'t': (0, th), 'c': (th, T), 'b': (th + T, bh)}
    names = {('l', 't'): 'topleft', ('c', 't'): 'top', ('r', 't'): 'topright', ('l', 'c'): 'left', ('c', 'c'): 'center',
             ('r', 'c'): 'right', ('l', 'b'): 'bottomleft', ('c', 'b'): 'bottom', ('r', 'b'): 'bottomright'}
    out = {}
    for (kx, ky), n in names.items():
        x, w = xs[kx]; y, h = ys[ky]
        out[n] = (im.copy(round(x * SC), round(y * SC), round(w * SC), round(h * SC)), w, h)
    return out


def frame_svg(prefixes):
    """prefixes: {prefix: {piece: (QImage, w, h)}} (or a single 'center' for maximized) → svg text."""
    parts, y0 = [], 0
    for prefix, pieces in prefixes.items():
        x, rowh = 0, 0
        for name, (img, w, h) in pieces.items():
            parts.append(f'<g id="{prefix}-{name}"><image x="{x}" y="{y0}" width="{w}" height="{h}" preserveAspectRatio="none" '
                         f'xlink:href="data:image/png;base64,{png64(img)}"/></g>')
            x += w + 20; rowh = max(rowh, h)
        if 'maximized' in prefix:
            parts.append(f'<rect id="{prefix}-hint-tile-center" x="{x}" y="{y0}" width="2" height="2" style="fill:none"/>')
        y0 += rowh + 30
    return PL.doc('\n'.join(parts), 1200, y0 + 10)


# ------------------------------------------------------------------ buttons
def squircle(cx, cy, r, n=64, p=3.0):
    path = QPainterPath()
    for i in range(n + 1):
        t = 2 * math.pi * i / n; c, s_ = math.cos(t), math.sin(t)
        x = cx + r * math.copysign(abs(c) ** (2 / p), c); y = cy + r * math.copysign(abs(s_) ** (2 / p), s_)
        path.moveTo(x, y) if i == 0 else path.lineTo(x, y)
    return path


def halo(q, c, r, col):
    for k in range(14, 0, -1):
        rr = r * (0.62 + 0.38 * k / 14); al = min(1, (0.95 - (rr / r - .05)) / .18) * .9
        q.setPen(Qt.NoPen); q.setBrush(C(col, 255 * max(0, al) / 14 * 2.2)); q.drawPath(squircle(c.x(), c.y(), rr))


def soft_glow(q, c, r, col, a):
    g = QRadialGradient(c, r); k = QColor(col)
    for t, al in ((0, .55), (.45, .25), (1, 0)):
        k.setAlphaF(al * a); g.setColorAt(t, QColor(k))
    q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawEllipse(c, r, r)


def glyph(q, kind, c, s, pen):
    q.setPen(pen); q.setBrush(Qt.NoBrush); x, y = c.x(), c.y()
    if kind == 'minimize': q.drawLine(QPointF(x - s, y + s * .35), QPointF(x + s, y + s * .35))
    elif kind == 'maximize': q.drawRect(QRectF(x - s * .8, y - s * .8, 1.6 * s, 1.6 * s))
    elif kind == 'restore':
        q.drawRect(QRectF(x - s * .8, y - s * .4, 1.2 * s, 1.2 * s)); q.drawPolyline([QPointF(x - s * .4, y - s * .4), QPointF(x - s * .4, y - s * .8),
                                                                                       QPointF(x + s * .8, y - s * .8), QPointF(x + s * .8, y + s * .4), QPointF(x + s * .4, y + s * .4)])
    elif kind == 'close':
        q.drawLine(QPointF(x - s * .8, y - s * .8), QPointF(x + s * .8, y + s * .8)); q.drawLine(QPointF(x - s * .8, y + s * .8), QPointF(x + s * .8, y - s * .8))
    elif kind == 'keepabove':
        q.drawPolyline([QPointF(x - s * .8, y + s * .3), QPointF(x, y - s * .5), QPointF(x + s * .8, y + s * .3)])
    elif kind == 'keepbelow':
        q.drawPolyline([QPointF(x - s * .8, y - s * .3), QPointF(x, y + s * .5), QPointF(x + s * .8, y - s * .3)])
    elif kind == 'alldesktops':
        for dx, dy in ((-.45, -.45), (.45, -.45), (-.45, .45), (.45, .45)):
            q.drawEllipse(QPointF(x + dx * s, y + dy * s), s * .18, s * .18)
    elif kind == 'shade':
        q.drawLine(QPointF(x - s * .8, y - s * .45), QPointF(x + s * .8, y - s * .45))
        q.drawPolyline([QPointF(x - s * .5, y + s * .45), QPointF(x, y), QPointF(x + s * .5, y + s * .45)])


def lit_glyph(q, kind, c, s, col, strength):
    glyph(q, kind, c, s, QPen(C(col, 60 * strength), 5.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    glyph(q, kind, c, s, QPen(C(col, 130 * strength), 3.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    glyph(q, kind, c, s, QPen(C(mixc(col, '#ffffff', .25 + .35 * strength), 140 + 115 * strength), 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))


def button(style, kind, state, pal, dark, bw, bh, gran):
    im = QImage(round(bw * BSC), round(bh * BSC), QImage.Format_ARGB32_Premultiplied); im.fill(0)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform); q.scale(BSC, BSC)
    acc = pal['accent']; c = QPointF(bw / 2, bh / 2)
    inactive = state.endswith('inactive'); base = 'active' if state == 'inactive' else state.replace('-inactive', '')
    strength = {'active': .7, 'hover': 1.0, 'pressed': 1.0, 'deactivated': .25}[base] * (.5 if inactive else 1)
    rmax = min(bw, bh) / 2 - .5
    if base == 'pressed': halo(q, c, rmax, acc)
    elif base == 'hover': soft_glow(q, c, rmax, acc, .7)
    s = bh * (.16 if style == 'stone' else .19)
    if style == 'stone':
        rw, rh = bh * .70, bh * .64; rr = QRectF(c.x() - rw / 2, c.y() - rh / 2, rw, rh)
        q.save(); p = QPainterPath(); p.addRoundedRect(rr, 5, 5); q.setClipPath(p)
        q.drawTiledPixmap(rr, gran, QPointF((bw * 3) % 97, (bh * 5) % 89))
        g = QLinearGradient(rr.topLeft(), rr.bottomLeft())
        g.setColorAt(0, QColor(255, 255, 255, 50 if dark else 90)); g.setColorAt(1, QColor(0, 0, 0, 90 if dark else 60))
        q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawRect(rr)
        if inactive: q.setBrush(C(pal['bg_color'], 80)); q.drawRect(rr)
        q.restore()
        q.setPen(QPen(QColor(0, 0, 0, 120 if dark else 70), 1)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(rr, 5, 5)
        glyph(q, kind, c, s, QPen(QColor(0, 0, 0, 150), 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        lit_glyph(q, kind, c, s * .96, acc, strength)
    else:
        lit_glyph(q, kind, c, s, acc, strength)
    q.end(); return im


def button_svg(style, kind, pal, dark, bw, bh, gran):
    parts = []
    for i, st in enumerate(STATES):
        im = button(style, kind, st, pal, dark, bw, bh, gran)
        x = (i % 4) * (bw + 10); y = (i // 4) * (bh + 10)
        parts.append(f'<g id="{st}-center"><image x="{x}" y="{y}" width="{bw}" height="{bh}" preserveAspectRatio="none" '
                     f'xlink:href="data:image/png;base64,{png64(im)}"/></g>')
    return PL.doc('\n'.join(parts), 4 * (bw + 10), 2 * (bh + 10))


# ------------------------------------------------------------------ files
def rgba(h, a=255):
    c = QColor(h); return f'{c.red()},{c.green()},{c.blue()},{a}'


def rc_text(g, pal, geo):
    L = g['layout']
    return (
        "[General]\n"
        f"ActiveTextColor={rgba(pal['text_tint'])}\nInactiveTextColor={rgba(pal['neutral_tint'])}\n"
        "TitleAlignment=Center\nTitleVerticalAlignment=Center\nAnimation=120\nUseTextShadow=false\n"
        "HaloActive=false\nHaloInactive=false\nShadow=true\nLeftButtons=M\nRightButtons=IAX\n\n"
        "[Layout]\n"
        f"BorderLeft={geo.b}\nBorderRight={geo.b}\nBorderBottom={geo.b}\nBorderTop=0\n"
        f"TitleEdgeTop={L['title_edge_top']}\nTitleEdgeBottom={L['title_edge_bottom']}\n"
        f"TitleEdgeLeft={L['title_edge_side']}\nTitleEdgeRight={L['title_edge_side']}\n"
        f"TitleEdgeTopMaximized={L['title_edge_top']}\nTitleEdgeBottomMaximized={L['title_edge_bottom']}\n"
        "TitleEdgeLeftMaximized=4\nTitleEdgeRightMaximized=4\n"
        f"TitleBorderLeft={L['title_border']}\nTitleBorderRight={L['title_border']}\nTitleHeight={L['title_height']}\n"
        f"ButtonWidth={L['button_width']}\nButtonHeight={L['button_height']}\nButtonSpacing={L['button_spacing']}\n"
        f"ButtonMarginTop=0\nExplicitButtonSpacer=10\n"
        f"PaddingTop={geo.pt}\nPaddingBottom={geo.pb}\nPaddingLeft={geo.pl}\nPaddingRight={geo.pr}\n"
    )


def metadata(tid, name, comment, version):
    return (f"[Desktop Entry]\nName={name}\nComment={comment}\nX-KDE-PluginInfo-Name={tid}\n"
            f"X-KDE-PluginInfo-Author=Markus\nX-KDE-PluginInfo-Website=https://github.com/Markus-Peter/themes\n"
            f"X-KDE-PluginInfo-Version={version}\nX-KDE-PluginInfo-License=LicenseRef-TBD\n")


def build(spec, out, only=None, preview=False):
    cfg = spec['parts']['decoration']; version = cfg.get('version', '0.1.0')
    stone_cfg = spec['parts']['plasma']['runes']['stone']; strength = spec['parts']['plasma']['runes'].get('strength', 1.0)
    grans = {}
    made = {}
    for lv in spec['levels']:
        e = cfg.get(lv)
        if not e or e.get('builtin'):
            continue
        g = cfg['geometry'][e['style']]
        geo = Geo(g)
        for slug, mode, cid, pname in S.palettes():
            tid = e['id'].format(palette=slug, mode=mode)
            if only and tid not in only:
                continue
            dark = mode == 'dark'
            pal = json.loads((S.ROOT / 'palettes' / f'{slug}.json').read_text())[mode]
            if e['style'] == 'stone' and mode not in grans:
                grans[mode] = granite_pixmap(stone_cfg[mode], dark, strength)
            gran = grans.get(mode)
            d = out / 'aurorae' / tid; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
            pieces = {'decoration': cut(model(e['style'], geo, pal, dark, True, gran), geo),
                      'decoration-inactive': cut(model(e['style'], geo, pal, dark, False, gran), geo)}
            mx = {}
            for pre, act in (('decoration-maximized', True), ('decoration-maximized-inactive', False)):
                im = model(e['style'], geo, pal, dark, act, gran, maximized=True)
                mx[pre] = {'center': (im, T, geo.tb)}
            (d / 'decoration.svg').write_text(frame_svg({**pieces, **mx}))
            L = g['layout']
            for k in BUTTONS:
                (d / f'{k}.svg').write_text(button_svg(e['style'], k, pal, dark, L['button_width'], L['button_height'], gran))
            (d / f'{tid}rc').write_text(rc_text(g, pal, geo))
            (d / 'metadata.desktop').write_text(metadata(tid, e['name'].format(palette=pname.replace(' Dark', '').replace(' Light', ''), mode=mode.title()),
                                                         e['comment'], version))
            made.setdefault(lv, {})[cid] = tid
            kb = sum(f.stat().st_size for f in d.rglob('*') if f.is_file()) // 1024
            print(f"[decoration] {tid}: {kb} KB", flush=True)
    if preview:
        from ..preview import decoration as P_
        P_.sheets(spec, out)
    rec = {'kind': KIND, 'about': 'kwinrc [org.kde.kdecoration2] library=org.kde.kwin.aurorae, theme=__aurorae__svg__<id>'}
    for lv in spec['levels']:
        e = cfg.get(lv)
        if not e:
            continue
        if e.get('builtin'):
            rec[lv] = {'per': 'none', 'library': 'org.kde.breeze', 'theme': 'Breeze', 'name': 'Breeze'}
        else:
            rec[lv] = {'per': 'palette', 'id_pattern': e['id'], 'ids': made.get(lv, {})}
    path = spec['_dir'] / 'pack.json'; pj = json.loads(path.read_text())
    old = pj.get('parts', {}).get('decoration', {})
    if only:       # keep ids built earlier
        for lv, ids in made.items():
            rec[lv]['ids'] = {**old.get(lv, {}).get('ids', {}), **ids}
    pj.setdefault('parts', {})['decoration'] = rec
    path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + '\n')

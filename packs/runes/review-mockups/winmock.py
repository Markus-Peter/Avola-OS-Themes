"""Group 2 mock-ups: window title bar styles and title-bar buttons for Runes.
python3 winmock.py  -> writes out/*.png"""
import os, sys, json, math
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import numpy as np, cv2
from PySide6.QtGui import (QGuiApplication, QPixmap, QImage, QPainter, QColor, QFont, QPen, QBrush, QPainterPath,
                           QLinearGradient, QRadialGradient)
from PySide6.QtCore import QRectF, QRect, Qt, QPointF
app = QGuiApplication([])
T = '/home/claude/themes/packs/runes'
sys.path.insert(0, T + '/plasma/tools')
import build_style as BS
PAL = json.load(open('/home/claude/themes/palettes/gladsheim.json'))
PV = T + '/scenes/standing-stones/previews/'
WALL = {'dark': PV + 'winter-2200-ink-watercolour.jpg', 'light': PV + 'summer-1400-ink-watercolour.jpg'}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'); os.makedirs(OUT, exist_ok=True)
W, H = 1600, 900
TB = 36            # title bar height

def qimg_rgb(a):
    a = np.ascontiguousarray(np.clip(a, 0, 255).astype(np.uint8))
    return QImage(a.data, a.shape[1], a.shape[0], a.shape[1] * 3, QImage.Format_RGB888).copy()

_gran = {}
def granite(dark):
    if dark not in _gran:
        col, _ = BS.granite(BS.P * BS.S, dark, 1.0)
        col = cv2.resize(col, (BS.P, BS.P), interpolation=cv2.INTER_AREA)     # 1 px per unit on a 1x screen
        _gran[dark] = QPixmap.fromImage(qimg_rgb(col))
    return _gran[dark]

def P(col, w, cap):
    p = QPen(col, w); p.setCapStyle(cap); return p

def C(h, a=255):
    c = QColor(h); c.setAlpha(a); return c

def mix(a, b, t):
    a, b = QColor(a), QColor(b)
    return QColor(round(a.red() + (b.red() - a.red()) * t), round(a.green() + (b.green() - a.green()) * t), round(a.blue() + (b.blue() - a.blue()) * t))

def text(q, r, s, col, size=11, bold=False, align=Qt.AlignLeft | Qt.AlignVCenter):
    f = QFont('Inter', size); f.setBold(bold); f.setPixelSize(round(size * 1.33)); q.setFont(f); q.setPen(QColor(col)); q.drawText(r, align, s)

def shadow(q, r, rad, strength):
    for i in range(18, 0, -1):
        q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, int(strength * 7 / i)))
        q.drawRoundedRect(r.adjusted(-i, -i + 6, i, i + 6), rad + i, rad + i)

# ---------------------------------------------------------------- buttons
def glow(q, c, r, colr, a=1.0):
    g = QRadialGradient(c, r); k = QColor(colr)
    for t, al in ((0, .55), (.45, .25), (1, 0)): k.setAlphaF(al * a); g.setColorAt(t, QColor(k))
    q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawEllipse(c, r, r)

def glyph(q, kind, c, s, pen):
    q.setPen(pen); q.setBrush(Qt.NoBrush); x, y = c.x(), c.y()
    if kind == 'min': q.drawLine(QPointF(x - s, y + s * .35), QPointF(x + s, y + s * .35))
    elif kind == 'max': q.drawRect(QRectF(x - s, y - s, 2 * s, 2 * s))
    else: q.drawLine(QPointF(x - s, y - s), QPointF(x + s, y + s)); q.drawLine(QPointF(x - s, y + s), QPointF(x + s, y - s))

def buttons(q, style, x_right, cy, mode, active=True, hover=None, z=1.0):
    """Draw min/max/close right-aligned ending at x_right. hover in (None,'min','max','close')."""
    pal = PAL[mode]; dark = mode == 'dark'; fg = pal['text_tint']; acc = pal['accent']; red = pal['destructive']
    step = 30 * z; xs = [x_right - step * 2.5, x_right - step * 1.5, x_right - step * .5]
    for kind, x in zip(('min', 'max', 'close'), xs):
        c = QPointF(x, cy); h = hover == kind
        if style == 'b1':                                   # Breeze: plain glyphs, circle on hover, close = filled circle
            if kind == 'close':
                q.setPen(Qt.NoPen); q.setBrush(C(red if h else mix(fg, pal['bg_color'], .35).name(), 255 if active else 110))
                q.drawEllipse(c, 9 * z, 9 * z)
                glyph(q, kind, c, 3.6 * z, P(C(pal['bg_color'] if not h else '#ffffff'), 1.7 * z, Qt.RoundCap))
            else:
                if h: q.setPen(Qt.NoPen); q.setBrush(C(fg, 40)); q.drawEllipse(c, 9 * z, 9 * z)
                glyph(q, kind, c, 3.8 * z if kind == 'max' else 4.6 * z, P(C(fg, 230 if active else 110), 1.6 * z, Qt.RoundCap))
        elif style == 'b2':                                 # small carved stones with engraved symbols
            r = 10.5 * z; rr = QRectF(x - r, cy - r * .92, 2 * r, 2 * r * .92)
            if h: glow(q, c, 19 * z, red if kind == 'close' else acc, 1)
            q.save(); p = QPainterPath(); p.addRoundedRect(rr, 6 * z, 6 * z); q.setClipPath(p)
            q.drawTiledPixmap(rr, granite(dark), QPointF(x * 3 % 97, cy * 5 % 89))
            gg = QLinearGradient(rr.topLeft(), rr.bottomLeft())
            gg.setColorAt(0, QColor(255, 255, 255, 50 if dark else 90)); gg.setColorAt(1, QColor(0, 0, 0, 90 if dark else 60))
            q.setPen(Qt.NoPen); q.setBrush(QBrush(gg)); q.drawRect(rr); q.restore()
            q.setPen(QPen(QColor(0, 0, 0, 120 if dark else 70), 1 * z)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(rr, 6 * z, 6 * z)
            s = 3.6 * z if kind == 'max' else 4.4 * z
            lit = (red if kind == 'close' else acc) if h else None
            glyph(q, kind, c + QPointF(0, .8 * z), s, P(QColor(255, 255, 255, 70 if dark else 150), 2.2 * z, Qt.RoundCap))   # lower lip
            glyph(q, kind, c, s, P(C(lit) if lit else QColor(0, 0, 0, 200 if active else 110), 2.2 * z, Qt.RoundCap))
        else:                                               # b3: thin carved glyphs that glow in the accent on hover
            col = red if kind == 'close' else acc
            if h: glow(q, c, 16 * z, col, .9)
            s = 3.8 * z if kind == 'max' else 4.8 * z
            if h:
                glyph(q, kind, c, s, P(C(col, 120), 4.5 * z, Qt.RoundCap))
                glyph(q, kind, c, s, P(C(mix(col, '#ffffff', .45).name()), 1.6 * z, Qt.RoundCap))
            else:
                glyph(q, kind, c, s, P(C(fg, 200 if active else 90), 1.4 * z, Qt.RoundCap))
                if active and kind == 'close': glyph(q, kind, c, s, P(C(acc, 70), 3.6 * z, Qt.RoundCap))


def squircle(cx, cy, r, n=64, p=3.0):
    path = QPainterPath()
    for i in range(n + 1):
        t = 2 * math.pi * i / n; c, s_ = math.cos(t), math.sin(t)
        x = cx + r * math.copysign(abs(c) ** (2 / p), c); y = cy + r * math.copysign(abs(s_) ** (2 / p), s_)
        path.moveTo(x, y) if i == 0 else path.lineTo(x, y)
    return path

def halo(q, c, r, col, a=1.0):
    """Task-manager style halo: squircle, solid disc with a soft rim, accent colour."""
    for k in range(14, 0, -1):
        rr = r * (0.62 + 0.38 * k / 14); al = min(1, (0.95 - (rr / r - .05)) / .18) * .9 * a
        q.setPen(Qt.NoPen); q.setBrush(C(col, int(255 * max(0, al) / 14 * 2.2))); q.drawPath(squircle(c.x(), c.y(), rr))

def lit_glyph(q, kind, c, s, col, z, strength):
    glyph(q, kind, c, s, P(C(col, int(60 * strength)), 6 * z, Qt.RoundCap))
    glyph(q, kind, c, s, P(C(col, int(130 * strength)), 3.4 * z, Qt.RoundCap))
    glyph(q, kind, c, s, P(C(mix(col, '#ffffff', .25 + .35 * strength).name(), int(140 + 115 * strength)), 1.7 * z, Qt.RoundCap))

def buttons_lit(q, style, x_right, cy, mode, active=True, hover=None, press=None, z=1.0):
    pal = PAL[mode]; dark = mode == 'dark'; acc = pal['accent']
    step = 36 * z; xs = [x_right - step * 2.5, x_right - step * 1.5, x_right - step * .5]
    for kind, x in zip(('min', 'max', 'close'), xs):
        c = QPointF(x, cy); h = hover == kind; pr = press == kind
        strength = (1.0 if h or pr else .7) if active else .35
        if pr: halo(q, c, (23 if style == 'b2l' else 17) * z, acc, 1.0)
        elif h: glow(q, c, (22 if style == 'b2l' else 17) * z, acc, .7)
        s = 4.6 * z if kind == 'max' else 5.6 * z
        if style == 'b2l':
            r = 13 * z; rr = QRectF(x - r, cy - r * .92, 2 * r, 2 * r * .92)
            q.save(); p = QPainterPath(); p.addRoundedRect(rr, 7 * z, 7 * z); q.setClipPath(p)
            q.drawTiledPixmap(rr, granite(dark), QPointF(x * 3 % 97, cy * 5 % 89))
            gg = QLinearGradient(rr.topLeft(), rr.bottomLeft())
            gg.setColorAt(0, QColor(255, 255, 255, 50 if dark else 90)); gg.setColorAt(1, QColor(0, 0, 0, 90 if dark else 60))
            q.setPen(Qt.NoPen); q.setBrush(QBrush(gg)); q.drawRect(rr); q.restore()
            q.setPen(QPen(QColor(0, 0, 0, 120 if dark else 70), 1 * z)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(rr, 7 * z, 7 * z)
            glyph(q, kind, c, s, P(QColor(0, 0, 0, 150), 2.6 * z, Qt.RoundCap))       # the cut
            lit_glyph(q, kind, c, s * .96, acc, z * .85, strength)
        else:
            lit_glyph(q, kind, c, s, acc, z, strength)

# ---------------------------------------------------------------- title bars
def titlebar(q, style, r, mode, title, active=True, btn='b1', hover=None, z=1.0, press=None):
    pal = PAL[mode]; dark = mode == 'dark'; fg = pal['text_tint']; acc = pal['accent']
    tb = QRectF(r.x(), r.y(), r.width(), TB * z); rad = 10 * z
    path = QPainterPath(); path.addRoundedRect(QRectF(r.x(), r.y(), r.width(), TB * z + rad), rad, rad)
    q.save(); q.setClipPath(path); q.setClipRect(tb, Qt.IntersectClip)
    if style == 't1':                                       # granite title bar, carved groove glowing along its foot
        q.drawTiledPixmap(tb, granite(dark), QPointF(0, 0))
        g = QLinearGradient(tb.topLeft(), tb.bottomLeft())
        g.setColorAt(0, QColor(255, 255, 255, 34 if dark else 60)); g.setColorAt(.5, QColor(0, 0, 0, 0)); g.setColorAt(1, QColor(0, 0, 0, 50 if dark else 30))
        q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawRect(tb)
        if not active: q.setBrush(C(pal['bg_color'], 90)); q.drawRect(tb)
        y = tb.bottom() - 4.5 * z
        q.setPen(QPen(QColor(0, 0, 0, 150), 2.2 * z)); q.drawLine(QPointF(tb.left() + 10 * z, y), QPointF(tb.right() - 10 * z, y))
        if active:
            for w_, a in ((7, 40), (3.5, 90), (1.3, 230)): q.setPen(P(C(acc, a), w_ * z, Qt.RoundCap)); q.drawLine(QPointF(tb.left() + 10 * z, y), QPointF(tb.right() - 10 * z, y))
        q.setPen(QPen(QColor(255, 255, 255, 40 if dark else 120), 1 * z)); q.drawLine(QPointF(tb.left() + 10 * z, y + 2 * z), QPointF(tb.right() - 10 * z, y + 2 * z))
    elif style == 't2':                                     # plain bar in the window colour, glowing groove along the top edge
        q.setPen(Qt.NoPen); q.setBrush(C(pal['primary_container_bg'] if not dark else pal['bg_color'])); q.drawRect(tb)
        y = tb.top() + 2.2 * z
        if active:
            for w_, a in ((8, 30), (4, 80), (1.6, 240)): q.setPen(P(C(acc, a), w_ * z, Qt.FlatCap)); q.drawLine(QPointF(tb.left(), y), QPointF(tb.right(), y))
        else:
            q.setPen(QPen(C(pal['neutral_tint'], 90), 1.2 * z)); q.drawLine(QPointF(tb.left(), y), QPointF(tb.right(), y))
    else:                                                   # t3: plain Breeze in the palette colours
        q.setPen(Qt.NoPen); q.setBrush(C(pal['secondary_container_bg'] if active else pal['primary_container_bg'])); q.drawRect(tb)
        q.setPen(QPen(C(pal['neutral_tint'], 60), 1)); q.drawLine(tb.bottomLeft(), tb.bottomRight())
    q.restore()
    # app icon + title
    ic = QRectF(tb.left() + 12 * z, tb.center().y() - 8 * z, 16 * z, 16 * z)
    q.setPen(Qt.NoPen); q.setBrush(C(acc, 230 if active else 120)); q.drawRoundedRect(ic, 3 * z, 3 * z)
    q.setBrush(C('#ffffff', 200)); q.drawRect(QRectF(ic.x() + 3 * z, ic.y() + 5 * z, 10 * z, 2 * z))
    tcol = fg if active else pal['neutral_tint']
    text(q, QRectF(tb.left(), tb.top() + (1 * z if style == 't2' else -1 * z), tb.width(), tb.height()), title, tcol, 10.5 * z, True, Qt.AlignCenter)
    by = tb.center().y() + (1 * z if style == 't2' else -1 * z)
    if btn.endswith('l'): buttons_lit(q, btn, tb.right() - 6 * z, by, mode, active, hover, press, z)
    else: buttons(q, btn, tb.right() - 8 * z, by, mode, active, hover, z)

# ---------------------------------------------------------------- window content (a Dolphin-like file manager)
def content(q, r, mode, active):
    pal = PAL[mode]; dark = mode == 'dark'; fg = pal['text_tint']; dim = pal['neutral_tint']; acc = pal['accent']
    bg = pal['bg_color'] if dark else pal['primary_container_bg']; side = pal['primary_container_bg'] if dark else pal['bg_color']
    q.setPen(Qt.NoPen); q.setBrush(C(bg)); q.drawRect(r)
    tool = QRectF(r.x(), r.y(), r.width(), 40); q.setBrush(C(side)); q.drawRect(tool)
    for i, w_ in enumerate((26, 26, 26, 300)):
        x = r.x() + 12 + sum((26, 26, 26, 300)[:i]) + i * 8
        q.setBrush(C(fg, 25)); q.drawRoundedRect(QRectF(x, r.y() + 8, w_, 24), 5, 5)
    text(q, QRectF(r.x() + 120, r.y() + 8, 300, 24), '  Home  ›  Pictures  ›  Wallpapers', dim, 9.5)
    sb = QRectF(r.x(), r.y() + 40, 190, r.height() - 40); q.setBrush(C(side)); q.drawRect(sb)
    for i, s in enumerate(['Home', 'Desktop', 'Documents', 'Downloads', 'Music', 'Pictures', 'Videos', 'Trash']):
        yy = sb.y() + 14 + i * 30
        if s == 'Pictures':
            q.setPen(Qt.NoPen); q.setBrush(C(acc, 70 if active else 35)); q.drawRoundedRect(QRectF(sb.x() + 6, yy - 2, sb.width() - 12, 26), 5, 5)
        q.setPen(Qt.NoPen); q.setBrush(C(acc if s == 'Pictures' else dim, 220)); q.drawRoundedRect(QRectF(sb.x() + 16, yy + 4, 14, 12), 2, 2)
        text(q, QRectF(sb.x() + 40, yy, 140, 22), s, fg, 10)
    for i in range(12):
        cx = r.x() + 230 + (i % 6) * 130; cy = r.y() + 70 + (i // 6) * 140
        q.setPen(Qt.NoPen); q.setBrush(C(mix(acc, bg, .25).name())); q.drawRoundedRect(QRectF(cx + 14, cy + 10, 72, 56), 6, 6)
        q.setBrush(C(acc)); q.drawRoundedRect(QRectF(cx + 14, cy + 20, 72, 46), 6, 6)
        text(q, QRectF(cx, cy + 74, 100, 20), ['Runes', 'Scenes', 'Stones', 'Oak', 'Aurora', 'Village'][i % 6] + ('' if i < 6 else ' 2'), fg, 9.5, False, Qt.AlignCenter)
    q.setPen(QPen(C(dim, 50), 1)); q.drawLine(QPointF(sb.right(), sb.top()), QPointF(sb.right(), sb.bottom()))

def window(q, style, r, mode, title, active, btn, hover=None):
    pal = PAL[mode]; rad = 10
    shadow(q, r, rad, 1.0 if active else .6)
    p = QPainterPath(); p.addRoundedRect(r, rad, rad); q.save(); q.setClipPath(p)
    content(q, QRectF(r.x(), r.y() + TB, r.width(), r.height() - TB), mode, active)
    q.restore()
    titlebar(q, style, r, mode, title, active, btn, hover)
    q.setPen(QPen(QColor(0, 0, 0, 90) if mode == 'dark' else C(pal['neutral_tint'], 90), 1)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(r, rad, rad)

def frame(style, btn, mode, out, hover='close'):
    im = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
    q.drawImage(QRect(0, 0, W, H), QImage(WALL[mode]))
    window(q, style, QRectF(90, 70, 860, 520), mode, 'Notes – Kate', False, btn)
    window(q, style, QRectF(470, 200, 1000, 580), mode, 'Wallpapers — Dolphin', True, btn, hover)
    # zoom x3 of the active title bar's right end
    zr = QRectF(40, 640, 520, 220)
    sub = QImage(int(zr.width()), int(zr.height()), QImage.Format_ARGB32_Premultiplied); sub.fill(0)
    s = QPainter(sub); s.setRenderHint(QPainter.Antialiasing)
    s.drawImage(QRectF(0, 0, zr.width(), zr.height()), im, QRectF(470 + 1000 - 520 / 3, 200 - 10, 520 / 3, 220 / 3))
    s.end()
    s = QPainter(sub); s.setRenderHint(QPainter.Antialiasing); s.setRenderHint(QPainter.SmoothPixmapTransform)
    s.scale(3, 3); s.translate(-(470 + 1000 - 520 / 3), -(200 - 10))
    titlebar(s, style, QRectF(470, 200, 1000, 580), mode, 'Wallpapers — Dolphin', True, btn, hover)
    s.end()
    q.drawImage(zr, sub)
    q.setPen(QPen(QColor('#ffffff'), 2)); q.setBrush(Qt.NoBrush); q.drawRect(zr)
    q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, 160)); q.drawRect(QRectF(zr.x() + 2, zr.bottom() - 26, 170, 24))
    text(q, QRectF(zr.x() + 8, zr.bottom() - 24, 200, 20), 'zoom ×3', '#ffffff', 9)
    q.end(); im.save(out)

def strip(btn, out):
    """Buttons close-up: dark and light, on each title bar style, states normal / hover min / hover close / inactive."""
    Wz, Hz = 1600, 900; z = 2.2
    im = QImage(Wz, Hz, QImage.Format_ARGB32_Premultiplied); im.fill(QColor('#20232b'))
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
    cols = [('normal', None, True, None), ('hover', 'max', True, None), ('clicked (halo)', None, True, 'max'), ('inactive window', None, False, None)] if btn.endswith('l') else [(a, b, c, None) for a, b, c in [('normal', None, True), ('hover', 'max', True), ('close hovered', 'close', True), ('inactive window', None, False)]]
    y = 40
    for mode in ('dark', 'light'):
        for style, nm in ((('t1', 'granite bar'), ('t2', 'groove bar')) if btn.endswith('l') else (('t1', 'granite bar'), ('t2', 'groove bar'), ('t3', 'Breeze bar'))):
            for i, (lab, hv, act, prs) in enumerate(cols):
                x = 170 + i * 357
                sub = QImage(340, int(TB * z), QImage.Format_ARGB32_Premultiplied); sub.fill(0)
                p = QPainter(sub); p.setRenderHint(QPainter.Antialiasing); p.setRenderHint(QPainter.SmoothPixmapTransform)
                p.scale(z, z); titlebar(p, style, QRectF(-80, 0, 340 / z + 80, TB), mode, '', act, btn, hv, 1.0, prs); p.end()
                q.drawImage(QPointF(x, y), sub)
                if y == 40: text(q, QRectF(x, 8, 340, 24), lab, '#c8cbd6', 10, True, Qt.AlignCenter)
            text(q, QRectF(10, y, 155, TB * z), f'{mode} · {nm}', '#c8cbd6', 9.5)
            y += TB * z + topgap
    q.end(); im.save(out)

topgap = 54
if __name__ == '__main__':
    for t, b in (('t1', 'b2l'), ('t2', 'b3l'), ('t1', 'b3l'), ('t2', 'b2l')):
        for m in ('dark', 'light'):
            frame(t, b, m, f'{OUT}/v2-{t}-{b}-{m}.png', hover=None)
    for b in ('b2l', 'b3l'): strip(b, f'{OUT}/v2-btn-{b}.png')
    print('ok')

"""Group 2b mock-ups: window frame + shadow (f1-f3) and app controls (c1-c3)."""
import math
import winmock as M
from winmock import (QImage, QPainter, QColor, QPen, QBrush, QPainterPath, QLinearGradient, QRadialGradient,
                     QRectF, QRect, Qt, QPointF, PAL, C, P, mix, text, granite, TB, W, H, WALL, OUT, halo)

# ---------------------------------------------------------------- frames + shadows
def shadow_variant(q, r, rad, kind, mode, active):
    acc = PAL[mode]['accent']
    if kind == 'f3' and active:                       # accent-tinted glow instead of a black shadow
        for i in range(26, 0, -1):
            q.setPen(Qt.NoPen); q.setBrush(C(acc, int(10 * (1 - i / 27) ** 1.5 * (3 if mode == 'dark' else 2))))
            q.drawRoundedRect(r.adjusted(-i, -i, i, i), rad + i, rad + i)
        for i in range(14, 0, -1):
            q.setBrush(QColor(0, 0, 0, int(6 / i * 4))); q.drawRoundedRect(r.adjusted(-i, -i + 5, i, i + 5), rad + i, rad + i)
        return
    big = 22 if kind == 'f1' else 16
    for i in range(big, 0, -1):
        q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, int((9 if active else 5) / i * (big / 6))))
        q.drawRoundedRect(r.adjusted(-i, -i + 7, i, i + 7), rad + i, rad + i)

def frame_edge(q, r, rad, kind, mode, active):
    pal = PAL[mode]; dark = mode == 'dark'; acc = pal['accent']
    if kind == 'f1':
        q.setPen(QPen(QColor(0, 0, 0, 110) if dark else C(pal['neutral_tint'], 110), 1)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(r, rad, rad)
    elif kind == 'f2':                                # a thin granite rim around the whole window, carved groove glows on active
        rim = 5
        outer = QPainterPath(); outer.addRoundedRect(r.adjusted(-rim, -rim, rim, rim), rad + rim, rad + rim)
        inner = QPainterPath(); inner.addRoundedRect(r, rad, rad)
        ring = outer.subtracted(inner)
        q.save(); q.setClipPath(ring); q.drawTiledPixmap(r.adjusted(-rim, -rim, rim, rim).toRect(), granite(dark)); q.restore()
        q.setPen(QPen(QColor(0, 0, 0, 140), 1)); q.setBrush(Qt.NoBrush); q.drawPath(outer)
        g = r.adjusted(-2.5, -2.5, 2.5, 2.5)
        if active:
            for w_, a in ((4, 50), (2, 110), (1, 230)): q.setPen(QPen(C(acc, a), w_)); q.drawRoundedRect(g, rad + 2.5, rad + 2.5)
        else:
            q.setPen(QPen(QColor(0, 0, 0, 120), 1.2)); q.drawRoundedRect(g, rad + 2.5, rad + 2.5)
    else:                                             # f3: hairline in the accent on the active window
        q.setPen(QPen(C(acc, 210) if active else (QColor(0, 0, 0, 100) if dark else C(pal['neutral_tint'], 100)), 1.2)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(r, rad, rad)

def win(q, r, mode, title, active, frame='f1', body=None):
    rad = 10
    shadow_variant(q, r, rad, frame, mode, active)
    p = QPainterPath(); p.addRoundedRect(r, rad, rad); q.save(); q.setClipPath(p)
    (body or M.content)(q, QRectF(r.x(), r.y() + TB, r.width(), r.height() - TB), mode, active)
    q.restore()
    M.titlebar(q, 't1', r, mode, title, active, 'b2l')
    frame_edge(q, r, rad, frame, mode, active)

def zoom(q, im, src, dst, label, redraw=None):
    sub = QImage(int(dst.width()), int(dst.height()), QImage.Format_ARGB32_Premultiplied); sub.fill(0)
    s = QPainter(sub); s.setRenderHint(QPainter.Antialiasing); s.setRenderHint(QPainter.SmoothPixmapTransform)
    s.drawImage(QRectF(0, 0, dst.width(), dst.height()), im, src)
    if redraw:
        k = dst.width() / src.width(); s.scale(k, k); s.translate(-src.x(), -src.y()); redraw(s)
    s.end()
    q.drawImage(dst, sub); q.setPen(QPen(QColor('#ffffff'), 2)); q.setBrush(Qt.NoBrush); q.drawRect(dst)
    q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, 160)); q.drawRect(QRectF(dst.x() + 2, dst.bottom() - 26, 200, 24))
    text(q, QRectF(dst.x() + 8, dst.bottom() - 24, 200, 20), label, '#ffffff', 9)

def frame_pic(kind, mode, out):
    im = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
    q.drawImage(QRect(0, 0, W, H), QImage(WALL[mode]))
    a = QRectF(90, 70, 860, 520); b = QRectF(470, 200, 1000, 580)
    win(q, a, mode, 'Notes – Kate', False, kind); win(q, b, mode, 'Wallpapers — Dolphin', True, kind)
    q.end()
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing)
    def redraw(s):
        s.drawImage(QRectF(0, 0, W, H), QImage(WALL[mode]))
        win(s, a, mode, 'Notes – Kate', False, kind); win(s, b, mode, 'Wallpapers — Dolphin', True, kind)
    zoom(q, im, QRectF(440, 176, 520 / 4, 220 / 4), QRectF(40, 640, 520, 220), 'zoom ×4 · active window corner', redraw)
    q.end(); im.save(out)

# ---------------------------------------------------------------- app controls
def controls(style):
    def body(q, r, mode, active):
        pal = PAL[mode]; dark = mode == 'dark'; fg = pal['text_tint']; dim = pal['neutral_tint']; acc = pal['accent']
        bg = pal['bg_color'] if dark else pal['primary_container_bg']; card = pal['primary_container_bg'] if dark else pal['bg_color']
        q.setPen(Qt.NoPen); q.setBrush(C(bg)); q.drawRect(r)
        x0, y0 = r.x() + 28, r.y() + 20
        stone = style == 'c2'

        def surface(rr, rad, pressed=False, raised=True):
            if stone:
                p = QPainterPath(); p.addRoundedRect(rr, rad, rad); q.save(); q.setClipPath(p)
                q.drawTiledPixmap(rr, granite(dark), QPointF(rr.x() % 61, rr.y() % 53))
                g = QLinearGradient(rr.topLeft(), rr.bottomLeft())
                top, bot = (QColor(255, 255, 255, 45 if dark else 80), QColor(0, 0, 0, 80 if dark else 50))
                if pressed: top, bot = bot, top
                g.setColorAt(0, top); g.setColorAt(1, bot); q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawRect(rr); q.restore()
                q.setPen(QPen(QColor(0, 0, 0, 110 if dark else 70), 1)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(rr, rad, rad)
            else:
                q.setPen(QPen(C(dim, 90), 1)); q.setBrush(C(mix(card, fg, .06).name()))
                q.drawRoundedRect(rr, rad, rad)

        def groove(rr, rad):                         # a carved track (sliders, progress, scrollbar, fields)
            if style == 'c1':
                q.setPen(QPen(C(dim, 90), 1)); q.setBrush(C(mix(bg, fg, .08).name())); q.drawRoundedRect(rr, rad, rad); return
            q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, 95 if dark else 40)); q.drawRoundedRect(rr, rad, rad)
            q.setPen(QPen(QColor(0, 0, 0, 120 if dark else 60), 1)); q.drawLine(QPointF(rr.left() + rad, rr.top() + .5), QPointF(rr.right() - rad, rr.top() + .5))
            q.setPen(QPen(QColor(255, 255, 255, 30 if dark else 140), 1)); q.drawLine(QPointF(rr.left() + rad, rr.bottom() - .5), QPointF(rr.right() - rad, rr.bottom() - .5))

        def fill(rr, rad):                           # accent fill inside a track
            if style == 'c1':
                q.setPen(Qt.NoPen); q.setBrush(C(acc)); q.drawRoundedRect(rr, rad, rad); return
            for k, a in ((3, 50), (1.5, 90)):
                q.setPen(Qt.NoPen); q.setBrush(C(acc, a)); q.drawRoundedRect(rr.adjusted(-k, -k, k, k), rad + k, rad + k)
            q.setBrush(C(mix(acc, '#ffffff', .2).name())); q.drawRoundedRect(rr, rad, rad)

        # tabs
        tabs = ['General', 'Appearance', 'Advanced']; tx = x0
        for i, t in enumerate(tabs):
            w_ = 120; rr = QRectF(tx, y0, w_, 34)
            if i == 1:
                if style == 'c1': q.setPen(Qt.NoPen); q.setBrush(C(acc)); q.drawRect(QRectF(rr.x(), rr.bottom() - 3, w_, 3))
                else:
                    for k, a in ((5, 40), (2.5, 100), (1, 240)): q.setPen(QPen(C(acc, a), k)); q.drawLine(QPointF(rr.x() + 8, rr.bottom() - 2), QPointF(rr.right() - 8, rr.bottom() - 2))
            text(q, rr, t, fg if i == 1 else dim, 10, i == 1, Qt.AlignCenter); tx += w_ + 4
        q.setPen(QPen(C(dim, 70), 1)); q.drawLine(QPointF(x0, y0 + 35), QPointF(r.right() - 28, y0 + 35))
        y = y0 + 60
        # buttons
        for i, (lab, st) in enumerate((('Apply', 'default'), ('Cancel', 'normal'), ('Pressed', 'pressed'))):
            rr = QRectF(x0 + i * 140, y, 124, 34)
            if st == 'pressed' and style != 'c1':
                for k in range(10, 0, -1):
                    q.setPen(Qt.NoPen); q.setBrush(C(acc, int(16 + 10 * (10 - k) / 10))); q.drawRoundedRect(rr.adjusted(-k, -k, k, k), 7 + k, 7 + k)
            surface(rr, 7 if style != 'c3' else 9, pressed=st == 'pressed')
            if st == 'default':
                if style == 'c1': q.setPen(QPen(C(acc), 1.6)); q.setBrush(C(acc, 40)); q.drawRoundedRect(rr, 7, 7)
                else:
                    for k, a in ((3, 60), (1.4, 220)): q.setPen(QPen(C(acc, a), k)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(rr.adjusted(1, 1, -1, -1), 7, 7)
            if st == 'pressed' and style == 'c1': q.setPen(Qt.NoPen); q.setBrush(C(acc, 90)); q.drawRoundedRect(rr, 7, 7)
            text(q, rr, lab, fg, 10, st == 'default', Qt.AlignCenter)
        y += 64
        # checkboxes, radios, switch
        for i, (lab, on) in enumerate((('Show hidden files', True), ('Open folders in tabs', False))):
            rr = QRectF(x0, y + i * 34, 18, 18)
            if style == 'c1':
                q.setPen(QPen(C(acc if on else dim), 1.4)); q.setBrush(C(acc) if on else C(bg)); q.drawRoundedRect(rr, 4, 4)
                if on: M.glyph(q, 'min', rr.center(), 0, QPen(QColor(0, 0, 0, 0)))
            else:
                groove(rr, 4)
            if on:
                pen = P(C('#ffffff') if style == 'c1' else C(mix(acc, '#ffffff', .3).name()), 2.2, Qt.RoundCap)
                if style != 'c1':
                    for k, a in ((6, 50), (3.6, 110)): q.setPen(P(C(acc, a), k, Qt.RoundCap)); q.drawPolyline([QPointF(rr.x() + 4, rr.y() + 9.5), QPointF(rr.x() + 8, rr.y() + 13.5), QPointF(rr.x() + 14.5, rr.y() + 5)])
                q.setPen(pen); q.drawPolyline([QPointF(rr.x() + 4, rr.y() + 9.5), QPointF(rr.x() + 8, rr.y() + 13.5), QPointF(rr.x() + 14.5, rr.y() + 5)])
            text(q, QRectF(rr.right() + 12, rr.y() - 3, 260, 24), lab, fg, 10)
        sx = x0 + 330
        for i, (lab, on) in enumerate((('Light', False), ('Dark', True))):
            c = QPointF(sx + 9, y + 9 + i * 34)
            if style == 'c1': q.setPen(QPen(C(acc if on else dim), 1.4)); q.setBrush(C(bg)); q.drawEllipse(c, 9, 9)
            else: groove(QRectF(c.x() - 9, c.y() - 9, 18, 18), 9)
            if on:
                if style != 'c1': q.setPen(Qt.NoPen); q.setBrush(C(acc, 70)); q.drawEllipse(c, 7, 7)
                q.setPen(Qt.NoPen); q.setBrush(C(acc if style == 'c1' else mix(acc, '#ffffff', .25).name())); q.drawEllipse(c, 4.5, 4.5)
            text(q, QRectF(c.x() + 18, c.y() - 12, 200, 24), lab, fg, 10)
        # toggle switch
        tr = QRectF(sx + 170, y, 44, 22)
        groove(tr, 11) if style != 'c1' else (q.setPen(Qt.NoPen), q.setBrush(C(acc)), q.drawRoundedRect(tr, 11, 11))
        if style != 'c1': fill(tr.adjusted(3, 3, -3, -3), 8)
        kn = QRectF(tr.right() - 20, tr.y() + 2, 18, 18)
        if style == 'c2': surface(kn, 9)
        else: q.setPen(QPen(C(dim, 80), 1)); q.setBrush(C('#ffffff')); q.drawEllipse(kn)
        text(q, QRectF(tr.right() + 12, tr.y() - 1, 200, 24), 'Animations', fg, 10)
        y += 92
        # slider
        text(q, QRectF(x0, y - 12, 200, 24), 'Glow strength', fg, 10)
        tr = QRectF(x0 + 150, y - 3, 360, 6); groove(tr, 3); fill(QRectF(tr.x(), tr.y(), 230, 6), 3)
        kn = QRectF(tr.x() + 230 - 10, y - 10, 20, 20)
        if style == 'c2': surface(kn, 10)
        elif style == 'c3':
            q.setPen(Qt.NoPen); q.setBrush(C(acc, 60)); q.drawEllipse(kn.adjusted(-4, -4, 4, 4)); q.setBrush(C(mix(acc, '#ffffff', .15).name())); q.drawEllipse(kn)
        else: q.setPen(QPen(C(acc), 1.4)); q.setBrush(C(bg)); q.drawEllipse(kn)
        y += 46
        # text field (focused) + combo
        tf = QRectF(x0, y, 300, 34)
        if style == 'c1': q.setPen(QPen(C(acc), 1.6)); q.setBrush(C(mix(bg, fg, .04).name())); q.drawRoundedRect(tf, 6, 6)
        else:
            groove(tf, 6)
            for k, a in ((4, 50), (1.4, 220)): q.setPen(QPen(C(acc, a), k)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(tf.adjusted(-1, -1, 1, 1), 7, 7)
        text(q, tf.adjusted(12, 0, 0, 0), 'Yggdrasil|', fg, 10)
        cb = QRectF(x0 + 330, y, 180, 34); surface(cb, 7)
        text(q, cb.adjusted(12, 0, 0, 0), 'Ink & watercolour', fg, 10)
        M.glyph(q, 'min', QPointF(0, 0), 0, QPen(QColor(0, 0, 0, 0)))
        q.setPen(P(C(acc if style != 'c1' else fg), 1.6, Qt.RoundCap)); q.drawPolyline([QPointF(cb.right() - 22, cb.center().y() - 3), QPointF(cb.right() - 17, cb.center().y() + 2), QPointF(cb.right() - 12, cb.center().y() - 3)])
        y += 62
        # progress
        text(q, QRectF(x0, y - 12, 200, 24), 'Downloading set', fg, 10)
        tr = QRectF(x0 + 150, y - 4, 360, 8); groove(tr, 4); fill(QRectF(tr.x(), tr.y(), 250, 8), 4)
        text(q, QRectF(tr.right() + 12, y - 12, 80, 24), '69 %', dim, 9.5)
        # scrollbar on the right
        sr = QRectF(r.right() - 16, r.y() + 60, 8, r.height() - 80); groove(sr, 4)
        hr = QRectF(sr.x(), sr.y() + 40, 8, 120)
        if style == 'c1': q.setPen(Qt.NoPen); q.setBrush(C(dim, 160)); q.drawRoundedRect(hr, 4, 4)
        else: fill(hr, 4)
    return body

def controls_pic(style, mode, out):
    im = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
    q.drawImage(QRect(0, 0, W, H), QImage(WALL[mode]))
    wr = QRectF(560, 60, 700, 560)
    win(q, wr, mode, 'Settings — Runes', True, 'f1', controls(style))
    q.end()
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing)
    def redraw(s):
        s.drawImage(QRectF(0, 0, W, H), QImage(WALL[mode])); win(s, wr, mode, 'Settings — Runes', True, 'f1', controls(style))
    zoom(q, im, QRectF(580, 170, 520 / 2.2, 300 / 2.2), QRectF(30, 560, 520, 300), 'zoom ×2.2', redraw)
    q.end(); im.save(out)

if __name__ == '__main__':
    for k in ('f1', 'f2', 'f3'):
        for m in ('dark', 'light'): frame_pic(k, m, f'{OUT}/fr-{k}-{m}.png')
    for k in ('c1', 'c2', 'c3'):
        for m in ('dark', 'light'): controls_pic(k, m, f'{OUT}/ct-{k}-{m}.png')
    print('ok')

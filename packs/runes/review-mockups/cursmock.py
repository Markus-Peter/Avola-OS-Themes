"""Group 3 mock-ups: Runes mouse pointers, 3 designs (k1 clean, k2 carved stone, k3 glowing rune)."""
import math
import winmock as M
import g2b
from winmock import (QImage, QPainter, QColor, QPen, QBrush, QPainterPath, QLinearGradient, QRectF, QRect, Qt, QPointF,
                     PAL, C, P, mix, text, granite, W, H, WALL, OUT, halo)
from PySide6.QtGui import QTransform

# ---------------------------------------------------------------- shapes on a 32-unit grid (hot spot noted)
def poly(pts):
    p = QPainterPath(); p.moveTo(*pts[0])
    for x, y in pts[1:]: p.lineTo(x, y)
    p.closeSubpath(); return p

def arrow():
    return poly([(4, 3), (4, 25), (9.2, 20.2), (13, 28.5), (16.6, 27), (12.9, 18.9), (20, 18.6)])

def hand():
    p = QPainterPath()
    p.addRoundedRect(QRectF(11, 2.5, 5, 15), 2.5, 2.5)                        # index finger
    for x, top in ((16, 10), (20.5, 11), (25, 12.5)): p.addRoundedRect(QRectF(x - .3, top, 4.8, 9), 2.4, 2.4)
    palm = QPainterPath(); palm.addRoundedRect(QRectF(9, 13, 20.5, 16.5), 5, 5)
    thumb = poly([(11, 22), (6.2, 16.5), (4.6, 18.3), (9.5, 26.5)])
    return p.united(palm).united(thumb).simplified()

def ibeam():
    p = QPainterPath()
    p.addRect(QRectF(14.6, 6, 2.8, 20))
    p.addRoundedRect(QRectF(10, 4, 12, 3), 1.5, 1.5); p.addRoundedRect(QRectF(10, 25, 12, 3), 1.5, 1.5)
    return p.simplified()

def resize():
    a = poly([(5, 5), (14, 5), (11, 8), (24, 21), (27, 18), (27, 27), (18, 27), (21, 24), (8, 11), (5, 14)])
    return a

def move():
    p = QPainterPath()
    for ang in (0, 90, 180, 270):
        t = QTransform().translate(16, 16).rotate(ang).translate(-16, -16)
        p = p.united(t.map(poly([(16, 2.5), (21.5, 8.5), (17.6, 8.5), (17.6, 16), (14.4, 16), (14.4, 8.5), (10.5, 8.5)])))
    return p.simplified()

def forbidden():
    o = QPainterPath(); o.addEllipse(QPointF(16, 16), 11, 11)
    i = QPainterPath(); i.addEllipse(QPointF(16, 16), 7.6, 7.6)
    ring = o.subtracted(i)
    bar = QTransform().translate(16, 16).rotate(45).translate(-16, -16).map(poly([(14.3, 5.5), (17.7, 5.5), (17.7, 26.5), (14.3, 26.5)]))
    return ring.united(bar.intersected(o)).simplified()

def busy_ring():
    o = QPainterPath(); o.addEllipse(QPointF(16, 16), 11.5, 11.5)
    i = QPainterPath(); i.addEllipse(QPointF(16, 16), 7.2, 7.2)
    return o.subtracted(i)

SHAPES = [('Arrow', arrow), ('Link', hand), ('Text', ibeam), ('Busy', busy_ring), ('Resize', resize), ('Move', move), ('Not allowed', forbidden)]
# simple rune strokes in a unit box (x 0..1, y 0..1): fehu, uruz, jera, ansuz, raido, kaunan, gebo, wunjo
# (Markus 2026-12-13: no rune with a right-wing history – never algiz, tiwaz, othala, sowilo, hagalaz; thurisaz left out too)
RUNES = [[[(.3,0),(.3,1)],[(.3,.15),(.75,0)],[(.3,.45),(.75,.3)]],
         [[(.25,1),(.25,0),(.75,.3),(.75,1)]],
         [[(.45,.05),(.2,.3),(.45,.55)],[(.55,.45),(.8,.7),(.55,.95)]],
         [[(.3,0),(.3,1)],[(.3,0),(.75,.25)],[(.3,.3),(.75,.55)]],
         [[(.3,0),(.3,1)],[(.3,0),(.75,.22),(.3,.45),(.75,1)]],
         [[(.7,0),(.3,.5),(.7,1)]],
         [[(.2,0),(.8,1)],[(.8,0),(.2,1)]],
         [[(.3,0),(.3,1)],[(.3,0),(.75,.25),(.3,.5)]]]

def rune(q, i, cx, cy, size, col, width):
    q.setPen(P(col, width, Qt.RoundCap)); q.setBrush(Qt.NoBrush)
    for st in RUNES[i]:
        pts = [QPointF(cx + (x - .5) * size, cy + (y - .5) * size) for x, y in st]
        for a, b in zip(pts, pts[1:]): q.drawLine(a, b)

# ---------------------------------------------------------------- styles
def draw(q, style, name, path, mode, x, y, s, phase=0.0):
    """Draw one pointer at (x,y), s = pixels per unit (1 = 32 px pointer)."""
    pal = PAL[mode]; dark = mode == 'dark'; acc = pal['accent']
    q.save(); q.translate(x, y); q.scale(s, s)
    # soft drop shadow
    q.save(); q.translate(.9, 1.4)
    for k, a in ((2.2, 20), (1.2, 35), (.5, 50)):
        q.setPen(QPen(QColor(0, 0, 0, a), k)); q.setBrush(QColor(0, 0, 0, a)); q.drawPath(path)
    q.restore()
    if style == 'k1':                                     # clean: solid fill + contrasting outline, accent only where it means something
        fillc = QColor('#1b1f2e') if dark else QColor('#ffffff'); edge = QColor('#ffffff') if dark else QColor('#1b1f2e')
        q.setPen(QPen(edge, 1.5)); q.setBrush(fillc); q.drawPath(path)
        if name == 'Busy':
            q.setPen(P(C(acc), 3, Qt.RoundCap)); q.setBrush(Qt.NoBrush)
            q.drawArc(QRectF(6.6, 6.6, 18.8, 18.8), int(-phase * 16 * 360), 110 * 16)
        if name == 'Arrow':
            q.setPen(Qt.NoPen); q.setBrush(C(acc)); q.drawEllipse(QPointF(5.6, 6.6), 1.3, 1.3)
    elif style == 'k2':                                   # carved stone: granite body, bevel, glowing carved groove inside the edge
        q.save(); q.setClipPath(path)
        q.drawTiledPixmap(QRectF(0, 0, 32, 32), granite(dark), QPointF(13, 7))
        g = QLinearGradient(QPointF(0, 0), QPointF(0, 32))
        g.setColorAt(0, QColor(255, 255, 255, 60 if dark else 70)); g.setColorAt(1, QColor(0, 0, 0, 90 if dark else 50))
        q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawRect(QRectF(0, 0, 32, 32))
        # groove: an inset copy of the outline
        for w_, a in ((2.6, 60), (1.4, 140), (.6, 255)):
            q.setPen(QPen(C(mix(acc, '#ffffff', .2).name() if w_ < 1 else acc, a), w_)); q.setBrush(Qt.NoBrush)
            q.drawPath(QTransform().translate(16, 16).scale(.0, .0).translate(-16, -16).map(path) if False else path)
        q.restore()
        q.setPen(QPen(QColor(0, 0, 0, 200) if dark else QColor(40, 44, 58, 220), .9)); q.setBrush(Qt.NoBrush); q.drawPath(path)
        if name == 'Busy':
            for i in range(8):
                a = 2 * math.pi * i / 8 - math.pi / 2; lit = (i - phase * 8) % 8
                al = max(0.15, 1 - lit / 3.0) if lit < 3 else .15
                rune(q, i, 16 + 9.35 * math.cos(a), 16 + 9.35 * math.sin(a), 4.2, C(mix(acc, '#ffffff', .3).name(), int(255 * al)), 1.0)
    else:                                                 # k3 glowing rune: dark/light glass body, the outline glows in the accent
        body = QColor(18, 22, 34, 215) if dark else QColor(255, 255, 255, 225)
        q.setPen(Qt.NoPen); q.setBrush(body); q.drawPath(path)
        k = .45 if name == 'Busy' else 1
        for w_, a in ((4.2, 35), (2.4, 90), (1.3, 200)):
            q.setPen(P(C(acc, int(a * k)), w_, Qt.RoundCap)); q.setBrush(Qt.NoBrush); q.drawPath(path)
        q.setPen(QPen(C(mix(acc, '#ffffff', .55).name(), int(255 * k)), .6)); q.drawPath(path)
        if name == 'Busy':
            for i in range(8):
                a = 2 * math.pi * i / 8 - math.pi / 2; lit = (i - phase * 8) % 8
                al = max(0.2, 1 - lit / 3.0) if lit < 3 else .2
                rune(q, i, 16 + 9.35 * math.cos(a), 16 + 9.35 * math.sin(a), 4.2, C(mix(acc, '#ffffff', .45).name(), int(255 * al)), 1.0)
    q.restore()

import cv2, numpy as np
def _blur(path):
    a = cv2.imread(path); a = cv2.resize(a, (W, 450), interpolation=cv2.INTER_AREA); a = cv2.GaussianBlur(a, (0, 0), 9)
    a = cv2.cvtColor(a, cv2.COLOR_BGR2RGB).copy(); return QImage(a.data, a.shape[1], a.shape[0], a.shape[1] * 3, QImage.Format_RGB888).copy()
BLUR = {m: _blur(WALL[m]) for m in ('dark', 'light')}

def sheet(style, out):
    im = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
    for row, mode in enumerate(('dark', 'light')):
        band = QRectF(0, row * 450, W, 450)
        q.drawImage(band, BLUR[mode])
        q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, 90) if mode == 'dark' else QColor(255, 255, 255, 110)); q.drawRect(band)
        tc = '#ffffff' if mode == 'dark' else '#1b1f2e'
        text(q, QRectF(30, band.y() + 14, 600, 28), f'{"Dark" if mode == "dark" else "Light"} set', tc, 12, True)
        for i, (nm, fn) in enumerate(SHAPES):
            cx = 40 + i * 222
            draw(q, style, nm, fn(), mode, cx, band.y() + 60, 4.0, .15)        # 128 px
            draw(q, style, nm, fn(), mode, cx + 20, band.y() + 270, 1.5, .15)  # 48 px
            draw(q, style, nm, fn(), mode, cx + 110, band.y() + 282, 1.0, .15)  # 32 px
            text(q, QRectF(cx, band.y() + 345, 200, 24), nm, tc, 10.5, True)
            text(q, QRectF(cx, band.y() + 368, 200, 22), '48 px · 32 px', tc, 9)
    q.end(); im.save(out)

def context(style, mode, out):
    im = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
    q.drawImage(QRect(0, 0, W, H), QImage(WALL[mode]))
    g2b.win(q, QRectF(90, 70, 860, 520), mode, 'Notes – Kate', False, 'f1')
    g2b.win(q, QRectF(470, 200, 1000, 580), mode, 'Wallpapers — Dolphin', True, 'f1')
    draw(q, style, 'Arrow', arrow(), mode, 1012, 352, 1.0)       # over the "Oak" folder
    draw(q, style, 'Link', hand(), mode, 620, 440, 1.0)            # over "Pictures" in the sidebar
    draw(q, style, 'Busy', busy_ring(), mode, 1290, 470, 1.0, .3)
    q.end()
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing)
    def redraw(s):
        s.drawImage(QRectF(0, 0, W, H), QImage(WALL[mode]))
        g2b.win(s, QRectF(90, 70, 860, 520), mode, 'Notes – Kate', False, 'f1'); g2b.win(s, QRectF(470, 200, 1000, 580), mode, 'Wallpapers — Dolphin', True, 'f1')
        draw(s, style, 'Arrow', arrow(), mode, 1012, 352, 1.0)
    g2b.zoom(q, im, QRectF(980, 330, 520 / 4, 220 / 4), QRectF(40, 640, 520, 220), 'zoom ×4 · real size 32 px', redraw)
    q.end(); im.save(out)

if __name__ == '__main__':
    for k in ('k1', 'k2', 'k3'):
        sheet(k, f'{OUT}/cur-{k}-sheet.png')
        for m in ('dark', 'light'): context(k, m, f'{OUT}/cur-{k}-{m}.png')
    print('ok')

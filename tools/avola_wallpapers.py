"""Avola OS wallpapers (Markus's picks, 19 Dec 2026): Arches, Gold thread, Ripples, Folded light – each dark and light.

draw(kind, mode, w, h) → a w×h BGR picture (numpy uint8). Everything is placed in fractions of the screen and sized by
k = short side / 1080, so each screen shape is framed on its own. Used by tools/avola.py.
"""
import math

import cv2
import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient

KINDS = ('arches', 'thread', 'ripples', 'folded')
NAMES = {'arches': 'Arches', 'thread': 'Gold thread', 'ripples': 'Ripples', 'folded': 'Folded light'}
M = {'dark': dict(bg='#0E0F13', bg2='#15171D', line='#E9E9EC', gold='#E6C15A', deep='#0A0B0E'),
     'light': dict(bg='#EEEEF1', bg2='#F7F7F9', line='#17181B', gold='#B08A1E', deep='#E2E2E7')}


def _col(c, a):
    x = QColor(c); x.setAlphaF(max(0.0, min(1.0, a))); return x


class Pic:
    def __init__(self, w, h, m):
        self.w, self.h, self.m = w, h, m
        self.k = min(w, h) / 1080
        self.im = QImage(w, h, QImage.Format_RGB32); self.im.fill(QColor(m['bg']))
        self.q = QPainter(self.im); self.q.setRenderHint(QPainter.Antialiasing)

    def vignette(self, strength):
        w, h = self.w, self.h
        g = QRadialGradient(QPointF(w / 2, h * .55), max(w, h) * .75)
        g.setColorAt(0, _col(self.m['bg2'], 0)); g.setColorAt(1, _col(self.m['deep'], strength))
        self.q.fillRect(0, 0, w, h, QBrush(g))

    def arch(self, cx, base, aw, ah, colour, alpha, width):
        p = QPainterPath(); r = aw / 2
        p.moveTo(cx - r, base); p.lineTo(cx - r, base - ah + r); p.arcTo(QRectF(cx - r, base - ah, aw, aw), 180, -180); p.lineTo(cx + r, base)
        self.q.setPen(QPen(_col(colour, alpha), width * self.k)); self.q.setBrush(Qt.NoBrush); self.q.drawPath(p)

    def done(self):
        self.q.end()
        a = np.frombuffer(bytes(self.im.constBits()), np.uint8).reshape(self.h, self.w, 4)[..., :3]
        return a.astype(np.float32)


def _glow(b, m, cx, cy, rx, ry, a, light):
    """soft gold light, drawn at quarter size"""
    h, w = b.shape[:2]
    s = np.zeros((h // 4, w // 4), np.float32)
    cv2.ellipse(s, (int(cx / 4), int(cy / 4)), (max(1, int(rx / 4)), max(1, int(ry / 4))), 0, 0, 360, 1, -1)
    s = cv2.GaussianBlur(s, (0, 0), max(rx, ry) / 10)
    s = cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR)[..., None]
    g = np.array(QColor(m['gold']).getRgb()[2::-1], np.float32)
    return b * (1 - s * a * .5) + s * a * .5 * g if light else b + s * g * a


def arches(p, light):
    m, w, h, k = p.m, p.w, p.h, p.k
    p.vignette(.25 if light else .6)
    base = h * (.80 if h > w else .86)
    # the reviewed look on 16:9: nine arches 300…1500 wide (1080 lines), 150 apart; wider screens get more of the same outside
    aw = 1500 * k
    widths = [aw - j * 150 * k for j in range(9)]
    while widths[0] < w * 1.05:
        widths.insert(0, widths[0] + 150 * k)
    for aw in widths:
        t = 1 - min(1, aw / (1500 * k))
        a = (.16 - .10 * t) if light else (.14 - .09 * t)
        p.arch(w / 2, base, aw, min(aw * 1.18, h * 1.4), m['line'], a, 2.2)
    p.q.setPen(QPen(_col(m['line'], .12 if light else .08), 2 * k)); p.q.drawLine(QPointF(0, base), QPointF(w, base))
    p.arch(w / 2, base, 200 * k, 330 * k, m['gold'], .9, 6)
    b = p.done()
    b = _glow(b, m, w / 2, base - 150 * k, 170 * k, 220 * k, .24, light)
    return _glow(b, m, w / 2, base + 40 * k, 620 * k, 60 * k, .12, light)


def thread(p, light):
    m, w, h, k = p.m, p.w, p.h, p.k
    p.vignette(.2 if light else .5)
    y0 = h * (.66 if h > w else .62)
    waves = max(1.4, 2.0 * (w / h) / (16 / 9))          # about two waves across a 16:9 screen, more on wider ones

    def curve(dy, amp, ph):
        path = QPainterPath(); n = 240
        for i in range(n + 1):
            x = w * i / n
            y = y0 + dy * k + amp * k * math.sin(i / n * math.pi * waves + ph) + 60 * k * math.sin(i / n * math.pi * waves * 2.5 + ph * 2)
            path.moveTo(x, y) if i == 0 else path.lineTo(x, y)
        return path
    p.q.setBrush(Qt.NoBrush)
    for j in range(7):
        p.q.setPen(QPen(_col(m['line'], (.07 + .012 * j) if light else (.05 + .01 * j)), 1.6 * k))
        p.q.drawPath(curve(-140 + j * 26, 110 - j * 6, .4 + j * .07))
    p.q.setPen(QPen(_col(m['gold'], .85), 3.2 * k, Qt.SolidLine, Qt.RoundCap)); p.q.drawPath(curve(46, 70, .95))
    return _glow(p.done(), m, w * .5, y0 + 40 * k, w * .36, 90 * k, .05, light)


def ripples(p, light):
    m, w, h, k = p.m, p.w, p.h, p.k
    p.vignette(.25 if light else .6)
    cx, cy = w * .5, h * (.66 if h > w else .70)
    n = int(max(w, h) / (120 * k) * .55) + 8
    p.q.setBrush(Qt.NoBrush)
    for i in range(1, n):
        rx = i * 120 * k; ry = rx * .28
        a = (.2 if light else .16) * (1 - i / n)
        p.q.setPen(QPen(_col(m['line'], a), 2 * k)); p.q.drawEllipse(QPointF(cx, cy), rx, ry)
    p.q.setPen(QPen(_col(m['gold'], .9), 3 * k)); p.q.drawEllipse(QPointF(cx, cy), 46 * k, 13 * k)
    p.q.setPen(Qt.NoPen); p.q.setBrush(_col(m['gold'], .95)); p.q.drawEllipse(QPointF(cx, cy), 6 * k, 6 * k)
    return _glow(p.done(), m, cx, cy, 120 * k, 40 * k, .2, light)


def folded(p, light):
    m, w, h, k = p.m, p.w, p.h, p.k
    planes = [[(0, h * .55), (w * .62, h * .18), (w, h * .42), (w, h), (0, h)],
              [(0, h * .78), (w * .45, h * .40), (w, h * .70), (w, h), (0, h)],
              [(w * .2, h), (w * .7, h * .62), (w, h * .88), (w, h)]]
    for i, pl in enumerate(planes):
        path = QPainterPath(); path.moveTo(*pl[0])
        for pt in pl[1:]:
            path.lineTo(*pt)
        path.closeSubpath()
        g = QLinearGradient(0, 0, 0, h)
        g.setColorAt(0, _col(m['line'], (.03 + .025 * i) if light else (.025 + .02 * i))); g.setColorAt(1, _col(m['line'], 0))
        p.q.setPen(Qt.NoPen); p.q.setBrush(QBrush(g)); p.q.drawPath(path)
    p.q.setPen(QPen(_col(m['line'], .16 if light else .12), 1.6 * k))
    p.q.drawLine(QPointF(0, h * .55), QPointF(w * .62, h * .18)); p.q.drawLine(QPointF(w * .62, h * .18), QPointF(w, h * .42))
    p.q.setPen(QPen(_col(m['gold'], .85), 3 * k, Qt.SolidLine, Qt.RoundCap)); p.q.drawLine(QPointF(0, h * .78), QPointF(w * .45, h * .40))
    p.vignette(.15 if light else .45)
    return _glow(p.done(), m, w * .45, h * .40, 160 * k, 90 * k, .12, light)


def draw(kind, mode, w, h):
    p = Pic(w, h, M[mode])
    b = {'arches': arches, 'thread': thread, 'ripples': ripples, 'folded': folded}[kind](p, mode == 'light')
    # a fixed, faint grain against banding in the dark gradients (same seed → same picture)
    noise = np.random.default_rng(1).normal(0, .6, (h, w, 1)).astype(np.float32)
    return np.clip(b + noise + .5, 0, 255).astype(np.uint8)

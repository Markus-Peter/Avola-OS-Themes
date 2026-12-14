"""Shared drawing for the start-up and login parts (boot menu, boot splash, login, lock, splash after login).

Ported from packs/runes/review-mockups (g4mock / g4v2) so the generators no longer depend on the mock-up folder.
Everything is drawn at one size (W×H) and reads its stone from theme.json (plasma.runes.stone) – no colours
are hard-coded except the gold of the pre-login parts (GOLD, Markus's pick).
"""
import json
import math
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (QBrush, QColor, QFont, QGuiApplication, QImage, QLinearGradient,  # noqa: E402
                           QPainter, QPainterPath, QPen, QPixmap, QRadialGradient)
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

from .. import spec as S  # noqa: E402
from . import plasma as PL  # noqa: E402

_app = QGuiApplication.instance() or QGuiApplication([])

W, H = 1920, 1080                 # every picture of the pre-login parts (16:9; the TUXEDO's 16:10 crops the sides)
GOLD = '#E8C35A'                  # pre-login gold (settings spec rule 3)
GOLD_DARK = '#9A7414'             # gold on light backgrounds
RUNES_OK = (0, 1, 2, 3, 4, 5, 6, 7)   # indices into RUNES below – see the rune list (no right-wing history)
SCENE_STONES = S.ROOT / 'packs' / 'runes' / 'scenes' / 'standing-stones' / 'previews' / 'winter-2200-ink-watercolour.jpg'
LOGO_SVG = (S.ROOT / 'branding' / 'gladsheim-logo-yggdrasil.svg').read_text()
RUNE_NAMES = ('fehu', 'uruz', 'jera', 'ansuz', 'raido', 'kaunan', 'gebo', 'wunjo')

# simple rune strokes in a unit box (x 0..1, y 0..1) – same drawings as the mock-ups
RUNES = [[[(.3, 0), (.3, 1)], [(.3, .15), (.75, 0)], [(.3, .45), (.75, .3)]],
         [[(.25, 1), (.25, 0), (.75, .3), (.75, 1)]],
         [[(.45, .05), (.2, .3), (.45, .55)], [(.55, .45), (.8, .7), (.55, .95)]],
         [[(.3, 0), (.3, 1)], [(.3, 0), (.75, .25)], [(.3, .3), (.75, .55)]],
         [[(.3, 0), (.3, 1)], [(.3, 0), (.75, .22), (.3, .45), (.75, 1)]],
         [[(.7, 0), (.3, .5), (.7, 1)]],
         [[(.2, 0), (.8, 1)], [(.8, 0), (.2, 1)]],
         [[(.3, 0), (.3, 1)], [(.3, 0), (.75, .25), (.3, .5)]]]


def stone(dark=True):
    """The Runes stone (base, texture amplitude, fleck) from theme.json – the same for every palette."""
    spec = json.loads((S.ROOT / 'packs' / 'runes' / 'theme.json').read_text())
    return spec['parts']['plasma']['runes']['stone']['dark' if dark else 'light']


def C(h, a=255):
    c = QColor(h); c.setAlpha(int(max(0, min(255, a)))); return c


def mix(a, b, t):
    a, b = QColor(a), QColor(b)
    return QColor(round(a.red() + (b.red() - a.red()) * t), round(a.green() + (b.green() - a.green()) * t),
                  round(a.blue() + (b.blue() - a.blue()) * t))


def pal(slug='gladsheim', mode='dark'):
    """Colours of the boot/login parts: the palette's own dark colours (the gold replaces the accent)."""
    return json.loads((S.ROOT / 'palettes' / f'{slug}.json').read_text())[mode]


# ------------------------------------------------------------------ textures and pictures
def tile_granite(dark=True, n=640, seed=7):
    """Seamless granite texture (RGB uint8, n×n) from the plasma part's noise – one tile for the whole sheet."""
    col, _ = PL.granite(n, stone(dark), dark, 1.0, seed)
    return np.ascontiguousarray(np.clip(col, 0, 255).astype(np.uint8))


def granite_pixmap(dark=True):
    t = tile_granite(dark)
    im = QImage(t.data, t.shape[1], t.shape[0], t.shape[1] * 3, QImage.Format_RGB888).copy()
    return QPixmap.fromImage(im)


def granite_background(dark=True, seed=3):
    """Screen-sized granite pattern with large darker/lighter patches and soft veins (the 'granite pattern' background)."""
    rng = np.random.default_rng(seed)

    def noise(cells):
        g = rng.standard_normal((cells, int(cells * W / H) + 1)).astype(np.float32)
        return cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC)
    low = noise(3) * .5 + noise(6) * .3 + noise(14) * .2
    vein = np.abs(noise(9) + noise(4) * .6)
    vein = np.exp(-(vein / .09) ** 2)
    base = 46 if dark else 205
    v = base + low * (16 if dark else 14) - vein * (10 if dark else 18)
    img = np.repeat(v[..., None], 3, 2) + np.array([0, 2, 7] if dark else [0, 1, 4], np.float32)
    t = tile_granite(dark).astype(np.float32)
    tt = np.tile(t, (H // t.shape[0] + 1, W // t.shape[1] + 1, 1))[:H, :W]
    img = img + (tt - tt.mean()) * .9
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = np.clip(1 - (((xx / W - .5) * 1.3) ** 2 + ((yy / H - .5) * 1.5) ** 2), 0, 1)
    img = img * (.62 + .38 * vig[..., None]) if dark else img * (.9 + .1 * vig[..., None])
    return np.clip(img, 0, 255).astype(np.uint8)


def stones_background(dark=True):
    """Blurred, darkened standing-stones render (the 'blurred standing stones' background).

    The render is the winter-night picture for dark; the light variant is only used by the lock and splash parts."""
    a = cv2.imread(str(SCENE_STONES))
    h, w = a.shape[:2]
    if w / h > W / H:                       # cover: crop the sides, keep the middle
        nw = int(h * W / H); a = a[:, (w - nw) // 2:(w - nw) // 2 + nw]
    else:
        nh = int(w * H / W); a = a[(h - nh) // 2:(h - nh) // 2 + nh]
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)
    a = cv2.GaussianBlur(a, (0, 0), 14)
    a = (a * .55).astype(np.uint8)
    rgb = cv2.cvtColor(a, cv2.COLOR_BGR2RGB)
    if not dark:
        rgb = (rgb * .75 + 255 * .25).astype(np.uint8)
    return np.ascontiguousarray(rgb)


def background_array(kind, dark=True):
    return granite_background(dark) if kind == 'granite' else stones_background(dark)


def to_qimage(a):
    a = np.ascontiguousarray(a)
    return QImage(a.data, a.shape[1], a.shape[0], a.shape[1] * 3, QImage.Format_RGB888).copy()


# ------------------------------------------------------------------ painting primitives
def new_canvas(w=W, h=H, transparent=True):
    fmt = QImage.Format_ARGB32_Premultiplied if transparent else QImage.Format_RGB32
    im = QImage(w, h, fmt)
    if transparent:
        im.fill(QColor(0, 0, 0, 0))
    q = QPainter(im)
    q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
    return im, q


def text(q, r, s, col, px=17, bold=False, align=Qt.AlignLeft | Qt.AlignVCenter, family='Inter'):
    f = QFont(family); f.setPixelSize(px); f.setBold(bold); q.setFont(f); q.setPen(QColor(col)); q.drawText(r, align, s)


def logo(q, c, size, col, glow=0.0):
    """The Yggdrasil logo, drawn in one colour; glow > 0 puts a soft halo behind it."""
    if glow:
        g = QRadialGradient(c, size * .75); k = QColor(col)
        for t, a in ((0, .45 * glow), (.6, .18 * glow), (1, 0)):
            k.setAlphaF(a); g.setColorAt(t, QColor(k))
        q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawEllipse(c, size * .75, size * .75)
    r = QSvgRenderer(QByteArray(LOGO_SVG.replace('currentColor', QColor(col).name()).encode()))
    r.render(q, QRectF(c.x() - size / 2, c.y() - size / 2, size, size))


def carved_logo(q, c, size, gran, acc, dark=True):
    """The logo carved into a round granite stone, the cut glowing in the accent colour."""
    R = size * .62
    p = QPainterPath(); p.addEllipse(c, R, R)
    q.save(); q.setClipPath(p)
    q.drawTiledPixmap(QRectF(c.x() - R, c.y() - R, 2 * R, 2 * R), gran)
    g = QRadialGradient(c + QPointF(-R * .3, -R * .35), R * 1.4)
    g.setColorAt(0, QColor(255, 255, 255, 45 if dark else 70)); g.setColorAt(1, QColor(0, 0, 0, 120 if dark else 70))
    q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawEllipse(c, R, R); q.restore()
    q.setPen(QPen(QColor(0, 0, 0, 150), 1.5)); q.setBrush(Qt.NoBrush); q.drawEllipse(c, R, R)
    logo(q, c + QPointF(0, 1.5), size, '#000000')          # the dark cut
    logo(q, c, size, acc)
    logo(q, c, size, mix(acc, '#ffffff', .35).name())


def rune(q, i, cx, cy, size, col, width):
    q.setPen(QPen(col, width, Qt.SolidLine, Qt.RoundCap)); q.setBrush(Qt.NoBrush)
    for st in RUNES[i]:
        pts = [QPointF(cx + (x - .5) * size, cy + (y - .5) * size) for x, y in st]
        for a, b in zip(pts, pts[1:]):
            q.drawLine(a, b)


def rune_ring(q, c, R, acc, lit=2.3, size=14, width=2.0, base=.18, light=False, only_glow=False):
    """16 runes on a ring; `lit` is the position of the light (fractional index), the rest fade out behind it."""
    size *= 1.5; width *= 1.4; base = max(base, .32)
    for i in range(16):
        a = 2 * math.pi * i / 16 - math.pi / 2
        d = (lit - i) % 16
        al = max(base, 1 - d / 4) if d < 4 else base
        x, y = c.x() + R * math.cos(a), c.y() + R * math.sin(a)
        if d < 1.5:
            g = QRadialGradient(QPointF(x, y), size * 1.4); k = QColor(acc)
            k.setAlphaF(.35); g.setColorAt(0, QColor(k)); k.setAlphaF(0); g.setColorAt(1, QColor(k))
            q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawEllipse(QPointF(x, y), size * 1.4, size * 1.4)
        if not only_glow:
            rune(q, i % 8, x, y, size, C(mix(acc, '#000000' if light else '#ffffff', .25 if light else .3).name(), int(255 * al)), width)


def slab(q, r, tex, acc, rad=18, groove=True, dark=True):
    """Carved panel: granite (or flat fill when tex is None), soft drop shadow, glowing groove on the edge."""
    p = QPainterPath(); p.addRoundedRect(r, rad, rad)
    for i in range(20, 0, -1):
        q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, int(6 / i * 5)))
        q.drawRoundedRect(r.adjusted(-i, -i + 8, i, i + 8), rad + i, rad + i)
    q.save(); q.setClipPath(p)
    if tex is not None:
        q.drawTiledPixmap(r, tex)
    g = QLinearGradient(r.topLeft(), r.bottomLeft())
    g.setColorAt(0, QColor(255, 255, 255, 30 if dark else 60)); g.setColorAt(1, QColor(0, 0, 0, 50 if dark else 25))
    q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawRect(r); q.restore()
    if groove:
        gr = r.adjusted(7, 7, -7, -7)
        q.setPen(QPen(QColor(0, 0, 0, 140), 2.4)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(gr, rad - 7, rad - 7)
        for w_, a in ((7, 35), (3.5, 90), (1.4, 230)):
            q.setPen(QPen(C(acc, a), w_)); q.drawRoundedRect(gr, rad - 7, rad - 7)
    q.setPen(QPen(QColor(0, 0, 0, 120) if dark else C('#000000', 60), 1)); q.setBrush(Qt.NoBrush)
    q.drawRoundedRect(r, rad, rad)


def glow_edge(q, r, acc, rad=8):
    """A glowing accent outline (the selected item / focused field)."""
    for w_, a in ((7, 40), (3, 110), (1.3, 240)):
        q.setPen(QPen(C(acc, a), w_)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(r, rad, rad)


def save_jpg(im, path, quality=92):
    """GRUB reads baseline JPEG only (Fedora's signed GRUB has no PNG) – RGB, no alpha, no progressive scan."""
    im.convertToFormat(QImage.Format_RGB32).save(str(path), 'JPEG', quality)


def save_png(im, path):
    im.save(str(path), 'PNG')

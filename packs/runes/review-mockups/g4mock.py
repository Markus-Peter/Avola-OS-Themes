"""Group 4 mock-ups: boot menu, boot splash, login, splash after login, lock screen – each in std1 / std2 / runes."""
import math, os
import numpy as np, cv2
import winmock as M
from winmock import (QImage, QPainter, QColor, QPen, QBrush, QPainterPath, QLinearGradient, QRadialGradient, QRectF, QRect,
                     Qt, QPointF, PAL, C, P, mix, text, granite, W, H, WALL, OUT)
from cursmock import rune
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import QByteArray

LOGO = open('/home/claude/themes/branding/gladsheim-logo-yggdrasil.svg').read()
YGG = '/home/claude/themes/packs/runes/scenes/yggdrasil/'

def logo(q, c, size, col, glow=0.0):
    if glow:
        g = QRadialGradient(c, size * .75); k = QColor(col)
        for t, a in ((0, .45 * glow), (.6, .18 * glow), (1, 0)): k.setAlphaF(a); g.setColorAt(t, QColor(k))
        q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawEllipse(c, size * .75, size * .75)
    r = QSvgRenderer(QByteArray(LOGO.replace('currentColor', QColor(col).name()).encode()))
    r.render(q, QRectF(c.x() - size / 2, c.y() - size / 2, size, size))

def carved_logo(q, c, size, mode, acc):
    """The logo carved into a round granite stone, the cut glowing in the accent."""
    dark = 'light' not in mode; R = size * .62
    p = QPainterPath(); p.addEllipse(c, R, R)
    q.save(); q.setClipPath(p); q.drawTiledPixmap(QRectF(c.x() - R, c.y() - R, 2 * R, 2 * R), granite(dark))
    g = QRadialGradient(c + QPointF(-R * .3, -R * .35), R * 1.4)
    g.setColorAt(0, QColor(255, 255, 255, 45 if dark else 70)); g.setColorAt(1, QColor(0, 0, 0, 120 if dark else 70))
    q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawEllipse(c, R, R); q.restore()
    q.setPen(QPen(QColor(0, 0, 0, 150), 1.5)); q.setBrush(Qt.NoBrush); q.drawEllipse(c, R, R)
    logo(q, c + QPointF(0, 1.5), size, '#000000')          # the dark cut
    logo(q, c, size, acc, 0.0)
    logo(q, c, size * 1.0, mix(acc, '#ffffff', .35).name())

def rune_ring(q, c, R, acc, lit=2.3, size=14, width=2.0, base=.18, light=False):
    size *= 1.5; width *= 1.4; base = max(base, .32)
    for i in range(16):
        a = 2 * math.pi * i / 16 - math.pi / 2; d = (lit - i) % 16
        al = max(base, 1 - d / 4) if d < 4 else base
        if d < 1.5:
            g = QRadialGradient(QPointF(c.x() + R * math.cos(a), c.y() + R * math.sin(a)), size * 1.4); k = QColor(acc)
            k.setAlphaF(.35); g.setColorAt(0, QColor(k)); k.setAlphaF(0); g.setColorAt(1, QColor(k))
            q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawEllipse(QPointF(c.x() + R * math.cos(a), c.y() + R * math.sin(a)), size * 1.4, size * 1.4)
        rune(q, i % 8, c.x() + R * math.cos(a), c.y() + R * math.sin(a), size, C(mix(acc, '#000000' if light else '#ffffff', .25 if light else .3).name(), int(255 * al)), width)

def bgimg(path, blur=0, dim=0, light=False):
    a = cv2.imread(path); a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)
    if blur: a = cv2.GaussianBlur(a, (0, 0), blur)
    if dim: a = (a * (1 - dim) + (255 if light else 0) * dim).astype(np.uint8)
    a = cv2.cvtColor(a, cv2.COLOR_BGR2RGB).copy()
    return QImage(a.data, W, H, W * 3, QImage.Format_RGB888).copy()

def slab(q, r, mode, rad=18, groove=True, texture=True):
    pal = PAL[mode]; dark = 'light' not in mode; acc = pal['accent']
    p = QPainterPath(); p.addRoundedRect(r, rad, rad)
    for i in range(20, 0, -1): q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, int(6 / i * 5))); q.drawRoundedRect(r.adjusted(-i, -i + 8, i, i + 8), rad + i, rad + i)
    q.save(); q.setClipPath(p)
    if texture: q.drawTiledPixmap(r, granite(dark))
    else: q.setPen(Qt.NoPen); q.setBrush(C(pal['primary_container_bg'], 235)); q.drawRect(r)
    g = QLinearGradient(r.topLeft(), r.bottomLeft()); g.setColorAt(0, QColor(255, 255, 255, 30 if dark else 60)); g.setColorAt(1, QColor(0, 0, 0, 50 if dark else 25))
    q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawRect(r); q.restore()
    if groove:
        gr = r.adjusted(7, 7, -7, -7)
        q.setPen(QPen(QColor(0, 0, 0, 140), 2.4)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(gr, rad - 7, rad - 7)
        for w_, a in ((7, 35), (3.5, 90), (1.4, 230)): q.setPen(QPen(C(acc, a), w_)); q.drawRoundedRect(gr, rad - 7, rad - 7)
    q.setPen(QPen(QColor(0, 0, 0, 120) if dark else C(pal['neutral_tint'], 120), 1)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(r, rad, rad)

def field(q, r, mode, level, label, focus=False, password=False):
    pal = PAL[mode]; dark = 'light' not in mode; fg = pal['text_tint']; acc = pal['accent']
    if level == 'std1':
        q.setPen(QPen(C(acc) if focus else C(pal['neutral_tint'], 150), 1.4 if focus else 1)); q.setBrush(C(pal['bg_color'], 230)); q.drawRoundedRect(r, 7, 7)
    else:
        q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, 110 if dark else 45)); q.drawRoundedRect(r, 8, 8)
        q.setPen(QPen(QColor(255, 255, 255, 35 if dark else 150), 1)); q.drawLine(QPointF(r.left() + 8, r.bottom() - .5), QPointF(r.right() - 8, r.bottom() - .5))
        if focus:
            for w_, a in ((6, 45), (2.6, 110), (1.2, 235)): q.setPen(QPen(C(acc, a), w_)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(r, 8, 8)
    if password:
        for i in range(7): q.setPen(Qt.NoPen); q.setBrush(C(fg)); q.drawEllipse(QPointF(r.x() + 22 + i * 16, r.center().y()), 4.2, 4.2)
    else: text(q, r.adjusted(16, 0, 0, 0), label, fg, 12)

def button(q, r, mode, level, label):
    pal = PAL[mode]; acc = pal['accent']
    if level == 'runes':
        q.save(); p = QPainterPath(); p.addRoundedRect(r, 8, 8); q.setClipPath(p); q.drawTiledPixmap(r, granite('light' not in mode)); q.restore()
        for w_, a in ((5, 50), (1.6, 230)): q.setPen(QPen(C(acc, a), w_)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(r, 8, 8)
        text(q, r, label, PAL[mode]['text_tint'], 12, True, Qt.AlignCenter)
    elif level == 'std2':
        for k in range(8, 0, -1): q.setPen(Qt.NoPen); q.setBrush(C(acc, 10 + (8 - k) * 3)); q.drawRoundedRect(r.adjusted(-k, -k, k, k), 8 + k, 8 + k)
        q.setBrush(C(acc)); q.drawRoundedRect(r, 8, 8); text(q, r, label, '#ffffff', 12, True, Qt.AlignCenter)
    else:
        q.setPen(Qt.NoPen); q.setBrush(C(acc)); q.drawRoundedRect(r, 7, 7); text(q, r, label, '#ffffff', 12, True, Qt.AlignCenter)

def new():
    im = QImage(W, H, QImage.Format_ARGB32_Premultiplied); q = QPainter(im)
    q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform); return im, q

# ---------------------------------------------------------------- 1 boot menu (GRUB) – one look, dark
def grub(level, out):
    mode = 'dark'; pal = PAL[mode]; acc = pal['accent']; fg = pal['text_tint']
    im, q = new()
    if level == 'runes': q.drawTiledPixmap(QRectF(0, 0, W, H), granite(True)); q.fillRect(QRectF(0, 0, W, H), QColor(0, 0, 0, 90))
    else: q.fillRect(QRectF(0, 0, W, H), C(pal['bg_color']))
    c = QPointF(W / 2, 200)
    if level == 'std1': logo(q, c, 170, acc)
    elif level == 'std2': logo(q, c, 170, acc, 1.0); logo(q, c, 170, mix(acc, '#ffffff', .3).name())
    else: carved_logo(q, c, 190, mode, acc)
    entries = ['Gladsheim 45.20261213 (ostree:0)', 'Gladsheim 45.20261206 (ostree:1)', 'UEFI Firmware Settings']
    box = QRectF(W / 2 - 430, 380, 860, 64 * len(entries) + 40)
    if level == 'std2': slab(q, box, mode, 16, True, False)
    if level == 'runes': slab(q, box, mode, 16, True, True)
    for i, e in enumerate(entries):
        r = QRectF(box.x() + 30, box.y() + 20 + i * 64, box.width() - 60, 54)
        if i == 0:
            if level == 'std1': q.setPen(Qt.NoPen); q.setBrush(C(acc)); q.drawRoundedRect(r, 6, 6)
            else:
                q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, 110)); q.drawRoundedRect(r, 8, 8)
                for w_, a in ((7, 40), (3, 110), (1.3, 240)): q.setPen(QPen(C(acc, a), w_)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(r, 8, 8)
        text(q, r.adjusted(24, 0, 0, 0), e, '#ffffff' if (i == 0 and level == 'std1') else fg, 17, i == 0)
    text(q, QRectF(0, H - 90, W, 30), 'Starts automatically in 5 s  ·  ↑ ↓ to choose, Enter to boot', pal['neutral_tint'], 12, False, Qt.AlignCenter)
    q.end(); im.save(out)

# ---------------------------------------------------------------- 2 boot splash (Plymouth)
def plymouth(level, out):
    mode = 'dark'; pal = PAL[mode]; acc = pal['accent']
    im, q = new(); q.fillRect(QRectF(0, 0, W, H), QColor('#000000') if level == 'std1' else C(pal['bg_color']))
    c = QPointF(W / 2, H / 2 - 30)
    if level == 'std1':
        logo(q, c, 200, mix(acc, '#ffffff', .15).name())
        for i in range(5):
            q.setPen(Qt.NoPen); q.setBrush(C('#ffffff', 230 if i == 2 else 70)); q.drawEllipse(QPointF(W / 2 - 40 + i * 20, c.y() + 190), 5, 5)
    elif level == 'std2':
        logo(q, c, 200, acc, 1.0); logo(q, c, 200, mix(acc, '#ffffff', .3).name())
        rune_ring(q, c, 175, acc, 5.3, 16, 2.2)
    else:
        q.drawTiledPixmap(QRectF(0, 0, W, H), granite(True)); q.fillRect(QRectF(0, 0, W, H), QColor(0, 0, 0, 120))
        carved_logo(q, c, 220, mode, acc); rune_ring(q, c, 200, acc, 5.3, 16, 2.2)
    text(q, QRectF(0, H - 110, W, 30), 'Gladsheim', pal['neutral_tint'], 13, True, Qt.AlignCenter)
    q.end(); im.save(out)

# ---------------------------------------------------------------- 3 login (SDDM)
def login(level, mode, out):
    pal = PAL[mode]; acc = pal['accent']; fg = pal['text_tint']; dark = 'light' not in mode
    im, q = new()
    if level == 'std1': q.drawImage(0, 0, bgimg(YGG + f'base-{mode}.jpg', 0, .15, not dark))
    else: q.drawImage(0, 0, bgimg(WALL[mode], 6 if level == 'std2' else 3, .25, not dark))
    card = QRectF(W / 2 - 230, 150, 460, 560)
    if level == 'std2': slab(q, card, mode, 22, True, False)
    elif level == 'runes': slab(q, card, mode, 22, True, True)
    c = QPointF(W / 2, 270)
    if level == 'std1': logo(q, c, 150, pal['palette']['accent_yellow'])
    elif level == 'std2': logo(q, c, 150, acc, 1.0); logo(q, c, 150, mix(acc, '#ffffff', .3).name())
    else: carved_logo(q, c, 150, mode, acc)
    text(q, QRectF(card.x(), 380, card.width(), 40), 'Markus', fg, 18, True, Qt.AlignCenter)
    field(q, QRectF(card.x() + 50, 440, card.width() - 100, 48), mode, level, '', True, True)
    button(q, QRectF(card.x() + 50, 510, card.width() - 100, 48), mode, level, 'Log in')
    text(q, QRectF(card.x(), 590, card.width(), 30), 'Plasma (Wayland)   ·   Other user', pal['neutral_tint'], 10.5, False, Qt.AlignCenter)
    text(q, QRectF(40, 30, 400, 40), '19:52', '#ffffff' if dark else '#1b1f2e', 22, True)
    text(q, QRectF(W - 440, 30, 400, 40), 'Sunday, 13 December', '#ffffff' if dark else '#1b1f2e', 13, False, Qt.AlignRight | Qt.AlignVCenter)
    q.end(); im.save(out)

# ---------------------------------------------------------------- 4 splash after login
def splash(level, mode, out, pk=None):
    pal = PAL[pk or mode]; acc = pal['accent']; fg = pal['text_tint']; dark = 'light' not in mode
    im, q = new()
    if level == 'runes': q.drawImage(0, 0, bgimg(WALL[mode], 10, .35, not dark))
    else: q.fillRect(QRectF(0, 0, W, H), C(pal['bg_color']))
    c = QPointF(W / 2, H / 2 - 40)
    if level == 'std1':
        logo(q, c, 180, acc)
        tr = QRectF(W / 2 - 150, c.y() + 170, 300, 6); q.setPen(Qt.NoPen); q.setBrush(C(pal['neutral_tint'], 70)); q.drawRoundedRect(tr, 3, 3)
        q.setBrush(C(acc)); q.drawRoundedRect(QRectF(tr.x(), tr.y(), 190, 6), 3, 3)
    elif level == 'std2':
        logo(q, c, 180, acc, 1.0); logo(q, c, 180, mix(acc, '#ffffff', .3).name()); rune_ring(q, c, 160, acc, 9.6, 15, 2.0, .12, not dark)
    else:
        carved_logo(q, c, 200, mode, acc); rune_ring(q, c, 185, acc, 9.6, 15, 2.0, .12, not dark)
    text(q, QRectF(0, c.y() + 220, W, 30), 'Welcome, Markus', fg, 13, False, Qt.AlignCenter)
    q.end(); im.save(out)

# ---------------------------------------------------------------- 5 lock screen
def lock(level, mode, out, pk=None):
    pal = PAL[pk or mode]; acc = pal['accent']; fg = pal['text_tint']; dark = 'light' not in mode
    im, q = new()
    q.drawImage(0, 0, bgimg(YGG + f'base-{mode}.jpg' if level == 'std1' else WALL[mode], 0 if level == 'std1' else 4, .2, not dark))
    tc = '#ffffff' if dark else '#1b1f2e'
    if level == 'std1':
        text(q, QRectF(0, 170, W, 120), '19:52', tc, 72, False, Qt.AlignCenter)
        text(q, QRectF(0, 280, W, 40), 'Sunday, 13 December', tc, 16, False, Qt.AlignCenter)
        field(q, QRectF(W / 2 - 170, 560, 340, 46), mode, level, '', True, True)
    else:
        card = QRectF(W / 2 - 300, 140, 600, 520)
        slab(q, card, mode, 22, True, level == 'runes')
        # clock digits with a carved, glowing look
        for w_, a in ((10, 25), (5, 60)):
            f = M.QFont('Inter'); f.setPixelSize(110); f.setWeight(M.QFont.Light); q.setFont(f)
        text(q, QRectF(card.x(), 190, card.width(), 130), '19:52', mix(acc, '#ffffff', .55 if dark else 0).name() if dark else mix(acc, '#000000', .25).name(), 76, False, Qt.AlignCenter)
        text(q, QRectF(card.x(), 320, card.width(), 40), 'Sunday, 13 December', fg, 15, False, Qt.AlignCenter)
        if level == 'runes': carved_logo(q, QPointF(W / 2, 420), 70, mode, acc)
        else: logo(q, QPointF(W / 2, 420), 70, acc, .8)
        field(q, QRectF(card.x() + 110, 500, card.width() - 220, 48), mode, level, '', True, True)
        text(q, QRectF(card.x(), 570, card.width(), 30), 'Markus  ·  Switch user', pal['neutral_tint'], 10.5, False, Qt.AlignCenter)
    q.end(); im.save(out)

if __name__ == '__main__':
    for lv in ('std1', 'std2', 'runes'):
        grub(lv, f'{OUT}/g4-grub-{lv}.png'); plymouth(lv, f'{OUT}/g4-ply-{lv}.png')
        for m in ('dark', 'light'):
            login(lv, m, f'{OUT}/g4-login-{lv}-{m}.png'); splash(lv, m, f'{OUT}/g4-splash-{lv}-{m}.png'); lock(lv, m, f'{OUT}/g4-lock-{lv}-{m}.png')
    print('ok')

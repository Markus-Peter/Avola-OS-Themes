"""Group 4, round 2 (Markus's notes): boot menu, boot splash and login in GOLD (they start before any user theme),
background variations (richer granite pattern / blurred scene); lock screen and splash after login follow the theme
colour – shown with the new Gold and Silver palettes."""
import math
import numpy as np, cv2
import g4mock as G
from g4mock import (QImage, QPainter, QColor, QPen, QBrush, QPainterPath, QLinearGradient, QRadialGradient, QRectF, QRect,
                    Qt, QPointF, PAL, C, P, mix, text, granite, W, H, WALL, OUT, logo, carved_logo, rune_ring, bgimg, slab, field, button)
import json
for s in ('gold', 'silver'):
    p = json.load(open(f'/home/claude/themes/palettes/{s}.json')); PAL[s + '-dark'] = p['dark']; PAL[s + '-light'] = p['light']
    PAL[s + '-dark'].setdefault('palette', {}); PAL[s + '-light'].setdefault('palette', {})
GOLD = '#E8C35A'
# the boot/login parts use a fixed gold "palette": Gladsheim dark colours with a gold accent
PAL['bootgold'] = dict(PAL['dark'], accent=GOLD)

# ---------------------------------------------------------------- backgrounds
def varied_granite(dark=True, seed=3):
    """Screen-sized granite with large-scale variation: darker/lighter patches, soft veins, the fine grain on top."""
    rng = np.random.default_rng(seed)
    def noise(cells):
        g = rng.standard_normal((cells, int(cells * W / H) + 1)).astype(np.float32)
        return cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC)
    low = noise(3) * .5 + noise(6) * .3 + noise(14) * .2
    vein = np.abs(noise(9) + noise(4) * .6); vein = np.exp(-(vein / .09) ** 2)
    base = 46 if dark else 205
    v = base + low * (16 if dark else 14) - vein * (10 if dark else 18)
    img = np.repeat(v[..., None], 3, 2) + np.array([0, 2, 7] if dark else [0, 1, 4], np.float32)
    tile = granite(dark).toImage().convertToFormat(QImage.Format_RGB888)
    t = np.frombuffer(tile.constBits(), np.uint8).reshape(tile.height(), tile.bytesPerLine())[:, :tile.width() * 3].reshape(tile.height(), tile.width(), 3).astype(np.float32)
    tt = np.tile(t, (H // t.shape[0] + 1, W // t.shape[1] + 1, 1))[:H, :W]
    img = img + (tt - tt.mean()) * .9
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = np.clip(1 - (((xx / W - .5) * 1.3) ** 2 + ((yy / H - .5) * 1.5) ** 2), 0, 1)
    img = img * (.62 + .38 * vig[..., None]) if dark else img * (.9 + .1 * vig[..., None])
    a = np.clip(img, 0, 255).astype(np.uint8).copy()
    return QImage(a.data, W, H, W * 3, QImage.Format_RGB888).copy()

VG = {True: varied_granite(True), False: varied_granite(False)}
BLUR = {'dark': bgimg(WALL['dark'], 14, .45), 'light': bgimg(WALL['light'], 14, .25, True)}

def background(q, bg, mode='dark'):
    if bg == 'pattern': q.drawImage(0, 0, VG[mode == 'dark'])
    else: q.drawImage(0, 0, BLUR[mode])

# ---------------------------------------------------------------- 1 boot menu, gold
def grub(level, bg, out):
    pal = PAL['bootgold']; acc = GOLD; fg = pal['text_tint']
    im, q = G.new(); background(q, bg)
    c = QPointF(W / 2, 200)
    if level == 'std1': logo(q, c, 170, acc)
    elif level == 'std2': logo(q, c, 170, acc, 1.0); logo(q, c, 170, mix(acc, '#ffffff', .3).name())
    else: carved_logo(q, c, 190, 'bootgold', acc)
    entries = ['Gladsheim 45.20261213 (ostree:0)', 'Gladsheim 45.20261206 (ostree:1)', 'UEFI Firmware Settings']
    box = QRectF(W / 2 - 430, 380, 860, 64 * len(entries) + 40)
    if level == 'std1':
        q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, 110)); q.drawRoundedRect(box, 14, 14)
    else: slab(q, box, 'bootgold', 16, True, level == 'runes')
    for i, e in enumerate(entries):
        r = QRectF(box.x() + 30, box.y() + 20 + i * 64, box.width() - 60, 54)
        if i == 0:
            if level == 'std1': q.setPen(Qt.NoPen); q.setBrush(C(acc)); q.drawRoundedRect(r, 6, 6)
            else:
                q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, 110)); q.drawRoundedRect(r, 8, 8)
                for w_, a in ((8, 40), (3.4, 110), (1.4, 245)): q.setPen(QPen(C(acc, a), w_)); q.setBrush(Qt.NoBrush); q.drawRoundedRect(r, 8, 8)
        text(q, r.adjusted(24, 0, 0, 0), e, '#1b1608' if (i == 0 and level == 'std1') else fg, 17, i == 0)
    text(q, QRectF(0, H - 90, W, 30), 'Starts automatically in 5 s  ·  ↑ ↓ to choose, Enter to boot', '#b9b29f', 12, False, Qt.AlignCenter)
    q.end(); im.save(out)

# ---------------------------------------------------------------- 2 boot splash, gold, clean runes
def plymouth(level, bg, out):
    acc = GOLD
    im, q = G.new(); background(q, bg)
    c = QPointF(W / 2, H / 2 - 30)
    if level == 'std1':
        logo(q, c, 200, acc)
        for i in range(5): q.setPen(Qt.NoPen); q.setBrush(C(acc, 240 if i == 2 else 80)); q.drawEllipse(QPointF(W / 2 - 40 + i * 20, c.y() + 190), 5, 5)
    elif level == 'std2':
        logo(q, c, 200, acc, 1.0); logo(q, c, 200, mix(acc, '#ffffff', .3).name()); rune_ring(q, c, 175, acc, 5.3, 16, 2.2)
    else:
        carved_logo(q, c, 220, 'bootgold', acc); rune_ring(q, c, 200, acc, 5.3, 16, 2.2)
    text(q, QRectF(0, H - 110, W, 30), 'Gladsheim', '#b9b29f', 13, True, Qt.AlignCenter)
    q.end(); im.save(out)

# ---------------------------------------------------------------- 3 login, gold
def login(level, bg, mode, out):
    pk = 'bootgold' if mode == 'dark' else 'light'
    lk = '_login' if mode == 'dark' else '_login-light'
    pal = dict(PAL[pk], accent=GOLD if mode == 'dark' else '#9A7414'); PAL[lk] = pal
    acc = pal['accent']; fg = pal['text_tint']; dark = mode == 'dark'
    im, q = G.new(); background(q, bg, mode)
    card = QRectF(W / 2 - 230, 150, 460, 560)
    if level != 'std1': slab(q, card, lk, 22, True, level == 'runes')
    else: q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, 90) if dark else QColor(255, 255, 255, 150)); q.drawRoundedRect(card, 22, 22)
    c = QPointF(W / 2, 270)
    if level == 'std1': logo(q, c, 150, GOLD if dark else '#9A7414')
    elif level == 'std2': logo(q, c, 150, acc, 1.0); logo(q, c, 150, mix(acc, '#ffffff', .3).name())
    else: carved_logo(q, c, 150, lk, acc)
    text(q, QRectF(card.x(), 380, card.width(), 40), 'Markus', fg, 18, True, Qt.AlignCenter)
    field(q, QRectF(card.x() + 50, 440, card.width() - 100, 48), lk, level, '', True, True)
    G.button(q, QRectF(card.x() + 50, 510, card.width() - 100, 48), lk, level, 'Log in')
    text(q, QRectF(card.x(), 590, card.width(), 30), 'Plasma (Wayland)   ·   Other user', pal['neutral_tint'], 10.5, False, Qt.AlignCenter)
    tc = '#ffffff' if dark else '#1b1f2e'
    text(q, QRectF(40, 30, 400, 40), '19:52', tc, 22, True); text(q, QRectF(W - 440, 30, 400, 40), 'Sunday, 13 December', tc, 13, False, Qt.AlignRight | Qt.AlignVCenter)
    q.end(); im.save(out)

if __name__ == '__main__':
    for lv in ('std1', 'std2', 'runes'):
        for bg in ('pattern', 'blur'):
            grub(lv, bg, f'{OUT}/g4b-grub-{lv}-{bg}.png'); plymouth(lv, bg, f'{OUT}/g4b-ply-{lv}-{bg}.png')
            login(lv, bg, 'dark', f'{OUT}/g4b-login-{lv}-{bg}-dark.png')
        login(lv, 'blur', 'light', f'{OUT}/g4b-login-{lv}-blur-light.png')
        # lock screen + splash after login follow the theme: show Gold dark and Silver light
        keep = (PAL['dark'], PAL['light']); PAL['dark'], PAL['light'] = PAL['gold-dark'], PAL['silver-light']
        G.lock(lv, 'dark', f'{OUT}/g4b-lock-{lv}-gold.png'); G.lock(lv, 'light', f'{OUT}/g4b-lock-{lv}-silver.png')
        G.splash(lv, 'dark', f'{OUT}/g4b-splash-{lv}-gold.png'); G.splash(lv, 'light', f'{OUT}/g4b-splash-{lv}-silver.png')
        PAL['dark'], PAL['light'] = keep
    print('ok')

"""Part: mouse pointers as Xcursor themes.

Levels (theme.json parts.cursors):
  std1  – Breeze pointers (KDE built in): nothing to build
  std2  – style "glow": dark/light glass body, the outline glows in the accent (Markus's "glowing rune")
  runes – style "stone": granite body with a bevel and a glowing carved outline (Markus's default)
The busy pointer is a ring of runes lighting up in turn – only runes without a right-wing history
(Fehu, Uruz, Jera, Ansuz, Raidō, Kaunan, Gebo, Wunjo).

One theme per palette × mode (the accent is baked in), sizes 24/32/48/64 px, written straight in the
Xcursor file format (no xcursorgen needed). Every pointer is filed under its CSS name plus the old
X11 names (extra names are symlinks).

Output: <out>/cursors/<id>/ (index.theme, cursors/*) → /usr/share/icons/<id>/
Switch: plasma-apply-cursortheme <id>
"""
import json
import math
import os
import shutil
import struct

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (QBrush, QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath, QPen,  # noqa: E402
                           QTransform)

from .. import spec as S  # noqa: E402
from . import decoration as DE  # noqa: E402

KIND = "xcursor-theme"
SIZES = (24, 32, 48, 64)
FRAMES, DELAY = 8, 90


# ------------------------------------------------------------------ shapes on a 32-unit grid
def poly(pts):
    p = QPainterPath(); p.moveTo(*pts[0])
    for x, y in pts[1:]: p.lineTo(x, y)
    p.closeSubpath(); return p


def arrow():
    return poly([(4, 3), (4, 25), (9.2, 20.2), (13, 28.5), (16.6, 27), (12.9, 18.9), (20, 18.6)])


def hand():
    p = QPainterPath()
    p.addRoundedRect(QRectF(11, 2.5, 5, 15), 2.5, 2.5)
    for x, top in ((16, 10), (20.5, 11), (25, 12.5)): p.addRoundedRect(QRectF(x - .3, top, 4.8, 9), 2.4, 2.4)
    palm = QPainterPath(); palm.addRoundedRect(QRectF(9, 13, 20.5, 16.5), 5, 5)
    return p.united(palm).united(poly([(11, 22), (6.2, 16.5), (4.6, 18.3), (9.5, 26.5)])).simplified()


def ibeam():
    p = QPainterPath(); p.addRect(QRectF(14.6, 6, 2.8, 20))
    p.addRoundedRect(QRectF(10, 4, 12, 3), 1.5, 1.5); p.addRoundedRect(QRectF(10, 25, 12, 3), 1.5, 1.5)
    return p.simplified()


def diag():
    return poly([(5, 5), (14, 5), (11, 8), (24, 21), (27, 18), (27, 27), (18, 27), (21, 24), (8, 11), (5, 14)])


def rot(path, ang, mirror=False):
    t = QTransform().translate(16, 16)
    if mirror: t = t.scale(-1, 1)
    return t.rotate(ang).translate(-16, -16).map(path)


def move():
    p = QPainterPath()
    for ang in (0, 90, 180, 270):
        p = p.united(rot(poly([(16, 2.5), (21.5, 8.5), (17.6, 8.5), (17.6, 16), (14.4, 16), (14.4, 8.5), (10.5, 8.5)]), ang))
    return p.simplified()


def forbidden():
    o = QPainterPath(); o.addEllipse(QPointF(16, 16), 11, 11)
    i = QPainterPath(); i.addEllipse(QPointF(16, 16), 7.6, 7.6)
    bar = rot(poly([(14.3, 5.5), (17.7, 5.5), (17.7, 26.5), (14.3, 26.5)]), 45)
    return o.subtracted(i).united(bar.intersected(o)).simplified()


def ring():
    o = QPainterPath(); o.addEllipse(QPointF(16, 16), 11.5, 11.5)
    i = QPainterPath(); i.addEllipse(QPointF(16, 16), 7.2, 7.2)
    return o.subtracted(i)


def cross():
    p = QPainterPath(); p.addRect(QRectF(15, 3, 2, 10)); p.addRect(QRectF(15, 19, 2, 10)); p.addRect(QRectF(3, 15, 10, 2)); p.addRect(QRectF(19, 15, 10, 2))
    return p.simplified()


# name → (shape, hot spot, badge, busy, aliases)
POINTERS = {
    'default': (arrow, (4, 3), None, False, ['left_ptr', 'arrow', 'top_left_arrow', 'left_arrow']),
    'pointer': (hand, (13.5, 3), None, False, ['hand1', 'hand2', 'pointing_hand', 'openhand', 'grab', 'grabbing', 'closedhand', 'dnd-move', 'dnd-none',
                                               '9d800788f1b08800ae810202380a0822', 'e29285e634086352946a0e7090d73106']),
    'text': (ibeam, (16, 16), None, False, ['xterm', 'ibeam', 'vertical-text']),
    'wait': (ring, (16, 16), None, True, ['watch']),
    'progress': (arrow, (4, 3), 'busy', True, ['left_ptr_watch', 'half-busy', '3ecb610c1bf2410f44200f48c40d3599', '00000000000000020006000e7e9ffc3f']),
    'not-allowed': (forbidden, (16, 16), None, False, ['crossed_circle', 'forbidden', 'no-drop', 'circle', 'dnd-no-drop', 'X_cursor', 'pirate']),
    'all-scroll': (move, (16, 16), None, False, ['fleur', 'move', 'size_all']),
    'nwse-resize': (diag, (16, 16), None, False, ['size_fdiag', 'bd_double_arrow', 'nw-resize', 'se-resize', 'top_left_corner', 'bottom_right_corner',
                                                  'c7088f0f3e6c8088236ef8e1e3e70000']),
    'nesw-resize': (lambda: rot(diag(), 0, mirror=True), (16, 16), None, False, ['size_bdiag', 'fd_double_arrow', 'ne-resize', 'sw-resize', 'top_right_corner',
                                                                                  'bottom_left_corner', 'fcf1c3c7cd4491d801f1e1c78f100000']),
    'ew-resize': (lambda: rot(diag(), -45), (16, 16), None, False, ['size_hor', 'sb_h_double_arrow', 'h_double_arrow', 'e-resize', 'w-resize', 'left_side',
                                                                     'right_side', 'col-resize', 'split_h', '028006030e0e7ebffc7f7070c0600140']),
    'ns-resize': (lambda: rot(diag(), 45), (16, 16), None, False, ['size_ver', 'sb_v_double_arrow', 'v_double_arrow', 'n-resize', 's-resize', 'top_side',
                                                                   'bottom_side', 'row-resize', 'split_v', '00008160000006810000408080010102']),
    'crosshair': (cross, (16, 16), None, False, ['cross', 'tcross', 'cell', 'color-picker']),
    'help': (arrow, (4, 3), '?', False, ['question_arrow', 'whats_this', 'left_ptr_help', 'd9ce0ab605698f320427677b458ad60b', '5c6cd98b3f3ebcb1f9c7f1c204630408']),
    'copy': (arrow, (4, 3), '+', False, ['dnd-copy', '1081e37283d90000800003c07f3ef6bf', '6407b0e94181790501fd1e167b474872']),
    'alias': (arrow, (4, 3), '↗', False, ['dnd-link', 'link', '3085a0e285430894940527032f8b26df', '640fb0e74195791501fd1ed57b41487f']),
}

RUNES = [[[(.3, 0), (.3, 1)], [(.3, .15), (.75, 0)], [(.3, .45), (.75, .3)]],
         [[(.25, 1), (.25, 0), (.75, .3), (.75, 1)]],
         [[(.45, .05), (.2, .3), (.45, .55)], [(.55, .45), (.8, .7), (.55, .95)]],
         [[(.3, 0), (.3, 1)], [(.3, 0), (.75, .25)], [(.3, .3), (.75, .55)]],
         [[(.3, 0), (.3, 1)], [(.3, 0), (.75, .22), (.3, .45), (.75, 1)]],
         [[(.7, 0), (.3, .5), (.7, 1)]],
         [[(.2, 0), (.8, 1)], [(.8, 0), (.2, 1)]],
         [[(.3, 0), (.3, 1)], [(.3, 0), (.75, .25), (.3, .5)]]]


def rune_ring(q, cx, cy, rad, size, col, phase, width=1.0, floor=.15):
    for i in range(8):
        a = 2 * math.pi * i / 8 - math.pi / 2; lit = (i - phase * 8) % 8
        al = max(floor, 1 - lit / 3.0) if lit < 3 else floor
        q.setPen(QPen(DE.C(col, 255 * al), width, Qt.SolidLine, Qt.RoundCap)); q.setBrush(Qt.NoBrush)
        x0, y0 = cx + rad * math.cos(a), cy + rad * math.sin(a)
        for st in RUNES[i]:
            pts = [QPointF(x0 + (x - .5) * size, y0 + (y - .5) * size) for x, y in st]
            for p1, p2 in zip(pts, pts[1:]): q.drawLine(p1, p2)


def render(style, name, pal, dark, gran, px, phase=0.0):
    shape, hot, badge, busy, _ = POINTERS[name]
    path = shape(); acc = pal['accent']
    im = QImage(px, px, QImage.Format_ARGB32_Premultiplied); im.fill(0)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform); q.scale(px / 32, px / 32)
    q.save(); q.translate(.9, 1.4)            # soft drop shadow
    for k, a in ((2.2, 20), (1.2, 35), (.5, 50)):
        q.setPen(QPen(QColor(0, 0, 0, a), k)); q.setBrush(QColor(0, 0, 0, a)); q.drawPath(path)
    q.restore()
    lit = DE.mixc(acc, '#ffffff', .3)
    if style == 'stone':
        q.save(); q.setClipPath(path)
        q.drawTiledPixmap(QRectF(0, 0, 32, 32), gran, QPointF(13 * 2, 7 * 2))
        g = QLinearGradient(QPointF(0, 0), QPointF(0, 32))
        g.setColorAt(0, QColor(255, 255, 255, 60 if dark else 70)); g.setColorAt(1, QColor(0, 0, 0, 90 if dark else 50))
        q.setPen(Qt.NoPen); q.setBrush(QBrush(g)); q.drawRect(QRectF(0, 0, 32, 32))
        for w_, a in ((2.6, 60), (1.4, 140), (.6, 255)):
            q.setPen(QPen(DE.C(DE.mixc(acc, '#ffffff', .2) if w_ < 1 else acc, a), w_)); q.setBrush(Qt.NoBrush); q.drawPath(path)
        q.restore()
        q.setPen(QPen(QColor(0, 0, 0, 200) if dark else QColor(40, 44, 58, 220), .9)); q.setBrush(Qt.NoBrush); q.drawPath(path)
        if busy and name == 'wait': rune_ring(q, 16, 16, 9.35, 4.2, lit, phase)
    else:
        q.setPen(Qt.NoPen); q.setBrush(QColor(18, 22, 34, 215) if dark else QColor(255, 255, 255, 225)); q.drawPath(path)
        k = .45 if name == 'wait' else 1
        for w_, a in ((4.2, 35), (2.4, 90), (1.3, 200)):
            q.setPen(QPen(DE.C(acc, a * k), w_, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); q.setBrush(Qt.NoBrush); q.drawPath(path)
        q.setPen(QPen(DE.C(DE.mixc(acc, '#ffffff', .55), 255 * k), .6)); q.drawPath(path)
        if busy and name == 'wait': rune_ring(q, 16, 16, 9.35, 4.2, DE.mixc(acc, '#ffffff', .45), phase, floor=.2)
    if badge:                                 # small accent badge at the lower right (progress, help, copy, link)
        c = QPointF(23.5, 23.5)
        q.setPen(QPen(QColor(0, 0, 0, 120), .8)); q.setBrush(QColor(18, 22, 34, 235) if dark else QColor(255, 255, 255, 240)); q.drawEllipse(c, 6.6, 6.6)
        q.setPen(QPen(DE.C(acc), 1.3)); q.setBrush(Qt.NoBrush); q.drawEllipse(c, 6.0, 6.0)
        if badge == 'busy':
            q.setPen(QPen(DE.C(lit), 1.8, Qt.SolidLine, Qt.RoundCap)); q.drawArc(QRectF(c.x() - 3.6, c.y() - 3.6, 7.2, 7.2), int(-phase * 360 * 16), 120 * 16)
        else:
            f = QFont('Inter', 7); f.setBold(True); f.setPixelSize(9); q.setFont(f); q.setPen(DE.C(lit))
            q.drawText(QRectF(c.x() - 6, c.y() - 6.4, 12, 12), Qt.AlignCenter, badge)
    q.end()
    return im, (round(hot[0] * px / 32), round(hot[1] * px / 32))


def xcursor(images):
    """images: [(size, QImage, (xhot, yhot), delay)] → Xcursor file bytes."""
    n = len(images); hdr = 16; toc = 12 * n
    chunks, pos = [], hdr + toc
    entries = []
    for size, im, (hx, hy), delay in images:
        w, h = im.width(), im.height()
        pix = bytes(im.constBits())[: w * h * 4]           # ARGB32 premultiplied, little endian = what Xcursor wants
        chunk = struct.pack('<IIIIIIIII', 36, 0xfffd0002, size, 1, w, h, hx, hy, delay) + pix
        entries.append(struct.pack('<III', 0xfffd0002, size, pos)); pos += len(chunk); chunks.append(chunk)
    return struct.pack('<4sIII', b'Xcur', hdr, 0x10000, n) + b''.join(entries) + b''.join(chunks)


def build(spec, out, only=None, preview=False):
    cfg = spec['parts']['cursors']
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
            dark = mode == 'dark'; pal = json.loads((S.ROOT / 'palettes' / f'{slug}.json').read_text())[mode]
            if e['style'] == 'stone' and mode not in grans:
                grans[mode] = DE.granite_pixmap(stone_cfg[mode], dark, strength)
            d = out / 'cursors' / tid; shutil.rmtree(d, ignore_errors=True); (d / 'cursors').mkdir(parents=True)
            for name, (_, _, _, busy, aliases) in POINTERS.items():
                imgs = []
                for px in SIZES:
                    for f in range(FRAMES if busy else 1):
                        im, hot = render(e['style'], name, pal, dark, grans.get(mode), px, f / FRAMES)
                        imgs.append((px, im, hot, DELAY if busy else 0))
                (d / 'cursors' / name).write_bytes(xcursor(imgs))
                for a in aliases:
                    os.symlink(name, d / 'cursors' / a)
            nm = e['name'].format(palette=pname.replace(' Dark', '').replace(' Light', ''), mode=mode.title())
            (d / 'index.theme').write_text(f"[Icon Theme]\nName={nm}\nComment={e['comment']}\nInherits=breeze_cursors\n")
            (d / 'cursor.theme').write_text(f"[Icon Theme]\nName={nm}\nInherits={tid}\n")
            made.setdefault(lv, {})[cid] = tid
            kb = sum(f.stat().st_size for f in (d / 'cursors').iterdir() if not f.is_symlink()) // 1024
            print(f"[cursors] {tid}: {len(POINTERS)} pointers, {kb} KB", flush=True)
    if preview:
        sheets(spec, out, grans)
    rec = {'kind': KIND, 'about': 'plasma-apply-cursortheme <id>'}
    path = spec['_dir'] / 'pack.json'; pj = json.loads(path.read_text()); old = pj.get('parts', {}).get('cursors', {})
    for lv in spec['levels']:
        e = cfg.get(lv)
        if not e:
            continue
        rec[lv] = ({'per': 'none', 'id': 'breeze_cursors', 'name': 'Breeze'} if e.get('builtin') else
                   {'per': 'palette', 'id_pattern': e['id'], 'ids': {**old.get(lv, {}).get('ids', {}), **made.get(lv, {})}})
    pj.setdefault('parts', {})['cursors'] = rec
    path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + '\n')


def sheets(spec, out, grans):
    """One review sheet per sample palette: every pointer at 64 px, plus the busy ring in 4 phases."""
    cfg = spec['parts']['cursors']; pdir = out / 'preview' / 'cursors'; pdir.mkdir(parents=True, exist_ok=True)
    pv = spec['_dir'] / 'scenes' / 'standing-stones' / 'previews'
    wall = {'dark': str(pv / 'winter-2200-ink-watercolour.jpg'), 'light': str(pv / 'summer-1400-ink-watercolour.jpg')}
    for lv in spec['levels']:
        e = cfg.get(lv)
        if not e or e.get('builtin'):
            continue
        for slug, m in (('gladsheim', 'dark'), ('gold', 'dark'), ('gladsheim', 'light'), ('moss', 'light')):
            pal = json.loads((S.ROOT / 'palettes' / f'{slug}.json').read_text())[m]; dark = m == 'dark'
            if e['style'] == 'stone' and m not in grans:
                grans[m] = DE.granite_pixmap(spec['parts']['plasma']['runes']['stone'][m], dark, 1.0)
            names = list(POINTERS)
            Wd, Hd = 100 * 9 + 40, 330
            im = QImage(Wd, Hd, QImage.Format_ARGB32_Premultiplied)
            q = QPainter(im); q.setRenderHint(QPainter.SmoothPixmapTransform)
            q.drawImage(QRectF(0, 0, Wd, Hd), QImage(wall[m]))
            q.fillRect(QRectF(0, 0, Wd, Hd), QColor(0, 0, 0, 90) if dark else QColor(255, 255, 255, 110))
            for i, n in enumerate(names):
                x, y = 30 + (i % 9) * 100, 20 + (i // 9) * 100
                c, _ = render(e['style'], n, pal, dark, grans.get(m), 64, .2)
                q.drawImage(x, y, c)
                f = QFont('Inter', 8); q.setFont(f); q.setPen(QColor(pal['text_tint']))
                q.drawText(QRectF(x - 10, y + 66, 90, 16), Qt.AlignCenter, n)
            for k in range(4):
                c, _ = render(e['style'], 'wait', pal, dark, grans.get(m), 64, k / 8)
                q.drawImage(530 + k * 90, 230, c)
            q.end()
            tid = e['id'].format(palette=slug, mode=m); im.save(str(pdir / f'{tid}.png'))
            print(f"[cursors] preview {tid}", flush=True)

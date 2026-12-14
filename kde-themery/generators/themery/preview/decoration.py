"""Review mock-ups for the decoration part: windows assembled from the generated Aurorae files
(decoration.svg frame pieces via QtSvg, button SVGs per state, rc geometry) over a wallpaper."""
import json
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QByteArray, QRect, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

from .. import spec as S  # noqa: E402
from .plasma import Frame, text  # noqa: E402

W, H = 1600, 900


def rc(path):
    out, sec = {}, None
    for line in open(path):
        line = line.strip()
        if line.startswith('['): sec = line[1:-1]; out[sec] = {}
        elif '=' in line: k, v = line.split('=', 1); out[sec][k] = v
    return out


def window(q, d, tid, pal, x, y, w, h, active, title, hover=None, press=None):
    r = rc(d / f'{tid}rc'); L = {k: int(v) for k, v in r['Layout'].items()}
    pre = 'decoration-' if active else 'decoration-inactive-'
    fr = Frame(str(d / 'decoration.svg'), pal, pre)
    pl, pr, pt, pb, b = L['PaddingLeft'], L['PaddingRight'], L['PaddingTop'], L['PaddingBottom'], L['BorderLeft']
    tb = L['TitleEdgeTop'] + L['TitleHeight'] + L['TitleEdgeBottom']
    fr.paint(q, x - pl - b, y - pt - tb, w + pl + pr + 2 * b, h + pt + pb + tb + b)
    # client area: a few lines of "content"
    wbg = pal['bg_color'] if pal is not None and 'bg_color' in pal else '#202020'
    q.fillRect(QRect(x, y, w, h), QColor(pal['primary_container_bg']))
    for i in range(6):
        q.fillRect(QRect(x + 20, y + 24 + i * 26, w // 2 - i * 30, 8), QColor(pal['neutral_tint']))
    # caption + buttons
    ty = y - tb + L['TitleEdgeTop']; th = L['TitleHeight']
    col = r['General']['ActiveTextColor' if active else 'InactiveTextColor'].split(',')
    text(q, x, ty + th / 2 + 1, title, '#%02x%02x%02x' % tuple(int(c) for c in col[:3]), 11, True, Qt.AlignHCenter) if False else None
    f = QFont('Inter', 11); f.setBold(True); q.setFont(f); q.setPen(QColor(*[int(c) for c in col[:3]]))
    q.drawText(QRectF(x, ty, w, th), Qt.AlignCenter, title)
    q.setPen(Qt.NoPen); q.setBrush(QColor(pal['accent'])); q.drawRoundedRect(QRectF(x - b + L['TitleEdgeLeft'] + 4, ty + th / 2 - 8, 16, 16), 3, 3)
    bw, bh, sp = L['ButtonWidth'], L['ButtonHeight'], L['ButtonSpacing']
    bx = x + w + b - L['TitleEdgeRight'] - bw
    for kind in ('close', 'maximize', 'minimize'):
        st = ('pressed' if press == kind else 'hover' if hover == kind else 'active')
        st = st if active else ('inactive' if st == 'active' else st + '-inactive')
        rnd = QSvgRenderer(QByteArray(open(d / f'{kind}.svg').read().encode()))
        rnd.render(q, f'{st}-center', QRectF(bx, ty + (th - bh) / 2, bw, bh))
        bx -= bw + sp


def sheets(spec, out):
    cfg = spec['parts']['decoration']; pdir = out / 'preview' / 'decoration'; pdir.mkdir(parents=True, exist_ok=True)
    pv = spec['_dir'] / 'scenes' / 'standing-stones' / 'previews'
    wall = {'dark': str(pv / 'winter-2200-ink-watercolour.jpg'), 'light': str(pv / 'summer-1400-ink-watercolour.jpg')}
    pal = lambda slug, m: json.loads((S.ROOT / 'palettes' / f'{slug}.json').read_text())[m]
    for lv in spec['levels']:
        e = cfg.get(lv)
        if not e or e.get('builtin'):
            continue
        for slug, m in (('gladsheim', 'dark'), ('gold', 'dark'), ('gladsheim', 'light'), ('ember', 'light')):
            tid = e['id'].format(palette=slug, mode=m); d = out / 'aurorae' / tid
            if not d.exists():
                continue
            p = pal(slug, m)
            im = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
            q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
            q.drawImage(QRect(0, 0, W, H), QImage(wall[m]))
            window(q, d, tid, p, 120, 150, 760, 420, False, 'Inactive window – Konsole')
            window(q, d, tid, p, 560, 330, 880, 470, True, 'Active window – Dolphin', hover='close')
            # button states strip
            sx, sy = 120, 650
            q.fillRect(QRect(sx - 20, sy - 20, 380, 200), QColor(p['bg_color'] if m == 'dark' else p['primary_container_bg']))
            for row, (lab, sts) in enumerate((('active', ('active', 'hover', 'pressed')), ('inactive', ('inactive', 'hover-inactive', 'pressed-inactive')))):
                for i, kind in enumerate(('minimize', 'maximize', 'close')):
                    for j, st in enumerate(sts):
                        rnd = QSvgRenderer(QByteArray(open(d / f'{kind}.svg').read().encode()))
                        rnd.render(q, f'{st}-center', QRectF(sx + j * 120 + i * 36, sy + row * 80, 34, 30))
            f = QFont('Inter', 10); q.setFont(f); q.setPen(QColor(p['text_tint']))
            for j, lab in enumerate(('normal', 'hover', 'pressed')):
                q.drawText(QRectF(sx + j * 120, sy + 150, 110, 20), Qt.AlignLeft, lab)
            q.end(); im.save(str(pdir / f'{tid}.png'))
            print(f"[decoration] preview {tid}", flush=True)

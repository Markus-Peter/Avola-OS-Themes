"""Review mock-ups for the Plasma-style part, drawn with QtSvg (the renderer KSvg uses): corners at their
size, edges and centre tiled like KSvg's FrameSvg. Colours come from a palette (all ColorScheme classes)."""
import glob
import json
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QByteArray, QPointF, QRect, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter, QPen, QPixmap  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

from .. import spec as S  # noqa: E402

_app = QGuiApplication.instance() or QGuiApplication([])
W, H = 1600, 900


def colourise(txt, pal):
    rep = {'.ColorScheme-Text{color:#232629;}': '.ColorScheme-Text{color:%s;}' % pal['text_tint'],
           '.ColorScheme-Background{color:#eff0f1;}': '.ColorScheme-Background{color:%s;}' % pal['primary_container_bg'],
           '.ColorScheme-Highlight{color:#3daee9;}': '.ColorScheme-Highlight{color:%s;}' % pal['accent']}
    for a, b in rep.items():
        txt = txt.replace(a, b)
    return txt


class Frame:
    def __init__(self, path, pal, prefix=''):
        self.r = QSvgRenderer(QByteArray(colourise(open(path).read(), pal).encode())); self.p = prefix; self.cache = {}

    def size(self, e):
        b = self.r.boundsOnElement(self.p + e); return b.width(), b.height()

    def img(self, e):
        if e not in self.cache:
            w, h = self.size(e)
            im = QImage(max(1, round(w)), max(1, round(h)), QImage.Format_ARGB32_Premultiplied); im.fill(0)
            q = QPainter(im); q.setRenderHint(QPainter.SmoothPixmapTransform)
            self.r.render(q, self.p + e, QRectF(0, 0, im.width(), im.height())); q.end()
            self.cache[e] = QPixmap.fromImage(im)
        return self.cache[e]

    def paint(self, q, x, y, w, h, borders=('top', 'bottom', 'left', 'right')):
        L = self.img('left').width() if 'left' in borders else 0; Rr = self.img('right').width() if 'right' in borders else 0
        T = self.img('top').height() if 'top' in borders else 0; Bt = self.img('bottom').height() if 'bottom' in borders else 0
        c = QRect(x + L, y + T, w - L - Rr, h - T - Bt)
        if self.r.elementExists(self.p + 'hint-tile-center'): q.drawTiledPixmap(c, self.img('center'))
        else: q.drawPixmap(c, self.img('center'))
        if T: q.drawTiledPixmap(QRect(x + L, y, w - L - Rr, T), self.img('top'))
        if Bt: q.drawTiledPixmap(QRect(x + L, y + h - Bt, w - L - Rr, Bt), self.img('bottom'))
        if L: q.drawTiledPixmap(QRect(x, y + T, L, h - T - Bt), self.img('left'))
        if Rr: q.drawTiledPixmap(QRect(x + w - Rr, y + T, Rr, h - T - Bt), self.img('right'))
        for cn, cx, cy, need in (('topleft', x, y, ('top', 'left')), ('topright', x + w - Rr, y, ('top', 'right')),
                                 ('bottomleft', x, y + h - Bt, ('bottom', 'left')), ('bottomright', x + w - Rr, y + h - Bt, ('bottom', 'right'))):
            if all(n in borders for n in need): q.drawPixmap(cx, cy, self.img(cn))


def text(q, x, y, s, col, size=11, bold=False, align=Qt.AlignLeft):
    f = QFont('Inter', size); f.setBold(bold); q.setFont(f); q.setPen(QColor(col))
    q.drawText(QRectF(x, y - size * 1.6, 600 if align == Qt.AlignLeft else 0, size * 2.4), align | Qt.AlignVCenter, s)


def mock(theme_dir, pal, wall, icons, layout, out):
    acc, fg, dim = pal['accent'], pal['text_tint'], pal['neutral_tint']
    panel = Frame(f'{theme_dir}/widgets/panel-background.svg', pal); dlg = Frame(f'{theme_dir}/dialogs/background.svg', pal)
    line = QSvgRenderer(QByteArray(colourise(open(f'{theme_dir}/widgets/line.svg').read(), pal).encode()))
    states = {k: Frame(f'{theme_dir}/widgets/tasks.svg', pal, k) for k in ('', 'normal-', 'focus-')}
    im = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
    q.drawImage(QRect(0, 0, W, H), QImage(wall))

    def dock_icons(x0, cy, cell, n, st):
        for i in range(n):
            x = x0 + i * cell
            states[st[i % len(st)]].paint(q, x + 2, cy - cell // 2 + 2, cell - 4, cell - 4)
            if icons:
                q.drawImage(QRect(x + (cell - 40) // 2, cy - 20, 40, 40), QImage(icons[i % len(icons)]))
    if layout == 'top':
        ph = 34; panel.paint(q, 0, 0, W, ph, borders=('bottom',))
        text(q, W / 2, ph / 2 + 2, '18:05  ·  Mon 14 Dec', fg, 11, True, Qt.AlignHCenter)
        text(q, 18, ph / 2 + 2, 'Runes', fg, 11, True)
        for i in range(4):
            q.setBrush(QColor(acc if i == 0 else dim)); q.setPen(Qt.NoPen); q.drawEllipse(QPointF(100 + i * 16, ph / 2), 4, 4)
        n, cell = 9, 56; dw = n * cell + 28; dx = (W - dw) // 2; dy = H - 84
        panel.paint(q, dx, dy, dw, 70); dock_icons(dx + 14, dy + 35, cell, n, ['', 'normal-', '', 'focus-', 'normal-', '', '', 'normal-', ''])
        px, py, pw, phh = W // 2 - 170, ph + 8, 340, 300
    else:
        ph = 46; y = H - ph; panel.paint(q, 0, y, W, ph, borders=('top',))
        dock_icons(60, y + ph // 2 + 2, 48, 9, ['normal-', '', 'focus-', 'normal-', '', '', 'normal-', '', ''])
        text(q, W - 130, y + ph / 2 + 3, '18:05', fg, 12, True)
        px, py, pw, phh = W - 360, y - 310, 340, 300
    dlg.paint(q, px, py, pw, phh)
    text(q, px + 22, py + 40, 'December 2026', fg, 13, True)
    line.render(q, 'horizontal-line', QRectF(px + 22, py + 58, pw - 44, 2))
    for i, d in enumerate(['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su']):
        text(q, px + 32 + i * 42, py + 86, d, dim, 10)
    for k in range(31):
        r, c = divmod(k, 7); xx = px + 32 + c * 42; yy = py + 116 + r * 34
        if k + 1 == 14:
            q.setBrush(QColor(acc)); q.setPen(Qt.NoPen); q.drawEllipse(QPointF(xx + 8, yy - 4), 14, 14)
        text(q, xx, yy, str(k + 1), fg, 11, k + 1 == 14)
    zx, zy = (px - 6, py - 6) if layout == 'top' else (px - 6, py + phh - 94)
    crop = im.copy(QRect(zx, zy, 170, 100)).scaled(510, 300, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    ix, iy = 24, (H - 330 if layout == 'top' else 60)
    q.setPen(QPen(QColor(fg), 2)); q.setBrush(Qt.NoBrush); q.drawImage(ix, iy, crop); q.drawRect(ix, iy, 510, 300)
    text(q, ix + 8, iy + 290, 'zoom ×3', fg, 10, True)
    q.end(); im.save(str(out))


def sheets(spec, out):
    """std2 with two palettes (dark + light), runes dark + light – top-bar layout."""
    cfg = spec['parts']['plasma']; pdir = out / 'preview' / 'plasma'; pdir.mkdir(parents=True, exist_ok=True)
    pv = spec['_dir'] / 'scenes' / 'standing-stones' / 'previews'
    wall = {'dark': str(pv / 'winter-2200-ink-watercolour.jpg'), 'light': str(pv / 'summer-1400-ink-watercolour.jpg')}
    ic = lambda m: sorted(glob.glob(str(spec['_dir'] / 'icons' / 'kde-test' / 'icons' / f'runes-{m}-test' / '48x48' / 'apps' / '*.png')))
    pal = lambda slug, m: json.loads((S.ROOT / 'palettes' / f'{slug}.json').read_text())[m]
    jobs = []
    for lv in spec['levels']:
        e = cfg.get(lv)
        if not e or e.get('builtin'):
            continue
        if e['style'] == 'smooth':
            for slug, m in (('gladsheim', 'dark'), ('gold', 'dark'), ('gladsheim', 'light'), ('moss', 'light')):
                jobs.append((out / 'plasma' / e['id'], pal(slug, m), wall[m], ic(m), f"{e['id']}-{slug}-{m}"))
        else:
            for m, ids in e['ids'].items():
                jobs.append((out / 'plasma' / ids['id'], pal('gladsheim', m), wall[m], ic(m), f"{ids['id']}-gladsheim-{m}"))
    for d, p, w, icons, name in jobs:
        mock(d, p, w, icons, 'top', pdir / f'{name}.png')
        print(f"[plasma] preview {name}", flush=True)

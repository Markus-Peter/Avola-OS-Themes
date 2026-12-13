"""Preview the Runes Plasma style the way KDE draws it: every frame element is rendered by QtSvg (the renderer KSvg
uses), corners at their size, edges and centre tiled – like KSvg's FrameSvg. Colours come from the gladsheim palette.
python3 mockup.py <style_dir> <dark|light> <top|bottom> <out.png>"""
import os, sys, json, glob
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6.QtGui import QGuiApplication, QImage, QPainter, QColor, QFont, QPixmap, QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import QByteArray, QRectF, QRect, Qt, QPointF
app = QGuiApplication([])
import os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..', '..', '..')
PAL = json.load(open(os.path.join(ROOT, 'palettes', 'gladsheim.json')))
W, H = 1600, 900
ICONS = os.path.join(HERE, '..', '..', 'icons', 'kde-test', 'icons', 'runes-{}-test', '48x48', 'apps')
# wallpapers behind the mock-up: set RUNES_WALL_DARK / RUNES_WALL_LIGHT, default = the scene previews
_PV = os.path.join(HERE, '..', '..', 'scenes', 'standing-stones', 'previews')
WALL = {'dark': os.environ.get('RUNES_WALL_DARK', os.path.join(_PV, 'winter-2200-ink-watercolour.jpg')),
        'light': os.environ.get('RUNES_WALL_LIGHT', os.path.join(_PV, 'summer-1400-ink-watercolour.jpg'))}

class Frame:
    def __init__(self, path, accent, prefix=''):
        txt = open(path).read().replace('.ColorScheme-Highlight{color:#3daee9;}', '.ColorScheme-Highlight{color:%s;}' % accent)
        self.r = QSvgRenderer(QByteArray(txt.encode())); self.p = prefix; self.cache = {}
    def size(self, e):
        b = self.r.boundsOnElement(self.p + e); return b.width(), b.height()
    def img(self, e):
        if e not in self.cache:
            w, h = self.size(e); im = QImage(max(1, round(w)), max(1, round(h)), QImage.Format_ARGB32_Premultiplied); im.fill(0)
            q = QPainter(im); q.setRenderHint(QPainter.SmoothPixmapTransform); self.r.render(q, self.p + e, QRectF(0, 0, im.width(), im.height())); q.end()
            self.cache[e] = QPixmap.fromImage(im)
        return self.cache[e]
    def paint(self, q, x, y, w, h, borders=('top', 'bottom', 'left', 'right')):
        L = self.img('left').width() if 'left' in borders else 0; Rr = self.img('right').width() if 'right' in borders else 0
        T = self.img('top').height() if 'top' in borders else 0; Bt = self.img('bottom').height() if 'bottom' in borders else 0
        if self.r.elementExists(self.p + 'hint-tile-center'): q.drawTiledPixmap(QRect(x + L, y + T, w - L - Rr, h - T - Bt), self.img('center'))
        else: q.drawPixmap(QRect(x + L, y + T, w - L - Rr, h - T - Bt), self.img('center'))
        if T: q.drawTiledPixmap(QRect(x + L, y, w - L - Rr, T), self.img('top'))
        if Bt: q.drawTiledPixmap(QRect(x + L, y + h - Bt, w - L - Rr, Bt), self.img('bottom'))
        if L: q.drawTiledPixmap(QRect(x, y + T, L, h - T - Bt), self.img('left'))
        if Rr: q.drawTiledPixmap(QRect(x + w - Rr, y + T, Rr, h - T - Bt), self.img('right'))
        for c, cx, cy, need in (('topleft', x, y, ('top', 'left')), ('topright', x + w - Rr, y, ('top', 'right')),
                                ('bottomleft', x, y + h - Bt, ('bottom', 'left')), ('bottomright', x + w - Rr, y + h - Bt, ('bottom', 'right'))):
            if all(n in borders for n in need): q.drawPixmap(cx, cy, self.img(c))

def text(q, x, y, s, col, size=11, bold=False, align=Qt.AlignLeft):
    f = QFont('Inter', size); f.setBold(bold); q.setFont(f); q.setPen(QColor(col))
    q.drawText(QRectF(x, y - size * 1.6, 600 if align == Qt.AlignLeft else 0, size * 2.4), align | Qt.AlignVCenter, s)

def main(style, mode, layout, out):
    dark = mode == 'dark'; pal = PAL[mode]; acc = pal['accent']; fg = pal['text_tint']; dim = pal['neutral_tint']
    th = f'{style}/runes-{mode}'
    panel = Frame(f'{th}/widgets/panel-background.svg', acc); dlg = Frame(f'{th}/dialogs/background.svg', acc)
    line = QSvgRenderer(f'{th}/widgets/line.svg')
    states = {k: Frame(f'{th}/widgets/tasks.svg', acc, k) for k in ('', 'normal-', 'focus-')}
    im = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
    q.drawImage(QRect(0, 0, W, H), QImage(WALL[mode]))
    icons = sorted(glob.glob(ICONS.format(mode) + '/*.png'))
    def dock_icons(x0, cy, cell, n, st):
        for i in range(n):
            x = x0 + i * cell; s = st[i % len(st)]
            states[s].paint(q, x + 2, cy - cell // 2 + 2, cell - 4, cell - 4)
            q.drawImage(QRect(x + (cell - 40) // 2, cy - 20, 40, 40), QImage(icons[i % len(icons)]))
    if layout == 'top':
        ph = 34; panel.paint(q, 0, 0, W, ph, borders=('bottom',))
        text(q, W / 2, ph / 2 + 2, '18:05  ·  Sun 13 Dec', fg, 11, True, Qt.AlignHCenter)
        text(q, 18, ph / 2 + 2, 'ᛉ  Runes', fg, 11, True)
        for i in range(4):
            q.setBrush(QColor(acc if i == 0 else dim)); q.setPen(Qt.NoPen); q.drawEllipse(QPointF(150 + i * 16, ph / 2), 4, 4)
        for i, s in enumerate(('◐', '♪', '⏻')): text(q, W - 110 + i * 32, ph / 2 + 2, s, fg, 12)
        n, cell = 9, 56; dw = n * cell + 28; dx = (W - dw) // 2; dy = H - 84
        panel.paint(q, dx, dy, dw, 70); dock_icons(dx + 14, dy + 35, cell, n, ['', 'normal-', '', 'focus-', 'normal-', '', '', 'normal-', ''])
        px, py, pw, phh = W // 2 - 170, ph + 8, 340, 300
    else:
        ph = 46; y = H - ph; panel.paint(q, 0, y, W, ph, borders=('top',))
        text(q, 18, y + ph / 2 + 3, 'ᛉ', fg, 15, True)
        dock_icons(60, y + ph // 2 + 2, 48, 9, ['normal-', '', 'focus-', 'normal-', '', '', 'normal-', '', ''])
        text(q, W - 130, y + ph / 2 + 3, '18:05', fg, 12, True)
        for i, s in enumerate(('◐', '♪', '⏻')): text(q, W - 250 + i * 32, y + ph / 2 + 3, s, fg, 12)
        px, py, pw, phh = W - 360, y - 310, 340, 300
    dlg.paint(q, px, py, pw, phh)
    text(q, px + 22, py + 40, 'December 2026', fg, 13, True)
    lw = pw - 44; line.render(q, 'horizontal-line', QRectF(px + 22, py + 58, lw, 2))
    days = ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su']
    for i, d in enumerate(days): text(q, px + 32 + i * 42, py + 86, d, dim, 10, False)
    for k in range(31):
        r, c = divmod(k + 1, 7); xx = px + 32 + c * 42; yy = py + 116 + r * 34
        if k + 1 == 13:
            q.setBrush(QColor(acc)); q.setPen(Qt.NoPen); q.drawEllipse(QPointF(xx + 8, yy - 4), 14, 14)
        text(q, xx, yy, str(k + 1), fg, 11, k + 1 == 13)
    # magnified corner so the stone texture can be judged
    zx, zy = (px - 6, py - 6) if layout == 'top' else (px - 6, py + phh - 94)
    crop = im.copy(QRect(zx, zy, 170, 100)).scaled(510, 300, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    ix, iy = 24, H - 330 if layout == 'top' else 60
    q.setPen(QPen(QColor(fg), 2)); q.setBrush(Qt.NoBrush); q.drawImage(ix, iy, crop); q.drawRect(ix, iy, 510, 300)
    text(q, ix + 8, iy + 290, 'zoom ×3', fg, 10, True)
    q.end(); im.save(out)

if __name__ == '__main__':
    main(*sys.argv[1:5])

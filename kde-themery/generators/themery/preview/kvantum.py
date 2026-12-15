"""Review sheet for the Kvantum part: controls drawn from the generated SVG the way Kvantum assembles
them (frame pieces <el>-<state>-top/… around the interior <el>-<state>)."""
import json
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QByteArray, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

from .. import spec as S  # noqa: E402

_app = QGuiApplication.instance() or QGuiApplication([])


class K:
    def __init__(self, path):
        self.r = QSvgRenderer(QByteArray(open(path).read().encode()))

    def el(self, q, eid, rect):
        if rect.width() > 0.5 and rect.height() > 0.5 and self.r.elementExists(eid):
            self.r.render(q, eid, rect)

    def frame(self, q, base, x, y, w, h, f):
        e = self.el
        e(q, base, QRectF(x + f, y + f, w - 2 * f, h - 2 * f))
        e(q, base + '-top', QRectF(x + f, y, w - 2 * f, f)); e(q, base + '-bottom', QRectF(x + f, y + h - f, w - 2 * f, f))
        e(q, base + '-left', QRectF(x, y + f, f, h - 2 * f)); e(q, base + '-right', QRectF(x + w - f, y + f, f, h - 2 * f))
        e(q, base + '-topleft', QRectF(x, y, f, f)); e(q, base + '-topright', QRectF(x + w - f, y, f, f))
        e(q, base + '-bottomleft', QRectF(x, y + h - f, f, f)); e(q, base + '-bottomright', QRectF(x + w - f, y + h - f, f, f))


def label(q, x, y, s, col, size=10, bold=False):
    f = QFont('Inter', size); f.setBold(bold); q.setFont(f); q.setPen(QColor(col)); q.drawText(QRectF(x, y, 400, 22), Qt.AlignVCenter, s)


def centred(q, r, s, col, size=10):
    f = QFont('Inter', size); q.setFont(f); q.setPen(QColor(col)); q.drawText(r, Qt.AlignCenter, s)


def sheet(d, tid, conf, out):
    k = K(str(d / f'{tid}.svg'))
    col, sec = {}, ''
    for line in open(d / f'{tid}.kvconfig'):
        line = line.strip()
        if line.startswith('['):
            sec = line[1:-1]
        elif '=' in line and line.split('=')[0].endswith('.color'):
            a, b = line.split('=', 1); col.setdefault(a, b); col.setdefault(f'{sec}/{a}', b)
    W, H = 1100, 560
    im = QImage(W, H, QImage.Format_ARGB32_Premultiplied); im.fill(QColor(col['window.color']))
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
    tx = col['window.text.color']
    label(q, 30, 14, 'Buttons: normal · hover · pressed · on · disabled', tx, 10, True)
    for i, st in enumerate(('normal', 'focused', 'pressed', 'toggled', 'disabled')):
        x = 30 + i * 140; k.frame(q, f'button-{st}', x, 44, 124, 34, 4)
        centred(q, QRectF(x, 44, 124, 34), 'Open', col['disabled.text.color'] if st == 'disabled' else
                col.get({'pressed': 'PanelButtonCommand/text.press.color', 'toggled': 'PanelButtonCommand/text.toggle.color'}.get(st, ''), tx))
    label(q, 30, 96, 'Text field: normal · focused', tx, 10, True)
    for i, st in enumerate(('normal', 'focused')):
        x = 30 + i * 260; k.frame(q, f'lineedit-{st}', x, 126, 240, 32, 4)
        label(q, x + 10, 131, 'Search files…' if i == 0 else 'runes', col['text.color'] if i else col['disabled.text.color'])
    label(q, 580, 96, 'Check boxes and radio buttons', tx, 10, True)
    for i, eid in enumerate(('checkbox-normal', 'checkbox-checked-normal', 'checkbox-checked-focused', 'checkbox-tristate-normal',
                             'radio-normal', 'radio-checked-normal', 'radio-checked-focused')):
        k.el(q, eid, QRectF(580 + i * 40, 134, 18, 18))
    label(q, 30, 176, 'Tabs: selected · normal · hover', tx, 10, True)
    k.frame(q, 'tabframe-normal', 30, 236, 520, 110, 4)
    for i, st in enumerate(('toggled', 'normal', 'focused')):
        x = 30 + i * 130; k.frame(q, f'tab-{st}', x, 204, 126, 34, 4)
        centred(q, QRectF(x, 204, 126, 34), ('Files', 'Places', 'Network')[i], tx)
    label(q, 50, 256, 'Slider and progress bar', tx, 10)
    k.frame(q, 'slider-normal', 50, 290, 300, 6, 3); k.frame(q, 'slider-toggled', 50, 290, 180, 6, 3)
    k.el(q, 'slidercursor-focused', QRectF(221, 284, 18, 18))
    k.frame(q, 'progress-normal', 50, 318, 460, 10, 4); k.frame(q, 'progress-pattern-normal', 50, 318, 290, 10, 4)
    label(q, 580, 176, 'Menu with a hovered item', tx, 10, True)
    k.frame(q, 'menu-normal', 580, 206, 240, 150, 5)
    for i, t in enumerate(('New tab', 'Open…', 'Save', 'Quit')):
        y = 216 + i * 32
        if i == 1: k.frame(q, 'menuitem-focused', 586, y, 228, 28, 4)
        label(q, 600, y + 3, t, col.get('MenuItem/text.focus.color', col['highlight.text.color']) if i == 1 else tx)
    label(q, 850, 176, 'Scroll bar', tx, 10, True)
    for i, st in enumerate(('normal', 'focused', 'pressed')):
        k.frame(q, f'scrollbarslider-{st}', 860 + i * 30, 210, 10, 120, 3)
    label(q, 30, 370, 'List with a hovered and a selected row', tx, 10, True)
    q.fillRect(QRectF(30, 400, 520, 130), QColor(col['base.color']))
    for i, t in enumerate(('Documents', 'Pictures', 'Music', 'Runes')):
        y = 404 + i * 30
        if i == 1: k.frame(q, 'itemview-focused', 34, y, 512, 28, 4)
        if i == 2: k.frame(q, 'itemview-toggled', 34, y, 512, 28, 4)
        label(q, 48, y + 3, t, col.get('ItemView/text.toggle.color', col['highlight.text.color']) if i == 2 else col['text.color'])
    label(q, 580, 370, 'Tooltip · arrows', tx, 10, True)
    k.frame(q, 'tooltip-normal', 580, 400, 220, 34, 5); label(q, 594, 406, 'Open the selected file', col['tooltip.text.color'])
    for i, a in enumerate(('up', 'down', 'left', 'right', 'plus', 'minus')):
        k.el(q, f'arrow-{a}-normal', QRectF(580 + i * 28, 450, 14, 14)); k.el(q, f'arrow-{a}-focused', QRectF(580 + i * 28, 474, 14, 14))
    q.end(); im.save(str(out))


def sheets(spec, out):
    cfg = spec['parts']['kvantum']; pdir = out / 'preview' / 'kvantum'; pdir.mkdir(parents=True, exist_ok=True)
    for lv in spec['levels']:
        e = cfg.get(lv)
        if not e or e.get('builtin'):
            continue
        for slug, m in (('gladsheim', 'dark'), ('gold', 'dark'), ('gladsheim', 'light'), ('moss', 'light')):
            tid = e['id'].format(palette=slug, mode=m); d = out / 'kvantum' / tid
            if d.exists():
                sheet(d, tid, None, pdir / f'{tid}.png'); print(f"[kvantum] preview {tid}", flush=True)

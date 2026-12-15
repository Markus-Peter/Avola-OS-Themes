"""Review desktops for a style-kit theme: wallpaper, panel, dock with folder icons, a window with the controls
(Kvantum), a file window with the folder icons, the pointer – all drawn from the built files with QtSvg.

python3 -m themery.preview.kit <pack> <preset> <mode> <out.png>"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QRect, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

_app = QApplication.instance() or QApplication([])

from .. import spec as S  # noqa: E402
from .. import designs  # noqa: E402,F401
from . import decoration as D, kvantum as KV, plasma as PL  # noqa: E402
from themekit.make import ids  # noqa: E402
from themekit.roles import roles  # noqa: E402

W, H = 1600, 900
FOLDERS = [('folder-pictures', 'Pictures'), ('folder-documents', 'Documents'), ('folder-videos', 'Videos'),
           ('folder-music', 'Music'), ('folder-download', 'Downloads'), ('folder-dropbox', 'Dropbox'),
           ('folder-development', 'Projects'), ('folder', 'Notes'), ('folder-templates', 'Templates')]


def text(q, r, s, col, px, bold=False, align=Qt.AlignLeft | Qt.AlignVCenter):
    f = QFont('Inter'); f.setPixelSize(px); f.setBold(bold); q.setFont(f); q.setPen(QColor(col)); q.drawText(r, align, s)


def desktop(pack, pid, mode, out):
    pdir = S.ROOT / 'packs' / pack; build = S.ROOT / 'build' / pack
    theme = json.loads((pdir / 'theme.json').read_text())
    preset = next(p for p in json.loads((pdir / 'presets.json').read_text()) if p['id'] == pid)
    r = roles(preset[mode]); i = ids(theme, pid, mode); kit = build / 'kit' / f'{pid}-{mode}'
    pal = {'text_tint': r['text'], 'primary_container_bg': r['window'], 'accent': r['accent'], 'neutral_tint': r['dim']}
    im = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
    wk = theme['style']['wallpaper']['kind']
    wall = build / 'wallpapers' / f'{theme["id"]}-{wk}-{pid}' / 'contents' / ('images' if mode == 'light' else 'images_dark') / '3840x2160.jpg'
    if wall.exists():
        q.drawImage(QRect(0, 0, W, H), QImage(str(wall)))
    else:
        q.fillRect(0, 0, W, H, QColor(r['desktop']))
    pl = kit / 'plasma' / i['plasma']
    panel = PL.Frame(str(pl / 'widgets/panel-background.svg'), pal)
    panel.paint(q, 0, 0, W, 34, borders=('bottom',))
    text(q, QRectF(16, 0, 300, 34), theme['name'], r['text'], 13, True)
    text(q, QRectF(0, 0, W, 34), '22:44  ·  Tue 15 Dec', r['text'], 13, True, Qt.AlignCenter)
    icons = kit / 'icons' / i['icons'] / 'places'
    n, cell = 9, 56; dw = n * cell + 28; dx = (W - dw) // 2; dy = H - 80
    panel.paint(q, dx, dy, dw, 66)
    for k, (ic, _) in enumerate(FOLDERS):
        q.drawImage(QRect(dx + 14 + k * cell + 8, dy + 13, 40, 40), QImage(str(icons / '48' / f'{ic}.svg')))
    dec = kit / 'aurorae' / i['aurorae']
    # file window (inactive), right
    fx, fy, fw, fh = 1010, 170, 500, 420
    D.window(q, dec, i['aurorae'], pal, fx, fy, fw, fh, False, 'Home – Files')
    q.fillRect(fx, fy, fw, fh, QColor(r['field']))
    for k, (ic, name) in enumerate(FOLDERS):
        cx, cy = fx + 30 + (k % 3) * 155, fy + 26 + (k // 3) * 128
        q.drawImage(QRect(cx + 35, cy, 80, 80), QImage(str(icons / 'scalable' / f'{ic}.svg')))
        text(q, QRectF(cx, cy + 84, 150, 22), name, r['text'], 13, False, Qt.AlignHCenter | Qt.AlignVCenter)
    # controls window (active), left
    wx, wy, ww, wh = 120, 120, 820, 470
    D.window(q, dec, i['aurorae'], pal, wx, wy, ww, wh, True, 'Settings', hover='close')
    kvd = kit / 'kvantum' / i['kvantum']; tmp = Path('/tmp') / f'kv-{pack}-{pid}-{mode}.png'
    KV.sheet(kvd, i['kvantum'], None, tmp)
    sheet = QImage(str(tmp)).scaled(ww, wh, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    q.fillRect(wx, wy, ww, wh, QColor(r['window'])); q.drawImage(wx, wy + (wh - sheet.height()) // 2, sheet)
    cur = build / 'cursors' / f'{theme["id"]}-cursor-{pid}-{mode}'
    if cur.exists():
        from ..designs import pointer as P
        from ..parts.kit_extras import _raster
        acc = r['accent'] if mode == 'dark' else preset[mode]['a']
        q.drawImage(1180, 640, _raster(P.svg('normal', acc, mode == 'dark', body=r['window']), 40))
    q.end(); im.save(str(out))


if __name__ == '__main__':
    desktop(*sys.argv[1:5])

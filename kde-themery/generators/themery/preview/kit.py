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


def _icon(path, size):
    from PySide6.QtSvg import QSvgRenderer
    if str(path).endswith('.svg'):
        im = QImage(size, size, QImage.Format_ARGB32_Premultiplied); im.fill(0)
        q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); QSvgRenderer(str(path)).render(q); q.end(); return im
    return QImage(str(path)).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def desktop(pack, pid, mode, out, apps=None):
    """apps: icon files for the dock (the apps' own icons, as on the real desktop); None = folder icons."""
    pdir = S.ROOT / 'packs' / pack; build = S.ROOT / 'build' / pack
    theme = json.loads((pdir / 'theme.json').read_text())
    preset = next(p for p in json.loads((pdir / 'presets.json').read_text()) if p['id'] == pid)
    r = roles(preset[mode]); i = ids(theme, pid, mode); kit = build / 'kit' / f'{pid}-{mode}'
    pal = {'text_tint': r['text'], 'primary_container_bg': r['window'], 'accent': r['accent'], 'neutral_tint': r['dim']}
    im = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
    sub = 'images' if mode == 'light' else 'images_dark'
    if theme['style'].get('wallpapers'):        # accent wallpaper: base + accent × layer, as the shell's plugin does
        import cv2, numpy as np
        d = build / 'wallpapers' / f'{theme["id"]}-{theme["style"]["wallpapers"]["kinds"][0]}' / 'contents'
        wall = d / sub / '3840x2160.jpg'
        if wall.exists():
            b = cv2.imread(str(wall)).astype(np.float32); l = cv2.imread(str(d / 'accent' / mode / '3840x2160.jpg'), 0).astype(np.float32)[..., None] / 255
            a = QColor(r['accent']); acc = np.array([a.blue(), a.green(), a.red()], np.float32)
            pic = np.ascontiguousarray(np.clip(b + acc * l, 0, 255).astype(np.uint8)); hh, ww = pic.shape[:2]
            q.drawImage(QRect(0, 0, W, H), QImage(pic.data, ww, hh, ww * 3, QImage.Format_BGR888).copy())
    else:
        wk = theme['style']['wallpaper']['kind']
        wall = build / 'wallpapers' / f'{theme["id"]}-{wk}-{pid}' / 'contents' / sub / '3840x2160.jpg'
    if wall.exists() and not theme['style'].get('wallpapers'):
        q.drawImage(QRect(0, 0, W, H), QImage(str(wall)))
    elif wall.exists():
        pass
    else:
        q.fillRect(0, 0, W, H, QColor(r['desktop']))
    pl = kit / 'plasma' / i['plasma']
    panel = PL.Frame(str(pl / 'widgets/panel-background.svg'), pal)
    panel.paint(q, 0, 0, W, 34, borders=('bottom',))
    text(q, QRectF(16, 0, 300, 34), theme['name'], r['text'], 13, True)
    text(q, QRectF(0, 0, W, 34), '22:44  ·  Tue 15 Dec', r['text'], 13, True, Qt.AlignCenter)
    icons = kit / 'icons' / i['icons'] / 'places'
    dock = [_icon(a, 40) for a in apps] if apps else [QImage(str(icons / '48' / f'{ic}.svg')) for ic, _ in FOLDERS]
    n, cell = len(dock), 56; dw = n * cell + 28; dx = (W - dw) // 2; dy = H - 80
    panel.paint(q, dx, dy, dw, 66)
    for k, ic in enumerate(dock):
        q.drawImage(QRect(dx + 14 + k * cell + 8, dy + 13, 40, 40), ic)
        if apps and k in (0, 1, 3):                     # running apps: a small accent mark, the active one (Files) wider
            q.setPen(Qt.NoPen); c = QColor(r['accent']); q.setBrush(c)
            w = 16 if k == 1 else 6
            q.drawRoundedRect(QRectF(dx + 14 + k * cell + cell / 2 - w / 2, dy + 57, w, 3), 1.5, 1.5)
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
    desktop(*sys.argv[1:5], apps=sys.argv[5:] or None)

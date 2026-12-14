"""Part: boot splash (Plymouth) – the logo while the system starts, gold, on granite or standing stones.

Levels (theme.json parts.plymouth):
  std1  – gold logo + three dots that light up with the boot progress (the default)
  std2  – glowing gold logo + gold rune ring that lights up as the progress goes round
  runes – logo carved into a granite stone + the same gold rune ring

Output: <out>/plymouth/<id>/  → /usr/share/plymouth/themes/<id>/ (initramfs; see the system notes)
  <id>.plymouth, <id>.script       Plymouth script theme (ModuleName=script)
  background.png                  the active background (granite by default); background-granite.png,
                                  background-stones.png ship alongside (the settings' switch copies one over)
  logo.png, dot.png, rune-NN.png, ring-base.png   sprites (PNG – Plymouth reads PNG)
Switch: only if all three themes are in the initramfs and plymouth.splash=<id> is set (settings spec A4);
otherwise the std2 theme is fixed in the image.
"""
import shutil

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter

from .. import spec as S
from . import startup_art as A

KIND = 'plymouth-script-theme'
BACKGROUNDS = ('granite', 'stones')
LOGO = 240                    # logo size on the 1920×1080 screen
RING_R = 210                  # ring radius
RING_CANVAS = 480             # square canvas of a rune-ring sprite
RING_BASE = .32               # dim runes when no light is near
DOT = 12


def _logo(level):
    """logo.png – the logo itself (std1 gold, std2 glowing gold, runes carved)."""
    n = 360
    im, q = A.new_canvas(n, n)
    c = QPointF(n / 2, n / 2)
    if level == 'std1':
        A.logo(q, c, LOGO, A.GOLD)
    elif level == 'std2':
        A.logo(q, c, LOGO, A.GOLD, 1.0); A.logo(q, c, LOGO, A.mix(A.GOLD, '#ffffff', .3).name())
    else:
        A.carved_logo(q, c, 264, A.granite_pixmap(True), A.GOLD)
    q.end()
    return im


def _rune_sprites():
    """16 sprites: rune i alone, lit, with its glow – the script fades each one by its distance from the light."""
    sprites = []
    for i in range(16):
        im, q = A.new_canvas(RING_CANVAS, RING_CANVAS)
        c = QPointF(RING_CANVAS / 2, RING_CANVAS / 2)
        import math
        a = 2 * math.pi * i / 16 - math.pi / 2
        x, y = c.x() + RING_R * math.cos(a), c.y() + RING_R * math.sin(a)
        size = 16 * 1.2 * 1.5
        g = A.QRadialGradient(QPointF(x, y), size * 1.4); k = QColor(A.GOLD)
        k.setAlphaF(.35); g.setColorAt(0, QColor(k)); k.setAlphaF(0); g.setColorAt(1, QColor(k))
        q.setPen(Qt.NoPen); q.setBrush(A.QBrush(g)); q.drawEllipse(QPointF(x, y), size * 1.4, size * 1.4)
        A.rune(q, i % 8, x, y, size, QColor(A.mix(A.GOLD, '#ffffff', .3)), 2.2 * 1.2 * 1.4)
        q.end()
        sprites.append(im)
    return sprites


def _ring_base():
    """All sixteen runes dim – the ring shows its shape before the light arrives."""
    im, q = A.new_canvas(RING_CANVAS, RING_CANVAS)
    c = QPointF(RING_CANVAS / 2, RING_CANVAS / 2)
    A.rune_ring(q, c, RING_R, A.GOLD, lit=-99, size=16 * 1.2, width=2.2 * 1.2, base=RING_BASE)
    q.end()
    return im


def _dot():
    im, q = A.new_canvas(DOT, DOT)
    q.setPen(Qt.NoPen); q.setBrush(QColor(A.GOLD)); q.drawEllipse(QRectF(0, 0, DOT, DOT))
    q.end()
    return im


def _script(tid, level):
    """Plymouth script. Logo and background are sprites; the progress is read from the boot-progress callback."""
    lines = [
        'Window.SetBackgroundTopColor(0.0, 0.0, 0.0);',
        'Window.SetBackgroundBottomColor(0.0, 0.0, 0.0);',
        'bg = Image("background.png");',
        'bg = bg.Scale(Window.GetWidth(), Window.GetHeight());',
        'bg_sprite = Sprite(bg);',
        'bg_sprite.SetPosition(Window.GetX(), Window.GetY(), 0);',
        'cx = Window.GetX() + Window.GetWidth() / 2;',
        'cy = Window.GetY() + Window.GetHeight() / 2 - 30;',
        'logo_img = Image("logo.png");',
        'logo_sprite = Sprite(logo_img);',
        'logo_sprite.SetPosition(cx - logo_img.GetWidth() / 2, cy - logo_img.GetHeight() / 2, 10);',
        'progress = 0;',
        'fun boot_progress_cb(duration, p) { progress = p; }',
    ]
    if level == 'std1':
        lines += [
            'dot_img = Image("dot.png");',
            'dot0 = Sprite(dot_img); dot1 = Sprite(dot_img); dot2 = Sprite(dot_img);',
            f'dot0.SetPosition(cx - 22 - {DOT / 2}, cy + 180, 10);',
            f'dot1.SetPosition(cx - {DOT / 2}, cy + 180, 10);',
            f'dot2.SetPosition(cx + 22 - {DOT / 2}, cy + 180, 10);',
            'fun refresh_callback() {',
            '  v0 = progress * 3; v1 = progress * 3 - 1; v2 = progress * 3 - 2;',
            '  if (v0 > 1) { v0 = 1; }  if (v0 < .25) { v0 = .25; }',
            '  if (v1 > 1) { v1 = 1; }  if (v1 < .25) { v1 = .25; }',
            '  if (v2 > 1) { v2 = 1; }  if (v2 < .25) { v2 = .25; }',
            '  dot0.SetOpacity(v0); dot1.SetOpacity(v1); dot2.SetOpacity(v2);',
            '}',
        ]
    else:
        lines += [
            'ring_img = Image("ring-base.png");',
            'ring_base = Sprite(ring_img);',
            'ring_base.SetPosition(cx - ring_img.GetWidth() / 2, cy - ring_img.GetHeight() / 2, 5);',
        ]
        names = [f'rune{i:02d}' for i in range(16)]
        for i, nm in enumerate(names):
            lines.append(f'{nm}_img = Image("rune-{i:02d}.png");')
            lines.append(f'{nm} = Sprite({nm}_img);')
            lines.append(f'{nm}.SetPosition(cx - {nm}_img.GetWidth() / 2, cy - {nm}_img.GetHeight() / 2, 6);')
            lines.append(f'{nm}.SetOpacity(0);')
        lines.append('fun refresh_callback() {')
        lines.append('  lit = progress * 16;')
        for i, nm in enumerate(names):
            # distance from the light, going round the ring: 0 .. 15
            lines.append(f'  d = lit - {i};')
            lines.append('  if (d < 0) { d = d + 16; }')
            lines.append(f'  if (d < 4) {{ {nm}.SetOpacity(1 - d / 4); }} else {{ {nm}.SetOpacity(0); }}')
        lines.append('}')
    lines += [
        'Plymouth.SetBootProgressFunction(boot_progress_cb);',
        'Plymouth.SetRefreshFunction(refresh_callback);',
    ]
    return '\n'.join(lines) + '\n'


def _plymouth(tid, level, name):
    return (f'[Plymouth Theme]\nName={name}\nDescription=Gladsheim boot splash ({level}), made with KDE-Themery\n'
            f'ModuleName=script\n\n[script]\nImageDir=/usr/share/plymouth/themes/{tid}\n'
            f'ScriptFile=/usr/share/plymouth/themes/{tid}/{tid}.script\n')


def build(spec, out, only=None, preview=False):
    part = spec['parts']['plymouth']
    entries = S.part_entries(spec, 'plymouth')
    todo = [e for e in entries if only is None or e[1]['id'] in only]
    for lv, e, extra in todo:
        tid = e['id']
        tdir = out / 'plymouth' / tid
        if tdir.exists():
            shutil.rmtree(tdir)
        tdir.mkdir(parents=True)
        for bg in BACKGROUNDS:
            A.save_png(A.to_qimage(A.background_array(bg, True)), tdir / f'background-{bg}.png')
        shutil.copyfile(tdir / f"background-{part.get('default_background', 'granite')}.png", tdir / 'background.png')
        A.save_png(_logo(lv), tdir / 'logo.png')
        if lv == 'std1':
            A.save_png(_dot(), tdir / 'dot.png')
        else:
            A.save_png(_ring_base(), tdir / 'ring-base.png')
            for i, im in enumerate(_rune_sprites()):
                A.save_png(im, tdir / f'rune-{i:02d}.png')
        (tdir / f'{tid}.script').write_text(_script(tid, lv))
        (tdir / f'{tid}.plymouth').write_text(_plymouth(tid, lv, e['name']))
        if preview:
            pdir = out / 'preview' / 'plymouth'; pdir.mkdir(parents=True, exist_ok=True)
            A.save_png(_preview(lv, tdir), pdir / f'{tid}.png')
        print(f'[plymouth] {tid}', flush=True)
    S.record_part(spec, 'plymouth', KIND, entries)


def _preview(level, tdir):
    """Review copy: the background with the logo and the light at about half the progress."""
    bg = QImage(str(tdir / 'background.png'))
    im = bg.copy()
    q = QPainter(im); q.setRenderHint(QPainter.SmoothPixmapTransform)
    c = QPointF(W_ / 2, H_ / 2 - 30)
    logo = QImage(str(tdir / 'logo.png'))
    q.drawImage(c.x() - logo.width() / 2, c.y() - logo.height() / 2, logo)
    if level == 'std1':
        dot = QImage(str(tdir / 'dot.png'))
        for i, op in enumerate((1, 1, .25)):
            q.setOpacity(op); q.drawImage(c.x() - 22 - DOT / 2 + i * 22, c.y() + 180, dot)
        q.setOpacity(1)
    else:
        base = QImage(str(tdir / 'ring-base.png'))
        q.drawImage(c.x() - base.width() / 2, c.y() - base.height() / 2, base)
        for i in range(16):
            d = (8 - i) % 16
            if d < 4:
                q.setOpacity(1 - d / 4)
                r = QImage(str(tdir / f'rune-{i:02d}.png'))
                q.drawImage(c.x() - r.width() / 2, c.y() - r.height() / 2, r)
        q.setOpacity(1)
    q.end()
    return im


W_, H_ = A.W, A.H

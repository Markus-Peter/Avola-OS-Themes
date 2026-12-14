"""Part: boot menu (GRUB) – the Yggdrasil logo and the three entries, gold, on granite or standing stones.

Levels (theme.json parts.grub):
  std1  – gold logo, a plain dark panel, a solid gold bar for the chosen entry (the default)
  std2  – glowing gold logo, smooth panel with a gold groove, chosen entry with a dark bar and a gold glow edge
  runes – logo carved into a granite stone, granite panel with a gold groove, the same chosen-entry bar

Output: <out>/grub/<id>/ → /boot/grub2/themes/<id>/ (copied by gladsheim-grub-sync)
  theme.txt               the menu layout (positions are absolute px for a 1920×1080 screen)
  background.jpg          the active background (granite by default) – the sync step copies the chosen one here
  background-granite.jpg, background-stones.jpg   both backgrounds ship with every level
  sel_<pos>.jpg           the chosen-entry bar, cut into nine pieces (GRUB's selected_item_pixmap_style)
  terminal_box_c.jpg      GRUB's terminal window (shown after Enter while kernel + initramfs load), full screen in
                          the mean colour of the active background – without it GRUB draws a black box over the menu.
                          terminal_box_c-granite.jpg / -stones.jpg ship too; the background switch copies both files
                          (background-<bg>.jpg → background.jpg, terminal_box_c-<bg>.jpg → terminal_box_c.jpg).
                          The sync step should also set `background_color` in custom.cfg (Gladsheim commit 542de5e).
Everything is baseline JPEG: Fedora's signed GRUB reads no PNG. The font must exist on the system as
"Unifont Regular 16" (unicode.pf2 from grub2-common) – the sync step provides it.
Switch: the boot-look and boot-background files in /etc (settings spec A4).
"""
import json
import shutil

from PySide6.QtCore import QRectF, QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter

from .. import spec as S
from . import startup_art as A

KIND = 'grub-theme'
BACKGROUNDS = ('granite', 'stones')
BOX = QRectF(A.W / 2 - 430, 380, 860, 64 * 3 + 40)          # the entries panel
ITEM = dict(left=560, top=400, width=800, height=54, spacing=10)   # GRUB geometry of the entries (same as BOX)
ENTRIES = ['Gladsheim 45.20261213 (ostree:0)', 'Gladsheim 45.20261206 (ostree:1)', 'UEFI Firmware Settings']
K = 12                                                       # corner size of the nine highlight pieces


def _background(level, bg):
    """Background + logo + panel, no text: what GRUB draws the entries on."""
    im, q = A.new_canvas(transparent=False)
    q.drawImage(0, 0, A.to_qimage(A.background_array(bg, True)))
    gran = A.granite_pixmap(True)
    c = QPointF(A.W / 2, 200)
    if level == 'std1':
        A.logo(q, c, 170, A.GOLD)
        q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, 110)); q.drawRoundedRect(BOX, 14, 14)
    elif level == 'std2':
        A.logo(q, c, 170, A.GOLD, 1.0); A.logo(q, c, 170, A.mix(A.GOLD, '#ffffff', .3).name())
        A.slab(q, BOX, None, A.GOLD, 16, True, True)
    else:
        A.carved_logo(q, c, 190, gran, A.GOLD)
        A.slab(q, BOX, gran, A.GOLD, 16, True, True)
    q.end()
    return im


def _highlight(level):
    """The chosen-entry bar as one picture, then cut into nine pieces."""
    im, q = A.new_canvas(ITEM['width'], ITEM['height'], transparent=False)
    if level == 'std1':
        q.fillRect(im.rect(), QColor(A.GOLD))
    else:
        q.fillRect(im.rect(), QColor('#0b0e16'))
        r = QRectF(2, 2, ITEM['width'] - 4, ITEM['height'] - 4)
        A.glow_edge(q, r, A.GOLD, 8)
    q.end()
    return im


def _pieces(bar):
    """nine pieces named the way GRUB expects: sel_c, sel_n, sel_ne, sel_e, sel_se, sel_s, sel_sw, sel_w, sel_nw."""
    w, h = bar.width(), bar.height()
    xs = [(0, K), (K, w - 2 * K), (w - K, K)]
    ys = [(0, K), (K, h - 2 * K), (h - K, K)]
    names = {(0, 0): 'nw', (1, 0): 'n', (2, 0): 'ne', (0, 1): 'w', (1, 1): 'c', (2, 1): 'e', (0, 2): 'sw', (1, 2): 's', (2, 2): 'se'}
    out = {}
    for (ix, iy), nm in names.items():
        out[nm] = bar.copy(xs[ix][0], ys[iy][0], xs[ix][1], ys[iy][1])
    return out


def _mean(im):
    """Mean colour of a picture (what the terminal window is filled with)."""
    small = im.scaled(1, 1, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    return QColor(small.pixel(0, 0))


def _terminal_box(colour):
    im = QImage(8, 8, QImage.Format_RGB32)
    im.fill(colour)
    return im


def _theme_txt(e, level, desk):
    txt = f"""# {e['name']} – KDE-Themery (level {level}). Generated: do not edit by hand.
desktop-image: "background.jpg"
desktop-color: "{desk}"
title-text: ""
message-font: "Unifont Regular 16"
terminal-font: "Unifont Regular 16"

# After Enter, while GRUB loads the kernel and initramfs, it shows its terminal window. Without these
# lines that is a black box over the menu; now it fills the screen in the background's mean colour,
# with no border, until the boot splash takes over.
terminal-left: "0"
terminal-top: "0"
terminal-width: "100%"
terminal-height: "100%"
terminal-border: "0"
terminal-box: "terminal_box_*.jpg"

+ boot_menu {{
  left = {ITEM['left']}
  top = {ITEM['top']}
  width = {ITEM['width']}
  height = {3 * (ITEM['height'] + ITEM['spacing'])}
  item_font = "Unifont Regular 16"
  item_color = "#E3E9F5"
  selected_item_color = "{'#1b1608' if level == 'std1' else A.GOLD}"
  item_height = {ITEM['height']}
  item_spacing = {ITEM['spacing']}
  item_padding = 24
  item_icon_space = 0
  selected_item_pixmap_style = "sel_*.jpg"
}}

+ label {{
  left = 0
  top = 990
  width = 1920
  align = "center"
  color = "#b9b29f"
  font = "Unifont Regular 16"
  text = "Starts automatically in 5 s  -  Up/Down to choose, Enter to boot"
}}
"""
    return txt


def _preview(level, bg, out):
    """A review copy of the finished menu (text drawn in place of GRUB's font)."""
    im = _background(level, bg)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
    bar = _highlight(level)
    q.drawImage(ITEM['left'], ITEM['top'], bar)
    for i, e in enumerate(ENTRIES):
        r = QRectF(ITEM['left'] + 24, ITEM['top'] + i * (ITEM['height'] + ITEM['spacing']), ITEM['width'] - 24, ITEM['height'])
        col = ('#1b1608' if level == 'std1' else A.GOLD) if i == 0 else '#E3E9F5'
        A.text(q, r, e, col, 17, i == 0)
    A.text(q, QRectF(0, 990, A.W, 30), 'Starts automatically in 5 s  -  Up/Down to choose, Enter to boot', '#b9b29f', 14,
           False, Qt.AlignCenter)
    q.end()
    A.save_png(im, out)


def build(spec, out, only=None, preview=False):
    part = spec['parts']['grub']
    entries = S.part_entries(spec, 'grub')
    todo = [e for e in entries if only is None or e[1]['id'] in only]
    for lv, e, extra in todo:
        tdir = out / 'grub' / e['id']
        if tdir.exists():
            shutil.rmtree(tdir)
        tdir.mkdir(parents=True)
        dflt = part.get('default_background', 'granite')
        means = {}
        for bg in BACKGROUNDS:
            img = _background(lv, bg)
            A.save_jpg(img, tdir / f'background-{bg}.jpg')
            means[bg] = _mean(A.to_qimage(A.background_array(bg, True)))
            A.save_jpg(_terminal_box(means[bg]), tdir / f'terminal_box_c-{bg}.jpg', 95)
        shutil.copyfile(tdir / f'background-{dflt}.jpg', tdir / 'background.jpg')
        shutil.copyfile(tdir / f'terminal_box_c-{dflt}.jpg', tdir / 'terminal_box_c.jpg')
        for nm, piece in _pieces(_highlight(lv)).items():
            A.save_jpg(piece, tdir / f'sel_{nm}.jpg', 95)
        (tdir / 'theme.txt').write_text(_theme_txt(e, lv, means[dflt].name()))
        if preview:
            pdir = out / 'preview' / 'grub'
            pdir.mkdir(parents=True, exist_ok=True)
            _preview(lv, part.get('default_background', 'granite'), pdir / f'{e["id"]}.png')
        print(f'[grub] {e["id"]}', flush=True)
    S.record_part(spec, 'grub', KIND, entries)

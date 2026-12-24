#!/usr/bin/env python3
"""Avola OS start-up look  →  dist/avola/ (logo files, boot menu, boot splash, login). Markus's picks of 19 Dec 2026.

  python3 tools/avola.py            write dist/avola/
  python3 tools/avola.py --preview  also draw preview pictures into build/avola-preview/ (not committed)

These belong to the IMAGE (Avola-OS-KDE installs them); themes cannot change them, except the login, which a theme may
replace. Source: branding/avola/*.svg (made by tools/avola_logo.py). Needs PySide6 (Qt 6, with QtSvg) – unlike
tools/generate.py, which is standard library only and leaves dist/avola/ alone.

  dist/avola/logo/        the SVGs, plus PNGs: icons (hicolor sizes) and the logo for About pages
  dist/avola/grub/avola/  GRUB theme (layout A): logo + tagline above the entries, chosen entry gold.
                          Pictures are baseline JPEG (Fedora's GRUB reads no PNG). Fonts the image must provide as .pf2:
                          "Adwaita Sans Regular 30", "Adwaita Sans Bold 30", "Adwaita Sans Regular 20"
  dist/avola/plymouth/avola/  Plymouth script theme: logo + tagline, a thin gold line fills with the boot progress;
                          disk-password field
  dist/avola/sddm/avola/  SDDM theme (Qt 6 QML, layout A): logo + tagline, user, password, session, clock, power row
  dist/avola/lookandfeel/avola-afterlogin/  splash after login (KSplash, Look-and-Feel package): the boot splash's look –
                          logo + tagline, a thin gold line that fills as Plasma starts
  dist/avola/installer/   the installer ISO's own pieces (Anaconda web UI header logo, favicon, the "Install Avola OS" app
                          icon + symbolic, the Secure Boot key window icon) – build chat handover of 24 Dec 2026
  dist/avola/wallpapers/avola-<kind>/  four Plasma wallpaper packages (Arches, Gold thread, Ripples, Folded light),
                          each light (images/) and dark (images_dark/), one picture per screen shape
"""
import json
import os
import shutil
import sys
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
SRC = ROOT / 'branding' / 'avola'
OUT = ROOT / 'dist' / 'avola'
PREVIEW = ROOT / 'build' / 'avola-preview'
_app = QGuiApplication.instance() or QGuiApplication([])

BG = '#0E0F13'
GOLD = '#E6C15A'
TEXT = '#E9E9EC'
ENTRY = '#C9CBD1'
DIM = '#8B8E96'
FAINT = '#6B6E76'
FIELD = '#16181D'
BORDER = '#2E3038'
TRACK = '#2A2C33'
ERROR = '#E5484D'
H_UNITS = 100            # the logo's height in the source SVGs (the A of Avola)
ICON_SIZES = (16, 22, 24, 32, 48, 64, 96, 128, 256, 512)


def view_box(svg_text):
    r = QSvgRenderer(QByteArray(svg_text.encode())).viewBoxF()
    return r.x(), r.y(), r.width(), r.height()


def render(svg_text, w, h, bg=None):
    im = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    im.fill(QColor(bg) if bg else Qt.transparent)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing)
    QSvgRenderer(QByteArray(svg_text.encode())).render(q, QRectF(0, 0, w, h)); q.end()
    return im


def save(im, path, fmt='PNG', quality=-1):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fmt == 'JPEG':
        im = im.convertToFormat(QImage.Format_RGB32)
    ba = QByteArray(); buf = QBuffer(ba); buf.open(QIODevice.WriteOnly)
    im.save(buf, fmt, quality); buf.close()
    path.write_bytes(bytes(ba))


def sized(svg_text, logo_px, bg=None):
    """Render a logo SVG so that the logo (H_UNITS) is logo_px tall. Returns the image and px per unit."""
    x, y, w, h = view_box(svg_text)
    k = logo_px / H_UNITS
    return render(svg_text, round(w * k), round(h * k), bg), k, (x, y)


# ------------------------------------------------------------------ logo files

def logo():
    d = OUT / 'logo'
    for f in sorted(SRC.glob('avola-*.svg')):
        (d / f.name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, d / f.name)
    icon = (SRC / 'avola-icon-dark.svg').read_text()
    for n in ICON_SIZES:
        save(render(icon, n, n), d / 'hicolor' / f'{n}x{n}' / 'apps' / 'avola-os.png')
    mark = (SRC / 'avola-mark-dark.svg').read_text()
    for n in (64, 128, 256):
        x, y, w, h = view_box(mark)
        save(render(mark, round(n * w / h), n), d / 'png' / f'avola-mark-dark-{n}.png')
    for mode in ('dark', 'light'):
        for px in (48, 96):         # logo height 48 px (About, 1x) and 96 px (2x)
            for kind in ('logo', 'logo-tagline'):
                im, _, _ = sized((SRC / f'avola-{kind}-{mode}.svg').read_text(), px)
                save(im, d / 'png' / f'avola-{kind}-{mode}-{px}.png')


# ------------------------------------------------------------------ installer ISO (24 Dec 2026)
# claude/avola-installer-artwork-handover.md: no Fedora logo anywhere; Avola's own mark in its own light/dark colours
# (never another project's logo tinted). The stick's boot menu and splash reuse grub/avola and plymouth/avola as they are.

INSTALLER_SQ = {'dark': '#0E0F13', 'light': '#F4F4F6'}       # the app icon's tile, as in avola-icon-*


def _door(mode):
    """The Doorway's drawing (viewBox units of the mark SVG: 14 12 72 82) in a mode's colours."""
    body = (SRC / f'avola-mark-{mode}.svg').read_text()
    return body[body.index('<path'):body.rindex('</svg>')]


def _svg(view, body, title):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}"><title>{title}</title>{body}</svg>\n'


def _tile_with_badge(badge, title):
    """The app icon (Doorway on the dark rounded square), the Doorway moved up-left to make room for a gold badge
    in the lower right corner. Designed on 128 units for 48 px; the badge is cut out of the tile by a ring."""
    door = _door('dark')
    body = (f'<rect x="0" y="0" width="128" height="128" rx="28" fill="{INSTALLER_SQ["dark"]}"/>'
            f'<g transform="translate(55 58) scale(1.06) translate(-50 -53)">{door}</g>'
            f'<circle cx="97" cy="97" r="27" fill="{INSTALLER_SQ["dark"]}"/>'
            f'<circle cx="97" cy="97" r="22" fill="{GOLD}"/>{badge}')
    return _svg('0 0 128 128', body, title)


# "install": an arrow down into a drive tray, dark on the gold badge
_INSTALL_BADGE = (f'<path d="M97 82v17m-8-8l8 8 8-8" fill="none" stroke="{BG}" stroke-width="4.5" '
                  f'stroke-linecap="round" stroke-linejoin="round"/>'
                  f'<path d="M85 104v4h24v-4" fill="none" stroke="{BG}" stroke-width="4.5" '
                  f'stroke-linecap="round" stroke-linejoin="round"/>')
# "key": a round bow with a hole and a bit with two teeth
_KEY_BADGE = (f'<circle cx="89" cy="97" r="7.5" fill="none" stroke="{BG}" stroke-width="4.5"/>'
              f'<path d="M96.5 97H110m-5 0v6m-5-6v4" fill="none" stroke="{BG}" stroke-width="4.5" '
              f'stroke-linecap="round" stroke-linejoin="round"/>')
# symbolic (16 px, one colour, KDE tints it): the Doorway's arch with an arrow down through the door
_SYMBOLIC = ('<style id="current-color-scheme">.ColorScheme-Text{color:#232629}</style>'
             '<g class="ColorScheme-Text" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" '
             'stroke-linejoin="round"><path d="M2.75 14.25V7.5a5.25 5.25 0 0 1 10.5 0v6.75"/>'
             '<path d="M8 5.5v7m-2.5-2.5L8 12.5 10.5 10"/></g>')


def installer():
    d = OUT / 'installer'
    d.mkdir(parents=True, exist_ok=True)
    # 1. header logo of the installer's web UI (shown 32x32, background-size: contain): the Doorway, square, no text.
    #    "-light" = for a light header (dark artwork) – Avola's own light-mode mark; "-dark" = for a dark header.
    for mode in ('light', 'dark'):
        (d / f'installer-logo-{mode}.svg').write_text(_svg('9 12 82 82', _door(mode), 'Avola OS'))
    # 2. favicon (window, tab, task bar): the app icon – the dark tile reads on light and dark tabs
    icon = (SRC / 'avola-icon-dark.svg').read_text()
    shutil.copyfile(SRC / 'avola-icon-dark.svg', d / 'installer-favicon.svg')
    for n in (32, 16):
        save(render(icon, n, n), d / f'installer-favicon-{n}.png')
    # 3. "Install Avola OS" app icon (replaces org.fedoraproject.AnacondaInstaller) + its symbolic version
    inst = _tile_with_badge(_INSTALL_BADGE, 'Install Avola OS')
    (d / 'avola-installer.svg').write_text(inst)
    (d / 'avola-installer-symbolic.svg').write_text(_svg('0 0 16 16', _SYMBOLIC, 'Install Avola OS'))
    # 4. Secure Boot key window
    (d / 'avola-secureboot-key.svg').write_text(_tile_with_badge(_KEY_BADGE, 'Avola OS – Secure Boot key'))
    # PNG sizes of the app icons for hicolor (the build chat may use the SVGs alone)
    for name, svg in (('avola-installer', inst), ('avola-secureboot-key', (d / 'avola-secureboot-key.svg').read_text())):
        for n in (16, 22, 24, 32, 48, 64, 128, 256):
            save(render(svg, n, n), d / 'hicolor' / f'{n}x{n}' / 'apps' / f'{name}.png')


# ------------------------------------------------------------------ GRUB (layout A)

GRUB = dict(logo_px=101, logo_top=-250, entries_top=20, item_h=60, spacing=6, width=760, hint_bottom=100)


def grub():
    d = OUT / 'grub' / 'avola'; d.mkdir(parents=True)
    svg = (SRC / 'avola-logo-tagline-dark.svg').read_text()
    im, k, (vx, vy) = sized(svg, GRUB['logo_px'], BG)
    # even size on a flat background; the Doorway's left edge sits at -vx * k px from the picture's left
    w, h = im.width() + im.width() % 2, im.height() + im.height() % 2
    pic = QImage(w, h, QImage.Format_RGB32); pic.fill(QColor(BG))
    q = QPainter(pic); q.drawImage(0, 0, im); q.end()
    save(pic, d / 'logo.jpg', 'JPEG', 95)
    box = QImage(8, 8, QImage.Format_RGB32); box.fill(QColor(BG)); save(box, d / 'terminal_box_c.jpg', 'JPEG', 95)
    # The same 8×8 picture is the menu's desktop-image: without one, GRUB scales a picture that isn't there and prints
    # "null src bitmap in grub_video_bitmap_create_scaled … Press any key" at every start (ISO test, Markus 24 Dec 2026)
    # GRUB keeps room for an entry icon (icon_width, 32 px by default) even with no icons – the themes set it to 0, so
    # the entries start exactly here (Markus 24 Dec 2026: they stood ~32 px right of the Doorway on the ISO's menu)
    door_left = round(-vx * k) + 5       # + the letters' own side bearing, so the text lines up with the Doorway
    g = GRUB
    (d / 'theme.txt').write_text(f'''# Avola OS – boot menu (layout A, Markus 19 Dec 2026). Generated by tools/avola.py: do not edit by hand.
# Everything is placed from the screen's centre in pixels, so it looks the same on any screen shape;
# a plain colour behind it (desktop-image is that colour too: GRUB prints an error without one); logo + tagline is one JPEG.
desktop-color: "{BG}"
desktop-image: "terminal_box_c.jpg"
title-text: ""
message-font: "Adwaita Sans Regular 20"
message-color: "{DIM}"
terminal-font: "Adwaita Sans Regular 20"
terminal-left: "0"
terminal-top: "0"
terminal-width: "100%"
terminal-height: "100%"
terminal-border: "0"
terminal-box: "terminal_box_*.jpg"

+ image {{
  file = "logo.jpg"
  left = 50%-{w // 2}
  top = 50%{g['logo_top']:+d}
  width = {w}
  height = {h}
}}

+ boot_menu {{
  left = 50%-{w // 2 - door_left}
  top = 50%{g['entries_top']:+d}
  width = {g['width']}
  height = {4 * (g['item_h'] + g['spacing'])}
  item_font = "Adwaita Sans Regular 30"
  selected_item_font = "Adwaita Sans Bold 30"
  item_color = "{ENTRY}"
  selected_item_color = "{GOLD}"
  item_height = {g['item_h']}
  item_spacing = {g['spacing']}
  item_padding = 0
  icon_width = 0
  icon_height = 0
  item_icon_space = 0
  scrollbar = false
}}

+ label {{
  id = "__timeout__"
  left = 0
  top = 100%-{g['hint_bottom']}
  width = 100%
  align = "center"
  color = "{FAINT}"
  font = "Adwaita Sans Regular 20"
  text = "Starts in %d s  -  Up/Down to choose, Enter to start"
}}
''')
    grub_sb(d)
    return pic, w, door_left


# Secure Boot: signed GRUB loads no font file, so only its built-in 8×16 font is there, and the screen is 1024×768.
# The fixed text (logo, tagline, keys hint) is a picture in our fonts; entries and the countdown use the built-in font.
GRUB_SB = dict(logo_px=44, logo_top=-190, entries_top=-30, item_h=24, spacing=6, width=560, timeout_bottom=92, hint_bottom=64)


def grub_sb(d):
    g = GRUB_SB
    svg = (SRC / 'avola-logo-tagline-dark.svg').read_text()
    im, k, (vx, vy) = sized(svg, g['logo_px'], BG)
    w, h = im.width() + im.width() % 2, im.height() + im.height() % 2
    pic = QImage(w, h, QImage.Format_RGB32); pic.fill(QColor(BG)); q = QPainter(pic); q.drawImage(0, 0, im); q.end()
    save(pic, d / 'logo-sb.jpg', 'JPEG', 95)
    hs = (SRC / 'grub-sb-hint.svg').read_text(); _, _, hw0, hh0 = view_box(hs)
    hint = QImage(round(hw0) + round(hw0) % 2, round(hh0) + round(hh0) % 2, QImage.Format_RGB32); hint.fill(QColor(BG))
    q = QPainter(hint); q.setRenderHint(QPainter.Antialiasing); QSvgRenderer(QByteArray(hs.encode())).render(q, QRectF(0, 0, hw0, hh0)); q.end()
    save(hint, d / 'hint-sb.jpg', 'JPEG', 95)
    door_left = round(-vx * k)
    (d / 'theme-sb.txt').write_text(f'''# Avola OS – boot menu with Secure Boot (Markus 19 Dec 2026). Generated by tools/avola.py: do not edit by hand.
# Signed GRUB loads no font file, so: the built-in 8x16 font for the entries and the countdown (no font names here),
# the fixed text as pictures in our fonts (logo + tagline, keys hint). Layout A, sized for 1024x768, placed from the centre.
desktop-color: "{BG}"
desktop-image: "terminal_box_c.jpg"
title-text: ""
message-color: "{DIM}"
terminal-left: "0"
terminal-top: "0"
terminal-width: "100%"
terminal-height: "100%"
terminal-border: "0"
terminal-box: "terminal_box_*.jpg"

+ image {{
  file = "logo-sb.jpg"
  left = 50%-{w // 2}
  top = 50%{g['logo_top']:+d}
  width = {w}
  height = {h}
}}

+ boot_menu {{
  left = 50%-{w // 2 - door_left}
  top = 50%{g['entries_top']:+d}
  width = {g['width']}
  height = {5 * (g['item_h'] + g['spacing'])}
  item_color = "{ENTRY}"
  selected_item_color = "{GOLD}"
  item_height = {g['item_h']}
  item_spacing = {g['spacing']}
  item_padding = 0
  icon_width = 0
  icon_height = 0
  item_icon_space = 0
  scrollbar = false
}}

+ label {{
  id = "__timeout__"
  left = 0
  top = 100%-{g['timeout_bottom']}
  width = 100%
  align = "center"
  color = "{FAINT}"
  text = "Starts in %d s"
}}

+ image {{
  file = "hint-sb.jpg"
  left = 50%-{hint.width() // 2}
  top = 100%-{g['hint_bottom']}
  width = {hint.width()}
  height = {hint.height()}
}}
''')
    return pic, hint, w, door_left


# ------------------------------------------------------------------ Plymouth

PLY = r'''# Avola OS – boot splash (layout A, Markus 19 Dec 2026). Generated by tools/avola.py: do not edit by hand.
Window.SetBackgroundTopColor({bg});
Window.SetBackgroundBottomColor({bg});
# k: size against a 1080-line screen (the pictures are drawn at 2x, so f = k / 2 scales them)
k = Window.GetHeight() / 1080;
if (k < 0.6) k = 0.6;
if (k > 2) k = 2;
f = k / 2;
cx = Window.GetX() + Window.GetWidth() / 2;
cy = Window.GetY() + Window.GetHeight() / 2;

fun scaled(name) {{
  img = Image(name);
  return img.Scale(Math.Int(img.GetWidth() * f + 0.5), Math.Int(img.GetHeight() * f + 0.5));
}}

logo_img = scaled("logo.png");
logo = Sprite(logo_img);
logo.SetPosition(cx - logo_img.GetWidth() / 2, cy - {logo_dy} * k, 5);

# the progress line: a dim track, and the gold line scaled to the progress
track_img = scaled("track.png");
track = Sprite(track_img);
bar_x = cx - track_img.GetWidth() / 2;
bar_y = cy + {bar_dy} * k;
track.SetPosition(bar_x, bar_y, 5);
fill_src = Image("fill.png");
fill = Sprite(); fill.SetPosition(bar_x, bar_y, 6);
bar_h = track_img.GetHeight();
shown = -1;

progress = 0;
fun boot_progress_cb(duration, p) {{ progress = p; }}
fun refresh_cb() {{
  w = Math.Int(track_img.GetWidth() * progress);
  if (w < 1) w = 1;
  if (w != shown) {{
    fill.SetImage(fill_src.Scale(w, bar_h));
    shown = w;
  }}
}}
Plymouth.SetBootProgressFunction(boot_progress_cb);
Plymouth.SetRefreshFunction(refresh_cb);

# disk password: the field takes the progress line's place
field_img = scaled("field.png");
field = Sprite(field_img); field.SetOpacity(0);
field_y = bar_y - field_img.GetHeight() / 2 + 62 * k;    # room for the text between tagline and field
field.SetPosition(cx - field_img.GetWidth() / 2, field_y, 20);
dot_img = scaled("dot.png");
prompt = Sprite(); prompt.SetZ(20);
for (i = 0; i < 32; i++) {{ dots[i] = Sprite(dot_img); dots[i].SetOpacity(0); dots[i].SetZ(21); }}

fun password_cb(text, bullets) {{
  field.SetOpacity(1);
  track.SetOpacity(0);
  fill.SetOpacity(0);
  # systemd asks "Please enter passphrase for disk luks-<long id>:" – short here (Markus 24 Dec 2026); any other
  # question (a PIN, a recovery key) keeps its own words
  if (text.SubString(0, 32) == "Please enter passphrase for disk") text = "Encryption password";
  prompt.SetImage(Image.Text(text, {text_rgb}));
  prompt.SetPosition(cx - prompt.GetImage().GetWidth() / 2, field_y - prompt.GetImage().GetHeight() - 14 * k, 20);
  prompt.SetOpacity(1);
  n = bullets; if (n > 32) n = 32;
  x0 = cx - field_img.GetWidth() / 2 + 22 * k;
  for (i = 0; i < 32; i++) {{
    if (i < n) {{ dots[i].SetPosition(x0 + i * 18 * k, field_y + field_img.GetHeight() / 2 - dot_img.GetHeight() / 2, 21); dots[i].SetOpacity(1); }}
    else dots[i].SetOpacity(0);
  }}
}}
fun normal_cb() {{
  field.SetOpacity(0); prompt.SetOpacity(0); track.SetOpacity(1); fill.SetOpacity(1);
  for (i = 0; i < 32; i++) dots[i].SetOpacity(0);
}}
Plymouth.SetDisplayPasswordFunction(password_cb);
Plymouth.SetDisplayNormalFunction(normal_cb);
Plymouth.SetQuitFunction(normal_cb);
'''
SPLASH = dict(logo_px=101, logo_top=-136, bar_dy=134, bar_w=300, bar_h=3)


def rgb(c):
    return ', '.join(f'{v / 255:.3f}' for v in QColor(c).getRgb()[:3])


def rounded(w, h, r, fill, border=None):
    im = QImage(w, h, QImage.Format_ARGB32_Premultiplied); im.fill(Qt.transparent)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing)
    q.setPen(QColor(border) if border else Qt.NoPen); q.setBrush(QColor(fill))
    o = .5 if border else 0
    q.drawRoundedRect(QRectF(o, o, w - 2 * o, h - 2 * o), r, r); q.end()
    return im


def plymouth():
    d = OUT / 'plymouth' / 'avola'; d.mkdir(parents=True)
    s = SPLASH
    im, k, _ = sized((SRC / 'avola-logo-tagline-dark.svg').read_text(), s['logo_px'] * 2)   # drawn at 2x
    save(im, d / 'logo.png')
    save(rounded(s['bar_w'] * 2, s['bar_h'] * 2, s['bar_h'], TRACK), d / 'track.png')
    save(rounded(s['bar_w'] * 2, s['bar_h'] * 2, s['bar_h'], GOLD), d / 'fill.png')
    save(rounded(840, 116, 24, FIELD, BORDER), d / 'field.png')
    save(rounded(20, 20, 10, TEXT), d / 'dot.png')
    (d / 'avola.script').write_text(PLY.format(bg=rgb(BG), text_rgb=rgb(DIM), logo_dy=-s['logo_top'], bar_dy=s['bar_dy']))
    (d / 'avola.plymouth').write_text(
        '[Plymouth Theme]\nName=Avola OS\nDescription=Avola OS boot splash: the logo and a gold progress line\n'
        'ModuleName=script\n\n[script]\nImageDir=/usr/share/plymouth/themes/avola\n'
        'ScriptFile=/usr/share/plymouth/themes/avola/avola.script\n')
    return im


# ------------------------------------------------------------------ SDDM (layout A)

SDDM_QML = r'''import QtQuick 2.15
import QtQuick.Controls 2.15

// Avola OS login (layout A, Markus 19 Dec 2026). Generated by tools/avola.py: do not edit by hand.
// Laid out for a 1080-line screen and scaled with the screen height (s).
Rectangle {
    id: root
    width: 1920; height: 1080
    color: config.background
    readonly property real s: height / 1080
    readonly property string fontFamily: config.font
    property int userIndex: Math.max(0, userModel.lastIndex)
    property string userName: userModel.lastUser
    property int sessionIndex: Math.max(0, sessionModel.lastIndex)

    // Optional: the current theme's wallpaper behind the login (theme.conf.user, written by the shell's helper –
    // Markus 20 Dec 2026). Without it the plain Avola background stays. A veil in the background colour keeps the
    // text readable; its strength is wallpaperVeil (0..1).
    Image {
        anchors.fill: parent
        visible: status === Image.Ready
        source: config.wallpaper ? (String(config.wallpaper).indexOf("/") === 0 ? "file://" + config.wallpaper : config.wallpaper) : ""
        fillMode: Image.PreserveAspectCrop
        asynchronous: true; smooth: true
        sourceSize.width: root.width; sourceSize.height: root.height
    }
    Rectangle {
        anchors.fill: parent
        visible: config.wallpaper ? true : false
        color: config.background
        opacity: config.wallpaperVeil ? Number(config.wallpaperVeil) : 0.55
    }

    function login() { sddm.login(root.userName, password.text, root.sessionIndex) }

    // logo + tagline
    Image {
        id: logo
        source: "logo-tagline.svg"
        height: Math.round(@LOGO_H@ * root.s)
        width: Math.round(@LOGO_W@ * root.s)
        sourceSize.height: height * 2
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round(150 * root.s)
        smooth: true
    }

    // users: one picture + name; with several users, the others sit small beside it – click to choose
    ListView {
        id: users
        orientation: ListView.Horizontal
        model: userModel
        currentIndex: root.userIndex
        interactive: false
        spacing: Math.round(28 * root.s)
        height: Math.round(200 * root.s)
        width: parent.width
        // the chosen user always sits in the middle, above the password field
        highlightRangeMode: ListView.StrictlyEnforceRange
        preferredHighlightBegin: width / 2 - Math.round(100 * root.s)
        preferredHighlightEnd: width / 2 + Math.round(100 * root.s)
        highlightMoveDuration: 250
        y: Math.round(400 * root.s)
        delegate: Item {
            id: u
            required property int index
            required property string name
            required property string realName
            required property string icon
            readonly property bool current: ListView.isCurrentItem
            width: Math.round((current ? 200 : 120) * root.s); height: users.height
            opacity: current ? 1 : 0.55
            Rectangle {
                id: pic
                readonly property real d: Math.round((u.current ? 140 : 84) * root.s)
                width: d; height: d; radius: d / 2
                anchors.horizontalCenter: parent.horizontalCenter
                y: Math.round(70 * root.s) - d / 2
                color: config.field
                border.color: config.border; border.width: 2
                clip: true
                Text {
                    anchors.centerIn: parent
                    visible: face.status !== Image.Ready
                    text: (u.realName || u.name || "?").charAt(0).toUpperCase()
                    color: config.text; font.family: root.fontFamily; font.weight: Font.Medium
                    font.pixelSize: Math.round(pic.d * 0.46)
                }
                // The user's own picture, else the Avola mark (faces/.face.icon – SDDM's default for this theme;
                // Markus 24 Dec 2026). SDDM hands over a file:// address already.
                Image {
                    id: face
                    visible: false
                    source: !u.icon ? "" : (u.icon.indexOf("file:") === 0 ? u.icon : "file://" + u.icon)
                    onStatusChanged: round.requestPaint()
                }
                Canvas {      // cut round, cropped to fill
                    id: round
                    anchors.fill: parent; anchors.margins: 2
                    visible: face.status === Image.Ready
                    onWidthChanged: requestPaint()
                    onPaint: {
                        var c = getContext("2d"); c.reset()
                        if (face.status !== Image.Ready) return
                        var iw = face.implicitWidth, ih = face.implicitHeight, m = Math.min(iw, ih)
                        c.beginPath(); c.arc(width / 2, height / 2, width / 2, 0, 2 * Math.PI); c.clip()
                        c.drawImage(face, (iw - m) / 2, (ih - m) / 2, m, m, 0, 0, width, height)
                    }
                }
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                y: Math.round(165 * root.s)
                text: u.realName || u.name
                color: config.text; font.family: root.fontFamily; font.weight: Font.Medium
                font.pixelSize: Math.round((u.current ? 32 : 22) * root.s)
            }
            MouseArea {
                anchors.fill: parent
                onClicked: { root.userIndex = u.index; root.userName = u.name; password.forceActiveFocus() }
            }
            Component.onCompleted: if (u.index === root.userIndex) root.userName = u.name
        }
    }

    // password
    TextField {
        id: password
        width: Math.round(420 * root.s); height: Math.round(58 * root.s)
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round(640 * root.s)
        echoMode: TextInput.Password
        passwordCharacter: "●"
        placeholderText: "Password"
        placeholderTextColor: config.faint
        color: config.text
        font.family: root.fontFamily; font.pixelSize: Math.round(20 * root.s)
        leftPadding: Math.round(22 * root.s); rightPadding: Math.round(56 * root.s)
        verticalAlignment: TextInput.AlignVCenter
        focus: true
        background: Rectangle {
            radius: Math.round(12 * root.s)
            color: config.field
            border.color: config.border; border.width: 1.5
            Rectangle {      // the gold line
                anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width - Math.round(28 * root.s); height: Math.max(2, Math.round(3 * root.s)); radius: height / 2
                color: config.accent
                opacity: password.activeFocus ? 1 : 0.35
            }
        }
        Keys.onPressed: (e) => { if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { root.login(); e.accepted = true } }
        Image {             // arrow: log in
            source: "icons/arrow.svg"
            width: Math.round(26 * root.s); height: width; sourceSize.width: width * 2; sourceSize.height: width * 2
            anchors.right: parent.right; anchors.rightMargin: Math.round(18 * root.s)
            anchors.verticalCenter: parent.verticalCenter
            MouseArea { anchors.fill: parent; anchors.margins: -8; onClicked: root.login() }
        }
    }

    // session (and messages)
    Text {
        id: sessionText
        x: password.x; y: password.y + password.height + Math.round(14 * root.s)
        text: "Session: " + root.sessionName() + "  ▾"
        color: config.faint; font.family: root.fontFamily; font.pixelSize: Math.round(19 * root.s)
        MouseArea {      // click: next session
            anchors.fill: parent; anchors.margins: -6
            enabled: sessionModel.rowCount() > 1
            onClicked: root.sessionIndex = (root.sessionIndex + 1) % sessionModel.rowCount()
        }
    }
    function sessionName() {
        var n = sessionModel.data(sessionModel.index(root.sessionIndex, 0), Qt.UserRole + 4)
        return n ? n : ""
    }
    Text {
        id: message
        anchors.horizontalCenter: parent.horizontalCenter
        y: sessionText.y + sessionText.height + Math.round(14 * root.s)
        text: keyboard && keyboard.capsLock ? "Caps Lock is on" : ""
        color: config.error; font.family: root.fontFamily; font.pixelSize: Math.round(19 * root.s)
    }

    // clock
    Text {
        id: clock
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round(850 * root.s)
        color: config.entry; font.family: root.fontFamily; font.weight: Font.Light; font.pixelSize: Math.round(44 * root.s)
    }
    Text {
        id: date
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: clock.bottom
        color: config.dim; font.family: root.fontFamily; font.pixelSize: Math.round(20 * root.s)
    }
    Timer {
        interval: 1000; running: true; repeat: true; triggeredOnStart: true
        onTriggered: { var d = new Date(); clock.text = Qt.formatTime(d, "HH:mm"); date.text = Qt.formatDate(d, "dddd, d MMMM") }
    }

    // keyboard layout + power
    Row {
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round(992 * root.s)
        spacing: Math.round(36 * root.s)
        Repeater {
            model: [
                ["keyboard", root.layoutName(), root.layoutCount() > 1, "layout"],
                ["sleep", "Sleep", sddm.canSuspend, "suspend"],
                ["restart", "Restart", sddm.canReboot, "reboot"],
                ["power", "Shut down", sddm.canPowerOff, "powerOff"]
            ]
            delegate: Item {
                required property var modelData
                visible: modelData[2] === true
                width: row.width; height: Math.round(36 * root.s)
                opacity: ma.containsMouse ? 1 : 0.8
                Row {
                    id: row
                    spacing: Math.round(10 * root.s)
                    anchors.verticalCenter: parent.verticalCenter
                    Image {
                        source: "icons/" + modelData[0] + ".svg"
                        width: Math.round(28 * root.s); height: width; sourceSize.width: width * 2; sourceSize.height: width * 2
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Text {
                        text: modelData[1]
                        color: config.dim; font.family: root.fontFamily; font.pixelSize: Math.round(20 * root.s)
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
                MouseArea {
                    id: ma
                    anchors.fill: parent; hoverEnabled: true
                    onClicked: {
                        if (modelData[3] === "layout")
                            keyboard.currentLayout = (keyboard.currentLayout + 1) % Math.max(1, root.layoutCount())
                        else
                            sddm[modelData[3]]()
                    }
                }
            }
        }
    }
    function layoutCount() { return keyboard && keyboard.layouts ? keyboard.layouts.length : 0 }
    function layoutName() {
        if (!keyboard || !keyboard.layouts) return ""
        var l = keyboard.layouts[keyboard.currentLayout]
        return l ? l.shortName.toUpperCase() : ""
    }

    Connections {
        target: sddm
        function onLoginFailed() { message.text = "Wrong password – try again"; password.text = ""; password.forceActiveFocus() }
    }
    Component.onCompleted: password.forceActiveFocus()
}
'''

ICONS = {   # 24×24 line icons, drawn in the dim grey
    'arrow': '<path d="M5 12h14M13 6l6 6-6 6" stroke="{gold}"/>',
    'keyboard': '<rect x="2.5" y="6" width="19" height="12" rx="2.5"/><path d="M7 14.5h10M6.5 10h.01M10 10h.01M13.5 10h.01M17 10h.01"/>',
    'sleep': '<path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.5 10.5z"/>',
    'restart': '<path d="M20 12a8 8 0 1 1-2.6-5.9"/><path d="M20 4v5h-5"/>',
    'power': '<path d="M12 3v8"/><path d="M6.3 6.8a8 8 0 1 0 11.4 0"/>',
}


def sddm():
    d = OUT / 'sddm' / 'avola'; (d / 'icons').mkdir(parents=True)
    svg = (SRC / 'avola-logo-tagline-dark.svg').read_text()
    shutil.copyfile(SRC / 'avola-logo-tagline-dark.svg', d / 'logo-tagline.svg')
    x, y, w, h = view_box(svg); k = 76 / H_UNITS                     # the A is 76 px tall at 1080 lines
    (d / 'Main.qml').write_text(SDDM_QML.replace('@LOGO_H@', f'{h * k:.1f}').replace('@LOGO_W@', f'{w * k:.1f}'))
    # default user picture: the Avola mark in the round field (a user's own picture wins)
    (d / 'faces').mkdir()
    mark = render((SRC / 'avola-mark-dark.svg').read_text(), 280, 280)
    pic = QImage(512, 512, QImage.Format_ARGB32); pic.fill(QColor(FIELD))
    q = QPainter(pic); q.drawImage(116, 108, mark); q.end()
    save(pic, d / 'faces' / '.face.icon', 'PNG')
    for n, body in ICONS.items():
        (d / 'icons' / f'{n}.svg').write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{DIM}" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round">{body.format(gold=GOLD)}</svg>\n')
    (d / 'theme.conf').write_text('[General]\n' + ''.join(f'{k}={v}\n' for k, v in (
        ('background', BG), ('accent', GOLD), ('text', TEXT), ('entry', ENTRY), ('dim', DIM), ('faint', FAINT),
        ('field', FIELD), ('border', BORDER), ('error', ERROR), ('font', 'Adwaita Sans'))))
    (d / 'metadata.desktop').write_text(
        '[SddmGreeterTheme]\nName=Avola OS\nDescription=Avola OS login: logo, user, password, clock\nAuthor=Markus-Peter\n'
        'License=MIT\nType=sddm-theme\nVersion=1.0\nMainScript=Main.qml\nConfigFile=theme.conf\n'
        'Theme-Id=avola\nTheme-API=2.0\nQtVersion=6\n')


# ------------------------------------------------------------------ splash after login (KSplash)

AFTERLOGIN_QML = r'''import QtQuick 2.15

// Avola OS – splash after login (Markus 19 Dec 2026): the boot splash's look, so boot splash → login → desktop is one
// flow. Generated by tools/avola.py: do not edit by hand. KSplash sets `stage` as Plasma starts (about 1 … 6).
Rectangle {
    id: root
    property int stage: 0
    color: "@BG@"
    readonly property real k: height / 1080
    readonly property real target: Math.max(0.04, Math.min(1, stage / 6))
    property real shown: 0.04
    Behavior on shown { NumberAnimation { duration: 700; easing.type: Easing.OutCubic } }
    onTargetChanged: shown = target

    Image {
        source: "images/logo-tagline.svg"
        width: Math.round(@LOGO_W@ * root.k); height: Math.round(@LOGO_H@ * root.k)
        sourceSize.width: width * 2; sourceSize.height: height * 2
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round(parent.height / 2 - @LOGO_DY@ * root.k)
        smooth: true
    }
    Rectangle {          // the track
        id: track
        width: Math.round(@BAR_W@ * root.k); height: Math.max(2, Math.round(@BAR_H@ * root.k)); radius: height / 2
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round(parent.height / 2 + @BAR_DY@ * root.k)
        color: "@TRACK@"
        Rectangle {      // the gold line
            width: Math.max(parent.height, parent.width * root.shown); height: parent.height; radius: parent.radius
            color: "@GOLD@"
        }
    }
}
'''


def afterlogin():
    d = OUT / 'lookandfeel' / 'avola-afterlogin'
    (d / 'contents' / 'splash' / 'images').mkdir(parents=True)
    svg = (SRC / 'avola-logo-tagline-dark.svg').read_text()
    shutil.copyfile(SRC / 'avola-logo-tagline-dark.svg', d / 'contents' / 'splash' / 'images' / 'logo-tagline.svg')
    x, y, w, h = view_box(svg); k = SPLASH['logo_px'] / H_UNITS                # same size and place as the boot splash
    s = SPLASH
    qml = AFTERLOGIN_QML
    for key, val in (('BG', BG), ('TRACK', TRACK), ('GOLD', GOLD), ('LOGO_W', f'{w * k:.1f}'), ('LOGO_H', f'{h * k:.1f}'),
                     ('LOGO_DY', str(-s['logo_top'])), ('BAR_DY', str(s['bar_dy'])), ('BAR_W', str(s['bar_w'])), ('BAR_H', str(s['bar_h']))):
        qml = qml.replace(f'@{key}@', val)
    (d / 'contents' / 'splash' / 'Splash.qml').write_text(qml)
    (d / 'metadata.json').write_text(json.dumps({
        'KPackageStructure': 'Plasma/LookAndFeel',
        'KPlugin': {'Id': 'avola-afterlogin', 'Name': 'Avola OS – splash after login',
                    'Description': 'Avola OS splash after login: the logo and a gold line, like the boot splash',
                    'Authors': [{'Name': 'Markus-Peter'}], 'License': 'MIT', 'Version': '1.0'},
        'X-Plasma-APIMinimum': '6.0'}, indent=1) + '\n')


# ------------------------------------------------------------------ wallpapers

WALL_SIZES = ('3840x2160', '2560x1600', '3440x1440', '5120x1440', '1440x2560')   # 16:9, 16:10, 21:9, 32:9, portrait


def wallpapers():
    import cv2
    import avola_wallpapers as AW
    for kind in AW.KINDS:
        d = OUT / 'wallpapers' / f'avola-{kind}'
        for mode, sub in (('light', 'images'), ('dark', 'images_dark')):
            (d / 'contents' / sub).mkdir(parents=True)
            for sz in WALL_SIZES:
                w, h = map(int, sz.split('x'))
                ok, buf = cv2.imencode('.jpg', AW.draw(kind, mode, w, h), [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_PROGRESSIVE, 0])
                (d / 'contents' / sub / f'{sz}.jpg').write_bytes(buf.tobytes())
        (d / 'metadata.json').write_text(json.dumps({'KPlugin': {
            'Id': f'avola-{kind}', 'Name': f'Avola – {AW.NAMES[kind]}', 'Authors': [{'Name': 'Markus-Peter'}],
            'License': 'CC-BY-SA-4.0', 'Description': 'Avola OS wallpaper (dark and light)'}}, indent=1) + '\n')
    # the order the shell's ◀ ▶ arrows step through (shell: /usr/share/avola/image-wallpapers, one id per line)
    (OUT / 'image-wallpapers').write_text(''.join(f'avola-{k}\n' for k in AW.KINDS))


# ------------------------------------------------------------------ README

README = '''# Avola OS start-up look – generated, do not edit by hand

Made by `tools/avola.py` from `branding/avola/` (Markus's picks, 19 Dec 2026).
These belong to the **image** (Avola-OS-KDE). Themes don't change them, except the login, which a theme may replace.

| Folder | Install to | What it is |
|---|---|---|
| `logo/*.svg` | `/usr/share/avola/logo/` | Logo, logo + tagline, mark (Doorway) and app icon; dark and light |
| `logo/hicolor/` | `/usr/share/icons/hicolor/` | `avola-os.png` app icon, 16–512 px |
| `logo/png/` | `/usr/share/avola/logo/` | Logo PNGs for About pages (48 px and 96 px tall) |
| `grub/avola/` | `/usr/share/grub/themes/avola/` (+ `GRUB_THEME`) | Boot menu, layout A; `theme-sb.txt` + `logo-sb.jpg` + `hint-sb.jpg` = the Secure Boot version (built-in font, 1024×768) |
| `plymouth/avola/` | `/usr/share/plymouth/themes/avola/` | Boot splash, layout A (`plymouth-set-default-theme avola`) |
| `sddm/avola/` | `/usr/share/sddm/themes/avola/` | Login, layout A (`[Theme] Current=avola`) |
| `wallpapers/avola-*/` | `/usr/share/wallpapers/` | 4 wallpapers, dark + light, 5 screen shapes; default: `avola-arches` |
| `lookandfeel/avola-afterlogin/` | `/usr/share/plasma/look-and-feel/avola-afterlogin/` | Splash after login (`ksplashrc` `[KSplash] Theme=avola-afterlogin`) |
| `image-wallpapers` | `/usr/share/avola/image-wallpapers` | their order for the shell's ◀ ▶ arrows |
| `installer/` | the installer ISO (build chat) | Installer web UI header logo `installer-logo-{light,dark}.svg` (light = for a light header), favicon `installer-favicon.svg` + 32/16 px PNG, app icon `avola-installer.svg` + `avola-installer-symbolic.svg` (replaces Fedora's Anaconda icon), Secure Boot key window icon `avola-secureboot-key.svg`; `installer/hicolor/` PNGs 16–256 px of both icons |

The installer ISO reuses `grub/avola/` (boot menu) and `plymouth/avola/` (splash) as they are.

Boot menu fonts: GRUB needs these as `.pf2` in the theme folder or `/boot/grub2/fonts/`
(`grub2-mkfont -s <size> -o … AdwaitaSans-Regular.ttf`; bold from AdwaitaSans-Bold, or Inter as a stand-in):
"Adwaita Sans Regular 30", "Adwaita Sans Bold 30", "Adwaita Sans Regular 20".
The login uses the font family "Adwaita Sans" (Fedora's default UI font).
'''


def preview():
    """Draw what the three screens look like (stand-ins for GRUB and Plymouth; SDDM is drawn by Qt Quick itself)."""
    PREVIEW.mkdir(parents=True, exist_ok=True)
    W, H = 1920, 1080
    # GRUB
    pic = QImage(str(OUT / 'grub' / 'avola' / 'logo.jpg'))
    im = QImage(W, H, QImage.Format_RGB32); im.fill(QColor(BG))
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing)
    q.drawImage(W // 2 - pic.width() // 2, H // 2 + GRUB['logo_top'], pic)
    left = W // 2 - (pic.width() // 2 - _GRUB_DOOR[0])
    for i, e in enumerate(['Avola OS Avola 26.12.18 alpha (ostree:0)', 'Avola OS Avola 26.12.17 alpha (ostree:1)',
                           'UEFI Firmware Settings']):
        f = QFont('Inter'); f.setPixelSize(30); f.setWeight(QFont.Bold if i == 0 else QFont.Normal); q.setFont(f)
        q.setPen(QColor(GOLD if i == 0 else ENTRY))
        q.drawText(QRectF(left, H // 2 + GRUB['entries_top'] + i * 66, 900, 60), Qt.AlignVCenter, e)
    f = QFont('Inter'); f.setPixelSize(20); q.setFont(f); q.setPen(QColor(FAINT))
    q.drawText(QRectF(0, H - GRUB['hint_bottom'], W, 30), Qt.AlignHCenter, 'Starts in 5 s  -  Up/Down to choose, Enter to start')
    q.end(); save(im, PREVIEW / 'grub.png')
    # GRUB with Secure Boot (1024×768, a stand-in for the built-in 8×16 font: a plain monospace, not smoothed)
    SW, SH = 1024, 768; d = OUT / 'grub' / 'avola'; g = GRUB_SB
    lg = QImage(str(d / 'logo-sb.jpg')); hn = QImage(str(d / 'hint-sb.jpg'))
    im = QImage(SW, SH, QImage.Format_RGB32); im.fill(QColor(BG)); q = QPainter(im)
    q.drawImage(SW // 2 - lg.width() // 2, SH // 2 + g['logo_top'], lg)
    left = SW // 2 - (lg.width() // 2 - _GRUB_DOOR[1])
    f = QFont('DejaVu Sans Mono'); f.setPixelSize(16); f.setStyleStrategy(QFont.NoAntialias); q.setFont(f)
    for i, e in enumerate(['Avola OS KDE 26.12.19 alpha (ostree:0)', 'Avola OS KDE 26.12.18 alpha (ostree:1)', 'UEFI Firmware Settings']):
        q.setPen(QColor(GOLD if i == 0 else ENTRY))
        q.drawText(QRectF(left, SH // 2 + g['entries_top'] + i * (g['item_h'] + g['spacing']), 700, g['item_h']), Qt.AlignVCenter, e)
    q.setPen(QColor(FAINT)); q.drawText(QRectF(0, SH - g['timeout_bottom'], SW, 20), Qt.AlignHCenter, 'Starts in 5 s')
    q.drawImage(SW // 2 - hn.width() // 2, SH - g['hint_bottom'], hn); q.end()
    save(im, PREVIEW / 'grub-secureboot.png')
    # Plymouth (60 %)
    d = OUT / 'plymouth' / 'avola'
    im = QImage(W, H, QImage.Format_RGB32); im.fill(QColor(BG)); q = QPainter(im); q.setRenderHint(QPainter.SmoothPixmapTransform)
    lg = QImage(str(d / 'logo.png')); lg = lg.scaled(lg.width() // 2, lg.height() // 2, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    q.drawImage(W // 2 - lg.width() // 2, H // 2 + SPLASH['logo_top'], lg)
    tr = QImage(str(d / 'track.png')).scaled(SPLASH['bar_w'], SPLASH['bar_h'], Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    fl = QImage(str(d / 'fill.png')).scaled(int(SPLASH['bar_w'] * .6), SPLASH['bar_h'], Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    bx = W // 2 - SPLASH['bar_w'] // 2
    q.drawImage(bx, H // 2 + SPLASH['bar_dy'], tr); q.drawImage(bx, H // 2 + SPLASH['bar_dy'], fl); q.end()
    save(im, PREVIEW / 'plymouth.png')


_GRUB_DOOR = [0, 0]


def _sb_door():
    svg = (SRC / 'avola-logo-tagline-dark.svg').read_text(); x, *_ = view_box(svg)
    return round(-x * GRUB_SB['logo_px'] / H_UNITS)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    logo()
    installer()
    _, _, door = grub(); _GRUB_DOOR[0] = door
    _GRUB_DOOR[1] = _sb_door()
    plymouth()
    sddm()
    afterlogin()
    wallpapers()
    (OUT / 'README.md').write_text(README)
    n = sum(1 for f in OUT.rglob('*') if f.is_file())
    print(f'wrote {n} files to dist/avola/')
    if '--preview' in sys.argv:
        preview()
        print(f'previews in {PREVIEW.relative_to(ROOT)}/')


if __name__ == '__main__':
    main()

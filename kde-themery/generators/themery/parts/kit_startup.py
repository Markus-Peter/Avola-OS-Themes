"""Part: start-up and login of a style-kit theme – layout "watch" (theme.json style.startup).

Before login there is no Plasma colour scheme, so these are made per preset (dark mode – the pre-login screens
are dark only, as in Runes). After login the packages follow the running colour scheme, so one each.

  grub/<theme>-grub-<preset>/        GRUB theme: the watch (all ticks dim) above the entries; baseline JPEGs only;
                                     fonts "Adwaita Sans Regular 36" + "JetBrains Mono Regular 26" (the image ships them)
  plymouth/<theme>-splash-<preset>/  Plymouth script theme: the watch's ticks light up with the boot progress,
                                     "Starting Avola" below; disk-password prompt
  sddm/<theme>-login-<preset>/       SDDM theme (Qt 6 QML): the watch shows the time, user + password beside it
  splash/<theme>-afterlogin/         Look-and-Feel splash: the ticks light up as Plasma starts
"""
import json
import shutil
from pathlib import Path
import time

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter

from .. import designs  # noqa: F401
from ..designs import watch as WT
from . import startup_art as A
from themekit.roles import roles

W, H = 1920, 1080
ENTRIES = ['Avola 45.20261215 (ostree:0)', 'Avola 45.20261214 (ostree:1)', 'UEFI Firmware Settings']
G = dict(watch_c=(960, 330), watch=330, left=690, top=575, width=600, item_h=60, spacing=6, hint_top=985)


def colours(p):
    r = roles(p['dark'])
    return {'accent': r['accent'], 'text': r['text'], 'dim': r['dim'], 'desktop': r['desktop'], 'field': r['field'],
            'border': r['border'], 'onAccent': r['onAccent'], 'error': r['error'], 'window': r['window']}


def _canvas(c, w=W, h=H):
    im = QImage(w, h, QImage.Format_RGB32); im.fill(QColor(c['desktop']))
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing)
    return im, q


def _font(q, px, family='Inter', bold=False):
    f = QFont(family); f.setPixelSize(px); f.setBold(bold); q.setFont(f)


# ------------------------------------------------------------------ GRUB

def grub_txt(name, c):
    return f'''# {name} – KDE-Themery (style kit, layout "watch"). Generated: do not edit by hand.
desktop-image: "background.jpg"
# any screen size: the picture is scaled to cover the screen without stretching (the watch stays round and centred),
# and the menu and hint are placed in % of the screen
desktop-image-scale-method: "crop"
desktop-image-h-align: "center"
desktop-image-v-align: "center"
desktop-color: "{c['desktop']}"
title-text: ""
message-font: "JetBrains Mono Regular 26"
message-color: "{c['dim']}"
terminal-font: "JetBrains Mono Regular 26"
terminal-left: "0"
terminal-top: "0"
terminal-width: "100%"
terminal-height: "100%"
terminal-border: "0"
terminal-box: "terminal_box_*.jpg"

+ boot_menu {{
  left = 50%-{G['width'] // 2}
  top = {G['top'] * 100 / H:.0f}%
  width = {G['width']}
  height = {4 * (G['item_h'] + G['spacing'])}
  item_font = "Adwaita Sans Regular 36"
  selected_item_font = "Adwaita Sans Regular 36"
  item_color = "{c['dim']}"
  selected_item_color = "{c['accent']}"
  item_height = {G['item_h']}
  item_spacing = {G['spacing']}
  item_padding = 0
  item_icon_space = 0
  scrollbar = false
}}

+ label {{
  id = "__timeout__"
  left = 0
  top = {G['hint_top'] * 100 / H:.0f}%
  width = 100%
  align = "center"
  color = "{c['dim']}"
  font = "JetBrains Mono Regular 26"
  text = "Starts in %d s  -  Up/Down to choose, Enter to start"
}}
'''


def grub(tdir, name, c, preview=None):
    tdir.mkdir(parents=True)
    im, q = _canvas(c)
    WT.paint(q, *G['watch_c'], G['watch'], c, lit=0)
    q.end()
    A.save_jpg(im, tdir / 'background.jpg', 92)
    box = QImage(8, 8, QImage.Format_RGB32); box.fill(QColor(c['desktop'])); A.save_jpg(box, tdir / 'terminal_box_c.jpg', 95)
    (tdir / 'theme.txt').write_text(grub_txt(name, c))
    if preview:
        q = QPainter(im); q.setRenderHint(QPainter.Antialiasing)
        _font(q, 34)
        for i, e in enumerate(ENTRIES):
            q.setPen(QColor(c['accent'] if i == 0 else c['dim']))
            q.drawText(QRectF(G['left'], G['top'] + i * (G['item_h'] + G['spacing']), G['width'], G['item_h']), Qt.AlignVCenter, e)
        _font(q, 22, 'JetBrains Mono'); q.setPen(QColor(c['dim']))
        q.drawText(QRectF(0, G['hint_top'], W, 34), Qt.AlignHCenter, 'Starts in 5 s  -  Up/Down to choose, Enter to start')
        q.end(); A.save_png(im, preview)


# ------------------------------------------------------------------ Plymouth

PW = 300            # watch size on the splash
PLY_SCRIPT = r'''# {name} – KDE-Themery (style kit, layout "watch"). Generated: do not edit by hand.
Window.SetBackgroundTopColor({bg});
Window.SetBackgroundBottomColor({bg});
# k: size against a 1080-line screen (the pictures are drawn at 2x, so f = k / 2 scales them)
k = Window.GetHeight() / 1080;
if (k < 0.6) k = 0.6;
if (k > 2) k = 2;
f = k / 2;
cx = Window.GetX() + Window.GetWidth() / 2;
cy = Window.GetY() + Window.GetHeight() / 2 - 40 * k;

fun scaled(name) {{
  img = Image(name);
  return img.Scale(Math.Int(img.GetWidth() * f + 0.5), Math.Int(img.GetHeight() * f + 0.5));
}}

base_img = scaled("watch.png");
base = Sprite(base_img);
base.SetPosition(cx - base_img.GetWidth() / 2, cy - base_img.GetHeight() / 2, 5);

label_img = scaled("label.png");
label = Sprite(label_img);
label.SetPosition(cx - label_img.GetWidth() / 2, cy + {label_dy} * k, 5);

{ticks}
progress = 0;
fun boot_progress_cb(duration, p) {{ progress = p; }}
fun refresh_cb() {{
  lit = progress * 60;
  for (i = 0; i < 60; i++) {{
    v = lit - i;
    if (v > 1) v = 1;
    if (v < 0) v = 0;
    tick[i].SetOpacity(v);
  }}
}}
Plymouth.SetBootProgressFunction(boot_progress_cb);
Plymouth.SetRefreshFunction(refresh_cb);

# disk password
field_img = Image("field.png");
field = Sprite(field_img); field.SetOpacity(0);
field.SetPosition(cx - field_img.GetWidth() / 2, cy + {field_dy} * k, 20);
dot_img = Image("dot.png");
prompt = Sprite(); prompt.SetZ(20);
for (i = 0; i < 32; i++) {{ dots[i] = Sprite(dot_img); dots[i].SetOpacity(0); dots[i].SetZ(21); }}

fun password_cb(text, bullets) {{
  field.SetOpacity(1);
  label.SetOpacity(0);
  prompt.SetImage(Image.Text(text, {text_rgb}));
  prompt.SetPosition(cx - prompt.GetImage().GetWidth() / 2, cy + {field_dy} * k - 34, 20);
  prompt.SetOpacity(1);
  n = bullets; if (n > 32) n = 32;
  x0 = cx - field_img.GetWidth() / 2 + 22;
  for (i = 0; i < 32; i++) {{
    if (i < n) {{ dots[i].SetPosition(x0 + i * 16, cy + {field_dy} * k + field_img.GetHeight() / 2 - 5, 21); dots[i].SetOpacity(1); }}
    else dots[i].SetOpacity(0);
  }}
}}
fun normal_cb() {{
  field.SetOpacity(0); prompt.SetOpacity(0); label.SetOpacity(1);
  for (i = 0; i < 32; i++) dots[i].SetOpacity(0);
}}
Plymouth.SetDisplayPasswordFunction(password_cb);
Plymouth.SetDisplayNormalFunction(normal_cb);
Plymouth.SetQuitFunction(normal_cb);
'''


def _transparent(w, h):
    im = QImage(w, h, QImage.Format_ARGB32_Premultiplied); im.fill(0)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing)
    return im, q


def plymouth(tdir, tid, name, c, preview=None):
    tdir.mkdir(parents=True)
    # drawn at 2x; the script scales everything with the screen height (k = height / 1080, 0.6 … 2)
    n = (PW + 40) * 2; cx = cy = n / 2
    im, q = _transparent(n, n); WT.paint(q, cx, cy, PW * 2, c, lit=0); q.end(); A.save_png(im, tdir / 'watch.png')
    lines = []
    for i in range(60):                               # one lit tick per sprite, on the same canvas size (simple positions)
        im, q = _transparent(n, n); WT.paint_tick(q, cx, cy, PW * 2, i, c['accent'], glow=True); q.end()
        b = _bbox(im); crop = im.copy(*b); A.save_png(crop, tdir / f'tick-{i:02d}.png')
        lines.append(f'tick[{i}] = Sprite(scaled("tick-{i:02d}.png")); '
                     f'tick[{i}].SetPosition(cx + ({b[0] - n / 2:g}) * f, cy + ({b[1] - n / 2:g}) * f, 6); tick[{i}].SetOpacity(0);')
    im, q = _transparent(840, 80); _font(q, 40); q.setPen(QColor(c['dim']))
    q.drawText(QRectF(0, 0, 840, 80), Qt.AlignCenter, 'Starting Avola'); q.end(); A.save_png(im, tdir / 'label.png')
    im, q = _transparent(560, 52); q.setPen(QColor(c['border'])); q.setBrush(QColor(c['field']))
    q.drawRoundedRect(QRectF(.5, .5, 559, 51), 8, 8); q.end(); A.save_png(im, tdir / 'field.png')
    im, q = _transparent(10, 10); q.setPen(Qt.NoPen); q.setBrush(QColor(c['accent'])); q.drawEllipse(QRectF(0, 0, 10, 10)); q.end()
    A.save_png(im, tdir / 'dot.png')
    bg = ', '.join(f'{v / 255:.3f}' for v in QColor(c['desktop']).getRgb()[:3])
    trgb = ', '.join(f'{v / 255:.3f}' for v in QColor(c['text']).getRgb()[:3])
    (tdir / f'{tid}.script').write_text(PLY_SCRIPT.format(name=name, bg=bg, ticks='\n'.join(lines), label_dy=PW // 2 + 50,
                                                          field_dy=PW // 2 + 60, text_rgb=trgb))
    (tdir / f'{tid}.plymouth').write_text(
        f'[Plymouth Theme]\nName={name}\nDescription=Boot splash (the watch), made with KDE-Themery\nModuleName=script\n\n'
        f'[script]\nImageDir=/usr/share/plymouth/themes/{tid}\nScriptFile=/usr/share/plymouth/themes/{tid}/{tid}.script\n')
    if preview:
        im, q = _canvas(c); WT.paint(q, W / 2, H / 2 - 40, PW, c, lit=38)
        _font(q, 20); q.setPen(QColor(c['dim'])); q.drawText(QRectF(0, H / 2 - 40 + PW / 2 + 50, W, 40), Qt.AlignHCenter, 'Starting Avola')
        q.end(); A.save_png(im, preview)


def _bbox(im):
    import numpy as np
    a = np.frombuffer(bytes(im.constBits())[: im.width() * im.height() * 4], np.uint8).reshape(im.height(), im.width(), 4)[..., 3]
    ys, xs = np.nonzero(a)
    return int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)


# ------------------------------------------------------------------ SDDM

SDDM_QML = r'''import QtQuick 2.15
import QtQuick.Controls 2.15

// Login (SDDM) – style kit, layout "watch". Colours come from theme.conf (one theme per preset).
Rectangle {
    id: root
    width: 1920; height: 1080
    color: config.desktop

    readonly property color accent: config.accent
    readonly property color textColor: config.text
    readonly property color dimColor: config.dim
    property int userIndex: Math.max(0, userModel.lastIndex)

    Text {
        id: dateLabel
        anchors.left: parent.left; anchors.top: parent.top; anchors.margins: 36
        color: root.dimColor; font.pixelSize: 18
        Timer { interval: 30000; running: true; repeat: true; triggeredOnStart: true
                onTriggered: dateLabel.text = Qt.formatDate(new Date(), "ddd d MMM") }
    }

    Row {
        anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 28
        spacing: 6
        Repeater {
            model: [["⏾", "suspend", sddm.canSuspend], ["↻", "reboot", sddm.canReboot], ["⏻", "powerOff", sddm.canPowerOff]]
            delegate: Rectangle {
                required property var modelData
                visible: modelData[2]
                width: 44; height: 44; radius: 8
                color: ma.containsMouse ? Qt.rgba(root.textColor.r, root.textColor.g, root.textColor.b, 0.10) : "transparent"
                Text { anchors.centerIn: parent; text: modelData[0]; color: root.dimColor; font.pixelSize: 20 }
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onClicked: sddm[modelData[1]]() }
            }
        }
    }

    Row {
        anchors.centerIn: parent
        spacing: 110
        Watch {
            width: Math.round(root.height * 0.39)     // 420 px on a 1080-line screen, scales with the screen
            anchors.verticalCenter: parent.verticalCenter
            hands: true
            accent: root.accent; textColor: root.textColor; dimColor: root.dimColor; face: config.desktop
        }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            spacing: 16
            Rectangle {
                width: 96; height: 96; radius: 48
                anchors.horizontalCenter: parent.horizontalCenter
                color: config.field; border.color: root.accent; border.width: 1.5
                Text {
                    anchors.centerIn: parent
                    text: (userName.text || "?").charAt(0).toUpperCase()
                    color: root.textColor; font.pixelSize: 40; font.weight: Font.Light
                }
            }
            Text {
                id: userName
                anchors.horizontalCenter: parent.horizontalCenter
                text: userModel.lastUser
                color: root.textColor; font.pixelSize: 22; font.weight: Font.DemiBold
                MouseArea {     // several users: click the name to go to the next one
                    anchors.fill: parent
                    enabled: userModel.count > 1
                    onClicked: {
                        root.userIndex = (root.userIndex + 1) % userModel.count;
                        userName.text = userModel.data(userModel.index(root.userIndex, 0), Qt.UserRole + 1);
                    }
                }
            }
            TextField {
                id: password
                width: 380; height: 50
                echoMode: TextInput.Password
                placeholderText: "Password…"
                placeholderTextColor: root.dimColor
                color: root.textColor
                font.pixelSize: 17
                leftPadding: 16
                focus: true
                background: Rectangle {
                    radius: 8; color: config.field
                    border.width: password.activeFocus ? 1.5 : 1
                    border.color: password.activeFocus ? root.accent : config.border
                }
                onAccepted: sddm.login(userName.text, password.text, sessionModel.lastIndex)
            }
            Text {
                id: status
                anchors.horizontalCenter: parent.horizontalCenter
                text: ""; color: config.error; font.pixelSize: 15
            }
        }
    }

    Connections {
        target: sddm
        function onLoginFailed() { status.text = "Wrong password"; password.text = ""; password.forceActiveFocus(); }
    }
}
'''


def sddm(tdir, tid, name, c):
    tdir.mkdir(parents=True)
    (tdir / 'Main.qml').write_text(SDDM_QML)
    (tdir / 'Watch.qml').write_text(WT.WATCH_QML)
    (tdir / 'theme.conf').write_text('[General]\n' + ''.join(f'{k}={v}\n' for k, v in
                                     (('desktop', c['desktop']), ('accent', c['accent']), ('text', c['text']), ('dim', c['dim']),
                                      ('field', c['field']), ('border', c['border']), ('error', c['error']))))
    (tdir / 'metadata.desktop').write_text(
        f'[SddmGreeterTheme]\nName={name}\nDescription=Login with the watch – KDE-Themery\nAuthor=Markus-Peter\nLicense=MIT\n'
        f'Type=sddm-theme\nVersion=0.1\nMainScript=Main.qml\nConfigFile=theme.conf\nTheme-Id={tid}\nTheme-API=2.0\nQtVersion=6\n')


# ------------------------------------------------------------------ Look-and-Feel: lock screen and splash after login

SPLASH_QML = r'''import QtQuick 2.15
import org.kde.plasma.core as PlasmaCore

// Splash after login – style kit, layout "watch". KSplash sets `stage` (0 … 6); the ticks light up with it.
Rectangle {
    id: root
    property int stage: 0
    color: PlasmaCore.Theme.backgroundColor
    readonly property real target: Math.min(1, stage / 6) * 60
    property real lit: 0
    Behavior on lit { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
    onTargetChanged: lit = target

    Watch {
        width: Math.round(root.height * 0.30)         // 320 px at 1080 lines
        anchors.centerIn: parent
        lit: root.lit
        accent: PlasmaCore.Theme.highlightColor
        textColor: PlasmaCore.Theme.textColor
        dimColor: Qt.tint(PlasmaCore.Theme.textColor, Qt.rgba(PlasmaCore.Theme.backgroundColor.r, PlasmaCore.Theme.backgroundColor.g,
                                                               PlasmaCore.Theme.backgroundColor.b, 0.45))
        face: PlasmaCore.Theme.backgroundColor
    }

    // the Avola logo, small at the bottom – on every theme's splash (Markus 20 Dec 2026, option C); never recoloured:
    // the dark-background or light-background version by the colour scheme's background
    readonly property bool darkBg: (0.299 * color.r + 0.587 * color.g + 0.114 * color.b) < 0.5
    Image {
        source: root.darkBg ? "images/avola-logo-dark.svg" : "images/avola-logo-light.svg"
        height: Math.round(root.height * 0.034)          // 37 px at 1080 lines
        width: Math.round(height * @LOGO_RATIO@)
        sourceSize.height: height * 2; sourceSize.width: width * 2
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom; anchors.bottomMargin: Math.round(root.height * 0.06)
        opacity: 0.9
        smooth: true
    }
}
'''


DAWN_QML = r"""import QtQuick 2.15
import QtQuick.Shapes 1.15
import org.kde.plasma.core as PlasmaCore

// Splash after login – style kit, layout "dawn" (Midgard, Markus 20 Dec 2026): a dark horizon over hills brightens into
// morning light in the accent while the desktop loads; a thin line fills with KSplash's `stage` (0 … 6).
// Colours come from the colour scheme only – background and accent – so it follows every Midgard colour.
Rectangle {
    id: root
    property int stage: 0
    readonly property color bg: PlasmaCore.Theme.backgroundColor
    readonly property color acc: PlasmaCore.Theme.highlightColor
    color: bg
    readonly property real target: Math.min(1, stage / 6)
    property real lit: 0
    Behavior on lit { NumberAnimation { duration: 900; easing.type: Easing.OutCubic } }
    onTargetChanged: lit = target
    function mix(a, b, t) { return Qt.rgba(a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t, 1) }
    readonly property real horizon: height * 0.62

    // the sky brightening: a wide glow of the accent behind the hills
    Shape {
        anchors.fill: parent
        ShapePath {
            strokeWidth: -1
            fillGradient: RadialGradient {
                centerX: root.width / 2; centerY: root.horizon; focalX: centerX; focalY: centerY
                centerRadius: root.width * 0.6; focalRadius: 0
                GradientStop { position: 0.0; color: Qt.rgba(root.acc.r, root.acc.g, root.acc.b, 0.08 + 0.55 * root.lit) }
                GradientStop { position: 0.45; color: Qt.rgba(root.acc.r, root.acc.g, root.acc.b, 0.03 + 0.18 * root.lit) }
                GradientStop { position: 1.0; color: Qt.rgba(root.acc.r, root.acc.g, root.acc.b, 0) }
            }
            startX: 0; startY: 0
            PathLine { x: root.width; y: 0 } PathLine { x: root.width; y: root.height } PathLine { x: 0; y: root.height }
        }
    }

    // three layers of hills, darker towards the front
    function hill(i) {
        var w = root.width, h = root.height, y0 = root.horizon + i * h * 0.035, a = h * (0.025 - i * 0.004)
        var d = "M0 " + (y0 + a * Math.sin(i * 1.7)).toFixed(1), n = 12
        for (var k = 1; k <= n; k++) {
            var x = w * k / n, y = y0 + a * Math.sin(k * (0.9 + i * 0.35) + i * 1.7) + a * 0.5 * Math.sin(k * 2.3 + i)
            var cx = w * (k - 0.5) / n, cy = y0 + a * Math.sin((k - 0.5) * (0.9 + i * 0.35) + i * 1.7) * 1.2
            d += " Q" + cx.toFixed(1) + " " + cy.toFixed(1) + " " + x.toFixed(1) + " " + y.toFixed(1)
        }
        return d + " L" + w + " " + h + " L0 " + h + " Z"
    }
    Repeater {
        model: 3
        Shape {
            anchors.fill: parent
            ShapePath {
                strokeWidth: -1
                // dark schemes: hills darker than the sky; light schemes: hills in a soft tint of the accent
                fillColor: root.darkBg
                    ? root.mix(root.mix(root.bg, root.acc, 0.10 * root.lit * (1 - index * 0.4)), Qt.rgba(0, 0, 0, 1), 0.12 + 0.14 * index)
                    : root.mix(root.bg, root.mix(root.acc, Qt.rgba(0, 0, 0, 1), 0.35), 0.16 + 0.12 * index)
                PathSvg { path: root.hill(index) }
            }
        }
    }

    // the thin progress line
    Rectangle {
        id: track
        width: Math.round(root.width * 0.14); height: Math.max(2, Math.round(root.height * 0.002)); radius: height / 2
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round(root.height * 0.84)
        color: root.mix(root.bg, Qt.rgba(1, 1, 1, 1), 0.12)
        Rectangle { width: parent.width * root.lit; height: parent.height; radius: parent.radius; color: root.acc }
    }

    // the Avola logo, small at the bottom – on every theme's splash (Markus 20 Dec 2026, option C); never recoloured
    readonly property bool darkBg: (0.299 * bg.r + 0.587 * bg.g + 0.114 * bg.b) < 0.5
    Image {
        source: root.darkBg ? "images/avola-logo-dark.svg" : "images/avola-logo-light.svg"
        height: Math.round(root.height * 0.034)
        width: Math.round(height * @LOGO_RATIO@)
        sourceSize.height: height * 2; sourceSize.width: width * 2
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom; anchors.bottomMargin: Math.round(root.height * 0.06)
        opacity: 0.9
        smooth: true
    }
}
"""


BRANDING = Path(__file__).resolve().parents[4] / 'branding' / 'avola'


def _ratio(svg):
    import re
    vb = re.search(r'viewBox="([^"]+)"', svg).group(1).split()
    return float(vb[2]) / float(vb[3])


def lnf(tdir, pid, name, kind, layout='watch'):
    sub = 'splash'
    (tdir / 'contents' / sub / 'images').mkdir(parents=True)
    for m in ('dark', 'light'):
        shutil.copyfile(BRANDING / f'avola-logo-{m}.svg', tdir / 'contents' / sub / 'images' / f'avola-logo-{m}.svg')
    ratio = _ratio((BRANDING / 'avola-logo-dark.svg').read_text())
    qml = DAWN_QML if layout == 'dawn' else SPLASH_QML
    (tdir / 'contents' / sub / 'Splash.qml').write_text(qml.replace('@LOGO_RATIO@', f'{ratio:.4f}'))
    if layout == 'watch':
        (tdir / 'contents' / sub / 'Watch.qml').write_text(WT.WATCH_QML)
    (tdir / 'metadata.json').write_text(json.dumps({
        'KPackageStructure': 'Plasma/LookAndFeel',
        'KPlugin': {'Id': pid, 'Name': name, 'Description': 'Splash after login '
                    f'({"dawn over the hills" if layout == "dawn" else "the watch"}) – KDE-Themery', 'Authors': [{'Name': 'Markus-Peter'}], 'License': 'MIT', 'Version': '0.1.0'},
        'X-Plasma-APIMinimum': '6.0'}, indent=4) + '\n')


# ------------------------------------------------------------------ build

def build(spec, out, only=None, preview=False):
    theme = json.loads((spec['_dir'] / 'theme.json').read_text())
    presets = json.loads((spec['_dir'] / 'presets.json').read_text())
    layout = theme['style'].get('startup', {}).get('layout', 'watch')
    if layout not in ('watch', 'dawn'):
        raise SystemExit(f'[kit-startup] unknown layout {layout!r}')
    if layout != 'watch' and theme['style'].get('startup', {}).get('boot_login', True):
        raise SystemExit(f'[kit-startup] layout {layout!r} has only a splash after login – set style.startup.boot_login false')
    tid, tn = theme['id'], theme['name']; t0 = time.time()
    pv = out / 'preview' / 'startup'
    if preview:
        pv.mkdir(parents=True, exist_ok=True)
    boot_login = theme['style'].get('startup', {}).get('boot_login', True)
    if not boot_login:           # Avola has its own boot menu, boot splash and login screen (Markus 19/20 Dec 2026)
        for kind in ('grub', 'plymouth', 'sddm'):
            shutil.rmtree(out / kind, ignore_errors=True)
    for p in presets if boot_login else ():
        if only and p['id'] not in only:
            continue
        c = colours(p); nm = f'{tn} – {p["name"]}'
        for kind in ('grub', 'plymouth', 'sddm'):
            d = out / kind / f'{tid}-{ {"grub": "grub", "plymouth": "splash", "sddm": "login"}[kind] }-{p["id"]}'
            shutil.rmtree(d, ignore_errors=True)
            if kind == 'grub':
                grub(d, nm, c, pv / f'grub-{p["id"]}.png' if preview else None)
            elif kind == 'plymouth':
                plymouth(d, d.name, nm, c, pv / f'plymouth-{p["id"]}.png' if preview else None)
            else:
                sddm(d, d.name, nm, c)
    # no lock screen part: Plasma 6.1+ loads no lock screen from themes (KDE moved it into the shell package, April 2024) – the lock screen is KDE's own, in the theme's colours and wallpaper.
    for kind, pid, nm in (('splash', f'{tid}-afterlogin', f'{tn} splash'),):
        d = out / kind / pid; shutil.rmtree(d, ignore_errors=True); lnf(d, pid, nm, kind, layout)
    print(f'[kit-startup] {(str(len(presets)) + " presets × grub/plymouth/sddm + ") if boot_login else ""}splash in {time.time() - t0:.0f} s', flush=True)
    path = spec['_dir'] / 'pack.json'; pj = json.loads(path.read_text())
    pj.setdefault('parts', {}).pop('lock', None)
    if not boot_login:
        for k in ('grub', 'plymouth', 'sddm'):
            pj['parts'].pop(k, None)
        pj['parts']['splash'] = {'kind': 'plasma-lookandfeel', 'per': 'none', 'id': f'{tid}-afterlogin', 'about': 'follows the colour scheme'}
        path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + '\n')
        return
    pj['parts'].update({
        'grub': {'kind': 'grub-theme', 'per': 'preset', 'id': f'{tid}-grub-<preset>', 'mode': 'dark only',
                 'fonts': ['Adwaita Sans Regular 36', 'JetBrains Mono Regular 26']},
        'plymouth': {'kind': 'plymouth-script-theme', 'per': 'preset', 'id': f'{tid}-splash-<preset>', 'mode': 'dark only'},
        'sddm': {'kind': 'sddm-theme', 'per': 'preset', 'id': f'{tid}-login-<preset>', 'mode': 'dark only'},
        'splash': {'kind': 'plasma-lookandfeel', 'per': 'none', 'id': f'{tid}-afterlogin', 'about': 'follows the colour scheme'},
    })
    path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + '\n')

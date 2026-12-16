"""Part: start-up and login of a style-kit theme – layout "watch" (theme.json style.startup).

Before login there is no Plasma colour scheme, so these are made per preset (dark mode – the pre-login screens
are dark only, as in Runes). After login the packages follow the running colour scheme, so one each.

  grub/<theme>-grub-<preset>/        GRUB theme: the watch (all ticks dim) above the entries; baseline JPEGs only;
                                     fonts "Adwaita Sans Regular 36" + "JetBrains Mono Regular 26" (the image ships them)
  plymouth/<theme>-splash-<preset>/  Plymouth script theme: the watch's ticks light up with the boot progress,
                                     "Starting Gladsheim" below; disk-password prompt
  sddm/<theme>-login-<preset>/       SDDM theme (Qt 6 QML): the watch shows the time, user + password beside it
  lock/<theme>-lock/                 Look-and-Feel lock screen: the watch with the time, the date, the password
  splash/<theme>-afterlogin/         Look-and-Feel splash: the ticks light up as Plasma starts
"""
import json
import shutil
import time

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter

from .. import designs  # noqa: F401
from ..designs import watch as WT
from . import startup_art as A
from themekit.roles import roles

W, H = 1920, 1080
ENTRIES = ['Gladsheim 45.20261215 (ostree:0)', 'Gladsheim 45.20261214 (ostree:1)', 'UEFI Firmware Settings']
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
    q.drawText(QRectF(0, 0, 840, 80), Qt.AlignCenter, 'Starting Gladsheim'); q.end(); A.save_png(im, tdir / 'label.png')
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
        _font(q, 20); q.setPen(QColor(c['dim'])); q.drawText(QRectF(0, H / 2 - 40 + PW / 2 + 50, W, 40), Qt.AlignHCenter, 'Starting Gladsheim')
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

LOCK_QML = r'''import QtQuick 2.15
import QtQuick.Controls 2.15
import org.kde.plasma.core as PlasmaCore

// Lock screen – style kit, layout "watch". Follows the running colour scheme.
Item {
    id: root
    anchors.fill: parent
    readonly property color accent: PlasmaCore.Theme.highlightColor
    readonly property color textColor: PlasmaCore.Theme.textColor
    readonly property color dimColor: Qt.tint(PlasmaCore.Theme.textColor, Qt.rgba(PlasmaCore.Theme.backgroundColor.r,
                                              PlasmaCore.Theme.backgroundColor.g, PlasmaCore.Theme.backgroundColor.b, 0.45))

    // emitted on Enter – the lock screen's authenticator checks it (same contract as the Runes lock screen)
    signal unlockRequested(string password)

    Rectangle { anchors.fill: parent; color: PlasmaCore.Theme.backgroundColor; opacity: 0.35 }

    Column {
        anchors.centerIn: parent
        spacing: 22
        Watch {
            width: Math.round(root.height * 0.42)     // 460 px at 1080 lines
            anchors.horizontalCenter: parent.horizontalCenter
            hands: true
            accent: root.accent; textColor: root.textColor; dimColor: root.dimColor; face: PlasmaCore.Theme.backgroundColor
        }
        Text {
            id: day
            anchors.horizontalCenter: parent.horizontalCenter
            color: root.dimColor; font.pixelSize: 20
            Timer { interval: 30000; running: true; repeat: true; triggeredOnStart: true
                    onTriggered: day.text = Qt.formatDate(new Date(), "dddd, d MMMM") }
        }
        TextField {
            id: password
            anchors.horizontalCenter: parent.horizontalCenter
            width: 340; height: 48
            echoMode: TextInput.Password
            placeholderText: "Password…"
            placeholderTextColor: root.dimColor
            color: root.textColor
            font.pixelSize: 16; leftPadding: 16
            focus: true
            opacity: activeFocus || text.length ? 1 : 0.6
            background: Rectangle {
                radius: 8
                color: Qt.rgba(PlasmaCore.Theme.backgroundColor.r, PlasmaCore.Theme.backgroundColor.g, PlasmaCore.Theme.backgroundColor.b, 0.85)
                border.width: password.activeFocus ? 1.5 : 1
                border.color: password.activeFocus ? root.accent : Qt.rgba(root.textColor.r, root.textColor.g, root.textColor.b, 0.25)
            }
            onAccepted: { root.unlockRequested(text); text = ""; }
        }
    }
}
'''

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
}
'''


def lnf(tdir, pid, name, kind):
    sub = 'lockscreen' if kind == 'lock' else 'splash'
    (tdir / 'contents' / sub).mkdir(parents=True)
    (tdir / 'contents' / sub / ('LockScreen.qml' if kind == 'lock' else 'Splash.qml')).write_text(LOCK_QML if kind == 'lock' else SPLASH_QML)
    (tdir / 'contents' / sub / 'Watch.qml').write_text(WT.WATCH_QML)
    (tdir / 'metadata.json').write_text(json.dumps({
        'KPackageStructure': 'Plasma/LookAndFeel',
        'KPlugin': {'Id': pid, 'Name': name, 'Description': f'{"Lock screen" if kind == "lock" else "Splash after login"} '
                    '(the watch) – KDE-Themery', 'Authors': [{'Name': 'Markus-Peter'}], 'License': 'MIT', 'Version': '0.1.0'},
        'X-Plasma-APIMinimum': '6.0'}, indent=4) + '\n')


# ------------------------------------------------------------------ build

def build(spec, out, only=None, preview=False):
    theme = json.loads((spec['_dir'] / 'theme.json').read_text())
    presets = json.loads((spec['_dir'] / 'presets.json').read_text())
    layout = theme['style'].get('startup', {}).get('layout', 'watch')
    if layout != 'watch':
        raise SystemExit(f'[kit-startup] unknown layout {layout!r}')
    tid, tn = theme['id'], theme['name']; t0 = time.time()
    pv = out / 'preview' / 'startup'
    if preview:
        pv.mkdir(parents=True, exist_ok=True)
    for p in presets:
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
    for kind, pid, nm in (('lock', f'{tid}-lock', f'{tn} lock screen'), ('splash', f'{tid}-afterlogin', f'{tn} splash')):
        d = out / kind / pid; shutil.rmtree(d, ignore_errors=True); lnf(d, pid, nm, kind)
    print(f'[kit-startup] {len(presets)} presets × grub/plymouth/sddm + lock + splash in {time.time() - t0:.0f} s', flush=True)
    path = spec['_dir'] / 'pack.json'; pj = json.loads(path.read_text())
    pj.setdefault('parts', {}).update({
        'grub': {'kind': 'grub-theme', 'per': 'preset', 'id': f'{tid}-grub-<preset>', 'mode': 'dark only',
                 'fonts': ['Adwaita Sans Regular 36', 'JetBrains Mono Regular 26']},
        'plymouth': {'kind': 'plymouth-script-theme', 'per': 'preset', 'id': f'{tid}-splash-<preset>', 'mode': 'dark only'},
        'sddm': {'kind': 'sddm-theme', 'per': 'preset', 'id': f'{tid}-login-<preset>', 'mode': 'dark only'},
        'lock': {'kind': 'plasma-lookandfeel', 'per': 'none', 'id': f'{tid}-lock', 'about': 'follows the colour scheme; signal unlockRequested(password)'},
        'splash': {'kind': 'plasma-lookandfeel', 'per': 'none', 'id': f'{tid}-afterlogin', 'about': 'follows the colour scheme'},
    })
    path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + '\n')

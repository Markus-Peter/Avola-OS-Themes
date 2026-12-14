"""Part: login screen (SDDM) – gold logo, user name, password, log-in button, on granite or standing stones.

Levels (theme.json parts.sddm):
  std1  – gold logo, a plain translucent panel, plain fields, gold button (the default)
  std2  – glowing gold logo, smooth card with a gold groove, fields and button with a glow
  runes – logo carved into a stone, granite card, carved fields, granite button with a gold glow

Output: <out>/sddm/<id>/ → /usr/share/sddm/themes/<id>/ (see the system notes)
  metadata.desktop, theme.conf, Main.qml   the theme (Qt 6 QML; one file for all levels, the look is config.look)
  background.jpg                           the active background (granite by default);
  background-granite.jpg, background-stones.jpg   the alternatives (the settings' switch copies one over)
  logo.png, card.png, field.png, field-focus.png, button.png   the pictures of the look
Switch: login-look and boot-background in /etc (settings spec A4); the theme name is set at the next login.
Not checked in a real greeter yet – the QML is written against the SDDM theme API (sddm.login, userModel, sessionModel).
"""
import shutil

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter

from .. import spec as S
from . import startup_art as A

KIND = 'sddm-theme'
BACKGROUNDS = ('granite', 'stones')
MARGIN = 40                       # room around the card for its shadow
CARD = (460, 560)
FIELD = (360, 48)
BUTTON = (360, 48)

MAIN_QML = r'''import QtQuick 2.15
import QtQuick.Controls 2.15

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: "#000000"

    // theme.conf: look = std1 | std2 | runes, accent = gold
    readonly property string look: config.look
    readonly property color gold: config.accent
    readonly property bool plain: look === "std1"

    Image {
        anchors.fill: parent
        source: "background.jpg"
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }

    Label {
        id: clock
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.margins: 40
        font.pixelSize: 26
        font.bold: true
        color: "#FFFFFF"
    }
    Label {
        id: dateLabel
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 40
        font.pixelSize: 16
        color: "#FFFFFF"
    }
    Timer {
        interval: 1000
        running: true
        repeat: true
        triggeredOnStart: true
        onTriggered: {
            clock.text = Qt.formatTime(new Date(), "hh:mm");
            dateLabel.text = Qt.formatDate(new Date(), "dddd, d MMMM");
        }
    }

    Item {
        id: card
        width: 460
        height: 560
        anchors.centerIn: parent

        Image {
            visible: !root.plain
            source: root.plain ? "" : "card.png"
            x: -40; y: -40
            width: 540; height: 640
        }
        Rectangle {
            visible: root.plain
            anchors.fill: parent
            radius: 22
            color: "#66000000"
        }

        Image {
            id: logo
            source: "logo.png"
            width: 150; height: 150
            anchors.horizontalCenter: parent.horizontalCenter
            y: 60
            fillMode: Image.PreserveAspectFit
            smooth: true
        }

        Label {
            id: userName
            text: userModel.lastUser
            color: "#E3E9F5"
            font.pixelSize: 18
            font.bold: true
            anchors.horizontalCenter: parent.horizontalCenter
            y: 225
        }

        TextField {
            id: password
            x: (parent.width - 360) / 2
            y: 270
            width: 360
            height: 48
            echoMode: TextInput.Password
            color: "#E3E9F5"
            placeholderText: "Password"
            placeholderTextColor: "#5B6B8F"
            focus: true
            font.pixelSize: 15
            leftPadding: 16
            verticalAlignment: TextInput.AlignVCenter
            background: Item {
                Image {
                    visible: !root.plain
                    anchors.fill: parent
                    source: root.plain ? "" : (password.activeFocus ? "field-focus.png" : "field.png")
                }
                Rectangle {
                    visible: root.plain
                    anchors.fill: parent
                    radius: 7
                    color: "#B0161B29"
                    border.width: password.activeFocus ? 1.4 : 1
                    border.color: password.activeFocus ? root.gold : "#5B6B8F"
                }
            }
            onAccepted: root.doLogin()
        }

        Button {
            id: loginButton
            x: (parent.width - 360) / 2
            y: 340
            width: 360
            height: 48
            text: "Log in"
            font.pixelSize: 15
            font.bold: true
            contentItem: Text {
                text: loginButton.text
                font: loginButton.font
                color: "#ffffff"
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }
            background: Item {
                Image {
                    visible: !root.plain
                    anchors.fill: parent
                    source: root.plain ? "" : "button.png"
                }
                Rectangle {
                    visible: root.plain
                    anchors.fill: parent
                    radius: 7
                    color: root.gold
                }
            }
            onClicked: root.doLogin()
        }

        Label {
            id: status
            text: ""
            color: "#E07A5F"
            font.pixelSize: 13
            anchors.horizontalCenter: parent.horizontalCenter
            y: 410
        }

        Label {
            text: "Plasma (Wayland)"
            color: "#5B6B8F"
            font.pixelSize: 11
            anchors.horizontalCenter: parent.horizontalCenter
            y: 520
        }
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            status.text = "Wrong password";
            password.text = "";
        }
    }

    function doLogin() {
        sddm.login(userName.text, password.text, sessionModel.lastIndex);
    }
}
'''


def _canvas(w, h):
    im, q = A.new_canvas(w, h)
    return im, q


def _logo(level):
    n = 300
    im, q = _canvas(n, n)
    c = QPointF(n / 2, n / 2)
    if level == 'std1':
        A.logo(q, c, 200, A.GOLD)
    elif level == 'std2':
        A.logo(q, c, 200, A.GOLD, 1.0); A.logo(q, c, 200, A.mix(A.GOLD, '#ffffff', .3).name())
    else:
        A.carved_logo(q, c, 200, A.granite_pixmap(True), A.GOLD)
    q.end()
    return im


def _card(level):
    w, h = CARD[0] + 2 * MARGIN, CARD[1] + 2 * MARGIN
    im, q = _canvas(w, h)
    r = QRectF(MARGIN, MARGIN, CARD[0], CARD[1])
    A.slab(q, r, A.granite_pixmap(True) if level == 'runes' else None, A.GOLD, 22, True, True)
    q.end()
    return im


def _field(level, focus):
    w, h = FIELD
    im, q = _canvas(w, h)
    r = QRectF(0, 0, w, h)
    if level == 'std2':
        q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, 110)); q.drawRoundedRect(r, 8, 8)
        q.setPen(QColor(255, 255, 255, 35)); q.drawLine(QPointF(8, h - .5), QPointF(w - 8, h - .5))
    else:
        q.save(); p = A.QPainterPath(); p.addRoundedRect(r, 8, 8); q.setClipPath(p)
        q.drawTiledPixmap(r, A.granite_pixmap(True)); q.restore()
        q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, 90)); q.drawRoundedRect(r, 8, 8)
    if focus:
        A.glow_edge(q, r.adjusted(1, 1, -1, -1), A.GOLD, 8)
    q.end()
    return im


def _button(level):
    w, h = BUTTON
    im, q = _canvas(w, h)
    r = QRectF(0, 0, w, h)
    if level == 'std2':
        for k in range(8, 0, -1):
            q.setPen(Qt.NoPen); q.setBrush(A.C(A.GOLD, 10 + (8 - k) * 3)); q.drawRoundedRect(r.adjusted(-k, -k, k, k), 8 + k, 8 + k)
        q.setPen(Qt.NoPen); q.setBrush(A.C(A.GOLD)); q.drawRoundedRect(r, 8, 8)
    else:
        q.save(); p = A.QPainterPath(); p.addRoundedRect(r, 8, 8); q.setClipPath(p)
        q.drawTiledPixmap(r, A.granite_pixmap(True)); q.restore()
        A.glow_edge(q, r, A.GOLD, 8)
    q.end()
    return im


def _conf(level, e):
    return ('[General]\n'
            f'look={level}\n'
            f'accent={A.GOLD}\n'
            'background=background.jpg\n')


def _metadata(tid, name, level):
    return ('[SddmGreeterTheme]\n'
            f'Name={name}\n'
            f'Description=Gladsheim login screen ({level}) – KDE-Themery\n'
            'Author=Markus-Peter\n'
            'License=MIT\n'
            'Version=0.1.0\n'
            'MainScript=Main.qml\n'
            'ConfigFile=theme.conf\n'
            f'Theme-Id={tid}\n'
            'QtVersion=6\n')


def _preview(level, tdir):
    """Review copy: background, card, logo, field and button at their places on a 1920×1080 screen (no text)."""
    im = QImage(str(tdir / 'background.jpg')).copy()
    q = QPainter(im); q.setRenderHint(QPainter.SmoothPixmapTransform)
    cx, top = A.W / 2, A.H / 2 - CARD[1] / 2          # the card is centred; its top-left is (cx - 230, top)
    card = QImage(str(tdir / 'card.png'))
    if not card.isNull():
        q.drawImage(cx - card.width() / 2, top - MARGIN, card)
    logo = QImage(str(tdir / 'logo.png'))
    q.drawImage(QRectF(cx - 75, top + 60, 150, 150), logo)
    if level != 'std1':
        fld = QImage(str(tdir / 'field-focus.png')); btn = QImage(str(tdir / 'button.png'))
        q.drawImage(cx - FIELD[0] / 2, top + 270, fld)
        q.drawImage(cx - BUTTON[0] / 2, top + 340, btn)
    q.end()
    return im


def build(spec, out, only=None, preview=False):
    entries = S.part_entries(spec, 'sddm')
    todo = [e for e in entries if only is None or e[1]['id'] in only]
    part = spec['parts']['sddm']
    for lv, e, extra in todo:
        tid = e['id']
        tdir = out / 'sddm' / tid
        if tdir.exists():
            shutil.rmtree(tdir)
        tdir.mkdir(parents=True)
        for bg in BACKGROUNDS:
            A.save_jpg(A.to_qimage(A.background_array(bg, True)), tdir / f'background-{bg}.jpg')
        shutil.copyfile(tdir / f"background-{part.get('default_background', 'granite')}.jpg", tdir / 'background.jpg')
        A.save_png(_logo(lv), tdir / 'logo.png')
        if lv != 'std1':
            A.save_png(_card(lv), tdir / 'card.png')
            A.save_png(_field(lv, False), tdir / 'field.png')
            A.save_png(_field(lv, True), tdir / 'field-focus.png')
            A.save_png(_button(lv), tdir / 'button.png')
        (tdir / 'Main.qml').write_text(MAIN_QML)
        (tdir / 'theme.conf').write_text(_conf(lv, e))
        (tdir / 'metadata.desktop').write_text(_metadata(tid, e['name'], lv))
        if preview:
            pdir = out / 'preview' / 'sddm'; pdir.mkdir(parents=True, exist_ok=True)
            A.save_png(_preview(lv, tdir), pdir / f'{tid}.png')
        print(f'[sddm] {tid}', flush=True)
    S.record_part(spec, 'sddm', KIND, entries)

"""Part: splash after login (the lock-screen code below is kept only for reference: Plasma 6.1+ loads no lock screen
from themes – KDE moved it into the shell package in April 2024; no part builds it any more).

Was: lock screen and splash after login – a Plasma look-and-feel package that follows the theme colour.

Levels (theme.json parts.lock / parts.splash):
  lock:   std1 big clock, plain field (default) · std2 smooth card, accent clock, glowing logo · runes granite card, carved logo
  splash: std1 logo in the accent colour + a thin progress bar · std2 glowing logo + rune ring as progress (default) · runes carved logo + rune ring

The accent colour and the light/dark mode come from the running Plasma colour scheme (PlasmaCore.Theme), so one
package per level serves every palette. Only the granite and the rune pictures are shipped (neutral, white or
granite); the logo and the runes are tinted in QML with MultiEffect.

Two parts, two packages (the settings spec keeps them apart: lock std1, splash std2 by default):
  lock    → <out>/lock/<id>/   metadata.json, contents/lockscreen/LockScreen.qml, contents/images/
  splash  → <out>/splash/<id>/ metadata.json, contents/splash/Splash.qml, contents/images/
Installed as Look-and-Feel packages (see the KDE-Themery app / shell handover).
Not run in Plasma yet: the lock screen's password check is a signal (unlockRequested) that must be wired to
the lock screen's authenticator in the VM test.
"""
import math
import shutil

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen

from .. import spec as S
from . import startup_art as A

KIND = 'plasma-lookandfeel'
LOGO_SVG_MONO = A.LOGO_SVG.replace('currentColor', '#ffffff')

LOCK_QML = '''import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Effects
import org.kde.plasma.core as PlasmaCore

// Lock screen – {look}. The wallpaper is drawn behind this by the lock screen.
Item {{
    id: root
    anchors.fill: parent
    readonly property string look: "{look}"
    readonly property color accent: PlasmaCore.Theme.highlightColor
    readonly property bool dark: PlasmaCore.Theme.backgroundColor.hsvValue < 0.5
    readonly property color textColor: PlasmaCore.Theme.textColor

    // emitted when the user presses Enter; the lock screen's authenticator checks it (wired in the VM test)
    signal unlockRequested(string password)

    Timer {{
        interval: 1000; running: true; repeat: true; triggeredOnStart: true
        onTriggered: {{
            clock.text = Qt.formatTime(new Date(), "hh:mm");
            day.text = Qt.formatDate(new Date(), "dddd, d MMMM");
        }}
    }}

    Rectangle {{
        id: card
        visible: root.look !== "std1"
        width: 600; height: 520
        anchors.centerIn: parent
        radius: 22
        color: root.look === "runes" ? "transparent" : "#66000000"
        clip: true
        border.width: root.look === "std2" ? 2 : 0
        border.color: root.accent
        Image {{
            visible: root.look === "runes"
            anchors.fill: parent
            source: root.dark ? "../images/granite-dark.png" : "../images/granite-light.png"
            fillMode: Image.Tile
        }}
    }}

    Label {{
        id: clock
        anchors.horizontalCenter: parent.horizontalCenter
        y: root.look === "std1" ? parent.height * 0.22 : card.y + 40
        font.pixelSize: root.look === "std1" ? 96 : 76
        font.weight: Font.Light
        color: root.look === "std2" ? root.accent : root.textColor
    }}
    Label {{
        id: day
        anchors.horizontalCenter: parent.horizontalCenter
        y: clock.y + clock.height - 8
        font.pixelSize: 16
        color: root.textColor
    }}

    Item {{
        id: mark
        visible: root.look !== "std1"
        width: 96; height: 96
        anchors.horizontalCenter: parent.horizontalCenter
        y: card.y + 200
        Image {{
            id: logoSrc
            visible: false
            anchors.fill: parent
            source: "../images/logo-mono.svg"
            sourceSize.width: 256; sourceSize.height: 256
            smooth: true
        }}
        MultiEffect {{
            anchors.fill: parent
            source: logoSrc
            colorization: 1.0
            colorizationColor: root.accent
        }}
    }}

    TextField {{
        id: password
        width: root.look === "std1" ? 340 : 380
        height: 46
        anchors.horizontalCenter: parent.horizontalCenter
        y: root.look === "std1" ? parent.height * 0.22 + 230 : card.y + 350
        echoMode: TextInput.Password
        placeholderText: "Password"
        color: root.textColor
        focus: true
        leftPadding: 16
        verticalAlignment: TextInput.AlignVCenter
        background: Rectangle {{
            radius: 7
            color: root.look === "std1" ? PlasmaCore.Theme.backgroundColor : "#B0161B29"
            border.width: password.activeFocus ? 1.4 : 1
            border.color: password.activeFocus ? root.accent : "#5B6B8F"
        }}
        onAccepted: root.unlockRequested(text)
    }}
}}
'''

SPLASH_QML = '''import QtQuick 2.15
import QtQuick.Effects
import org.kde.plasma.core as PlasmaCore

// Splash after login – {look}. KSplash sets `stage` (0 … 6) as the session starts.
Rectangle {{
    id: root
    property int stage: 0
    readonly property string look: "{look}"
    readonly property color accent: PlasmaCore.Theme.highlightColor
    readonly property bool dark: PlasmaCore.Theme.backgroundColor.hsvValue < 0.5
    readonly property real progress: Math.min(1, Math.max(0, stage / 6))
    readonly property real lit: progress * 16
    readonly property real ringR: 150
    color: PlasmaCore.Theme.backgroundColor

    Image {{
        visible: root.look === "runes"
        anchors.fill: parent
        source: root.dark ? "../images/granite-dark.png" : "../images/granite-light.png"
        fillMode: Image.Tile
    }}

    Item {{
        id: mark
        width: 200; height: 200
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -30
        Image {{
            id: logoSrc
            visible: false
            anchors.fill: parent
            source: "../images/logo-mono.svg"
            sourceSize.width: 400; sourceSize.height: 400
            smooth: true
        }}
        MultiEffect {{
            anchors.fill: parent
            source: logoSrc
            colorization: 1.0
            colorizationColor: root.accent
            shadowEnabled: root.look !== "std1"
            shadowColor: root.accent
            shadowBlur: 0.8
        }}
    }}

    // std2 / runes: the rune ring, the light goes round with the progress
    Repeater {{
        model: root.look === "std1" ? 0 : 16
        delegate: Image {{
            required property int index
            readonly property real a: 2 * Math.PI * index / 16 - Math.PI / 2
            readonly property real d: (root.lit - index + 16) % 16
            width: 34; height: 34
            x: root.width / 2 + root.ringR * Math.cos(a) - width / 2
            y: root.height / 2 - 30 + root.ringR * Math.sin(a) - height / 2
            source: "../images/rune-" + (index % 8) + ".png"
            sourceSize.width: 128; sourceSize.height: 128
            opacity: d < 4 ? Math.max(0.32, 1 - d / 4) : 0.32
            layer.enabled: true
            layer.effect: MultiEffect {{
                colorization: 1.0
                colorizationColor: root.accent
            }}
        }}
    }}

    // std1: a thin progress bar under the logo
    Rectangle {{
        visible: root.look === "std1"
        width: 300; height: 6; radius: 3
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height / 2 + 140
        color: Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.25)
        Rectangle {{
            width: parent.width * root.progress; height: parent.height; radius: 3
            color: root.accent
        }}
    }}
}}
'''

METADATA = '''{{
    "KPackageStructure": "Plasma/LookAndFeel",
    "KPlugin": {{
        "Id": "{id}",
        "Name": "{name}",
        "Description": "Avola lock screen and splash ({look}) – KDE-Themery",
        "Authors": [{{ "Name": "Markus-Peter" }}],
        "License": "MIT",
        "Version": "0.1.0"
    }},
    "X-Plasma-APIMinimum": "6.0"
}}
'''


def _rune_white(i):
    """One white rune (for MultiEffect to tint) on transparent."""
    n = 128
    im, q = A.new_canvas(n, n)
    A.rune(q, i, n / 2, n / 2, n * .72, QColor('#ffffff'), 9)
    q.end()
    return im


def _disc(dark):
    """A granite disc for the carved logo (the cut is drawn in QML in the accent colour)."""
    n = 300
    im, q = A.new_canvas(n, n)
    c = QPointF(n / 2, n / 2); R = n / 2 - 2
    from PySide6.QtGui import QPainterPath
    p = QPainterPath(); p.addEllipse(c, R, R)
    q.save(); q.setClipPath(p); q.drawTiledPixmap(QRectF(0, 0, n, n), A.granite_pixmap(dark)); q.restore()
    q.end()
    return im


def _granite_tile(dark):
    t = A.tile_granite(dark)
    im = QImage(t.data, t.shape[1], t.shape[0], t.shape[1] * 3, QImage.Format_RGB888).copy()
    return im


def build_part(spec, out, part, only=None, preview=False):
    """part = 'lock' (lock screen package) or 'splash' (splash-after-login package). Each is its own package."""
    entries = S.part_entries(spec, part)
    todo = [e for e in entries if only is None or e[1]['id'] in only]
    for lv, e, extra in todo:
        pid = e['id']
        pdir = out / part / pid
        if pdir.exists():
            shutil.rmtree(pdir)
        (pdir / 'contents').mkdir(parents=True)
        (pdir / 'metadata.json').write_text(METADATA.format(id=pid, name=e['name'], look=lv))
        img = pdir / 'contents' / 'images'
        img.mkdir()
        (img / 'logo-mono.svg').write_text(LOGO_SVG_MONO)
        A.save_png(_granite_tile(True), img / 'granite-dark.png')
        A.save_png(_granite_tile(False), img / 'granite-light.png')
        if part == 'lock':
            (pdir / 'contents' / 'lockscreen').mkdir()
            (pdir / 'contents' / 'lockscreen' / 'LockScreen.qml').write_text(LOCK_QML.format(look=lv))
        else:
            (pdir / 'contents' / 'splash').mkdir()
            (pdir / 'contents' / 'splash' / 'Splash.qml').write_text(SPLASH_QML.format(look=lv))
            for i in range(8):
                A.save_png(_rune_white(i), img / f'rune-{i}.png')
        if preview:
            prev = out / 'preview' / part; prev.mkdir(parents=True, exist_ok=True)
            A.save_png(_preview(lv, part), prev / f'{pid}.png')
        print(f'[{part}] {pid}', flush=True)
    S.record_part(spec, part, KIND, entries)


def _preview(level, part="splash"):
    """Review copy of the splash at mid progress with the accent of Gold (the picture of the review page)."""
    im, q = A.new_canvas(A.W, A.H, transparent=False)
    if part == 'lock':
        q.drawImage(0, 0, A.to_qimage(A.background_array('stones', True)))
        card = QRectF(A.W / 2 - 300, 140, 600, 520)
        if level != 'std1':
            A.slab(q, card, A.granite_pixmap(True) if level == 'runes' else None, A.GOLD, 22, True, True)
        else:
            q.setPen(Qt.NoPen); q.setBrush(QColor(0, 0, 0, 90)); q.drawRoundedRect(card, 22, 22)
        A.text(q, QRectF(0, 170, A.W, 120), '19:52', '#ffffff', 72, False, Qt.AlignCenter)
        A.text(q, QRectF(0, 290, A.W, 40), 'Sunday, 14 December', '#E3E9F5', 16, False, Qt.AlignCenter)
        q.setPen(QColor('#5B6B8F')); q.setBrush(Qt.NoBrush)
        q.setPen(QPen(QColor('#5B6B8F'), 1.2)); q.drawRoundedRect(QRectF(A.W / 2 - 170, 560, 340, 46), 7, 7)
        q.end()
        return im
    bg = QColor(A.pal('avola', 'dark')['bg_color'])
    q.fillRect(im.rect(), bg)
    if level == 'runes':
        q.drawTiledPixmap(im.rect(), A.granite_pixmap(True))
    accent = QColor(A.GOLD)
    c = QPointF(A.W / 2, A.H / 2 - 30)
    if level == 'std1':
        A.logo(q, c, 200, accent.name())
        q.setPen(Qt.NoPen); q.setBrush(A.C(accent.name(), 60)); q.drawRoundedRect(QRectF(A.W / 2 - 150, A.H / 2 + 140, 300, 6), 3, 3)
        q.setBrush(accent); q.drawRoundedRect(QRectF(A.W / 2 - 150, A.H / 2 + 140, 150, 6), 3, 3)
    else:
        if level == 'std2':
            A.logo(q, c, 200, accent.name(), 1.0)
        else:
            A.carved_logo(q, c, 200, A.granite_pixmap(True), accent.name())
        A.rune_ring(q, c, 150, accent.name(), lit=8, size=16, width=2.0, base=.32)
    q.end()
    return im

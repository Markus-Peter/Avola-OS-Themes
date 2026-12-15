"""The Watch (Supernova start-up look): 60 ticks on a 100-unit face, the hour marks longer and in the text colour.
Its ticks light up in the accent as progress; with hands it shows the time (login, lock screen).

paint(q, cx, cy, size, c, lit=0, hands=None, glow=True) draws it with QPainter; QML is in WATCH_QML."""
import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPen


def _c(h, a=1.0):
    c = QColor(h); c.setAlphaF(a); return c


def tick(i):
    """(r1, r2, width) of tick i on the 100 grid."""
    hour = i % 5 == 0
    return (40 if hour else 44), 47, (1.2 if hour else .6)


def paint_tick(q, cx, cy, size, i, colour, glow=False):
    k = size / 100; r1, r2, w = tick(i); a = math.radians(i * 6)
    p1 = QPointF(cx + r1 * k * math.sin(a), cy - r1 * k * math.cos(a))
    p2 = QPointF(cx + r2 * k * math.sin(a), cy - r2 * k * math.cos(a))
    if glow:
        for ww, al in ((w * 5, .10), (w * 3, .18)):
            q.setPen(QPen(_c(colour, al), ww * k, Qt.SolidLine, Qt.RoundCap)); q.drawLine(p1, p2)
    q.setPen(QPen(_c(colour), w * k, Qt.SolidLine, Qt.FlatCap)); q.drawLine(p1, p2)


def paint(q, cx, cy, size, c, lit=0, hands=None, glow=True):
    """c: dict with accent, text, dim, desktop. hands: (hour, minute) or None."""
    for i in range(60):
        on = i < lit
        paint_tick(q, cx, cy, size, i, c['accent'] if on else (c['text'] if i % 5 == 0 else c['dim']), glow and on)
    if hands:
        k = size / 100; h, m = hands
        for ang, ln, w in (((h % 12 + m / 60) * 30, 23, 1.6), (m * 6, 36, 1.0)):
            a = math.radians(ang)
            q.setPen(QPen(_c(c['text']), w * k, Qt.SolidLine, Qt.RoundCap))
            q.drawLine(QPointF(cx, cy), QPointF(cx + ln * k * math.sin(a), cy - ln * k * math.cos(a)))
        q.setPen(QPen(_c(c['accent']), 1.2 * k)); q.setBrush(_c(c['desktop'])); q.drawEllipse(QPointF(cx, cy), 2.4 * k, 2.4 * k)


WATCH_QML = r'''import QtQuick

// The Supernova watch: 60 ticks, hour marks longer. `lit` ticks glow in the accent (progress);
// with `hands` it shows the time. Sizes are on a 100-unit face (u = width / 100).
Item {
    id: w
    property color accent: "#4C6EF5"
    property color textColor: "#E3E9F5"
    property color dimColor: "#7A8399"
    property color face: "#10131C"
    property real lit: 0
    property bool hands: false
    property date now: new Date()
    readonly property real u: width / 100
    height: width

    Timer {
        interval: 1000; running: w.hands; repeat: true; triggeredOnStart: true
        onTriggered: w.now = new Date()
    }

    Repeater {
        model: 60
        delegate: Item {
            id: t
            required property int index
            readonly property bool hour: index % 5 === 0
            readonly property real r1: (hour ? 40 : 44) * w.u
            readonly property real r2: 47 * w.u
            readonly property real on: Math.max(0, Math.min(1, w.lit - index))
            x: w.width / 2; y: w.height / 2
            rotation: index * 6
            Rectangle {      // glow under a lit tick
                visible: t.on > 0
                width: (t.hour ? 1.2 : 0.6) * w.u * 4; height: t.r2 - t.r1 + width * 0.6
                x: -width / 2; y: -t.r2 - width * 0.3
                radius: width / 2
                color: w.accent; opacity: 0.16 * t.on
            }
            Rectangle {
                width: (t.hour ? 1.2 : 0.6) * w.u; height: t.r2 - t.r1
                x: -width / 2; y: -t.r2
                antialiasing: true
                color: t.on > 0 ? Qt.tint(t.hour ? w.textColor : w.dimColor, Qt.rgba(w.accent.r, w.accent.g, w.accent.b, t.on))
                                : (t.hour ? w.textColor : w.dimColor)
            }
        }
    }

    Item {
        visible: w.hands
        x: w.width / 2; y: w.height / 2
        Rectangle {          // hour hand
            width: 1.6 * w.u; height: 23 * w.u; radius: width / 2; antialiasing: true
            x: -width / 2; y: -height
            color: w.textColor
            transform: Rotation { origin.x: 0.8 * w.u; origin.y: 23 * w.u
                angle: ((w.now.getHours() % 12) + w.now.getMinutes() / 60) * 30 }
        }
        Rectangle {          // minute hand
            width: 1.0 * w.u; height: 36 * w.u; radius: width / 2; antialiasing: true
            x: -width / 2; y: -height
            color: w.textColor
            transform: Rotation { origin.x: 0.5 * w.u; origin.y: 36 * w.u
                angle: w.now.getMinutes() * 6 + w.now.getSeconds() / 10 }
        }
        Rectangle {
            width: 4.8 * w.u; height: width; radius: width / 2; antialiasing: true
            x: -width / 2; y: -height / 2
            color: w.face; border.color: w.accent; border.width: 1.2 * w.u
        }
    }
}
'''

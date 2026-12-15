"""Load one QML file of a theme in Qt Quick (software, offscreen) with stand-ins for what SDDM / Plasma provide.
Prints ERR lines for load errors; with a second argument saves a screenshot. Used by themery.check."""
import os
import sys
import tempfile
from pathlib import Path

os.environ['QT_QPA_PLATFORM'] = 'offscreen'; os.environ['QT_QUICK_BACKEND'] = 'software'
from PySide6.QtCore import Property, QAbstractListModel, QModelIndex, QObject, QTimer, QUrl, Signal, Slot  # noqa: E402
from PySide6.QtGui import QColor, QGuiApplication  # noqa: E402
from PySide6.QtQuick import QQuickView  # noqa: E402

_C = (os.environ.get('STUB_COLOURS') or '#F97316,#F5EBE6,#211A17').split(',')   # accent, text, background
STUB = {'qmldir': 'module org.kde.plasma.core\nsingleton Theme 1.0 Theme.qml\n',
        'Theme.qml': 'pragma Singleton\nimport QtQuick\nQtObject {\n property color highlightColor: "%s"\n'
                     ' property color textColor: "%s"\n property color backgroundColor: "%s"\n}\n' % tuple(_C)}


class Sddm(QObject):
    loginFailed = Signal()
    canSuspend = Property(bool, lambda s: True, constant=True)
    canReboot = Property(bool, lambda s: True, constant=True)
    canPowerOff = Property(bool, lambda s: True, constant=True)

    @Slot(str, str, int)
    def login(self, u, p, i): pass


class Users(QAbstractListModel):
    def rowCount(self, p=QModelIndex()): return 1
    def data(self, i, r): return 'markus'
    lastUser = Property(str, lambda s: 'markus', constant=True)
    lastIndex = Property(int, lambda s: 0, constant=True)
    count = Property(int, lambda s: 1, constant=True)


class Sessions(QObject):
    lastIndex = Property(int, lambda s: 0, constant=True)


def main(qml, out=None, stage=None):
    app = QGuiApplication([])
    tmp = Path(tempfile.mkdtemp()); d = tmp / 'org' / 'kde' / 'plasma' / 'core'; d.mkdir(parents=True)
    for k, v in STUB.items():
        (d / k).write_text(v)
    cfg = {}
    conf = Path(qml).parent / 'theme.conf'
    if conf.exists():
        for line in conf.read_text().splitlines():
            if '=' in line:
                k, v = line.split('=', 1); cfg[k] = v
    v = QQuickView(); v.engine().addImportPath(str(tmp)); v.setColor(QColor(0, 0, 0, 0))
    objs = [Sddm(v), Users(v), Sessions(v)]
    for n, o in zip(('sddm', 'userModel', 'sessionModel'), objs):
        v.rootContext().setContextProperty(n, o)
    v.rootContext().setContextProperty('config', cfg)
    v.setResizeMode(QQuickView.SizeRootObjectToView); v.resize(1920, 1080)
    msgs = []
    v.engine().warnings.connect(lambda ws: msgs.extend(w.toString() for w in ws))
    v.setSource(QUrl.fromLocalFile(str(qml)))
    for e in v.errors():
        print('ERR', e.toString())
    if v.rootObject() is None:
        print('ERR no root object'); return 1
    if stage is not None:
        v.rootObject().setProperty('stage', int(stage))
    v.show()

    def done():
        for m in msgs:
            print('ERR', m)
        if out:
            v.grabWindow().save(out)
        app.quit()
    QTimer.singleShot(1200, done); app.exec()
    return 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:4]))

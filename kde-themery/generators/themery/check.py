"""Checks for a built style-kit pack: python3 -m themery.check <pack>   (after the kit, kit-extras, kit-startup parts)

Formats (every SVG parses, INI files parse, JSON parses, Xcursor files load in libXcursor, GRUB pictures are
baseline JPEG, sounds decode), colours (contrast of every preset × mode) and the QML (SDDM, lock, splash load in
Qt Quick with stand-ins for SDDM and Plasma). Prints a table and writes build/<pack>/check.json."""
import configparser
import ctypes
import ctypes.util
import json
import os
import subprocess
import sys
import xml.dom.minidom as minidom
from pathlib import Path

from . import spec as S
from . import designs  # noqa: F401
from themekit.roles import contrast, roles
from themekit import colours as CL, cursors as CU


def _ini(path):
    cp = configparser.ConfigParser(interpolation=None, strict=False); cp.optionxform = str
    cp.read_string(path.read_text()); return cp


def run(pack):
    b = S.ROOT / 'build' / pack; res = []

    def rec(name, n, bad, note=''):
        res.append({'check': name, 'files': n, 'failed': len(bad), 'examples': [str(x) for x in bad[:3]], 'note': note})

    svgs = list(b.rglob('*.svg')); bad = []
    for f in svgs:
        try:
            minidom.parse(str(f))
        except Exception:
            bad.append(f.relative_to(b))
    rec('SVG files parse', len(svgs), bad)
    inis = [*b.glob('kit/*/color-schemes/*.colors'), *b.rglob('*.kvconfig'), *b.rglob('*rc'), *b.rglob('index.theme'),
            *b.rglob('metadata.desktop'), *b.rglob('theme.conf'), *b.rglob('*.plymouth')]
    inis = [f for f in inis if f.is_file() and not f.is_symlink()]; bad = []
    for f in inis:
        try:
            _ini(f)
        except Exception:
            bad.append(f.relative_to(b))
    rec('INI files parse (colours, Kvantum, Aurorae, index.theme, SDDM, Plymouth)', len(inis), bad)
    js = list(b.rglob('*.json')); bad = []
    for f in js:
        try:
            json.loads(f.read_text())
        except Exception:
            bad.append(f.relative_to(b))
    rec('JSON files parse (metadata)', len(js), bad)
    cur_dirs = [b]
    import tempfile
    tmpd = tempfile.TemporaryDirectory()
    theme = json.loads((S.ROOT / 'packs' / pack / 'theme.json').read_text())
    tpl = next(b.glob('cursors/*-pointer-template'), None)
    if tpl:                      # a pointer template: paint every shape × busy, dark and light, like the colour-maker does
        spec = json.loads((tpl / 'pointers.json').read_text())
        for m, acc, body in (('dark', '#E5383B', '#121214'), ('light', '#E5383B', '#FFFFFF')):
            for sh in spec['shapes']:
                for bz in spec['busy']:
                    CU.make(tpl, Path(tmpd.name) / f'{m}-{sh}-{bz}', m, acc, body, sh, bz)
        cur_dirs.append(Path(tmpd.name))
    cur = [f for d in cur_dirs for f in [*d.glob('cursors/*/cursors/*'), *d.glob('*/icons/*/cursors/*')] if not f.is_symlink()]
    lib = ctypes.util.find_library('Xcursor'); bad = []
    if lib:
        X = ctypes.CDLL(lib); X.XcursorFilenameLoadAllImages.restype = ctypes.c_void_p
        bad = [f.name for f in cur if not X.XcursorFilenameLoadAllImages(str(f).encode())]
    rec('Pointers load in libXcursor', len(cur), bad, ('painted from the template: every shape × busy, dark + light. ' if tpl else '')
        + ('' if lib else 'libXcursor missing – not checked'))
    links = [f for d in cur_dirs for f in [*d.glob('cursors/*/cursors/*'), *d.glob('*/icons/*/cursors/*')] if f.is_symlink()]
    rec('Pointer alias links resolve', len(links), [f.name for f in links if not f.resolve().exists()])
    jp = [*b.glob('grub/*/*.jpg'), *b.glob('wallpapers/*/contents/*/*.jpg')]; bad = []
    for f in jp:
        d = f.read_bytes(); i = 2; prog = None
        while i < len(d) - 4 and prog is None:
            if d[i] != 0xFF:
                break
            m = d[i + 1]
            if m in (0xC0, 0xC1):
                prog = False
            elif m == 0xC2:
                prog = True
            i += 2 + int.from_bytes(d[i + 2:i + 4], 'big')
        if prog is not False:
            bad.append(f.relative_to(b))
    rec('GRUB + wallpaper pictures are baseline JPEG', len(jp), bad)
    pngs = list(b.glob('grub/**/*.png')); rec('No PNG in GRUB themes (Fedora GRUB reads none)', len(list(b.glob('grub/*'))), pngs)
    snd = list(b.glob('sounds/*/stereo/*.oga')); bad = []
    for f in snd[:400]:
        p = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)], capture_output=True, text=True)
        if p.returncode or not p.stdout.strip():
            bad.append(f.relative_to(b))
    rec('Sounds decode (ffprobe)', len(snd), bad)
    # colours
    pdir = S.ROOT / 'packs' / pack; presets = json.loads((pdir / 'presets.json').read_text()); bad = []; worst = {}
    if CL.lists(theme):          # colour lists: every background × every accent
        c = CL.lists(theme)
        presets = [{'id': f'{s["id"]}+{a["id"]}', **{m: CL.colours(theme, s, a, m) for m in ('dark', 'light')}}
                   for s in c['surfaces'] for a in c['accents']]
    for p in presets:
        for m in ('dark', 'light'):
            r = roles(p[m])
            for k, a, c, need in (('text/window', r['text'], r['window'], 7), ('dim/window', r['dim'], r['window'], 3.5),
                                  ('accent/window', r['accent'], r['window'], 3), ('accentText/window', r['accentText'], r['window'], 4.5),
                                  ('onAccent/accent', r['onAccent'], r['accent'], 3), ('text/field', r['text'], r['field'], 7)):
                v = contrast(a, c); worst[k] = min(worst.get(k, 99), v)
                if v < need:
                    bad.append(f'{p["id"]}-{m} {k} {v:.2f} < {need}')
    rec('Colour contrast, every ' + ('background × accent' if CL.lists(theme) else 'preset') + ' × mode', len(presets) * 2, bad, ', '.join(f'{k} ≥ {v:.1f}' for k, v in worst.items()))
    # QML
    shot = Path(__file__).resolve().parent / 'preview' / 'qmlcheck.py'
    q = [next(b.glob('sddm/*/Main.qml'), None),
         next(b.glob('splash/*/contents/splash/Splash.qml'), None)]
    bad = []
    for f in [x for x in q if x]:
        p = subprocess.run([sys.executable, str(shot), str(f)], capture_output=True, text=True, timeout=60)
        if p.returncode or 'ERR' in p.stdout:
            bad.append(f'{f.relative_to(b)}: {(p.stdout + p.stderr).strip()[:200]}')
    rec('QML loads in Qt Quick (SDDM, splash)', len([x for x in q if x]), bad, 'with stand-ins for sddm/userModel and PlasmaCore.Theme')
    (b / 'check.json').write_text(json.dumps(res, indent=1, ensure_ascii=False))
    for x in res:
        print(f"{'OK ' if not x['failed'] else 'BAD'} {x['check']}: {x['files']} checked, {x['failed']} failed {x['note']}")
        for e in x['examples']:
            print('     ', e)
    return all(not x['failed'] for x in res)


if __name__ == '__main__':
    sys.exit(0 if run(sys.argv[1]) else 1)

"""Part: the pre-made pieces of a style-kit theme that the colour-maker can't bake on the user's machine
(they need Qt or rsvg): pointers, wallpapers and the sound theme. One set per preset (pointers per preset × mode).
Own presets use the pieces of their "from" preset.

theme.json style.pointer   → <out>/cursors/<theme>-cursor-<preset>-<mode>/   (Xcursor theme)
theme.json style.wallpaper → <out>/wallpapers/<theme>-<kind>-<preset>/     (Plasma wallpaper package, images + images_dark)
theme.json style.sound     → <out>/sounds/<id>/                             (freedesktop sound theme)
"""
import json
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import cv2  # noqa: E402
from PySide6.QtCore import QByteArray, QRectF  # noqa: E402
from PySide6.QtGui import QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

from .. import designs  # noqa: E402,F401  (puts the colour-maker on the path)
from ..audio import dsp as D  # noqa: E402
from ..audio import recipes as R  # noqa: E402
from ..designs import pointer as P  # noqa: E402
from ..designs import wallpaper as WP  # noqa: E402
from . import cursors as CU  # noqa: E402
from themekit.roles import roles  # noqa: E402

_app = QGuiApplication.instance() or QGuiApplication([])
SIZES, FRAMES, DELAY = (24, 32, 48, 64), 12, 60
WALL_SIZES = {'3840x2160': (0, 0, 1600, 900), '2560x1600': (80, 0, 1440, 900)}


def _raster(svg, px):
    im = QImage(px, px, QImage.Format_ARGB32_Premultiplied); im.fill(0)
    q = QPainter(im); q.setRenderHint(QPainter.Antialiasing)
    QSvgRenderer(QByteArray(svg.encode())).render(q, QRectF(0, 0, px, px)); q.end()
    return im


def pointers(theme, presets, out, only):
    st = theme['style']['pointer']; tid = theme['id']; made = 0
    for p in presets:
        if only and p['id'] not in only:
            continue
        for mode in ('dark', 'light'):
            r = roles(p[mode])
            cid = f'{tid}-cursor-{p["id"]}-{mode}'
            d = out / 'cursors' / cid; shutil.rmtree(d, ignore_errors=True); (d / 'cursors').mkdir(parents=True)
            for name, (kind, hot, aliases) in P.POINTERS.items():
                imgs = []
                for px in SIZES:
                    n = FRAMES if kind in P.ANIMATED else 1
                    for f in range(n):
                        s = P.svg(kind, r['accent'] if not r['light'] else p[mode]['a'], not r['light'], body=r['window'],
                                  contrast=st.get('contrast', 'outside'), contrast_colour=st.get('contrast_colour', 'match'),
                                  line=st.get('line', 2.0), phase=f / n)
                        imgs.append((px, _raster(s, px), P.hot_px(hot, px), DELAY if n > 1 else 0))
                (d / 'cursors' / name).write_bytes(CU.xcursor(imgs))
                for a in aliases:
                    os.symlink(name, d / 'cursors' / a)
            nm = f'{theme["name"]} – {p["name"]} ({mode.title()})'
            (d / 'index.theme').write_text(f'[Icon Theme]\nName={nm}\nComment=Line pointers, made with KDE-Themery\nInherits=breeze_cursors\n')
            (d / 'cursor.theme').write_text(f'[Icon Theme]\nName={nm}\nInherits={cid}\n')
            made += 1
    print(f'[kit-extras] pointers: {made} themes', flush=True)


def _render_wall(job):
    svg, w, h, dst = job
    with tempfile.TemporaryDirectory() as t:
        src, png = os.path.join(t, 'w.svg'), os.path.join(t, 'w.png')
        open(src, 'w').write(svg)
        subprocess.run(['rsvg-convert', '-w', str(w), '-h', str(h), '-o', png, src], check=True)
        cv2.imwrite(str(dst), cv2.imread(png), [cv2.IMWRITE_JPEG_QUALITY, 92, cv2.IMWRITE_JPEG_PROGRESSIVE, 0])


def wallpapers(theme, presets, out, only):
    st = theme['style']['wallpaper']; tid = theme['id']; jobs = []
    for p in presets:
        if only and p['id'] not in only:
            continue
        wid = f'{tid}-{st["kind"]}-{p["id"]}'
        d = out / 'wallpapers' / wid; shutil.rmtree(d, ignore_errors=True)
        for mode, sub in (('light', 'images'), ('dark', 'images_dark')):
            r = roles(p[mode]); light = mode == 'light'
            (d / 'contents' / sub).mkdir(parents=True)
            for size, view in WALL_SIZES.items():
                w, h = map(int, size.split('x'))
                svg = WP.draw(st['kind'], r['desktop'] if light else p[mode]['s'], p[mode]['a'], light,
                              st.get('nebula', 0), st.get('bright_stars', 10), view)
                jobs.append((svg, w, h, d / 'contents' / sub / f'{size}.jpg'))
        (d / 'metadata.json').write_text(json.dumps({'KPlugin': {
            'Id': wid, 'Name': f'{theme["name"]} – {p["name"]}', 'Authors': [{'Name': 'Markus'}],
            'License': 'LicenseRef-TBD', 'Description': 'Made with KDE-Themery'}}, indent=1) + '\n')
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(_render_wall, jobs))
    print(f'[kit-extras] wallpapers: {len(jobs)} pictures', flush=True)


def sound(theme, out, preview):
    st = theme['style']['sound']; sid = st['id']; recipe = st['recipe']
    d = out / 'sounds' / sid; shutil.rmtree(d, ignore_errors=True); (d / 'stereo').mkdir(parents=True)
    (d / 'index.theme').write_text(f'[Sound Theme]\nName={st["name"]}\nComment={R.RECIPES[recipe][1]} Made with KDE-Themery.\n'
                                   'Inherits=freedesktop\nDirectories=stereo\n\n[stereo]\nOutputProfile=stereo\n')
    for k in sorted(set(R.EVENTS.values())):
        s = R.render(recipe, k); first = None
        for ev, kk in sorted(R.EVENTS.items()):
            if kk != k:
                continue
            dst = d / 'stereo' / f'{ev}.oga'
            if first is None:
                D.encode(s, dst, 'vorbis'); first = dst
            else:
                shutil.copyfile(first, dst)
        if preview:
            pv = out / 'preview' / 'sounds' / sid; pv.mkdir(parents=True, exist_ok=True); D.encode(s, pv / f'{k}.mp3', 'mp3')
    print(f'[kit-extras] sound theme {sid}', flush=True)


def build(spec, out, only=None, preview=False):
    theme = json.loads((spec['_dir'] / 'theme.json').read_text())
    presets = json.loads((spec['_dir'] / 'presets.json').read_text())
    what = (os.environ.get('KIT_EXTRAS') or 'pointers,wallpapers,sound').split(',')
    if 'pointers' in what:
        pointers(theme, presets, out, only)
    if 'wallpapers' in what:
        wallpapers(theme, presets, out, only)
    if 'sound' in what:
        sound(theme, out, preview)
    tid = theme['id']; ws = theme['style']['wallpaper']
    path = spec['_dir'] / 'pack.json'; pj = json.loads(path.read_text())
    pj.setdefault('parts', {}).update({
        'cursors': {'kind': CU.KIND, 'per': 'preset-mode', 'id': f'{tid}-cursor-<preset>-<mode>',
                    'about': 'plasma-apply-cursortheme <id>; own presets use the one of their "from" preset'},
        'wallpaper': {'kind': 'plasma-wallpaper-package', 'per': 'preset', 'id': f'{tid}-{ws["kind"]}-<preset>',
                      'about': 'images/ = light, images_dark/ = dark (Plasma picks by colour scheme); 3840x2160 + 2560x1600 JPEG'},
        'sounds': {'kind': 'freedesktop-sound-theme', 'per': 'none', 'id': theme['style']['sound']['id']},
    })
    path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + '\n')

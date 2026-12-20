"""Part: the pre-made pieces of a style-kit theme that the colour-maker can't bake on the user's machine
(they need Qt or rsvg): pointers, wallpapers and the sound theme. One set per preset (pointers per preset × mode).
Own presets use the pieces of their "from" preset.

theme.json style.pointer   → <out>/cursors/<theme>-cursor-<preset>-<mode>/   (Xcursor theme)
theme.json style.pointer with "shapes" (colour-maker 4+) → <out>/cursors/<theme>-pointer-template/ – ONE template for
           every colour (pointers.json + pointers.bin); the colour-maker paints accent, body and contrast into it on the
           user's computer and writes the Xcursor theme there (themekit.cursors). Replaces the per-preset sets.
theme.json style.wallpaper → <out>/wallpapers/<theme>-<kind>-<preset>/     (Plasma wallpaper package, images + images_dark)
theme.json style.wallpapers (accent wallpapers, colour-maker 3+) → <out>/wallpapers/<theme>-<kind>/ – one package per design for
           every colour: images/ + images_dark/ = the neutral base, accent/light|dark/ = the grey accent layer, scene.json
           = format + the watch (see designs.accent_walls). Replaces the per-preset pictures.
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
from ..designs import accent_walls as AW  # noqa: E402
from . import cursors as CU  # noqa: E402
from themekit.roles import roles  # noqa: E402

_app = QGuiApplication.instance() or QGuiApplication([])
SIZES, FRAMES, DELAY = (24, 32, 48, 64, 72, 96), 12, 60       # up to 96 px: sharp at 300 % scaling
# wallpaper pictures, grouped by screen shape – each shape is framed on its own (designs.wallpaper.canvas);
# the first size of a group is rendered, the others are scaled down from it.
WALL_GROUPS = [('5120x2880', '3840x2160'),   # 16:9 (5K, 4K – Plasma scales to 1080p/1440p itself)
               ('2560x1600',),               # 16:10
               ('3440x1440',),               # 21:9 ultrawide
               ('5120x1440',),               # 32:9 super-ultrawide
               ('1440x2560',)]               # 9:16 portrait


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


TEMPLATE_FORMAT = 'pointer-template-1'
KEY = dict(accent='#FF0000', body='#00FF00', ct='#0000FF', track='#00000022')   # one colour per weight channel


def _variants(kind, st):
    """which choice a pointer kind depends on: '-' none, '<shape>', '<busy>', '<shape>+<busy>'"""
    shapes, busy = st['shapes'], st['busy']
    if kind == 'progress':
        return [f'{a}+{b}' for a in shapes for b in busy]
    if kind == 'wait':
        return list(busy)
    if kind in ('normal', 'help', 'copy', 'alias'):
        return list(shapes)
    return ['-']


def pointer_template(theme, out):
    """Pixels: Xcursor's own layout (B, G, R, A bytes, premultiplied) holding WEIGHTS, not colours – byte 0 = contrast
    line, 1 = body, 2 = accent, 3 = alpha; the faint ring track is alpha − the three. Over-compositing solid colours is
    linear, so colour = contrast·w0 + body·w1 + accent·w2 + track·(a − w0 − w1 − w2) is exact."""
    import zlib
    st = theme['style']['pointer']; tid = theme['id']
    d = out / 'cursors' / f'{tid}-pointer-template'; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    blob, index = bytearray(), {}
    for name, (kind, hot, aliases) in P.POINTERS.items():
        vs = {}
        for v in _variants(kind, st):
            shape = v.split('+')[0] if v != '-' and v.split('+')[0] in st['shapes'] else st['shapes'][0]
            busy = v.split('+')[-1] if v != '-' and v.split('+')[-1] in st['busy'] else st['busy'][0]
            imgs = []
            for px in SIZES:
                n = FRAMES if kind in P.ANIMATED else 1
                for f in range(n):
                    s = P.svg(kind, KEY['accent'], True, body=KEY['body'], contrast=st.get('contrast', 'outside'),
                              line=st.get('line', 2.0), phase=f / n, shape=shape, busy=busy, ct=KEY['ct'], track=KEY['track'])
                    im = _raster(s, px); raw = bytes(im.constBits())[: px * px * 4]
                    imgs.append([px, *P.hot_px(hot, px), DELAY if n > 1 else 0, len(blob)]); blob += raw
            vs[v] = imgs
        index[name] = {'aliases': aliases, 'variants': vs}
    (d / 'pointers.bin').write_bytes(zlib.compress(bytes(blob), 9))
    (d / 'pointers.json').write_text(json.dumps({
        'format': TEMPLATE_FORMAT, 'theme': tid, 'name': theme['name'],
        'about': 'images: [size px, hot x, hot y, delay ms, byte offset in the unpacked pointers.bin (zlib)]; each image is size² × 4 '
                 'bytes B,G,R,A = weights of contrast line, body, accent, and alpha (track = alpha − the three). '
                 'Variant keys: "-" (any), <shape>, <busy>, <shape>+<busy>.',
        'shapes': st['shapes'], 'busy': st['busy'], 'default': {'shape': st['shapes'][0], 'busy': st['busy'][0]},
        'track': {'dark': '#FFFFFF', 'light': '#000000'}, 'contrast': {'dark': '#000000', 'light': '#FFFFFF'},
        'pointers': index}, separators=(',', ':')) + '\n')
    print(f'[kit-extras] pointer template: {len(st["shapes"])} shapes × {len(st["busy"])} busy, '
          f'{len(blob) / 1e6:.1f} MB raw → {(d / "pointers.bin").stat().st_size / 1e6:.1f} MB', flush=True)


def _render_wall(job):
    svg, targets = job                      # targets: [(w, h, dst)], largest first
    with tempfile.TemporaryDirectory() as t:
        src, png = os.path.join(t, 'w.svg'), os.path.join(t, 'w.png')
        open(src, 'w').write(svg)
        w, h, _ = targets[0]
        subprocess.run(['rsvg-convert', '-w', str(w), '-h', str(h), '-o', png, src], check=True)
        im = cv2.imread(png)
        for tw, th, dst in targets:
            pic = im if (tw, th) == (w, h) else cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
            cv2.imwrite(str(dst), pic, [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_PROGRESSIVE, 0])


def _accent_job(job):
    kind, mode, group, d = job                       # render the first size of a screen shape, scale the others
    w, h = map(int, group[0].split('x'))
    base, layer, watch = AW.draw(kind, mode, w, h)
    sub = 'images' if mode == 'light' else 'images_dark'
    at = {}
    for sz in group:
        tw, th = map(int, sz.split('x')); f = tw / w
        b = base if (tw, th) == (w, h) else cv2.resize(base, (tw, th), interpolation=cv2.INTER_AREA)
        l = layer if (tw, th) == (w, h) else cv2.resize(layer, (tw, th), interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(d / 'contents' / sub / f'{sz}.jpg'), b, [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_PROGRESSIVE, 0])
        cv2.imwrite(str(d / 'contents' / 'accent' / mode / f'{sz}.jpg'), l, [cv2.IMWRITE_JPEG_QUALITY, 92, cv2.IMWRITE_JPEG_PROGRESSIVE, 0])
        at[sz] = [round(watch['cx'] * f, 1), round(watch['cy'] * f, 1), round(watch['r'] * f, 1)]
    return kind, mode, at, watch['stars']


def accent_wallpapers(theme, out):
    tid = theme['id']; kinds = theme['style']['wallpapers']['kinds']; jobs = []
    for kind in kinds:
        d = out / 'wallpapers' / f'{tid}-{kind}'; shutil.rmtree(d, ignore_errors=True)
        for mode, sub in (('light', 'images'), ('dark', 'images_dark')):
            (d / 'contents' / sub).mkdir(parents=True); (d / 'contents' / 'accent' / mode).mkdir(parents=True)
            jobs += [(kind, mode, g, d) for g in WALL_GROUPS]
    with ThreadPoolExecutor(2) as ex:
        res = list(ex.map(_accent_job, jobs))
    for kind in kinds:
        d = out / 'wallpapers' / f'{tid}-{kind}'
        at = {}; stars = True
        for k, mode, a, st in res:
            if k == kind:
                at.update(a); stars = st                 # the watch sits in the same place in dark and light
        (d / 'contents' / 'scene.json').write_text(json.dumps({
            'format': 'accent-layer-1',
            'about': 'picture = base (images/, images_dark/) + accent colour × layer (accent/<mode>/, grey 0…255 = 0…1); '
                     'watch: centre x, y and radius R in px of each picture size (hands and hour stars measured in R)',
            'name': AW.NAMES[kind], 'watch': {'stars_default': stars, 'at': at}}, indent=1) + '\n')
        (d / 'metadata.json').write_text(json.dumps({'KPlugin': {
            'Id': f'{tid}-{kind}', 'Name': f'{theme["name"]} – {AW.NAMES[kind]}', 'Authors': [{'Name': 'Markus'}],
            'License': 'LicenseRef-TBD', 'Description': 'Accent wallpaper made with KDE-Themery (base + accent layer)'}}, indent=1) + '\n')
    print(f'[kit-extras] accent wallpapers: {len(kinds)} designs × 2 modes × {sum(len(g) for g in WALL_GROUPS)} sizes', flush=True)


MOTION_ABOUT = ('motion-1 – a living wallpaper (Midgard, Markus 20 Dec 2026). Units: px are pixels of a 1920-wide picture – multiply by '
                'screen width / 1920. motion/<mode>/<WxH>.png is RGBA at a quarter of the picture size: R = flow amount 0…1, '
                'G = flow direction 0…255 = 0…360° (0 = right, 90° = down), B = pulse amount 0…1, A = pulse phase 0…1. '
                'Sliders: sp = 0.2 + 1.6 × speed, st = 0.3 + 1.4 × strength (both 1.0 at the default 0.5). '
                'Flow: n = value noise (smoothstep, lattice cell = flow.scale_px) at (p − t·sp·flow.speed_px·dir); '
                'd = R · flow.amp_px · st · (2n − 1); sample the composed picture (base + accent × layer) at '
                'p + d·(1.5·cos a − 0.4·sin a, 1.5·sin a + 0.6·cos a). '
                'Pulse: colour × (1 + B · pulse.depth · st · sin(2π(t · sp · pulse.rate_hz + A))). '
                'Particles are drawn live on top, see claude/midgard-2026-12-4-shell-handover.md.')
LIVING = dict(flow=dict(amp_px=7.0, scale_px=352, speed_px=10.0), pulse=dict(rate_hz=.36, depth=.45),
              speed_default=.5, strength_default=.5)


def _living_job(job):
    """Midgard's living wallpapers: render at most 3840 px wide, scale the rest of the group."""
    import importlib
    design, kind, mode, group, d = job
    M = importlib.import_module(f'themery.designs.{design}')
    w, h = map(int, group[0].split('x')); f0 = min(1.0, 3840 / max(w, h)); rw, rh = int(w * f0), int(h * f0)
    base, layer, watch, motion, parts = M.layers(kind, mode, rw, rh)
    sub = 'images' if mode == 'light' else 'images_dark'; at = {}
    for sz in group:
        tw, th = map(int, sz.split('x')); f = tw / rw
        rs = lambda a, interp=cv2.INTER_AREA: a if (tw, th) == (rw, rh) else cv2.resize(a, (tw, th), interpolation=cv2.INTER_CUBIC if tw > rw else interp)
        cv2.imwrite(str(d / 'contents' / sub / f'{sz}.jpg'), rs(base), [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_PROGRESSIVE, 0])
        cv2.imwrite(str(d / 'contents' / 'accent' / mode / f'{sz}.jpg'), rs(layer), [cv2.IMWRITE_JPEG_QUALITY, 92, cv2.IMWRITE_JPEG_PROGRESSIVE, 0])
        mq = cv2.resize(motion, (max(1, tw // 4), max(1, th // 4)), interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(d / 'contents' / 'motion' / mode / f'{sz}.png'), cv2.cvtColor(mq, cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_PNG_COMPRESSION, 9])
        at[sz] = [round(watch['cx'] * f, 1), round(watch['cy'] * f, 1), round(watch['r'] * f, 1)]
    return kind, mode, at, watch['stars'], parts


def _merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def living_wallpapers(theme, out):
    import importlib
    tid = theme['id']; spec = theme['style']['wallpapers']; kinds = spec['kinds']; design = spec['design']
    M = importlib.import_module(f'themery.designs.{design}'); jobs = []
    for kind in kinds:
        d = out / 'wallpapers' / f'{tid}-{kind}'; shutil.rmtree(d, ignore_errors=True)
        for mode, sub in (('light', 'images'), ('dark', 'images_dark')):
            for x in (sub, f'accent/{mode}', f'motion/{mode}'):
                (d / 'contents' / x).mkdir(parents=True, exist_ok=True)
            # painted at most 3840 px wide, so a 5K copy would only be scaled up: leave it out (Plasma scales 4K up itself)
            jobs += [(design, kind, mode, tuple(sz for sz in g if sz != '5120x2880'), d) for g in WALL_GROUPS]
    with ThreadPoolExecutor(2) as ex:
        res = list(ex.map(_living_job, jobs))
    for kind in kinds:
        d = out / 'wallpapers' / f'{tid}-{kind}'
        at = {'dark': {}, 'light': {}}; stars = False; parts = {'dark': [], 'light': []}
        for k, mode, a, st, pa in res:
            if k == kind:
                at[mode].update(a); stars = st; parts[mode] = pa
        (d / 'contents' / 'scene.json').write_text(json.dumps({
            'format': 'accent-layer-1',
            'about': 'picture = base (images/, images_dark/) + accent colour × layer (accent/<mode>/, grey 0…255 = 0…1); '
                     'watch: centre x, y and radius R in px of each picture size (hands and hour stars measured in R). '
                     'Midgard: dark = the scene at night, light = the same place by day, so the watch sits per mode (at_by_mode).',
            'name': M.NAMES[kind],
            'watch': {'stars_default': stars, 'at': at['dark'], 'at_by_mode': at},
            'motion': {'format': 'motion-1', 'about': MOTION_ABOUT, 'files': 'motion/<mode>/<WxH>.png',
                       **_merge(LIVING, M.living(kind, 'dark') if hasattr(M, 'living') else {}), 'particles': parts}}, indent=1) + '\n')
        (d / 'metadata.json').write_text(json.dumps({'KPlugin': {
            'Id': f'{tid}-{kind}', 'Name': f'{theme["name"]} – {M.NAMES[kind]}', 'Authors': [{'Name': 'Markus'}],
            'License': 'LicenseRef-TBD', 'Description': 'Living accent wallpaper made with KDE-Themery (base + accent layer + motion)'}}, indent=1) + '\n')
    print(f'[kit-extras] living wallpapers: {len(kinds)} scenes × 2 modes × {sum(len(g) for g in WALL_GROUPS) - 1} sizes', flush=True)


def wallpapers(theme, presets, out, only):
    if theme['style'].get('wallpapers', {}).get('design'):
        return living_wallpapers(theme, out)
    if theme['style'].get('wallpapers'):
        return accent_wallpapers(theme, out)
    st = theme['style']['wallpaper']; tid = theme['id']; jobs = []
    for p in presets:
        if only and p['id'] not in only:
            continue
        wid = f'{tid}-{st["kind"]}-{p["id"]}'
        d = out / 'wallpapers' / wid; shutil.rmtree(d, ignore_errors=True)
        for mode, sub in (('light', 'images'), ('dark', 'images_dark')):
            r = roles(p[mode]); light = mode == 'light'
            (d / 'contents' / sub).mkdir(parents=True)
            for group in WALL_GROUPS:
                targets = [(*map(int, sz.split('x')), d / 'contents' / sub / f'{sz}.jpg') for sz in group]
                svg = WP.draw(st['kind'], r['desktop'] if light else p[mode]['s'], p[mode]['a'], light,
                              st.get('nebula', 0), st.get('bright_stars', 10), WP.canvas(*targets[0][:2]))
                jobs.append((svg, targets))
        (d / 'metadata.json').write_text(json.dumps({'KPlugin': {
            'Id': wid, 'Name': f'{theme["name"]} – {p["name"]}', 'Authors': [{'Name': 'Markus'}],
            'License': 'LicenseRef-TBD', 'Description': 'Made with KDE-Themery'}}, indent=1) + '\n')
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(_render_wall, jobs))
    print(f'[kit-extras] wallpapers: {sum(len(j[1]) for j in jobs)} pictures', flush=True)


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
        if theme['style']['pointer'].get('shapes'):
            shutil.rmtree(out / 'cursors', ignore_errors=True); pointer_template(theme, out)
        else:
            pointers(theme, presets, out, only)
    if 'wallpapers' in what:
        wallpapers(theme, presets, out, only)
    if 'sound' in what:
        sound(theme, out, preview)
    tid = theme['id']; ws = theme['style'].get('wallpaper', {})
    path = spec['_dir'] / 'pack.json'; pj = json.loads(path.read_text())
    if theme['style'].get('wallpapers'):
        wp_part = {'kind': 'plasma-wallpaper-package', 'per': 'design', 'format': 'accent-layer-1',
                   **({'motion': 'motion-1'} if theme['style']['wallpapers'].get('design') else {}),
                   'ids': [f'{tid}-{k}' for k in theme['style']['wallpapers']['kinds']],
                   'about': 'one package per design for every colour: images/ + images_dark/ = neutral base, '
                            'accent/<mode>/ = grey accent layer, contents/scene.json = format + watch; the shell\'s Avola '
                            'Desktop plugin adds accent × layer live – KDE\'s picture wallpaper shows the base alone'}
    else:
        wp_part = {'kind': 'plasma-wallpaper-package', 'per': 'preset', 'id': f'{tid}-{ws.get("kind")}-<preset>',
                   'about': 'images/ = light, images_dark/ = dark (Plasma picks by colour scheme); baseline JPEG, '
                            + ', '.join(sz for g in WALL_GROUPS for sz in g) + ' – each screen shape framed on its own'}
    if theme['style']['pointer'].get('shapes'):
        cur = {'kind': 'pointer-template', 'format': TEMPLATE_FORMAT, 'per': 'none', 'id': f'{tid}-pointer-template',
               'shapes': theme['style']['pointer']['shapes'], 'busy': theme['style']['pointer']['busy'],
               'made_by': 'colour-maker 4+ (job "pointer": {shape, busy}) → Xcursor theme in ~/.local/share/icons, id in its answer "cursor"',
               'about': 'plasma-apply-cursortheme <the id the colour-maker returns>'}
    else:
        cur = {'kind': CU.KIND, 'per': 'preset-mode', 'id': f'{tid}-cursor-<preset>-<mode>',
               'about': 'plasma-apply-cursortheme <id>; own presets use the one of their "from" preset'}
    pj.setdefault('parts', {}).update({
        'cursors': cur,
        'wallpaper': wp_part,
        'sounds': {'kind': 'freedesktop-sound-theme', 'per': 'none', 'id': theme['style']['sound']['id']},
    })
    path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + '\n')

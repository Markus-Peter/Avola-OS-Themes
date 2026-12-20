#!/usr/bin/env python3
"""Colour-maker entry point for the Avola shell (interface: claude/kde-shell-handover-supernova.md, 5a).

  python3 -I colour_maker.py --input job.json --out ~/.local/share [--theme-dir DIR]

job.json: {"theme", "preset", "name", "own", "slug", "from", "mode", "colours": {s,t,l,a,w,e}, "glow", "transparency",
           colour-maker 4: "surface" + "accent" (ids from theme.json "colours" – colour lists; an old "preset" id still
           works and maps to a pair), "contrast": true (themes with colours.switches "contrast": a background
           without an explicit "accent" gets its contrast partner) and "pointer": {"shape", "busy"},
           optional "panels" (0..100, bar & dock see-through – colour-maker 2), optional "intensity" (0..100, how far the
           glow bleeds out, up to 7.5 mm) and "radius" (px, panel corners) – colour-maker 3, "ids": {"colorscheme", "aurorae", "kvantum", "plasma"}, optional "theme_dir", optional "screen": [w, h]}
Writes color-schemes/, aurorae/themes/, Kvantum/, plasma/desktoptheme/, icons/ (folder icons, accent baked) under --out
and prints one JSON line: ids, "icons", "wallpaper" (absolute path of the pre-made picture of the "from" preset, if
installed) and "roles"; colour-maker 4 adds "surface", "accent" (the pair used), "cursor" (Xcursor theme id under
icons/, made from the theme's pointer template – plasma-apply-cursortheme it) and "pointer" ({shape, busy} used). Standard library only; works with -I (adds its own folder to the path)."""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import themekit  # noqa: E402
from themekit.make import load_theme, make  # noqa: E402
from themekit import colours as CL, cursors as CU  # noqa: E402
from themekit.roles import roles  # noqa: E402

ROLE_KEYS = ('desktop', 'bar', 'card', 'window', 'field', 'text', 'dim', 'border', 'hairline', 'accent', 'glow', 'onAccent',
             'warning', 'error')


def find_theme(job, arg):
    cands = [arg, job.get('theme_dir')]
    for var in ('AVOLA_THEMES_DIR', 'GLADSHEIM_THEMES_DIR'):     # the old name until every shell has switched
        if os.environ.get(var):
            cands.append(os.path.join(os.environ[var], job['theme']))
    cands.append(HERE / 'styles' / job['theme'])
    for c in cands:
        if c and (Path(c) / 'theme.json').is_file() and (Path(c) / 'presets.json').is_file():
            return Path(c)
    raise SystemExit(f'colour-maker: no theme.json/presets.json for theme {job["theme"]!r}')


RENAMED = {'gladsheim': 'avola', 'avola': 'gladsheim'}   # Supernova's preset, renamed 19 Dec 2026


def find_wallpaper(theme, theme_dir, frm, mode, out, screen=None):
    """(picture, package folder) of the "from" preset's wallpaper, or (None, None).
    The package holds one picture per screen shape; the picture returned is the one closest to `screen`
    ([w, h], default 16:9), largest first. Setting the whole package lets Plasma pick per screen."""
    acc = theme.get('style', {}).get('wallpapers')
    if acc:                                     # accent wallpapers: one package per design, the first is the default
        pkg = f'{theme["id"]}-{acc["kinds"][0]}'
    else:
        kind = theme.get('style', {}).get('wallpaper', {}).get('kind')
        if not kind:
            return None, None
        pkg = f'{theme["id"]}-{kind}-{frm}'
    sub = 'images_dark' if mode == 'dark' else 'images'
    want = (screen[0] / screen[1]) if screen and len(screen) == 2 and screen[1] else 16 / 9
    for base in (Path(out) / 'wallpapers', Path(theme_dir) / 'wallpapers', Path('/usr/share/wallpapers')):
        d = base / pkg / 'contents' / sub
        pics = []
        for p in d.glob('*.jpg') if d.is_dir() else ():
            try:
                w, h = map(int, p.stem.split('x'))
            except ValueError:
                continue
            pics.append((abs(w / h - want), -w, p))
        if pics:
            return str(sorted(pics)[0][2].resolve()), str((base / pkg).resolve())
    return None, None


def main(argv=None):
    ap = argparse.ArgumentParser(prog='colour_maker')
    ap.add_argument('--input', required=True); ap.add_argument('--out', required=True); ap.add_argument('--theme-dir')
    a = ap.parse_args(argv)
    try:
        job = json.loads(Path(a.input).read_text())
        mode = job.get('mode', 'dark')
        if mode not in ('dark', 'light'):
            raise ValueError(f'mode must be dark or light, not {mode!r}')
        td = find_theme(job, a.theme_dir)
        _, theme, presets = load_theme(td)
        frm = job.get('from') or job.get('preset')
        pair = None
        if CL.lists(theme):                       # colour lists: a background and an accent
            sv, av = CL.pick(theme, job.get('surface'), job.get('accent'), frm, bool(job.get('contrast')))
            pair = (sv, av)
            presets = [{'id': f'{sv["id"]}-{av["id"]}', 'name': f'{sv["name"]} + {av["name"]}', mode: CL.colours(theme, sv, av, mode)}]
            frm = presets[0]['id']
        base = next((p for p in presets if p['id'] == frm), None)
        if base is None and frm in RENAMED:       # a preset id saved before the Avola rename, or an older theme
            alt = next((p for p in presets if p['id'] == RENAMED[frm]), None)
            if alt:
                base, frm = alt, RENAMED[frm]
        cols = dict((base or {}).get(mode, {}))
        cols.update(job.get('colours') or {})
        missing = [k for k in 'stla' if k not in cols]
        if missing:
            raise ValueError(f'colours missing: {", ".join(missing)}')
        cols.setdefault('w', '#F6C453'); cols.setdefault('e', '#E07A5F')
        preset = {'id': job.get('slug') or (frm if pair else job.get('preset')) or frm,
                  'name': job.get('name') or (presets[0]['name'] if pair else frm), mode: cols}
        ids = job.get('ids') or {}
        names = {'colours': ids.get('colorscheme'), 'plasma': ids.get('plasma'), 'aurorae': ids.get('aurorae'),
                 'kvantum': ids.get('kvantum'), 'icons': ids.get('icons')}
        files, i, r = make(td, preset, mode, job.get('glow'), job.get('transparency'), bool(job.get('own')), names,
                          job.get('panels'), job.get('intensity'), job.get('radius'))
        out = Path(os.path.expanduser(a.out))
        dest = {'color-schemes': out / 'color-schemes', 'plasma': out / 'plasma' / 'desktoptheme',
                'aurorae': out / 'aurorae' / 'themes', 'kvantum': out / 'Kvantum', 'icons': out / 'icons'}
        if os.path.expanduser('~/.local/share') == str(out).rstrip('/'):
            dest['kvantum'] = Path(os.path.expanduser('~/.config/Kvantum'))   # Kvantum reads ~/.config/Kvantum
        for area, fs in files.items():
            for top in {p.split('/')[0] for p in fs} if area != 'color-schemes' else ():
                shutil.rmtree(dest[area] / top, ignore_errors=True)
            for rel, txt in fs.items():
                f = dest[area] / rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(txt)
        res = {'version': themekit.__version__,
               **({'surface': pair[0]['id'], 'accent': pair[1]['id']} if pair else {}),
               # role "partner" (shell's avola-partner): the background's contrast accent where the theme has one
               **({'partner': next((a[mode] for a in theme['colours']['accents'] if a['id'] == pair[0]['contrast']), None)}
                  if pair and pair[0].get('contrast') else {}), 'colorscheme': i['colours'], 'plasma': i['plasma'], 'aurorae': i['aurorae'], 'kvantum': i['kvantum'],
               'kvantum_dir': str(dest['kvantum'] / i['kvantum']), 'icons': i['icons'],
               'roles': {k: (r['glowColour'] if k == 'glow' else r[k]) for k in ROLE_KEYS}}
        w, wp = find_wallpaper(theme, td, frm, mode, out, job.get('screen'))
        if w:
            res['wallpaper'] = w; res['wallpaper_package'] = wp
        acc = theme.get('style', {}).get('wallpapers')
        if acc:                                 # colour-maker 3: all of the theme's wallpapers, in order (◀ ▶)
            res['wallpapers'] = []
            for k in acc['kinds']:
                for base in (out / 'wallpapers', Path(td) / 'wallpapers', Path('/usr/share/wallpapers')):
                    if (base / f'{theme["id"]}-{k}' / 'metadata.json').is_file():
                        res['wallpapers'].append(str((base / f'{theme["id"]}-{k}').resolve())); break
            res['wallpaper_format'] = acc.get('format', 'accent-layer-1')
        tpl = CU.find_template(td, theme['id'], [out])
        if tpl:                                 # colour-maker 4: pointers painted from the theme's template
            pt = job.get('pointer') or {}
            rr = roles(cols)
            c = CU.make(tpl, out, mode, cols['a'] if rr['light'] else rr['accent'], rr['window'], pt.get('shape'), pt.get('busy'),
                        preset['name'])
            res['cursor'] = c['cursor']; res['pointer'] = c['pointer']
        print(json.dumps(res))
        return 0
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001 – one line for the shell
        print(f'colour-maker: {type(e).__name__}: {e}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

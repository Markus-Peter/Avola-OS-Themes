#!/usr/bin/env python3
"""Colour-maker entry point for the Gladsheim shell (interface: claude/kde-shell-handover-supernova.md, 5a).

  python3 -I colour_maker.py --input job.json --out ~/.local/share [--theme-dir DIR]

job.json: {"theme", "preset", "name", "own", "slug", "from", "mode", "colours": {s,t,l,a,w,e}, "glow", "transparency",
           "ids": {"colorscheme", "aurorae", "kvantum", "plasma"}, optional "theme_dir"}
Writes color-schemes/, aurorae/themes/, Kvantum/, plasma/desktoptheme/, icons/ (folder icons, accent baked) under --out
and prints one JSON line: ids, "icons", "wallpaper" (absolute path of the pre-made picture of the "from" preset, if
installed) and "roles". Standard library only; works with -I (adds its own folder to the path)."""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from themekit.make import load_theme, make  # noqa: E402

ROLE_KEYS = ('desktop', 'bar', 'card', 'window', 'field', 'text', 'dim', 'border', 'hairline', 'accent', 'glow', 'onAccent',
             'warning', 'error')


def find_theme(job, arg):
    cands = [arg, job.get('theme_dir')]
    if os.environ.get('GLADSHEIM_THEMES_DIR'):
        cands.append(os.path.join(os.environ['GLADSHEIM_THEMES_DIR'], job['theme']))
    cands.append(HERE / 'styles' / job['theme'])
    for c in cands:
        if c and (Path(c) / 'theme.json').is_file() and (Path(c) / 'presets.json').is_file():
            return Path(c)
    raise SystemExit(f'colour-maker: no theme.json/presets.json for theme {job["theme"]!r}')


def find_wallpaper(theme, theme_dir, frm, mode, out):
    kind = theme.get('style', {}).get('wallpaper', {}).get('kind')
    if not kind:
        return None
    pkg = f'{theme["id"]}-{kind}-{frm}'
    sub = 'images_dark' if mode == 'dark' else 'images'
    for base in (Path(out) / 'wallpapers', Path(theme_dir) / 'wallpapers', Path('/usr/share/wallpapers')):
        d = base / pkg / 'contents' / sub
        if d.is_dir():
            pics = sorted(d.glob('*.jpg'), key=lambda p: -int(p.stem.split('x')[0]) if 'x' in p.stem else 0)
            if pics:
                return str(pics[0].resolve())
    return None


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
        base = next((p for p in presets if p['id'] == frm), None)
        cols = dict((base or {}).get(mode, {}))
        cols.update(job.get('colours') or {})
        missing = [k for k in 'stla' if k not in cols]
        if missing:
            raise ValueError(f'colours missing: {", ".join(missing)}')
        cols.setdefault('w', '#F6C453'); cols.setdefault('e', '#E07A5F')
        preset = {'id': job.get('slug') or job.get('preset') or frm, 'name': job.get('name') or frm, mode: cols}
        ids = job.get('ids') or {}
        names = {'colours': ids.get('colorscheme'), 'plasma': ids.get('plasma'), 'aurorae': ids.get('aurorae'),
                 'kvantum': ids.get('kvantum'), 'icons': ids.get('icons')}
        files, i, r = make(td, preset, mode, job.get('glow'), job.get('transparency'), bool(job.get('own')), names)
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
        res = {'colorscheme': i['colours'], 'plasma': i['plasma'], 'aurorae': i['aurorae'], 'kvantum': i['kvantum'],
               'kvantum_dir': str(dest['kvantum'] / i['kvantum']), 'icons': i['icons'],
               'roles': {k: (r['glowColour'] if k == 'glow' else r[k]) for k in ROLE_KEYS}}
        w = find_wallpaper(theme, td, frm, mode, out)
        if w:
            res['wallpaper'] = w
        print(json.dumps(res))
        return 0
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001 – one line for the shell
        print(f'colour-maker: {type(e).__name__}: {e}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

"""themekit command line – what the Gladsheim engine calls.

  python3 -m themekit list  THEME_DIR
  python3 -m themekit apply THEME_DIR (--preset ID | --own FILE) [--mode dark|light] [--glow -100..100]
                             [--transparency 0..100] [--panels 0..100] [--data ~/.local/share] [--config ~/.config]

apply writes the colour scheme, Plasma style, window border, Kvantum theme and folder icons and prints the ids as
JSON; the engine then switches KDE to them (plasma-apply-colorscheme, plasma-apply-desktoptheme, kwriteconfig6 …).
"""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from .make import load_theme, make


def main(argv=None):
    ap = argparse.ArgumentParser(prog='themekit')
    sub = ap.add_subparsers(dest='cmd', required=True)
    l = sub.add_parser('list'); l.add_argument('theme')
    a = sub.add_parser('apply'); a.add_argument('theme')
    g = a.add_mutually_exclusive_group(required=True); g.add_argument('--preset'); g.add_argument('--own')
    a.add_argument('--mode', default='dark', choices=('dark', 'light'))
    a.add_argument('--glow', type=int); a.add_argument('--transparency', type=int); a.add_argument('--panels', type=int)
    a.add_argument('--data', default=os.path.expanduser('~/.local/share'))
    a.add_argument('--config', default=os.path.expanduser('~/.config'))
    args = ap.parse_args(argv)
    d, theme, presets = load_theme(args.theme)
    if args.cmd == 'list':
        print(json.dumps([{'id': p['id'], 'name': p['name'], 'group': p.get('group')} for p in presets], indent=1))
        return 0
    if args.own:
        preset, own = json.loads(Path(args.own).read_text()), True
    else:
        found = [p for p in presets if p['id'] == args.preset]
        if not found:
            sys.exit(f'themekit: no preset {args.preset!r} in {d}/presets.json')
        preset, own = found[0], False
    out, ids, r = make(d, preset, args.mode, args.glow, args.transparency, own, panels=args.panels)
    data, cfg = Path(args.data), Path(args.config)
    dest = {'color-schemes': data / 'color-schemes', 'plasma': data / 'plasma' / 'desktoptheme',
            'aurorae': data / 'aurorae' / 'themes', 'kvantum': cfg / 'Kvantum', 'icons': data / 'icons'}
    for area, fs in out.items():
        tops = {p.split('/')[0] for p in fs} if area != 'color-schemes' else set()
        for t in tops:                                   # replace whole folders so nothing stale stays behind
            shutil.rmtree(dest[area] / t, ignore_errors=True)
        for rel, txt in fs.items():
            f = dest[area] / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(txt)
    print(json.dumps({'ids': ids, 'light': r['light'], 'accent': r['accent']}))
    return 0


if __name__ == '__main__':
    sys.exit(main())

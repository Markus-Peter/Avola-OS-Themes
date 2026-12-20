"""Part: everything the colour-maker bakes (style-kit themes, theme.json "style"), for every preset × mode.

The same code runs on the user's machine (kde-themery/colour-maker, `python3 -m themekit apply`), so this part
is mainly the test and the reference build: build/<pack>/kit/<preset>-<mode>/{color-schemes,plasma,aurorae,kvantum,icons}.
pack.json gets parts.colours / plasma-style / decoration / kvantum / icons with the id pattern per preset."""
import json
import shutil
import sys

from .. import spec as S

sys.path.insert(0, str(S.GEN.parent / 'colour-maker'))
from themekit.make import ids, make  # noqa: E402
from themekit import colours as CL  # noqa: E402


def record(spec, parts):
    path = spec['_dir'] / 'pack.json'
    pj = json.loads(path.read_text())
    pj.setdefault('parts', {}).update(parts)
    path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + '\n')


def build(spec, out, only=None, preview=False):
    theme = json.loads((spec['_dir'] / 'theme.json').read_text())
    if CL.lists(theme):          # colour lists (B1): presets.json is made from them – one per background with its own accent
        (spec['_dir'] / 'presets.json').write_text(json.dumps(CL.as_presets(theme), indent=1, ensure_ascii=False) + '\n')
    presets = json.loads((spec['_dir'] / 'presets.json').read_text())
    base = out / 'kit'
    shutil.rmtree(base, ignore_errors=True)
    n = 0
    for p in presets:
        for mode in ('dark', 'light'):
            if only and p['id'] not in only:
                continue
            files, i, r = make(spec['_dir'], p, mode)
            for area, fs in files.items():
                for rel, txt in fs.items():
                    f = base / f'{p["id"]}-{mode}' / area / rel
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_text(txt)
            n += 1
    print(f'[kit] {n} preset variants → {base}', flush=True)
    # the colour-maker's own copy of the theme settings (used when the shell passes no theme folder) – generated
    sty = S.GEN.parent / 'colour-maker' / 'styles' / spec['id']
    shutil.rmtree(sty, ignore_errors=True); sty.mkdir(parents=True)
    for f in ('theme.json', 'presets.json', json.loads((spec['_dir'] / 'theme.json').read_text())['style'].get('tasks_svg', '')):
        if f and (spec['_dir'] / f).is_file():
            shutil.copyfile(spec['_dir'] / f, sty / f)
    t = spec['id']
    ex = ids(spec, 'PRESET', 'MODE')
    cm = {'kind': 'themekit', 'path': 'kde-themery/colour-maker', 'presets': 'presets.json',
          'apply': 'python3 -m themekit apply <theme dir> --preset <id>|--own <file> --mode dark|light --glow N --transparency N',
          'own_presets': '<THEMES_DIR>/<theme>/presets/<slug>.json (same shape + "from")'}
    if CL.lists(theme):
        cm.update({'colour_lists': 'theme.json "colours" (colour-lists-1): job "surface" + "accent"; picking a background sets its '
                                   'own accent; presets.json = one preset per background with its own accent (made from the lists)',
                   'min_version': theme.get('colour_maker_min', '4')})
    record(spec, {
        'colour-maker': cm,
        'colours': {'kind': 'kde-colour-scheme', 'per': 'preset-mode',
                    'id': ('Supernova<Surface><Accent><Mode>' if CL.lists(theme) else 'Supernova<Preset><Mode>') + ' (Own presets: Supernova<Own><Preset><Mode>)',
                    'made_by': 'colour-maker'},
        'plasma-style': {'kind': 'plasma-desktoptheme', 'per': 'none', 'id': t, 'made_by': 'colour-maker (glow/transparency baked)'},
        'decoration': {'kind': 'aurorae', 'per': 'preset-mode', 'id': f'{t}-<preset>-<mode>', 'made_by': 'colour-maker'},
        'kvantum': {'kind': 'kvantum-theme', 'per': 'preset-mode', 'id': f'{t}-<preset>-<mode>', 'made_by': 'colour-maker'},
        'icons': {'kind': 'icon-theme', 'per': 'none', 'id': f'{t}-folders', 'made_by': 'colour-maker (accent baked)'},
    })

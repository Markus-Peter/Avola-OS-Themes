"""One call for everything a preset bakes: make(theme_dir, preset, mode, glow, transparency, …, panels, intensity, radius) -> {area: {path: text}}.
Areas: 'color-schemes', 'plasma', 'aurorae', 'kvantum', 'icons' – the caller decides where they go."""
import json
import re
from pathlib import Path

from . import aurorae, folders, kde_colors, kvantum, plasma_style
from .roles import roles


def load_theme(theme_dir):
    d = Path(theme_dir)
    theme = json.loads((d / 'theme.json').read_text())
    presets = json.loads((d / 'presets.json').read_text())
    if isinstance(presets, dict):
        presets = presets.get('presets', [])
    return d, theme, presets


def camel(s):
    return ''.join(w[:1].upper() + w[1:] for w in re.split(r'[^A-Za-z0-9]+', s) if w)


def ids(theme, preset_id, mode, own=False):
    t = theme['id']
    p = ('own-' if own else '') + preset_id
    return {'colours': f'{camel(theme["name"])}{"Own" if own else ""}{camel(preset_id)}{mode.title()}',
            'plasma': t, 'aurorae': f'{t}-{p}-{mode}', 'kvantum': f'{t}-{p}-{mode}', 'icons': f'{t}-folders'}


def make(theme_dir, preset, mode='dark', glow=None, transparency=None, own=False, names=None, panels=None,
         intensity=None, radius=None):
    """preset: an entry of presets.json (or an own preset: same shape, own=True).
    names: ids chosen by the caller (keys colours, plasma, aurorae, kvantum, icons) – they win over the defaults."""
    d, theme, _ = load_theme(theme_dir)
    st = theme.get('style', {})
    glow = st.get('glow_default', 50) if glow is None else glow
    transparency = st.get('transparency_default', 20) if transparency is None else transparency
    panels = st.get('panels_default') if panels is None else panels      # None → bars follow transparency (v1 rule)
    r = roles(preset[mode], glow)
    i = {**ids(theme, preset['id'], mode, own), **{k: v for k, v in (names or {}).items() if v}}
    name = f'{theme["name"]} – {preset["name"]} ({mode.title()})'
    tasks = (d / st['tasks_svg']).read_text() if st.get('tasks_svg') and (d / st['tasks_svg']).is_file() else None
    pl = plasma_style.files(st.get('frames', {}), r, transparency, tasks, panels, intensity, radius)
    pl['metadata.json'] = plasma_style.metadata(i['plasma'], theme['name'])
    out = {
        'color-schemes': {f'{i["colours"]}.colors': kde_colors.scheme(name, r)},
        'plasma': {f'{i["plasma"]}/{k}': v for k, v in pl.items()},
        'aurorae': aurorae.files(i['aurorae'], st.get('border'), r, f'{theme["name"]} – {preset["name"]}'),
        'kvantum': kvantum.files(i['kvantum'], st.get('controls', 'glow'), r),
        'icons': folders.files(i['icons'], st.get('folders', {}), r, f'{theme["name"]} folders'),
    }
    return out, i, r

"""Colour lists (B1, colour-maker 4) – theme.json "colours": backgrounds × accents instead of fixed presets.

  "colours": {"format": "colour-lists-1", "default": {"surface", "accent"}, "status": {mode: {w, e}},
              "surfaces": [{id, name, accent, buttons, dark: {s, t, l}, light: {s, t, l}}],
              "accents":  [{id, name, dark: "#…", light: "#…"}],
              "old_presets": {old preset id: [surface, accent]}}

Optional per background: "contrast" – a second own accent, used when the theme's switch "contrast" is on
(theme.json "colours.switches"; job key "contrast": true). Midgard: tonal "accent", contrast partner "contrast".
A background's "accent" is its own accent: the shell sets it whenever the background is picked; any other accent can
be picked afterwards. The colour-maker only needs the pair (surface, accent) – or an old preset id, which maps to one."""

FORMAT = 'colour-lists-1'


def lists(theme):
    c = theme.get('colours')
    return c if isinstance(c, dict) and c.get('format') == FORMAT else None


def pick(theme, surface=None, accent=None, preset=None, contrast=False):
    """→ (surface entry, accent entry). Unknown ids fall back: an old preset id, then the background's own accent
    (its "contrast" accent when the theme's contrast switch is on and the background has one), then the default."""
    c = lists(theme)
    S = {s['id']: s for s in c['surfaces']}; A = {a['id']: a for a in c['accents']}
    if surface not in S and preset:
        surface, accent2 = (c.get('old_presets') or {}).get(preset, (None, None))
        accent = accent or accent2
        if surface not in S and preset in S:
            surface = preset
    s = S.get(surface) or S[c['default']['surface']]
    own = s.get('contrast') if contrast and s.get('contrast') else s.get('accent')
    a = A.get(accent) or A.get(own) or A[c['default']['accent']]
    return s, a


def colours(theme, s, a, mode):
    """the six preset colours {s, t, l, a, w, e} of a pair in one mode."""
    c = lists(theme)
    return {**s[mode], 'a': a[mode], **(c.get('status') or {}).get(mode, {'w': '#F6C453', 'e': '#E07A5F'})}


def as_presets(theme):
    """presets.json made from the lists: one preset per background with its own accent (for the reference build,
    previews and engines that only know presets)."""
    c = lists(theme); A = {a['id']: a for a in c['accents']}; out = []
    for s in c['surfaces']:
        a = A[s['accent']]
        out.append({'id': s['id'], 'name': s['name'], 'group': 'colour-lists', 'surface': s['id'], 'accent': a['id'],
                    'dark': colours(theme, s, a, 'dark'), 'light': colours(theme, s, a, 'light'), 'buttons': s.get('buttons', 40)})
    d = c['default']['surface']
    return sorted(out, key=lambda p: p['id'] != d)          # the default first

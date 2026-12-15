"""KDE colour scheme (.colors) from the roles."""
from .roles import hx, mix


def _c(h):
    return ','.join(str(v) for v in hx(h))


def scheme(name, r):
    def block(bg, alt, fg=None, sel=False):
        fg = fg or r['text']
        return {
            'BackgroundAlternate': alt, 'BackgroundNormal': bg,
            'DecorationFocus': r['accent'], 'DecorationHover': r['accent'],
            'ForegroundActive': r['accentText'], 'ForegroundInactive': r['dim'], 'ForegroundLink': r['accentText'],
            'ForegroundNegative': r['error'], 'ForegroundNeutral': r['warning'], 'ForegroundNormal': fg,
            'ForegroundPositive': r['positive'], 'ForegroundVisited': mix(r['accentText'], r['text'], .35)}
    sets = {
        'Colors:Button': block(r['field'], mix(r['field'], r['text'], .06)),
        'Colors:Complementary': block(r['bar'], r['card']),
        'Colors:Header': block(r['window'], r['card']),
        'Colors:Header][Inactive': block(r['window'], r['card']),
        'Colors:Selection': block(r['accent'], mix(r['accent'], r['window'], .2), fg=r['onAccent']),
        'Colors:Tooltip': block(r['card'], r['field']),
        'Colors:View': block(r['field'], mix(r['field'], r['text'], .03)),
        'Colors:Window': block(r['window'], r['card']),
    }
    out = []
    for sec, kv in sets.items():
        out.append(f'[{sec}]')
        out += [f'{k}={_c(v)}' for k, v in sorted(kv.items())]
        out.append('')
    out += ['[ColorEffects:Disabled]', f'Color={_c(r["window"])}', 'ColorAmount=0.3', 'ColorEffect=2',
            'ContrastAmount=0.65', 'ContrastEffect=1', 'IntensityAmount=0.1', 'IntensityEffect=2', '',
            '[ColorEffects:Inactive]', 'ChangeSelectionColor=false', f'Color={_c(r["window"])}', 'ColorAmount=0.025',
            'ColorEffect=2', 'ContrastAmount=0.1', 'ContrastEffect=2', 'Enable=false', 'IntensityAmount=0',
            'IntensityEffect=0', '',
            '[General]', f'ColorScheme={name}', f'Name={name}', 'shadeSortColumn=true', '',
            '[KDE]', 'contrast=4', '',
            '[WM]', f'activeBackground={_c(r["window"])}', f'activeBlend={_c(r["accent"])}',
            f'activeForeground={_c(r["text"])}', f'inactiveBackground={_c(r["window"])}',
            f'inactiveBlend={_c(r["dim"])}', f'inactiveForeground={_c(r["dim"])}', '']
    return '\n'.join(out)

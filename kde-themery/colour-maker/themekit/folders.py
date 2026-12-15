"""Folder icons (an icon theme that only replaces folder icons, everything else inherits Breeze).
Colours are baked per preset by the colour-maker, so they also work in GTK file managers (Nautilus)."""

SHAPES = {
    'classic': (['M6 11a4 4 0 0 1 4-4h13l5 5h26a4 4 0 0 1 4 4v28a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4z', 'M6 18h22l4-4'], (35, 22)),
    'round': (['M6 15a8 8 0 0 1 8-8h9.5a5 5 0 0 1 3.8 1.8L30 12h20a8 8 0 0 1 8 8v20a8 8 0 0 1-8 8H14a8 8 0 0 1-8-8z'], (34, 21)),
    'wave': (['M6 16a8 8 0 0 1 8-8h11c3 0 4.6 1.2 6 3.2S34 14 37 14h13a8 8 0 0 1 8 8v18a8 8 0 0 1-8 8H14a8 8 0 0 1-8-8z'], (34, 22)),
    'broken': (['M6 31V11a4 4 0 0 1 4-4h13l5 5', 'M34 12h20a4 4 0 0 1 4 4v28a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4v-6', 'M13 18h17'], (35, 22)),
    'front': (['M9 17v-3a7 7 0 0 1 7-7h8a5 5 0 0 1 3.8 1.8L31 12h18a7 7 0 0 1 7 7', 'M6 24a7 7 0 0 1 7-7h38a7 7 0 0 1 7 7v17a7 7 0 0 1-7 7H13a7 7 0 0 1-7-7z'], (34, 24)),
}
GLYPHS = {
    'doc': '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4M10 12h5M10 16h5"/>',
    'dl': '<path d="M12 4v11M7.5 10.5L12 15l4.5-4.5M6 20h12"/>',
    'mus': '<path d="M9 18V6l10-2v12"/><circle cx="7" cy="18" r="2.2"/><circle cx="17" cy="16" r="2.2"/>',
    'pic': '<rect x="3.5" y="5" width="17" height="14" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M4 17l5-4 4 3 3-3 4 3"/>',
    'vid': '<rect x="3" y="6" width="13" height="12" rx="2"/><path d="M16 10.5l5-2.5v8l-5-2.5"/>',
    'desk': '<rect x="3" y="4" width="18" height="12" rx="1.5"/><path d="M9 20h6M12 16v4"/>',
    'home': '<path d="M4 11l8-6.5 8 6.5M6 9.5V20h12V9.5"/><path d="M10 20v-5h4v5"/>',
    'cloud': '<path d="M7 18.5a4.2 4.2 0 0 1 .3-8.4 5.6 5.6 0 0 1 10.8 1.6 3.4 3.4 0 0 1-.4 6.8z"/><path d="M10.2 14.6L12 12.8l1.8 1.8M12 12.8v4"/>',
    'share': '<circle cx="6" cy="12" r="2.4"/><circle cx="18" cy="6" r="2.4"/><circle cx="18" cy="18" r="2.4"/><path d="M8.2 11l7.6-3.8M8.2 13l7.6 3.8"/>',
    'tpl': '<rect x="4" y="4" width="16" height="16" rx="2" stroke-dasharray="3 2.5"/><path d="M8 9h8M8 13h5"/>',
    'code': '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/>',
    'game': '<rect x="2.5" y="7" width="19" height="11" rx="5"/><path d="M7 11v3M5.5 12.5h3"/><circle cx="16" cy="11.5" r="1"/><circle cx="18" cy="13.5" r="1"/>',
}
# icon name -> glyph ('' = plain folder)
NAMES = {
    'folder': '', 'inode-directory': '', 'folder-open': '', 'folder-blue': '',
    'user-home': 'home', 'folder-home': 'home', 'user-desktop': 'desk', 'folder-desktop': 'desk',
    'folder-documents': 'doc', 'folder-download': 'dl', 'folder-downloads': 'dl', 'folder-music': 'mus',
    'folder-sound': 'mus', 'folder-pictures': 'pic', 'folder-images': 'pic', 'folder-image': 'pic',
    'folder-videos': 'vid', 'folder-video': 'vid', 'folder-dropbox': 'cloud', 'folder-cloud': 'cloud',
    'folder-publicshare': 'share', 'folder-public': 'share', 'folder-templates': 'tpl', 'folder-development': 'code',
    'folder-code': 'code', 'folder-games': 'game',
}
SIZES = (16, 22, 24, 32, 48, 64)


def icon(shape, glyph, colour, line=2.9, small=False):
    paths, (gx, gy) = SHAPES[shape]
    w = line + (.8 if small else 0)
    out = ''.join(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
                  for d in paths)
    if glyph and not small:
        out += (f'<g transform="translate({gx} {gy}) scale(.92)" fill="none" stroke="{colour}" stroke-width="1.8" '
                f'stroke-linecap="round" stroke-linejoin="round">{GLYPHS[glyph]}</g>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 2 64 54">{out}</svg>\n'


def index_theme(name, light):
    dirs = [f'places/{s}' for s in SIZES] + ['places/scalable']
    out = [f'[Icon Theme]\nName={name}\nComment=Folder icons made with KDE-Themery\n'
           f'Inherits={"breeze" if light else "breeze-dark"},hicolor\nDirectories={",".join(dirs)}\n']
    for s in SIZES:
        out.append(f'[places/{s}]\nSize={s}\nContext=Places\nType=Fixed\n')
    out.append('[places/scalable]\nSize=64\nMinSize=32\nMaxSize=512\nContext=Places\nType=Scalable\n')
    return '\n'.join(out)


def files(theme_id, style, r, title='Folders'):
    shape, line = style.get('shape', 'wave'), style.get('line', 2.9)
    col = r['accent']
    out = {f'{theme_id}/index.theme': index_theme(title, r['light'])}
    for name, g in NAMES.items():
        for s in SIZES:
            out[f'{theme_id}/places/{s}/{name}.svg'] = icon(shape, g, col, line, small=s < 32)
        out[f'{theme_id}/places/scalable/{name}.svg'] = icon(shape, g, col, line)
    return out

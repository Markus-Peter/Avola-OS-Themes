#!/usr/bin/env python3
"""Avola OS logo  →  branding/avola/*.svg (the SOURCE drawings; text turned into paths, no font needed to show them).

  python3 tools/avola_logo.py --fonts <folder with Yellowtail-Regular.ttf and Inter.ttf>

Run only when the logo itself changes. The fonts come from github.com/google/fonts:
  apache/yellowtail/Yellowtail-Regular.ttf   (Apache 2.0)
  ofl/inter/Inter[opsz,wght].ttf             (OFL 1.1, saved as Inter.ttf)
Needs fontTools. Markus's picks (19 Dec 2026, logo review rounds 1–6):
  Doorway + "Avola" in Yellowtail + "OS" in Inter Regular, all as tall as the A of Avola, on one baseline.
  Gold: on dark – arch and word #E9E9EC, door and OS #E6C15A; on light – arch and word #17181B, door and OS #B08A1E.
  Tagline "A Vault Of Lovely Apps" (Inter Regular, grey) centred under the logo.
"""
import argparse
import re
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'branding' / 'avola'
TAGLINE = 'A Vault Of Lovely Apps'
COLOURS = {
    'dark': dict(arch='#E9E9EC', word='#E9E9EC', door='#E6C15A', os='#E6C15A', tag='#8B8E96'),
    'light': dict(arch='#17181B', word='#17181B', door='#B08A1E', os='#B08A1E', tag='#5B5E66'),
}
H = 100                          # height of the A (and of the Doorway and the O)
DOOR = ('<path d="M22 88V46a28 28 0 0 1 56 0v42" fill="none" stroke="{arch}" stroke-width="8" stroke-linecap="round"/>'
        '<path d="M38 88V52a12 12 0 0 1 24 0v36" fill="none" stroke="{door}" stroke-width="8" stroke-linecap="round"/>')
_cache = {}


def font(path, axes=None):
    key = (str(path), tuple(sorted((axes or {}).items())))
    if key not in _cache:
        f = TTFont(path)
        if axes and 'fvar' in f:
            f = instancer.instantiateVariableFont(f, axes)
        _cache[key] = f
    return _cache[key]


def glyphs(f, text, size, x0=0.0, base=0.0):
    gs, cmap, k = f.getGlyphSet(), f.getBestCmap(), size / f['head'].unitsPerEm
    pen, bp, x = SVGPathPen(gs), BoundsPen(gs), x0
    for ch in text:
        g = cmap[ord(ch)]
        for p in (pen, bp):
            gs[g].draw(TransformPen(p, (k, 0, 0, -k, x, base)))
        x += f['hmtx'][g][0] * k
    return re.sub(r'(-?\d+\.\d)\d+', r'\1', pen.getCommands()), bp.bounds, x


def r1(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def parts(fonts, c):
    """The lockup's drawing (baseline y=0, left edge x=0) and its bounds."""
    yt = font(fonts / 'Yellowtail-Regular.ttf')
    inter = font(fonts / 'Inter.ttf', {'wght': 400, 'opsz': 32})
    a_top = -glyphs(yt, 'A', 200)[1][1]
    s = 200 * H / a_top
    o_top = -glyphs(inter, 'O', 100)[1][1]
    os_size = 100 * H / o_top
    dk = H / 74.0
    door_w = 64 * dk
    _, wb, _ = glyphs(yt, 'Avola', s)
    wd, wb, _ = glyphs(yt, 'Avola', s, x0=door_w + 0.42 * H - wb[0])
    od, ob, _ = glyphs(inter, 'OS', os_size, x0=wb[2] + 0.30 * H)
    door = (f'<g transform="translate(0 {-H}) scale({dk:.4f}) translate(-18 -16)">' + DOOR.format(**c) + '</g>')
    body = door + f'<path d="{wd}" fill="{c["word"]}"/><path d="{od}" fill="{c["os"]}"/>'
    return body, (min(0, wb[0]), min(wb[1], ob[1], -H), ob[2], max(wb[3], ob[3], 0))


def svg(view, body, title):
    x, y, w, h = view
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{r1(x)} {r1(y)} {r1(w)} {r1(h)}">'
            f'<title>{title}</title>{body}</svg>\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fonts', required=True, type=Path)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    inter = font(a.fonts / 'Inter.ttf', {'wght': 400, 'opsz': 32})
    for mode, c in COLOURS.items():
        body, (x0, y0, x1, y1) = parts(a.fonts, c)
        pad = 6
        (OUT / f'avola-logo-{mode}.svg').write_text(svg((x0 - pad, y0 - pad, x1 - x0 + 2 * pad, y1 - y0 + 2 * pad), body, 'Avola OS'))
        # tagline (boot-menu pick, 1080 lines): 36 px tall type under a 120 px logo, its baseline 86 px under the logo's baseline
        size = 0.355 * H
        _, tb, tw = glyphs(inter, TAGLINE, size)
        cx = (x0 + x1) / 2
        td, tb, _ = glyphs(inter, TAGLINE, size, x0=cx - tw / 2, base=0.85 * H)
        both = body + f'<path d="{td}" fill="{c["tag"]}"/>'
        bx0, bx1 = min(x0, tb[0]), max(x1, tb[2])
        (OUT / f'avola-logo-tagline-{mode}.svg').write_text(
            svg((bx0 - pad, y0 - pad, bx1 - bx0 + 2 * pad, tb[3] - y0 + 2 * pad), both, 'Avola OS – A Vault Of Lovely Apps'))
        (OUT / f'avola-mark-{mode}.svg').write_text(svg((14, 12, 72, 82), DOOR.format(**c), 'Avola OS'))
        # app-icon version of the mark: the Doorway on a rounded square
        sq = '#0E0F13' if mode == 'dark' else '#F4F4F6'
        icon = (f'<rect x="0" y="0" width="128" height="128" rx="28" fill="{sq}"/>'
                f'<g transform="translate(64 64) scale(1.2) translate(-50 -53)">' + DOOR.format(**c) + '</g>')
        (OUT / f'avola-icon-{mode}.svg').write_text(svg((0, 0, 128, 128), icon, 'Avola OS'))
    # Secure Boot boot menu: GRUB may load no font file there, so its fixed text is a picture (Inter, as paths)
    hint = 'Up/Down to choose  ·  Enter to start'
    hd, hb, _ = glyphs(inter, hint, 16, base=16)
    (OUT / 'grub-sb-hint.svg').write_text(svg((hb[0] - 2, hb[1] - 2, hb[2] - hb[0] + 4, hb[3] - hb[1] + 4),
                                              f'<path d="{hd}" fill="#6B6E76"/>', hint))
    print(f'wrote {OUT.relative_to(ROOT)}/')


if __name__ == '__main__':
    main()

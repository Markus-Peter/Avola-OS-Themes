"""Build the full Runes icon themes: Runes Dark + Runes Light, every app in data/items.json, 9 sizes.

python3 build_full.py <out_dir> [version]
  RUNES_ICON_SRC = folder with the apps' original icons (Package-Icon-List, not in git)

Per app: the engraving traced from its own icon (or the hand drawing / variant picked), carved through the stone
shape picked in round 1 (data/picks.json), engraving size from data/final_picks.json. The icon is filed under every
name the app uses (data/icon_names.json: Flatpak ID first, then native names); extra names are symlinks.
Both themes inherit Breeze, so everything not listed here stays Breeze. Also writes a contact sheet per theme."""
import os, sys, json, shutil
import numpy as np, cv2
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.abspath(sys.argv[1]); VERSION = sys.argv[2] if len(sys.argv) > 2 else '0.1.0'
from defs2 import items, picks, KIND, STEPS, HAND, VAR, hand, icon, lines   # chdir()s into ../data
fp = json.load(open('final_picks.json')); names = json.load(open('icon_names.json'))
idx = {a['slug']: i for i, a in enumerate(items)}
SIZES = [16, 22, 24, 32, 48, 64, 96, 128, 256]
SMALL = {16, 22}          # Markus 2026-12-13: at 16 and 22 px only the carved symbol, no stone

def symbol(e, dark, z):
    """Small-size icon: the engraving alone, light on dark themes, dark on light themes (BGRA)."""
    a = np.clip(cv2.resize(np.clip(e, 0, 1).astype(np.float32), (z, z), interpolation=cv2.INTER_AREA) * 1.7, 0, 1)
    col = (250, 238, 235) if dark else (52, 34, 30)          # BGR of #EBEEFA / #1E2234
    return np.dstack([np.full((z, z), c, np.uint8) for c in col] + [(a * 255).astype(np.uint8)])

def engraving(s):
    o = fp.get(s, fp.get('default', 2))
    if s in VAR: return hand(VAR[s][o - 1][1], STEPS[1][0]), STEPS[1][1]
    if s == 'vscodium':
        from extract import load
        al = load(s, 512)[..., 3].astype(np.float32) / 255
        sil = cv2.erode((al > .5).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
        return cv2.GaussianBlur(sil, (0, 0), 1.5), STEPS[o - 1][1]
    w, sc = STEPS[o - 1]
    return (hand(HAND[s], w) if s in HAND else lines(s, width=w)[0]), sc

def quant(im):
    rgba = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
    return Image.fromarray(rgba).quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)

def build():
    shutil.rmtree(OUT, ignore_errors=True)
    sheets = {}
    for dark in (True, False):
        th = 'runes-dark' if dark else 'runes-light'; base = f'{OUT}/{th}'; tiles = []
        for a in items:
            s = a['slug']; e, sc = engraving(s); k = KIND[picks.get(s, {}).get('pick') or 'A']
            big = icon(e, dark, '#000000', k, idx[s] + 3, sc, fp.get('dark_mode' if dark else 'light_mode', 'cut'))
            first, rest = names[s][0], names[s][1:]
            for z in SIZES:
                d = f'{base}/{z}x{z}/apps'; os.makedirs(d, exist_ok=True)
                img = symbol(e, dark, z) if z in SMALL else cv2.resize(big, (z, z), interpolation=cv2.INTER_AREA)
                quant(img).save(f'{d}/{first}.png')
                for n in rest:
                    if not os.path.exists(f'{d}/{n}.png'): os.symlink(f'{first}.png', f'{d}/{n}.png')
            tiles.append((a['name'], cv2.resize(big, (96, 96), interpolation=cv2.INTER_AREA)))
        dirs = ','.join(f'{z}x{z}/apps' for z in SIZES)
        txt = (f"[Icon Theme]\nName=Runes {'Dark' if dark else 'Light'}\n"
               f"Comment=App symbols carved in stone – Runes theme for Gladsheim ({VERSION})\n"
               f"Inherits={'breeze-dark' if dark else 'breeze'},hicolor\nDirectories={dirs}\n\n")
        txt += ''.join(f'[{z}x{z}/apps]\nSize={z}\nContext=Applications\nType=Fixed\n\n' for z in SIZES)
        open(f'{base}/index.theme', 'w').write(txt)
        sheets[th] = tiles
    return sheets

def sheet(tiles, dark, path, cols=13, accent=(245, 110, 76)):
    """Contact sheet: every icon on the dock halo (squircle, accent colour) as it will look when running."""
    from PIL import ImageDraw, ImageFont
    T, L = 96, 30; cw, ch = T + 24, T + L
    rows = (len(tiles) + cols - 1) // cols
    bg = (22, 27, 41) if dark else (238, 240, 245); fg = (230, 233, 245) if dark else (27, 31, 46)
    im = Image.new('RGB', (cols * cw + 20, rows * ch + 20), bg)
    yy, xx = np.mgrid[0:T, 0:T].astype(np.float32); u = np.abs((xx - T / 2 + .5) / (T / 2)); v = np.abs((yy - T / 2 + .5) / (T / 2))
    r = (u ** 3 + v ** 3) ** (1 / 3); ha = np.clip((0.95 - r) / 0.18, 0, 1) * 0.9
    halo = Image.fromarray(np.dstack([np.full((T, T), c, np.uint8) for c in accent[::-1]] + [(ha * 255).astype(np.uint8)]), 'RGBA')
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
    except OSError: font = ImageFont.load_default()
    d = ImageDraw.Draw(im)
    for i, (n, ic) in enumerate(tiles):
        x = 10 + (i % cols) * cw + 12; y = 10 + (i // cols) * ch
        im.paste(halo, (x, y), halo)
        icon_rgba = Image.fromarray(cv2.cvtColor(ic, cv2.COLOR_BGRA2RGBA)); im.paste(icon_rgba, (x, y), icon_rgba)
        label = n if len(n) <= 17 else n[:16] + '…'
        d.text((x + T / 2, y + T + 6), label, fill=fg, font=font, anchor='mt')
    im.save(path)

if __name__ == '__main__':
    sh = build()
    for th, tiles in sh.items(): sheet(tiles, th.endswith('dark'), f'{OUT}/{th}-sheet.png')
    total = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(OUT) for f in fs if not os.path.islink(os.path.join(r, f)) and not f.endswith('-sheet.png'))
    print(f'{len(items)} apps x {len(SIZES)} sizes x 2 themes, {total / 1e6:.1f} MB')

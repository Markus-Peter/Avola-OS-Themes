"""Part: icon themes.

The pack supplies the art (theme.json parts.icons.art → a module with apps(), engraving(slug) and
stone(slug, e, sc, dark)); this part does the rest: styles, sizes, theme files, names, symlinks, sheets.

Levels:
  std1  – a KDE built-in icon theme (Breeze / Breeze Dark): nothing to build ("original icons")
  std2  – style "symbol": the app's carved symbol alone, no stone; light on dark, dark on light,
          with a slight carved shading from 32 px up
  runes – style "stone": the symbol cut through a stone; at the small sizes (16/22 px) the symbol alone

Output: <out>/icons/<id>/ (index.theme, <z>x<z>/apps/*.png) → ~/.local/share/icons/<id>
Switch: kwriteconfig6 --file kdeglobals --group Icons --key Theme <id>
"""
import importlib.util
import json
import os
import shutil

import cv2
import numpy as np
from PIL import Image

from .. import spec as S

KIND = "icon-theme"
SYMBOL_COL = {True: (250, 238, 235), False: (52, 34, 30)}      # BGR of #EBEEFA (dark themes) / #1E2234 (light)


def load_art(spec):
    cfg = spec['parts']['icons']
    if cfg.get('src_env') and not os.environ.get(cfg['src_env']):
        raise SystemExit(f"[icons] set {cfg['src_env']} to the folder with the apps' original icons")
    path = S.ROOT / cfg['art']
    sp = importlib.util.spec_from_file_location('pack_icon_art', path)
    mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod)
    return mod


def symbol(e, dark, z, carved, pad=1.0):
    """The engraving alone (BGRA z×z). carved: shading as if cut into the surface (light from top-left).
    pad < 1 shrinks the symbol to leave the usual icon margin."""
    Z = z * 4 if carved else z
    e = np.clip(e, 0, 1).astype(np.float32)
    if pad < 1:
        n = e.shape[0]; m = int(round(n * pad)); o = (n - m) // 2
        small = cv2.resize(e, (m, m), interpolation=cv2.INTER_AREA); e = np.zeros_like(e); e[o:o + m, o:o + m] = small
    a = np.clip(cv2.resize(e, (Z, Z), interpolation=cv2.INTER_AREA) * 1.7, 0, 1)
    col = np.zeros((Z, Z, 3), np.float32) + np.array(SYMBOL_COL[dark], np.float32)
    if carved:
        g = cv2.GaussianBlur(a, (0, 0), max(1.0, Z / 90))
        gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
        s = (gx + gy) / (np.abs(gx + gy).max() + 1e-6)          # >0: wall facing away from the light
        inner = np.clip((a - .5) * 2, 0, 1)                     # shade only inside the cut, never on its rim
        dk = (np.clip(s, 0, 1) * inner)[..., None]; lt = (np.clip(-s, 0, 1) * inner)[..., None]
        col = col * (1 - .30 * dk) + (255 - col) * .25 * lt if dark else col * (1 - .15 * dk) + (255 - col) * .35 * lt
        col = cv2.resize(col, (z, z), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (z, z), interpolation=cv2.INTER_AREA)
    return np.dstack([np.clip(col, 0, 255).astype(np.uint8), (a * 255).astype(np.uint8)])


def quant(im):
    return Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)).quantize(256, method=Image.Quantize.FASTOCTREE,
                                                                          dither=Image.Dither.FLOYDSTEINBERG)


def index_theme(name, comment, inherits, sizes):
    dirs = ','.join(f'{z}x{z}/apps' for z in sizes)
    txt = f"[Icon Theme]\nName={name}\nComment={comment}\nInherits={inherits}\nDirectories={dirs}\n\n"
    return txt + ''.join(f'[{z}x{z}/apps]\nSize={z}\nContext=Applications\nType=Fixed\n\n' for z in sizes)


def sheet(tiles, dark, path, accent=(245, 110, 76), cols=13):
    """Contact sheet: every icon on the dock halo (squircle, accent colour) as when the app is running."""
    from PIL import ImageDraw, ImageFont
    T, L = 96, 30; cw, ch = T + 24, T + L
    rows = (len(tiles) + cols - 1) // cols
    bg = (22, 27, 41) if dark else (238, 240, 245); fg = (230, 233, 245) if dark else (27, 31, 46)
    im = Image.new('RGB', (cols * cw + 20, rows * ch + 20), bg)
    yy, xx = np.mgrid[0:T, 0:T].astype(np.float32); u = np.abs((xx - T / 2 + .5) / (T / 2)); v = np.abs((yy - T / 2 + .5) / (T / 2))
    ha = np.clip((0.95 - (u ** 3 + v ** 3) ** (1 / 3)) / 0.18, 0, 1) * 0.9
    halo = Image.fromarray(np.dstack([np.full((T, T), c, np.uint8) for c in accent[::-1]] + [(ha * 255).astype(np.uint8)]), 'RGBA')
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
    except OSError:
        font = ImageFont.load_default()
    d = ImageDraw.Draw(im)
    for i, (n, ic) in enumerate(tiles):
        x = 10 + (i % cols) * cw + 12; y = 10 + (i // cols) * ch
        im.paste(halo, (x, y), halo)
        rgba = Image.fromarray(cv2.cvtColor(ic, cv2.COLOR_BGRA2RGBA)); im.paste(rgba, (x, y), rgba)
        d.text((x + T / 2, y + T + 6), n if len(n) <= 17 else n[:16] + '…', fill=fg, font=font, anchor='mt')
    path.parent.mkdir(parents=True, exist_ok=True); im.save(path)


def build(spec, out, only=None, preview=False):
    cfg = spec['parts']['icons']; art = load_art(spec)
    sizes, small = cfg['sizes'], set(cfg['small_symbol_only'])
    targets = []      # (level, style, mode, id, name, comment)
    for lv in spec['levels']:
        e = cfg.get(lv)
        if not e or e.get('builtin'):
            continue
        for mode, ids in e['ids'].items():
            if only and ids['id'] not in only:
                continue
            targets.append((lv, e['style'], mode, ids['id'], ids['name'], e['comment'].format(mode=mode)))
    if not targets:
        return
    for _, _, _, tid, _, _ in targets:
        shutil.rmtree(out / 'icons' / tid, ignore_errors=True)
    tiles = {t[3]: [] for t in targets}
    for slug, title, names in art.apps():
        e, sc = art.engraving(slug)
        bigs = {}
        for lv, style, mode, tid, name, comment in targets:
            dark = mode == 'dark'
            if style == 'stone':
                if mode not in bigs:
                    bigs[mode] = art.stone(slug, e, sc, dark)
                big = bigs[mode]
                img_for = lambda z: symbol(e, dark, z, False) if z in small else cv2.resize(big, (z, z), interpolation=cv2.INTER_AREA)
                tile = cv2.resize(big, (96, 96), interpolation=cv2.INTER_AREA)
            else:
                img_for = lambda z: symbol(e, dark, z, carved=z >= 32, pad=1.0 if z in small else cfg['std2_pad'])
                tile = symbol(e, dark, 96, True, pad=cfg['std2_pad'])
            for z in sizes:
                d = out / 'icons' / tid / f'{z}x{z}' / 'apps'; d.mkdir(parents=True, exist_ok=True)
                quant(img_for(z)).save(d / f'{names[0]}.png')
                for n in names[1:]:
                    if not (d / f'{n}.png').exists():
                        os.symlink(f'{names[0]}.png', d / f'{n}.png')
            tiles[tid].append((title, tile))
        print(f"[icons] {slug}", flush=True)
    for lv, style, mode, tid, name, comment in targets:
        inh = cfg['inherits'][mode]
        (out / 'icons' / tid / 'index.theme').write_text(index_theme(name, comment, inh, sizes))
        if preview:
            sheet(tiles[tid], mode == 'dark', out / 'preview' / 'icons' / f'{tid}-sheet.png')
        kb = sum(f.stat().st_size for f in (out / 'icons' / tid).rglob('*.png') if not f.is_symlink()) // 1024
        print(f"[icons] {tid}: {len(tiles[tid])} apps × {len(sizes)} sizes, {kb} KB", flush=True)
    rec = {'kind': KIND}
    for lv in spec['levels']:
        e = cfg.get(lv)
        if e:
            rec[lv] = {'per': 'mode', 'ids': {m: v['id'] for m, v in e['ids'].items()},
                       'names': {m: v['name'] for m, v in e['ids'].items()}}
    path = spec['_dir'] / 'pack.json'; pj = json.loads(path.read_text())
    pj.setdefault('parts', {})['icons'] = rec
    path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + '\n')

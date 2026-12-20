"""Mouse pointers from a theme's pointer template (colour-maker 4) – standard library only.

The theme ships ONE template (parts/cursors/<theme>-pointer-template/: pointers.json + pointers.bin). Each pixel holds
weights, not colours: bytes B, G, R, A = contrast line, body, accent, alpha (the faint ring track is alpha minus the
three). Painting is exact because over-compositing solid colours is linear:
    colour = contrast·w0 + body·w1 + accent·w2 + track·(a − w0 − w1 − w2)
The result is a normal Xcursor theme: <data>/icons/<id>/ (index.theme, cursor.theme, cursors/*, X11 names as links).

The id carries a short hash of the colours and choices, so KDE always sees a new theme and every app switches;
older pointer themes of the same theme are removed."""
import array
import hashlib
import json
import os
import shutil
import struct
import zlib
from pathlib import Path

FORMAT = 'pointer-template-1'


def find_template(theme_dir, theme_id, data_dirs=()):
    """the template folder: next to theme.json (parts/cursors/…), in a data dir's icons/, or /usr/share/icons."""
    name = f'{theme_id}-pointer-template'
    cands = [Path(theme_dir) / 'parts' / 'cursors' / name, Path(theme_dir) / 'cursors' / name]
    cands += [Path(d) / 'icons' / name for d in data_dirs] + [Path('/usr/share/icons') / name]
    for c in cands:
        if (c / 'pointers.json').is_file() and (c / 'pointers.bin').is_file():
            return c
    return None


def _rgb(h):
    h = h.lstrip('#')
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _paint(raw, cols):
    """raw: weights (B,G,R,A per pixel); cols: (contrast, body, accent, track) as (r, g, b) → BGRA premultiplied."""
    src = array.array('I'); src.frombytes(raw)
    out = array.array('I', bytes(len(raw)))
    cache = {0: 0}
    (cr, cg, cb), (br, bg, bb), (ar, ag, ab), (tr, tg, tb) = cols
    for i, v in enumerate(src):
        o = cache.get(v)
        if o is None:
            w0, w1, w2, a = v & 255, (v >> 8) & 255, (v >> 16) & 255, v >> 24
            wt = max(0, a - w0 - w1 - w2)
            r = min(a, (cr * w0 + br * w1 + ar * w2 + tr * wt + 127) // 255)
            g = min(a, (cg * w0 + bg * w1 + ag * w2 + tg * wt + 127) // 255)
            b = min(a, (cb * w0 + bb * w1 + ab * w2 + tb * wt + 127) // 255)
            o = cache[v] = b | (g << 8) | (r << 16) | (a << 24)
        out[i] = o
    return out.tobytes()


def _xcursor(images):
    """images: [(size px, raw BGRA bytes, hot x, hot y, delay ms)] → Xcursor file bytes."""
    n = len(images); pos = 16 + 12 * n; toc, chunks = [], []
    for px, pix, hx, hy, delay in images:
        chunk = struct.pack('<IIIIIIIII', 36, 0xfffd0002, px, 1, px, px, hx, hy, delay) + pix
        toc.append(struct.pack('<III', 0xfffd0002, px, pos)); pos += len(chunk); chunks.append(chunk)
    return struct.pack('<4sIII', b'Xcur', 16, 0x10000, n) + b''.join(toc) + b''.join(chunks)


def make(template_dir, data_dir, mode, accent, body, shape=None, busy=None, label=''):
    """Writes the pointer theme and returns {"cursor": id, "pointer": {"shape", "busy"}, "path": folder}."""
    t = Path(template_dir)
    spec = json.loads((t / 'pointers.json').read_text())
    if spec.get('format') != FORMAT:
        raise ValueError(f'unknown pointer template format {spec.get("format")!r}')
    shape = shape if shape in spec['shapes'] else spec['default']['shape']
    busy = busy if busy in spec['busy'] else spec['default']['busy']
    cols = (_rgb(spec['contrast'][mode]), _rgb(body), _rgb(accent), _rgb(spec['track'][mode]))
    key = f'{spec["theme"]}|{mode}|{accent}|{body}|{shape}|{busy}|{(t / "pointers.bin").stat().st_size}'
    cid = f'{spec["theme"]}-cursor-{hashlib.sha1(key.encode()).hexdigest()[:8]}'
    icons = Path(data_dir) / 'icons'; d = icons / cid
    if not (d / 'index.theme').is_file():
        blob = zlib.decompress((t / 'pointers.bin').read_bytes())
        tmp = icons / f'.{cid}.new'; shutil.rmtree(tmp, ignore_errors=True); (tmp / 'cursors').mkdir(parents=True)
        for name, p in spec['pointers'].items():
            vs = p['variants']
            imgs = vs.get('-') or vs.get(shape) or vs.get(busy) or vs.get(f'{shape}+{busy}')
            if imgs is None:
                raise ValueError(f'template has no {name} for {shape}/{busy}')
            frames = [(px, _paint(blob[at:at + px * px * 4], cols), hx, hy, delay) for px, hx, hy, delay, at in imgs]
            (tmp / 'cursors' / name).write_bytes(_xcursor(frames))
            for a in p['aliases']:
                os.symlink(name, tmp / 'cursors' / a)
        nm = f'{spec["name"]}{" – " + label if label else ""} ({mode.title()})'
        (tmp / 'index.theme').write_text(f'[Icon Theme]\nName={nm}\nComment=Made by the Avola colour-maker\nInherits=breeze_cursors\n')
        (tmp / 'cursor.theme').write_text(f'[Icon Theme]\nName={nm}\nInherits={cid}\n')
        shutil.rmtree(d, ignore_errors=True); tmp.rename(d)
    for old in icons.glob(f'{spec["theme"]}-cursor-*'):        # keep only the current one (and nothing half-written)
        if old.name != cid and old.is_dir() and len(old.name) == len(cid):
            shutil.rmtree(old, ignore_errors=True)
    return {'cursor': cid, 'pointer': {'shape': shape, 'busy': busy}, 'path': str(d)}

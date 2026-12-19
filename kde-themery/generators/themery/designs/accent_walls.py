"""Accent wallpapers (Markus 19 Dec 2026): one design = a neutral base picture + a grey "accent layer".

The shell's wallpaper plugin (Avola Desktop) colours the layer with KDE's accent colour live and adds it to the base:
    picture = base + accent × layer                      (layer 0 … 1 per pixel; the base is already darkened there)
so one set of files fits every accent. KDE's own picture wallpaper shows the base alone (a calm, colourless picture).

draw(kind, mode, w, h) -> (base BGR uint8, layer grey uint8, watch dict)
watch: where the plugin draws the watch – centre (px), radius R (px; hands and hour stars are measured in R),
       and whether the hour stars are on by default.

Kinds: shockwave (Supernova's first design, from designs.wallpaper), eclipse, pulsar.
"""
import math
import os
import subprocess
import tempfile

import cv2
import numpy as np

from . import wallpaper as WP

KINDS = ('shockwave', 'eclipse', 'pulsar')
NAMES = {'shockwave': 'Shockwave', 'eclipse': 'Eclipse', 'pulsar': 'Pulsar'}
SURFACE = {'dark': '#17171A', 'light': '#F4F4F6'}      # Supernova's space (shockwave darkens it itself)


def _hex(c):
    c = c.lstrip('#'); return np.array([int(c[4:6], 16), int(c[2:4], 16), int(c[0:2], 16)], np.float32)


def _focus(w, h):
    return WP.focus(w, h)


def _blur(m, s):
    """a normalised soft glow of mask m (peak 1), drawn at quarter size for wide blurs"""
    if s >= 12:
        small = cv2.resize(m, (max(1, m.shape[1] // 4), max(1, m.shape[0] // 4)), interpolation=cv2.INTER_AREA)
        g = cv2.GaussianBlur(small, (0, 0), s / 4)
        g = cv2.resize(g, (m.shape[1], m.shape[0]), interpolation=cv2.INTER_LINEAR)
    else:
        g = cv2.GaussianBlur(m, (0, 0), s)
    mx = float(g.max())
    return g / mx if mx > 0 else g


def _space(w, h, light):
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top, bot = ((np.array([246, 245, 244.]), np.array([236, 234, 232.])) if light
                else (np.array([14, 12, 11.]), np.array([24, 20, 18.])))
    return np.broadcast_to(top * (1 - y) + bot * y, (h, w, 3)).astype(np.float32).copy()


def _stars(img, light, k, seed=3, density=170):
    w, h = img.shape[1], img.shape[0]
    r = np.random.default_rng(seed)
    n = int(density * w * h / (1920 * 1080))
    col = np.array((40, 40, 45) if light else (255, 255, 255), np.float32)
    m = np.zeros((h, w), np.float32)
    for _ in range(n):
        x, y, s = r.random() * w, r.random() * h, r.random()
        a = (.15 + .5 * s) * (.6 if light else 1)
        cv2.circle(m, (int(x), int(y)), max(1, round((1 if s < .85 else 2) * k)), a, -1, cv2.LINE_AA)
    img[:] = img * (1 - m[..., None]) + col * m[..., None]


def _nebula(w, h, cx, cy, seed, strength):
    r = np.random.default_rng(seed); n = np.zeros((h, w), np.float32)
    for sc, amp in ((8, 1), (16, .5), (32, .25)):
        z = r.random((max(2, sc * h // w) + 2, sc + 2)).astype(np.float32)
        n += cv2.resize(z, (w, h), interpolation=cv2.INTER_CUBIC) * amp
    n = (n - n.min()) / (n.max() - n.min()); n = np.clip((n - .45) * 2.2, 0, 1)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot((xx - cx) / w, (yy - cy) / h); m = np.clip(1 - d / .55, 0, 1) ** 1.6
    return cv2.GaussianBlur(n * m, (0, 0), 6 * min(w, h) / 1080) * strength


def _shockwave(mode, w, h):
    light = mode == 'light'

    def render(acc):
        svg = WP.draw('shockwave', SURFACE[mode], acc, light, .55, 10, WP.canvas(w, h))
        with tempfile.TemporaryDirectory() as t:
            src, png = os.path.join(t, 'w.svg'), os.path.join(t, 'w.png')
            open(src, 'w').write(svg)
            subprocess.run(['rsvg-convert', '-w', str(w), '-h', str(h), '-o', png, src], check=True)
            return cv2.imread(png).astype(np.float32)
    black, white = render('#000000'), render('#FFFFFF')
    layer = np.clip((white - black).mean(axis=2) / 255, 0, 1)          # how much of the accent shows, pixel by pixel
    base = black                                                       # = the picture with a black accent
    cx, cy = _focus(w, h); k = min(w, h) / 1080
    return base, layer, dict(cx=cx, cy=cy, r=300 * k, stars=True)


def _eclipse(mode, w, h):
    light = mode == 'light'; k = min(w, h) / 1080
    b = _space(w, h, light); _stars(b, light, k)
    cx, cy = (w * .62, h * .45) if w >= h else (w * .5, h * .40)
    R = 250 * k
    L = np.zeros((h, w), np.float32)
    ring = np.zeros((h, w), np.float32); cv2.circle(ring, (int(cx), int(cy)), int(R + 2 * k), 1, max(2, round(3 * k)), cv2.LINE_AA)
    L = np.maximum(L, ring * .95); L = np.maximum(L, _blur(ring, 10 * k) * .75); L = np.maximum(L, _blur(ring, 45 * k) * .4)
    L = np.maximum(L, _nebula(w, h, cx, cy, 7, .14))
    disk = np.zeros((h, w), np.float32); cv2.circle(disk, (int(cx), int(cy)), int(R), 1, -1, cv2.LINE_AA)
    planet = np.array([226, 224, 222.] if light else [10, 9, 8.], np.float32)
    b = b * (1 - disk[..., None]) + planet * disk[..., None]; L = L * (1 - disk * .97)
    bead = np.zeros((h, w), np.float32)
    cv2.circle(bead, (int(cx - R * .7), int(cy - R * .72)), max(2, round(4 * k)), 1, -1, cv2.LINE_AA)
    L = np.maximum(L, np.minimum(1, bead + _blur(bead, 10 * k) * .75))
    return b, np.clip(L, 0, 1), dict(cx=cx, cy=cy, r=R * .78, stars=False)


def _pulsar(mode, w, h):
    light = mode == 'light'; k = min(w, h) / 1080
    b = _space(w, h, light); _stars(b, light, k)
    cx, cy = w * .5, h * .5
    L = np.zeros((h, w), np.float32); a = math.radians(-28)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fade = np.clip(1 - np.hypot(xx - cx, yy - cy) / (900 * k), 0, 1) ** 1.5
    for s in (1, -1):
        beam = np.zeros((h, w), np.float32)
        cv2.line(beam, (int(cx), int(cy)), (int(cx + s * math.cos(a) * 1300 * k), int(cy + s * math.sin(a) * 1300 * k)),
                 1, max(1, round(2 * k)), cv2.LINE_AA)
        L = np.maximum(L, (beam * .9 + _blur(beam, 10 * k) * .45) * fade)
    for rr in (120, 240, 380):
        ring = np.zeros((h, w), np.float32); cv2.circle(ring, (int(cx), int(cy)), int(rr * k), 1, max(1, round(k)), cv2.LINE_AA)
        L = np.maximum(L, ring * (.5 - rr / 1000))
    core = np.zeros((h, w), np.float32); cv2.circle(core, (int(cx), int(cy)), max(3, round(7 * k)), 1, -1, cv2.LINE_AA)
    L = np.maximum(L, np.minimum(1, core + _blur(core, 45 * k) * .7))
    L = np.maximum(L, _nebula(w, h, cx, cy, 23, .15))
    return b, np.clip(L, 0, 1), dict(cx=cx, cy=cy, r=300 * k, stars=True)


def draw(kind, mode, w, h):
    base, layer, watch = {'shockwave': _shockwave, 'eclipse': _eclipse, 'pulsar': _pulsar}[kind](mode, w, h)
    if kind != 'shockwave':
        base = base * (1 - layer[..., None])                           # darken under the accent, so picture = base + accent × layer
    # a fixed, faint grain against banding (same seed → same picture)
    grain = np.random.default_rng(1).normal(0, .6, (h, w, 1)).astype(np.float32)
    base8 = np.clip(base + grain + .5, 0, 255).astype(np.uint8)
    layer8 = np.clip(layer * 255 + .5, 0, 255).astype(np.uint8)
    return base8, layer8, {k: (round(v, 1) if isinstance(v, float) else v) for k, v in watch.items()}


def compose(base8, layer8, accent):
    """what the plugin shows – for previews"""
    L = layer8.astype(np.float32)[..., None] / 255
    return np.clip(base8.astype(np.float32) + _hex(accent) * L, 0, 255).astype(np.uint8)

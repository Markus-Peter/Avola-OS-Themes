"""Midgard's living wallpapers (Markus 20 Dec 2026) – accent-layer-1 + watch + motion-1.

Each scene is a painting in fractions of the screen (k = short side / 1080), drawn as numpy float pictures (BGR 0…255).
The accent goes in linearly (alpha-over with fixed alphas, or added light), so drawing once with the accent black and
once with half-white gives the base and the grey accent layer exactly:  picture = base + accent × layer.

Dark mode = the scene at night, light mode = the same place by day (Markus 20:40).

layers(kind, mode, w, h) -> (base BGR uint8, layer grey uint8, watch dict, motion RGBA uint8 at quarter size)

Motion (format "motion-1", for the shell's Avola Desktop; still pictures until the shell draws it) – one RGBA picture:
  R  flow amount 0…1  – how far that pixel is pushed by a slowly scrolling noise (aurora curtains, mist, water)
  G  flow direction   – 0…255 = 0…360°, 0 = to the right, 90° = down (picture coordinates)
  B  pulse amount 0…1 – brightness breathing of that pixel (runes, fireflies, stars, glints)
  A  pulse phase 0…1  – where in the breathing cycle that pixel is (neighbours with near values breathe together)
Particles (snow, rain, …) are drawn live from scene.json's list – no pictures.
"""
import math

import cv2
import numpy as np

KINDS = ('stones', 'aurora', 'hills', 'lake', 'rain', 'snow', 'surf', 'meadow', 'waterfall', 'river', 'fog', 'meteors')
NAMES = {'stones': 'Rune circle', 'aurora': 'Aurora over the fjord', 'hills': 'Misty hills', 'lake': 'Firefly lake',
         'rain': 'Rain on the fjord', 'snow': 'Snow in the birches', 'surf': 'Sea cliffs', 'meadow': 'Midsummer meadow',
         'waterfall': 'Waterfall', 'river': 'Moonlit river', 'fog': 'Dawn fog', 'meteors': 'Ash tree under the stars'}

# Only runes without a right-wing history: never Algiz, Tiwaz, Othala, Sowilo, Hagalaz. Jera left out too
# (drawn small it can look like Sowilo). Used: Fehu, Uruz, Ansuz, Raidō, Kaunan, Gebo, Wunjo.
RUNES = [[[(.3, 0), (.3, 1)], [(.3, .15), (.75, 0)], [(.3, .45), (.75, .3)]],
         [[(.25, 1), (.25, 0), (.75, .3), (.75, 1)]],
         [[(.3, 0), (.3, 1)], [(.3, 0), (.75, .25)], [(.3, .3), (.75, .55)]],
         [[(.3, 0), (.3, 1)], [(.3, 0), (.75, .22), (.3, .45), (.75, 1)]],
         [[(.7, 0), (.3, .5), (.7, 1)]],
         [[(.2, 0), (.8, 1)], [(.8, 0), (.2, 1)]],
         [[(.3, 0), (.3, 1)], [(.3, 0), (.75, .25), (.3, .5)]]]


# ------------------------------------------------------------------ helpers

def hx(h):
    h = h.lstrip('#'); return np.array([int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)], np.float32)


class Canvas:
    def __init__(self, w, h, acc):
        self.w, self.h, self.k = w, h, min(w, h) / 1080
        self.acc = hx(acc)
        self.yy, self.xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.img = np.zeros((h, w, 3), np.float32)
        self.flow = np.zeros((h, w), np.float32); self.angle = np.zeros((h, w), np.float32)
        self.pulse = np.zeros((h, w), np.float32); self.phase = np.zeros((h, w), np.float32)
        self.living = {}                       # per-scene overrides of the motion settings (scene.json "motion")

    # value noise, smooth, 0…1, reproducible
    def noise(self, seed, scales, w=None, h=None):
        w = w or self.w; h = h or self.h
        r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp, tot = 1.0, 0.0
        for s in scales:
            g = r.random((max(2, int(s * h / w) + 2), s + 2)).astype(np.float32)
            out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); tot += amp; amp *= .55
        out /= tot
        return (out - out.min()) / max(1e-6, out.max() - out.min())

    def grad(self, stops, gamma=1.0):
        """vertical gradient through [(pos 0…1, colour)]"""
        t = (np.linspace(0, 1, self.h, dtype=np.float32) ** gamma)
        cols = np.stack([np.interp(t, [p for p, _ in stops], [hx(c)[i] for _, c in stops]) for i in range(3)], -1)
        self.img[:] = cols[:, None, :]

    def blur(self, m, s):
        if s >= 10:
            sm = cv2.resize(m, (max(1, self.w // 4), max(1, self.h // 4)), interpolation=cv2.INTER_AREA)
            return cv2.resize(cv2.GaussianBlur(sm, (0, 0), s / 4), (self.w, self.h), interpolation=cv2.INTER_LINEAR)
        return cv2.GaussianBlur(m, (0, 0), max(.3, s))

    def glow(self, cx, cy, rx, ry, col, a):
        d = ((self.xx - cx) / rx) ** 2 + ((self.yy - cy) / ry) ** 2
        self.img += col * (a * np.exp(-d))[..., None]

    def over(self, m, col):
        """alpha-over of a solid colour with mask m (0…1)"""
        self.img *= (1 - m)[..., None]; self.img += col * m[..., None]

    def ridge(self, seed, base, amp, freq=2.0, rough=.0):
        x = np.linspace(0, 1, self.w, dtype=np.float32); r = np.random.default_rng(seed)
        y = np.full(self.w, base, np.float32)
        for k in range(1, 7):
            y += amp / k * np.sin(2 * np.pi * (freq * k * x * self.w / self.h * 9 / 16 + r.random())) * (.8 + .4 * r.random())
        if rough:
            y += rough * (self.noise(seed + 99, (60, 120, 240), self.w, 2)[0] - .5)
        return y

    def peaks(self, seed, base, height, n, rough=6.0):
        r = np.random.default_rng(seed); x = np.arange(self.w, dtype=np.float32); y = np.full(self.w, base, np.float32)
        n = max(3, int(n * self.w / self.h * 9 / 16))
        for px in np.sort(r.random(n)) * self.w:
            hh = height * (.4 + .6 * r.random()); sl = hh * (1.2 + .9 * r.random())
            y = np.minimum(y, base - hh + np.abs(x - px) / sl * hh)
        return y + rough * self.k * (self.noise(seed + 7, (50, 100, 200), self.w, 2)[0] - .5)

    def below(self, y, soft=1.5):
        return np.clip((self.yy - y[None, :]) / (soft * self.k) + .5, 0, 1)

    def stars(self, seed, n, maxy, bright=210, pulse=True):
        r = np.random.default_rng(seed); n = int(n * self.w * self.h / (1920 * 1080))
        m = np.zeros((self.h, self.w), np.float32); ph = np.zeros((self.h, self.w), np.float32)
        for _ in range(n):
            x, y = int(r.random() * self.w), int(r.random() * maxy)
            v = r.random() ** 3; rad = max(1, int(round((.6 + v) * self.k)))
            cv2.circle(m, (x, y), rad, float(.25 + .75 * v), -1, cv2.LINE_AA)
            if pulse and v > .2:
                cv2.circle(ph, (x, y), rad + 1, float(r.random()), -1)
        self.img += (m * bright)[..., None] * np.array([1, 1, 1.03], np.float32)
        if pulse:
            self.pulse = np.maximum(self.pulse, m * .6); self.phase = np.where(ph > 0, ph, self.phase)
        return m

    def reflect(self, wy, amp, seed, tint, mix=.55, shimmer=.35, mirror_pulse=False):
        wy = int(wy); h = self.h - wy
        if mirror_pulse:                                                  # lights that breathe above breathe in the water too
            sp = self.pulse[max(0, wy - h):wy][::-1]; sph = self.phase[max(0, wy - h):wy][::-1]
            n0 = sp.shape[0]; pm = self.pulse[wy:wy + n0]; take = sp * .8 > pm
            self.pulse[wy:wy + n0] = np.where(take, sp * .8, pm); self.phase[wy:wy + n0] = np.where(take, sph, self.phase[wy:wy + n0])
        src = self.img[max(0, wy - h):wy][::-1].copy()
        if src.shape[0] < h:
            src = np.concatenate([src, np.repeat(src[-1:], h - src.shape[0], 0)], 0)
        n = self.noise(seed, (30, 60, 120, 240))
        sh = (n[wy:] - .5) * amp * self.k * (.3 + .7 * np.linspace(0, 1, h, dtype=np.float32)[:, None])
        mx = (self.xx[wy:] + sh).astype(np.float32); my = (self.yy[:h]).astype(np.float32)
        src = cv2.remap(src, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        self.img[wy:] = src * mix + hx(tint) * (1 - mix)
        self.flow[wy:] = np.maximum(self.flow[wy:], shimmer); self.angle[wy:] = 0.0      # water shimmers sideways

    def rune(self, x, y, s, k, v=1.0):
        m = np.zeros((self.h, self.w), np.float32); t = max(2, int(round(s / 8)))
        for line in RUNES[k % len(RUNES)]:
            p = np.array([[(x + (u - .5) * s * .8) * 8, (y + (w - .5) * s) * 8] for u, w in line], np.int32)
            cv2.polylines(m, [p], False, 1.0, t, cv2.LINE_AA, 3)
        return m * v

    def flakes(self, seed, n, maxr, a):
        r = np.random.default_rng(seed); n = int(n * self.w * self.h / (1920 * 1080)); m = np.zeros((self.h, self.w), np.float32)
        for _ in range(n):
            x, y = r.random() * self.w, r.random() * self.h; s = (r.random() ** 2 * maxr + .6) * self.k
            cv2.circle(m, (int(x * 8), int(y * 8)), max(4, int(s * 8)), float(.5 + .5 * r.random()), -1, cv2.LINE_AA, 3)
        return m * a


# ------------------------------------------------------------------ scenes

def stones(c, night):
    """Rune circle in deep snow. Night: aurora in the accent, runes glowing one after another. Day: bright winter
    morning, the runes carved and painted in the accent."""
    w, h, k, yy, xx = c.w, c.h, c.k, c.yy, c.xx
    if night:
        c.grad([(0, '#050911'), (.45, '#0D1824'), (.7, '#1A2834'), (1, '#1A2834')], .9)
        c.stars(31, 650, h * .55, 215)
        # aurora curtains, behind everything, in the accent
        n = c.noise(220, (2, 4, 8)); curve = h * .26 + h * .07 * np.sin(xx / w * 2 * np.pi * .9 + 1.2) + h * .05 * (n - .5) * 2
        rays = cv2.resize(cv2.resize(c.noise(221, (60, 120, 240)) * .6 + .4, (w, 4), interpolation=cv2.INTER_AREA), (w, h))
        up = np.clip((curve - yy) / (h * .19), 0, 1); band = np.exp(-((yy - curve) / (h * .032)) ** 2); tail = np.exp(-up * 2.4) * (yy < curve)
        aur = (band * .85 + tail * .5) * rays * (.55 + .45 * c.noise(222, (3, 6)))
        c.img += c.acc * (aur * .85)[..., None] + hx('#7A5FA8') * (np.clip(up - .45, 0, 1) * tail * rays * .25)[..., None]
        c.flow = np.maximum(c.flow, np.clip(aur * .7, 0, 1)); c.angle = np.where(aur > .05, 0.0, c.angle)    # Markus 22:15: a bit more, in big soft waves
        wave = (xx / w * 1.6 + c.noise(224, (2, 4)) * .4) % 1.0                             # slow light waves along the curtain
        c.pulse = np.maximum(c.pulse, np.clip(aur * 1.2, 0, 1) * .6); c.phase = np.where(aur > .05, wave, c.phase)
        c.glow(w * .17, h * .16, 150 * k, 150 * k, hx('#A8B4BE'), .28)
        cv2.circle(c.img, (int(w * .17), int(h * .16)), int(26 * k), (222, 228, 232), -1, cv2.LINE_AA)
        far, mid, snow = '#2A3642', '#6E7D8B', '#7F8E9B'
    else:
        c.grad([(0, '#5E8FC4'), (.5, '#A9C8E2'), (.62, '#D9E6EF'), (1, '#D9E6EF')], 1.0)
        c.glow(w * .78, h * .5, 520 * k, 300 * k, hx('#FFF4DC'), .55)                       # low winter sun
        c.glow(w * .78, h * .5, 120 * k, 120 * k, hx('#FFFFFF'), .9)
        c.glow(w * .78, h * .5, 400 * k, 220 * k, c.acc, .10)                               # its warmth takes the accent
        far, mid, snow = '#8EA3B8', '#DCE5EE', '#EEF3F8'
    c.over(c.below(c.ridge(200, h * .58, 22 * k, 1.5)), hx(far))
    hill = c.ridge(201, h * .66, 30 * k, 1.2); c.over(c.below(hill, 2), hx(mid))
    # the circle
    cx, cy, rx, ry = w / 2, h * .715, min(w * .27, h * .46), h * .065
    stones_ = [(cx + rx * math.cos(a), cy + ry * math.sin(a), math.sin(a), i)
               for i, a in enumerate(math.pi * 2 * i / 12 + math.pi / 12 for i in range(12))]
    rr = np.random.default_rng(3); runes = np.zeros((h, w), np.float32); phase = np.zeros((h, w), np.float32)
    seq = [0]
    stone_col = hx('#59636B') if night else hx('#8C949A')

    def stone(x, base, sw, sh, shade):
        col = stone_col * shade
        p = np.array([[x - sw / 2, base], [x - sw / 2 + 3 * k, base - sh], [x + sw / 2 - 2 * k, base - sh - 3 * k], [x + sw / 2, base]]) * 8
        cv2.fillConvexPoly(c.img, p.astype(np.int32), col.tolist(), cv2.LINE_AA, 3)
        side = np.array([[x + sw * .15, base], [x + sw * .15, base - sh], [x + sw / 2 - 2 * k, base - sh - 3 * k], [x + sw / 2, base]]) * 8
        cv2.fillConvexPoly(c.img, side.astype(np.int32), (col * (.78 if night else .86)).tolist(), cv2.LINE_AA, 3)
        cap = np.array([[x - sw / 2 + 1 * k, base - sh + 2 * k], [x - sw / 2 + 4 * k, base - sh - 6 * k], [x + sw / 2 - 3 * k, base - sh - 9 * k], [x + sw / 2, base - sh + 3 * k]]) * 8
        cv2.fillConvexPoly(c.img, cap.astype(np.int32), (hx('#E4EAF0') if night else hx('#FBFDFF')).tolist(), cv2.LINE_AA, 3)

    def carve(x, y, s, idx, v=1.0):
        m = c.rune(x, y, s, idx, v); seq[0] += 1
        ph = (seq[0] * .137) % 1.0                                          # each rune its own moment
        nonlocal_runes(m, ph)

    def nonlocal_runes(m, ph):
        np.maximum(runes, m, out=runes); phase[m > .05] = ph
        if night:
            core = hx('#FFFFFF') * .45 + c.acc * .55
        else:
            core = c.acc * .85 + hx('#2A2F33') * .15 * 0
        c.over(m * (1.0 if night else .85), core)

    def draw_one(x, base, depth, i):
        sc = (.75 + .35 * (depth + 1) / 2) * k; sw = 48 * sc; sh = (120 + 20 * rr.random()) * sc
        shade = .55 + .45 * (depth + 1) / 2 if night else .8 + .2 * (depth + 1) / 2
        if i % 3 == 0 and depth > -.2:
            stone(x - sw * .8, base, sw, sh * 1.25, shade); stone(x + sw * .8, base, sw, sh * 1.25, shade)
            lin = np.array([[x - sw * 1.4, base - sh * 1.25 - 18 * sc], [x + sw * 1.4, base - sh * 1.25 - 18 * sc],
                            [x + sw * 1.4, base - sh * 1.25 + 2 * sc], [x - sw * 1.4, base - sh * 1.25 + 2 * sc]]) * 8
            cv2.fillConvexPoly(c.img, lin.astype(np.int32), (stone_col * shade).tolist(), cv2.LINE_AA, 3)
            cap = np.array([[x - sw * 1.4, base - sh * 1.25 - 25 * sc], [x + sw * 1.4, base - sh * 1.25 - 25 * sc],
                            [x + sw * 1.4, base - sh * 1.25 - 16 * sc], [x - sw * 1.4, base - sh * 1.25 - 16 * sc]]) * 8
            cv2.fillConvexPoly(c.img, cap.astype(np.int32), (hx('#E4EAF0') if night else hx('#FBFDFF')).tolist(), cv2.LINE_AA, 3)
            if depth > 0:
                carve(x - sw * .8, base - sh * .7, 30 * sc, i); carve(x + sw * .8, base - sh * .7, 30 * sc, i + 3)
        else:
            stone(x, base, sw, sh, shade)
            if depth > -.6:
                carve(x, base - sh * .55, 28 * sc, i, .6 + .4 * (depth + 1) / 2)

    for st in sorted([s for s in stones_ if s[2] < 0], key=lambda s: s[2]):
        draw_one(*st)
    stone(cx, cy, 64 * k, 215 * k, 1.0 if night else 1.0)
    carve(cx, cy - 130 * k, 44 * k, 1); carve(cx, cy - 75 * k, 38 * k, 5)
    for st in sorted([s for s in stones_ if s[2] >= 0], key=lambda s: s[2]):
        draw_one(*st)
    if night:
        halo = c.blur(runes, 7 * k); c.img += c.acc * np.clip(halo * 1.6, 0, 1)[..., None] * .9
    c.pulse = np.maximum(c.pulse, np.clip(runes + c.blur(runes, 6 * k) * 2, 0, 1) * (1.0 if night else .25))
    c.phase = np.where(c.blur((runes > .05).astype(np.float32), 5 * k) > .02, c.blur(phase, 2 * k) / np.maximum(c.blur((phase > 0).astype(np.float32), 2 * k), 1e-3), c.phase)
    # foreground snow
    fl = np.full(w, cy + 40 * k, np.float32) + 16 * k * np.sin(np.linspace(0, 6, w, dtype=np.float32))
    c.over(c.below(fl, 8), hx(snow))
    if night:
        c.img += c.acc * (np.exp(-((yy - fl[None, :] - 30 * k) / (60 * k)) ** 2) * .12)[..., None]
        c.img *= (1 - np.clip((yy - fl[None, :]) / (300 * k), 0, 1) * .45)[..., None]
    else:
        sp = c.noise(230, (300, 600)); spark = np.clip((sp - .93) * 14, 0, 1) * (yy > fl[None, :])          # snow glitter
        c.img += (spark * 60)[..., None]; c.pulse = np.maximum(c.pulse, spark * .8)
        c.phase = np.where(spark > 0, c.noise(231, (80, 160)), c.phase)
        c.img *= (1 - np.clip((yy - fl[None, :]) / (500 * k), 0, 1) * .12)[..., None]
    # Markus 21:05: the watch above the great stone, in the dark sky between the aurora and the hills; runes and snow way slower
    watch = dict(cx=cx, cy=h * .405, r=92 * k, stars=False)
    c.living = dict(flow=dict(amp_px=10.0, scale_px=700, speed_px=6.0), pulse=dict(rate_hz=0.105, depth=.45))
    parts = [dict(kind='snow', density=.45 if night else .25, size=[.6, 3.0], speed=[25, 65], sway=30, colour='#F2F5F8')]
    return watch, parts


def aurora(c, night):
    """A fjord. Night: aurora in the accent over the mountains, mirrored in the water, cabins with lit windows.
    Day: blue fjord, the cabins' walls painted in the accent."""
    w, h, k, yy, xx = c.w, c.h, c.k, c.yy, c.xx
    if night:
        c.grad([(0, '#03070D'), (.5, '#0B1620'), (.66, '#16303A'), (1, '#16303A')], .9)
        c.stars(11, 520, h * .6, 205)
        n = c.noise(20, (2, 4, 8)); curve = h * .31 + h * .085 * np.sin(xx / w * 2 * np.pi * 1.05 + .6) + h * .055 * (n - .5) * 2
        rays = cv2.resize(cv2.resize(c.noise(21, (80, 160, 320)) * .6 + .4, (w, 4), interpolation=cv2.INTER_AREA), (w, h))
        up = np.clip((curve - yy) / (h * .21), 0, 1); band = np.exp(-((yy - curve) / (h * .035)) ** 2); tail = np.exp(-up * 2.6) * (yy < curve)
        aur = (band * .9 + tail * .55) * rays * (.55 + .45 * c.noise(23, (3, 6)))
        aur2 = np.exp(-((yy - curve + h * .065) / (h * .055)) ** 2) * .22 * rays
        A = aur + aur2
        c.img += c.acc * (A * .85)[..., None] + hx('#8A62B8') * (np.clip(up - .4, 0, 1) * tail * rays * .3)[..., None]
        c.flow = np.maximum(c.flow, np.clip(A * .25, 0, 1)); c.angle = np.where(A > .05, 0.0, c.angle)       # Markus 22:07: very slight
        wave = (xx / w * 1.6 + c.noise(25, (2, 4)) * .4) % 1.0
        c.pulse = np.maximum(c.pulse, np.clip(A * 1.2, 0, 1) * .6); c.phase = np.where(A > .05, wave, c.phase)
        cols = ('#0F1C23', '#0A141B', '#060D12')
    else:
        c.grad([(0, '#4F86BE'), (.45, '#9CC2E0'), (.62, '#D6E6F0'), (1, '#D6E6F0')], 1.0)
        cl = np.clip(c.noise(24, (3, 6, 12, 24)) * 2 - .9, 0, 1) * np.exp(-((yy - h * .25) / (h * .14)) ** 2)
        c.img = c.img * (1 - cl[..., None] * .7) + hx('#FFFFFF') * (cl * .7)[..., None]
        c.flow = np.maximum(c.flow, cl * .6); c.angle = np.where(cl > .05, 0.0, c.angle)
        cols = ('#7D93A6', '#5E7487', '#43566A')
    snowline = '#DDE6EE' if not night else '#55636E'
    p1 = c.peaks(5, h * .64, 300 * k, 7); c.over(c.below(p1, 1.5), hx(cols[0]))
    sl = h * .5 + 26 * k * (c.noise(6, (12, 24, 48)) - .5) * 2                # snow above a ragged snow line
    snowcap = c.below(p1, 1.5) * np.clip((sl - yy) / (6 * k), 0, 1)
    c.over(snowcap * (.85 if not night else .3), hx(snowline))
    p2 = c.peaks(6, h * .655, 150 * k, 10); c.over(c.below(p2, 1.5), hx(cols[1]))
    # cabins on the near shore, walls in the accent
    shore = h * .655
    r = np.random.default_rng(40); win = np.zeros((h, w), np.float32)
    for i in range(5):
        x = w * (.12 + .07 * i + .02 * r.random()) if i < 3 else w * (.7 + .06 * (i - 3)); bw = (26 + 10 * r.random()) * k; bh = bw * .6
        y0 = shore - 2 * k
        wall = np.array([[x - bw / 2, y0], [x - bw / 2, y0 - bh], [x + bw / 2, y0 - bh], [x + bw / 2, y0]]) * 8
        m = np.zeros((h, w), np.float32); cv2.fillConvexPoly(m, wall.astype(np.int32), 1.0, cv2.LINE_AA, 3)
        c.over(m * (.75 if night else .95), c.acc * (.35 if night else .85) + hx('#1A1A1A') * (.0))
        roof = np.array([[x - bw * .62, y0 - bh], [x, y0 - bh - bw * .42], [x + bw * .62, y0 - bh]]) * 8
        cv2.fillConvexPoly(c.img, roof.astype(np.int32), (hx('#14181B') if night else hx('#3A3F44')).tolist(), cv2.LINE_AA, 3)
        if night:
            wm = np.zeros((h, w), np.float32)
            cv2.rectangle(wm, (int(x - bw * .18), int(y0 - bh * .7)), (int(x + bw * .02), int(y0 - bh * .35)), 1.0, -1)
            win = np.maximum(win, wm)
    if night:
        c.over(win, hx('#FFD9A0')); c.img += hx('#FFC880') * c.blur(win, 6 * k)[..., None] * 1.2
        c.pulse = np.maximum(c.pulse, c.blur(win, 3 * k) * .35); c.phase = np.where(win > 0, .3, c.phase)
    c.reflect(shore + 4 * k, 12, 14, '#05090C' if night else '#5C7C92', .55 if night else .6, shimmer=.6, mirror_pulse=night)
    if night:                                                            # the cabins' lights in the water (Markus 22:07)
        st = cv2.resize(c.blur(win, 3 * k)[:int(shore)].max(axis=0)[None, :], (w, 1)); st = c.blur(np.repeat(st, 8, 0), 3 * k)[:1]
        st = np.clip(st / max(st.max(), 1e-3), 0, 1); st = np.repeat(st, h - int(shore), 0)
        streak = np.zeros((h, w), np.float32); streak[int(shore):] = st * np.exp(-np.linspace(0, 3.0, h - int(shore), dtype=np.float32))[:, None]
        streak *= .55 + .45 * c.noise(26, (40, 80, 160))
        c.img += (hx('#FFC880') * .7 + c.acc * .3) * np.clip(streak, 0, 1)[..., None] * .6
        sw = c.blur(np.clip(streak * 3, 0, 1), 5 * k)
        c.flow = np.maximum(c.flow, sw * .7); c.pulse = np.maximum(c.pulse, np.clip(streak, 0, 1) * .4); c.phase = np.where(streak > .02, c.noise(27, (60, 120)), c.phase)
    if not night:                                                        # light on the water, slightly in the accent
        gl = np.clip(c.noise(15, (40, 80, 160)) - .7, 0, 1) * 3 * (yy > shore + 10 * k) * np.exp(-((xx - w * .62) / (w * .2)) ** 2)
        c.img += (hx('#FFFFFF') * .6 + c.acc * .4) * (np.clip(gl, 0, 1) * .45)[..., None]
        c.pulse = np.maximum(c.pulse, np.clip(gl, 0, 1) * .6); c.phase = np.where(gl > .02, c.noise(16, (100, 200)), c.phase)
    watch = dict(cx=w * .5, cy=h * .14, r=95 * k, stars=False) if night else dict(cx=w * .82, cy=h * .16, r=105 * k, stars=False)
    c.living = dict(pulse=dict(rate_hz=.15))
    return watch, []


def hills(c, night):
    """Today's Midgard, alive: layered hills with mist between them. Night: under the moon, its halo in the accent.
    Day: morning sun, the mist lit in the accent."""
    w, h, k, yy, xx = c.w, c.h, c.k, c.yy, c.xx
    if night:
        c.grad([(0, '#070B0A'), (.6, '#16201C'), (1, '#1B2420')], .9); c.stars(9, 300, h * .42, 170)
        mx, my = w * .66, h * .28
        c.glow(mx, my, 260 * k, 260 * k, hx('#9FB59A'), .25); c.glow(mx, my, 230 * k, 230 * k, c.acc, .22)
        cv2.circle(c.img, (int(mx * 8), int(my * 8)), int(44 * k * 8), (222, 228, 226), -1, cv2.LINE_AA, 3)
        cols = ['#2E3D35', '#25322B', '#1B2620', '#131C17', '#0B110E']; mist_c = hx('#A9B8AE'); ma = .07
    else:
        c.grad([(0, '#7FA6C9'), (.55, '#D7E3E6'), (1, '#E8EEE8')], 1.0)
        mx, my = w * .3, h * .3
        c.glow(mx, my, 420 * k, 300 * k, hx('#FFF2D6'), .6); c.glow(mx, my, 110 * k, 110 * k, hx('#FFFFFF'), .9)
        cols = ['#9FB3A6', '#86A08F', '#6C8876', '#526E5C', '#3C5545']; mist_c = hx('#FFFFFF'); ma = .22
    mists = np.zeros((h, w), np.float32)
    for i, col in enumerate(cols):
        y = c.ridge(60 + i, h * (.44 + i * .085), (30 - 3 * i) * k, 2 + i * .5); c.over(c.below(y, 2), hx(col))
        if i < 4:
            band = np.exp(-((yy - (y[None, :] + 14 * k)) / ((26 + 8 * i) * k)) ** 2) * np.clip(c.noise(70 + i, (2, 4, 8)) * 1.4 - .3, 0, 1)
            c.img += (mist_c * ma + c.acc * (.04 if night else .07))[None, None, :] * band[..., None]
            mists = np.maximum(mists, band)
    c.flow = np.maximum(c.flow, np.clip(mists * 2.5, 0, 1)); c.angle = np.where(mists > .03, 0.0, c.angle)
    c.pulse = np.maximum(c.pulse, np.clip(mists * 2, 0, 1) * .5); c.phase = np.where(mists > .03, c.noise(52, (2, 4)), c.phase)
    c.living = dict(flow=dict(amp_px=26.0, scale_px=700, speed_px=6.0), pulse=dict(rate_hz=.06))   # 22:21: slower again   # Markus 22:07: it must move
    watch = dict(cx=w * .3, cy=h * .22, r=105 * k, stars=False) if night else dict(cx=w * .72, cy=h * .2, r=105 * k, stars=False)
    return watch, []


def lake(c, night):
    """A forest lake. Night: fireflies glowing in the accent over the water. Day: dawn, water lilies in the accent."""
    w, h, k, yy, xx = c.w, c.h, c.k, c.yy, c.xx
    shore = h * .58
    if night:
        c.grad([(0, '#05080A'), (.55, '#121C19'), (.58, '#1C2B27'), (1, '#1C2B27')], 1.2); c.stars(4, 220, h * .4, 150)
        c.glow(w * .25, h * .22, 220 * k, 220 * k, hx('#7F8C7A'), .22)
        c.glow(w * .5, shore, w * .7, 160 * k, hx('#2F4A44'), .9)                 # the last light behind the trees
        tree = hx('#0B120E'); far = hx('#14201B')
    else:
        c.grad([(0, '#8BAAC4'), (.5, '#E9D8C2'), (.58, '#F1E3CF'), (1, '#F1E3CF')], 1.0)
        c.glow(w * .6, shore, 500 * k, 200 * k, hx('#FFE2B8'), .6)
        tree = hx('#3D5546'); far = hx('#6F8878')
    c.over(c.below(c.ridge(80, shore - 40 * k, 18 * k, 1.5)), far)
    r = np.random.default_rng(80); x = 0.0
    while x < w:                                                         # spruce line
        th = (60 + r.random() * 120) * k; tw = th * (.22 + .08 * r.random())
        for lvl in range(4):
            yb = shore - th * lvl * .22; ww = tw * (1 - lvl * .2)
            pts = np.array([[x - ww, yb], [x, yb - th * .45], [x + ww, yb]]) * 8
            cv2.fillConvexPoly(c.img, pts.astype(np.int32), (tree * (.9 + .2 * r.random())).tolist(), cv2.LINE_AA, 3)
        x += tw * (1.1 + r.random())
    c.img[int(shore):] = hx('#0A1110') if night else hx('#C9D6D2')
    c.reflect(shore, 8, 81, '#0A1513' if night else '#9DB4B4', .6 if night else .55)
    if night:
        ff = np.zeros((h, w), np.float32); ph = np.zeros((h, w), np.float32)
        for i in range(int(55 * w / h * 9 / 16)):
            fx, fy = r.random() * w, shore - 120 * k + r.random() * (h - shore + 80 * k); s = (r.random() * 1.2 + .8) * k
            g = np.exp(-(((xx - fx) ** 2 + (yy - fy) ** 2) / (s * 7) ** 2))
            ff = np.maximum(ff, g); ph[g > .05] = r.random()
            if fy < h - 2:                                               # its dot in the water
                ry = int(2 * shore - fy)
                if 0 <= ry < h and ry > shore:
                    ff[ry - 1:ry + 2, max(0, int(fx) - 2):int(fx) + 3] = np.maximum(ff[ry - 1:ry + 2, max(0, int(fx) - 2):int(fx) + 3], .3)
        c.img += c.acc * (ff * .75)[..., None] + hx('#FFF1C0') * (np.clip(ff - .6, 0, 1) * 1.2)[..., None] * 120 / 255
        c.pulse = np.maximum(c.pulse, np.clip(ff * 1.5, 0, 1)); c.phase = np.where(ff > .05, ph, c.phase)
        c.flow = np.maximum(c.flow, np.clip(ff * 1.2, 0, 1) * .6); c.angle = np.where(ff > .05, math.pi * 1.5, c.angle)
        watch = dict(cx=w * .7, cy=h * .2, r=100 * k, stars=False)
    else:
        for i in range(int(26 * w / h * 9 / 16)):                       # water lilies
            lx, ly = r.random() * w, shore + (40 + r.random() * (h - shore - 60)) * k / k
            s = (12 + 16 * (ly - shore) / (h - shore)) * k
            cv2.ellipse(c.img, (int(lx * 8), int(ly * 8)), (int(s * 1.6 * 8), int(s * .55 * 8)), 0, 20, 340, hx('#4E6B45').tolist(), -1, cv2.LINE_AA, 3)
            fm = np.zeros((h, w), np.float32)
            for a in range(5):
                ang = a / 5 * math.pi * 2
                cv2.ellipse(fm, (int((lx + math.cos(ang) * s * .35) * 8), int((ly - s * .25 + math.sin(ang) * s * .15) * 8)),
                            (int(s * .35 * 8), int(s * .2 * 8)), math.degrees(ang), 0, 360, 1.0, -1, cv2.LINE_AA, 3)
            c.over(fm, c.acc * .9 + hx('#FFFFFF') * .1)
        watch = dict(cx=w * .2, cy=h * .2, r=100 * k, stars=False)
    return watch, []


def rain(c, night):
    """Rain on the fjord. Night: harbour boathouses with lit windows, their light in the accent on the wet water.
    Day: a grey rainy fjord, the boathouses painted in the accent. The rain itself is drawn live (particles)."""
    w, h, k, yy, xx = c.w, c.h, c.k, c.yy, c.xx
    shore = h * .62
    if night:
        c.grad([(0, '#141C21'), (.55, '#26333A'), (1, '#26333A')], 1.0)
        cols = ('#1C262C', '#151E23'); tint = '#0B1114'
    else:
        c.grad([(0, '#7F8C94'), (.55, '#B4BDC2'), (1, '#B4BDC2')], 1.0)
        cols = ('#8A979F', '#6D7B84'); tint = '#6F7E86'
    cl = c.noise(100, (2, 4, 8, 16)); clouds = np.clip(1 - yy / (h * .55), 0, 1) * cl
    c.img += (hx('#55646A') if night else hx('#E1E6E9')) * (clouds * (.5 if night else .35))[..., None]
    c.flow = np.maximum(c.flow, clouds * .7); c.angle = np.where(clouds > .05, 0.0, c.angle)
    c.over(c.below(c.peaks(101, shore - 10 * k, 230 * k, 6)), hx(cols[0]))
    c.over(c.below(c.peaks(102, shore, 120 * k, 9)), hx(cols[1]))
    # mist in the valleys
    mist = np.exp(-((yy - (shore - 60 * k)) / (55 * k)) ** 2) * np.clip(c.noise(103, (3, 6, 12)) * 1.5 - .3, 0, 1)
    c.img += (hx('#8FA0A8') if night else hx('#DDE3E6')) * (mist * (.25 if night else .4))[..., None]
    c.flow = np.maximum(c.flow, mist)
    # boathouses on stilts at the right
    r = np.random.default_rng(104); win = np.zeros((h, w), np.float32)
    for i in range(4):
        x = w * (.62 + .075 * i) + 10 * k * r.random(); bw = (54 + 18 * r.random()) * k; bh = bw * .55; y0 = shore + 4 * k
        m = np.zeros((h, w), np.float32)
        cv2.fillConvexPoly(m, (np.array([[x - bw / 2, y0], [x - bw / 2, y0 - bh], [x + bw / 2, y0 - bh], [x + bw / 2, y0]]) * 8).astype(np.int32), 1.0, cv2.LINE_AA, 3)
        c.over(m * (.55 if night else .95), c.acc * (.45 if night else .85))
        roof = np.array([[x - bw * .6, y0 - bh], [x, y0 - bh - bw * .38], [x + bw * .6, y0 - bh]]) * 8
        cv2.fillConvexPoly(c.img, roof.astype(np.int32), (hx('#101518') if night else hx('#3B4146')).tolist(), cv2.LINE_AA, 3)
        if night and i != 2:
            wm = np.zeros((h, w), np.float32)
            cv2.rectangle(wm, (int(x - bw * .12), int(y0 - bh * .7)), (int(x + bw * .12), int(y0 - bh * .3)), 1.0, -1); win = np.maximum(win, wm)
    if night:
        c.over(win, hx('#FFD9A0')); c.img += hx('#FFC880') * c.blur(win, 8 * k)[..., None] * 1.3
    c.reflect(shore + 4 * k, 16, 105, tint, .5)
    if night:                                                            # long light streaks on the wet water, in the accent
        st = cv2.resize(c.blur(win, 4 * k)[:int(shore)].max(axis=0)[None, :], (w, 1)); st = c.blur(np.repeat(st, 8, 0), 5 * k)[:1]
        st = np.clip(st / max(st.max(), 1e-3), 0, 1); st = np.repeat(st, h - int(shore), 0)
        streak = np.zeros((h, w), np.float32); streak[int(shore):] = st * np.linspace(1, .25, h - int(shore), dtype=np.float32)[:, None]
        streak *= .6 + .4 * c.noise(106, (40, 80, 160))
        c.img += (c.acc * .75 + hx('#FFB060') * .45) * np.clip(streak, 0, 1)[..., None] * .8          # Markus 22:08: more colour
        c.pulse = np.maximum(c.pulse, np.clip(streak, 0, 1) * .5); c.phase = np.where(streak > .02, c.noise(107, (60, 120)), c.phase)
        sw = c.blur(np.clip(streak * 3, 0, 1), 6 * k) * (yy > shore + 2 * k)          # the light in the water sways slightly (Markus 21:38)
        c.flow = np.maximum(c.flow, sw * .6); c.angle = np.where(sw > .03, 0.0, c.angle)
    # rain rings on the water, breathing
    rings = np.zeros((h, w), np.float32); ph = np.zeros((h, w), np.float32)
    for _ in range(int(70 * w / h * 9 / 16)):
        x, y = r.random() * w, shore + 10 * k + r.random() * (h - shore - 10 * k); s = (3 + 9 * (y - shore) / (h - shore)) * k
        m = np.zeros((h, w), np.float32); cv2.ellipse(m, (int(x * 8), int(y * 8)), (int(s * 8), int(s * .3 * 8)), 0, 0, 360, .6, max(1, int(k)), cv2.LINE_AA, 3)
        rings = np.maximum(rings, m); ph[m > .05] = r.random()
    c.img += (hx('#9AABB3') if night else hx('#E8EDEF')) * (rings * .35)[..., None]
    c.pulse = np.maximum(c.pulse, rings); c.phase = np.where(rings > .05, ph, c.phase)
    watch = dict(cx=w * .3, cy=h * .24, r=100 * k, stars=False)
    c.living = dict(flow=dict(speed_px=4.0), pulse=dict(rate_hz=0.15))          # Markus 21:45: all slower, like the snow
    parts = [dict(kind='rain', density=.42 if night else .33,           # Markus 21:38: a bit less
                   width=[1.2, 2.4], length=[12, 24], speed=[67, 110], angle_deg=100,
                  colour='#AEBDC4' if night else '#F4F7F8', alpha=.35)]
    return watch, parts


def snow(c, night):
    """Snowfall in a birch forest. Night: twilight blue, the last light low in the sky in the accent.
    Day: a bright snowy morning, the winter sun's haze touched with the accent. Snow falls live."""
    w, h, k, yy, xx = c.w, c.h, c.k, c.yy, c.xx
    if night:
        c.grad([(0, '#111A2A'), (.6, '#2A3446'), (1, '#3A4352')], 1.2)
        c.glow(w * .5, h * .62, w * .7, 150 * k, c.acc, .35)
        trunk = [hx('#4A5260'), hx('#7C8592'), hx('#B8BEC6')]; ground = '#8D99A6'; bark = (24, 26, 30)
    else:
        c.grad([(0, '#9DB9D6'), (.6, '#E3EBF2'), (1, '#F1F4F7')], 1.0)
        c.glow(w * .72, h * .3, 380 * k, 300 * k, hx('#FFFFFF'), .7); c.glow(w * .72, h * .3, 420 * k, 320 * k, c.acc, .12)
        trunk = [hx('#C8CED6'), hx('#E2E6EA'), hx('#F7F8FA')]; ground = '#F3F6F9'; bark = (60, 64, 68)
    r = np.random.default_rng(110)
    for layer, (n, wid) in enumerate(((26, 5), (15, 9), (8, 16))):
        for _ in range(int(n * w / h * 9 / 16)):
            x = r.random() * w; ww = max(2, int(wid * k * (.7 + .6 * r.random())))
            if abs(x - w * .3) < w * (.06 + .03 * layer):                   # a clearing for the watch
                continue
            cv2.rectangle(c.img, (int(x), 0), (int(x + ww), h), trunk[layer].tolist(), -1)
            for _ in range(int(6 + 4 * layer)):                           # birch marks: short, soft dashes
                yk = r.random() * h; L = ww * (.3 + .5 * r.random()); x0 = x + r.random() * (ww - L)
                cv2.line(c.img, (int(x0), int(yk)), (int(x0 + L), int(yk + k)), [v * .9 + 20 for v in bark], max(1, int(ww * .12)), cv2.LINE_AA)
            if layer > 0:
                cv2.line(c.img, (int(x + ww), 0), (int(x + ww), h), [v * .8 for v in trunk[layer].tolist()], max(1, ww // 5))
        if layer < 2:
            c.img = c.img * (1 - (.3 if night else .25)) + hx('#2A3446' if night else '#E3EBF2') * (.3 if night else .25)    # depth haze
    fl = np.full(w, h * .76, np.float32) + 18 * k * np.sin(np.linspace(0, 7, w, dtype=np.float32)); c.over(c.below(fl, 3), hx(ground))
    if night:
        c.img += c.acc * (np.exp(-((yy - fl[None, :]) / (40 * k)) ** 2) * .1)[..., None]
    else:
        sp = c.noise(111, (300, 600)); spark = np.clip((sp - .93) * 14, 0, 1) * (yy > fl[None, :])
        c.img += (spark * 55)[..., None]; c.pulse = np.maximum(c.pulse, spark * .8); c.phase = np.where(spark > 0, c.noise(112, (80, 160)), c.phase)
    fog = np.exp(-((yy - h * .7) / (70 * k)) ** 2) * np.clip(c.noise(113, (3, 6, 12)) * 1.8 - .5, 0, 1)    # ground fog drifting (Markus 22:08)
    c.img += (hx('#9AA7B8') if night else hx('#FFFFFF')) * (fog * (.22 if night else .35))[..., None]
    c.flow = np.maximum(c.flow, np.clip(fog * 2, 0, 1)); c.angle = np.where(fog > .03, 0.0, c.angle)
    watch = dict(cx=w * .3, cy=h * .3, r=100 * k, stars=False)
    c.living = dict(flow=dict(amp_px=18.0, scale_px=600, speed_px=8.0), pulse=dict(rate_hz=0.18))
    parts = [dict(kind='snow', density=.8 if night else .55, size=[.6, 3.6], speed=[36, 108], sway=30, colour='#F2F5F8')]
    return watch, parts


def surf(c, night):
    """Sea cliffs and surf. Night: the moon's path on the sea in the accent. Day: a low evening sun, its glow in the
    accent, foam washing against the rocks."""
    w, h, k, yy, xx = c.w, c.h, c.k, c.yy, c.xx
    hz = h * .56
    if night:
        c.grad([(0, '#070C14'), (.56, '#1B2838'), (1, '#1B2838')], 1.1); c.stars(120, 380, hz * .9, 190)
        mx, my = w * .38, h * .2; c.glow(mx, my, 200 * k, 200 * k, hx('#B8C4D0'), .4)
        cv2.circle(c.img, (int(mx * 8), int(my * 8)), int(30 * k * 8), (226, 230, 232), -1, cv2.LINE_AA, 3)
        sea0, sea1, rock, foam = '#122233', '#070E16', '#0D1114', hx('#8FA3B2')
    else:
        c.grad([(0, '#3E5A7C'), (.4, '#C9A98E'), (.56, '#F0C9A0'), (1, '#F0C9A0')], 1.0)
        mx, my = w * .38, hz - 30 * k; c.glow(mx, my, 360 * k, 140 * k, hx('#FFD9A8'), .55); c.glow(mx, my, 300 * k, 120 * k, c.acc, .2)
        c.glow(mx, my, 34 * k, 34 * k, hx('#FFFFFF'), .95)
        sea0, sea1, rock, foam = '#4F6F86', '#203646', '#2A2E31', hx('#F4F2EE')
    cl = np.clip(c.noise(113, (3, 6, 12, 24)) * 1.8 - .8, 0, 1) * np.exp(-((yy - h * .3) / (h * .12)) ** 2)
    c.img = c.img * (1 - cl[..., None] * .5) + (hx('#2A3646') if night else hx('#F6E2CF')) * (cl * .5)[..., None]
    c.flow = np.maximum(c.flow, cl * .6)
    sea = (yy > hz).astype(np.float32); t = np.clip((yy - hz) / (h - hz), 0, 1)
    seacol = hx(sea0)[None, None, :] * (1 - t[..., None]) + hx(sea1)[None, None, :] * t[..., None]
    c.img = c.img * (1 - sea[..., None]) + seacol * sea[..., None]
    wav = c.noise(114, (8, 16, 32, 64)); waves = np.zeros((h, w), np.float32)
    for i in range(16):
        y0 = hz + 6 * k + (i ** 1.7) * 5.2 * k
        waves = np.maximum(waves, np.exp(-((yy - y0 - 3 * k * np.sin(xx / ((60 + i * 15) * k) + i * 1.7)) / ((1 + i * .45) * k)) ** 2) * np.clip(wav * 2.2 - 1, 0, 1))
    c.img += foam * (waves * (.35 if night else .45))[..., None]
    streaks = np.clip(np.sin((yy - hz) / (3.2 * k) + 3 * c.noise(118, (40, 80))) * 1.6 - .6, 0, 1)
    path = np.exp(-((xx - mx) / ((8 * k + (yy - hz) * .16))) ** 2) * sea * streaks                               # moon / sun path
    c.img += (c.acc * .7 + hx('#FFFFFF') * .3) * (path * (.55 if night else .4))[..., None]
    c.pulse = np.maximum(c.pulse, np.clip(path * 1.4, 0, 1)); c.phase = np.where(path > .05, c.noise(115, (60, 120)), c.phase)
    c.flow = np.maximum(c.flow, sea * (.45 + .3 * waves)); c.angle = np.where(sea > 0, math.pi / 2, c.angle)                 # waves roll in
    edge = w * .7 - .5 * (yy - h * .26) + 40 * k * (c.noise(116, (10, 20, 40))[:, :1] - .5) * 2
    top = h * .26 + 50 * k * np.clip((xx - w * .7) / (w * .3), 0, 1)
    cliff = ((xx > edge) & (yy > top)).astype(np.float32)
    tex = c.noise(117, (20, 40, 80, 160)); c.img = c.img * (1 - cliff[..., None]) + (hx(rock) * (.65 + .7 * tex[..., None])) * cliff[..., None]
    grass = cliff * (yy < top + 14 * k); c.over(grass, hx('#2E3B26') if night else hx('#5C6E3A'))
    fo = np.exp(-((xx - edge) / (26 * k)) ** 2) * (yy > hz + 20 * k) * np.clip(wav * 2 - .6, 0, 1)
    c.img += foam * (fo * .8)[..., None]
    c.pulse = np.maximum(c.pulse, np.clip(fo, 0, 1) * .7); c.phase = np.where(fo > .05, (yy / h) % 1.0, c.phase)
    watch = dict(cx=w * .16, cy=h * .2, r=100 * k, stars=False)
    c.living = dict(flow=dict(speed_px=6.0, amp_px=4.0), pulse=dict(rate_hz=0.18))           # Markus 21:38: slower water
    parts = [dict(kind='meteor', every_s=[6, 20], length=[120, 320], speed=[500, 580], duration_s=.9, width=3.2, angle_deg=[20, 40], colour='accent', area=[0, 0, .55, .27])] if night else []
    return watch, parts


def meadow(c, night):
    """A midsummer meadow. Night: a light summer night, wildflowers glowing faintly in the accent, a few stars.
    Day: evening sun, wildflowers in the accent, pollen floating. The grass sways in slow waves."""
    w, h, k, yy, xx = c.w, c.h, c.k, c.yy, c.xx
    if night:
        c.grad([(0, '#121A2E'), (.55, '#33405A'), (.68, '#5A5A6E'), (1, '#5A5A6E')], 1.0); c.stars(121, 160, h * .4, 150)
        hill = ('#263024', '#1A2219'); blade = hx('#141B12'); sun = None
    else:
        c.grad([(0, '#3A4A6A'), (.5, '#D9A982'), (.68, '#F3D2A6'), (1, '#F3D2A6')], 1.1)
        sx, sy = w * .78, h * .6; c.glow(sx, sy, 300 * k, 260 * k, hx('#FFE0B0'), .8); c.glow(sx, sy, 50 * k, 50 * k, hx('#FFFFFF'), .95)
        hill = ('#4A5A48', '#35452F'); blade = hx('#1F2A17'); sun = (sx, sy)
    c.over(c.below(c.ridge(120, h * .64, 18 * k, 2)), hx(hill[0])); c.over(c.below(c.ridge(121, h * .68, 14 * k, 3)), hx(hill[1]))
    r = np.random.default_rng(122); grass = np.zeros((h, w), np.float32)
    for _ in range(int(3200 * w / h * 9 / 16)):
        x = r.random() * w; hh = (60 + r.random() * 280) * k; bend = (r.random() - .3) * 30 * k; y0 = h + 2
        pts = (np.array([[x, y0], [x + bend * .4, y0 - hh * .6], [x + bend, y0 - hh]]) * 8).astype(np.int32)
        cv2.polylines(c.img, [pts], False, (blade * (.7 + .6 * r.random())).tolist(), max(1, int(k)), cv2.LINE_AA, 3)
        cv2.polylines(grass, [pts], False, 1.0, max(1, int(k)), cv2.LINE_AA, 3)
    fl = np.zeros((h, w), np.float32)
    for _ in range(int(160 * w / h * 9 / 16)):
        x, y = r.random() * w, h * .7 + r.random() * h * .3; s = (2 + 5 * (y - h * .7) / (h * .3)) * k
        cv2.circle(fl, (int(x * 8), int(y * 8)), max(4, int(s * 8)), 1.0, -1, cv2.LINE_AA, 3)
    c.over(fl * (.6 if night else .95), c.acc * (.8 if night else .95) + hx('#FFFFFF') * .05)
    if night:
        c.img += c.acc * c.blur(fl, 4 * k)[..., None] * .35
    pol = np.zeros((h, w), np.float32)
    for _ in range(int(140 * w / h * 9 / 16)):
        cv2.circle(pol, (int(r.random() * w * 8), int((h * .66 + r.random() * h * .3) * 8)), max(4, int(1.2 * k * 8)), 1.0, -1, cv2.LINE_AA, 3)
    pol = c.blur(pol, 1.5 * k) * 2
    c.img += (hx('#FFE7B0') if not night else hx('#D8E0FF')) * (np.clip(pol, 0, 1) * (.6 if not night else .25))[..., None]
    g = c.blur(grass, 3 * k)
    c.flow = np.maximum(c.flow, np.clip(g * 2, 0, 1) * np.clip((yy - h * .55) / (h * .2), 0, 1)); c.angle = np.where(g > .02, 0.0, c.angle)
    c.pulse = np.maximum(c.pulse, np.clip(pol + fl * (.6 if night else .2), 0, 1)); c.phase = np.where(pol + fl > .05, c.noise(123, (80, 160)), c.phase)
    watch = dict(cx=w * .24, cy=h * .22, r=100 * k, stars=False)
    c.living = dict(flow=dict(scale_px=380, speed_px=4.5, amp_px=10.0), pulse=dict(rate_hz=0.1, depth=.5))   # Markus 22:09: slower, a bit less   # Markus 21:45: strength ok, much slower
    return watch, []


def waterfall(c, night):
    """A waterfall in a mossy gorge. Night: moonlight on the falling water and the mist, in the accent.
    Day: sun shafts through the gorge in the accent, bright moss. The water flows down, mist breathes."""
    w, h, k, yy, xx = c.w, c.h, c.k, c.yy, c.xx
    if night:
        c.grad([(0, '#0B1320'), (.3, '#1A2838'), (1, '#1A2622')], 1.0); c.stars(140, 260, h * .3, 180)
        rockc, mossc, waterc, poolc = hx('#161E1B'), hx('#24361F'), hx('#9FB4BC'), hx('#0E1C20')
    else:
        c.grad([(0, '#7FAED0'), (.3, '#CFE3EE'), (1, '#9DB29A')], 1.0)
        rockc, mossc, waterc, poolc = hx('#5B6455'), hx('#6A8A45'), hx('#F2F6F7'), hx('#4F7470')
    lip, fbot = h * .3, h * .74
    fx0, fx1 = w * .45, w * .55
    back = c.below(np.full(w, lip, np.float32) + 6 * k * np.sin(np.linspace(0, 9, w, dtype=np.float32)), 2)       # the cliff behind the fall
    c.img = c.img * (1 - back[..., None]) + rockc * (.45 + .3 * c.noise(149, (10, 20, 40))[..., None]) * back[..., None]
    for side in (0, 1):                                                   # the gorge walls open to the sky at the top
        sgn = 1 if side == 0 else -1
        open_ = np.clip((lip - yy[:, 0]) / (h * .3), 0, 1)                   # wider above the lip
        x0 = w * (.5 - sgn * (.07 + .26 * open_))
        edge = x0 - sgn * (30 * k * np.sin(yy[:, 0] / (90 * k) + side) + 40 * k * (c.noise(141 + side, (5, 10, 20))[:, 0] - .5))
        m = ((xx < edge[:, None]) if side == 0 else (xx > edge[:, None])).astype(np.float32)
        m = c.blur(m, 1.2 * k)
        tex = c.noise(143 + side, (10, 20, 40, 80))
        shade = .55 + .45 * np.clip(np.abs(xx - w * .5) / (w * .5), 0, 1)       # darker deeper in
        rock = rockc * (.75 + .5 * tex[..., None]) * shade[..., None]
        mo = np.clip((c.noise(145 + side, (8, 16, 32, 64)) - .45) * 3, 0, 1) * np.clip(1 - yy / (h * 1.1), .3, 1)
        rock = rock * (1 - mo[..., None] * .65) + mossc * (.8 + .4 * tex[..., None]) * (mo * .65)[..., None]
        c.img = c.img * (1 - m[..., None]) + rock * m[..., None]
    fall = ((xx > fx0 + 10 * k * np.sin(yy / (120 * k))) & (xx < fx1 + 10 * k * np.sin(yy / (140 * k) + 1)) & (yy > lip) & (yy < fbot)).astype(np.float32)
    fall = c.blur(fall, 1.5 * k)
    streak = cv2.resize(cv2.resize(c.noise(146, (200, 400)), (w, 4), interpolation=cv2.INTER_AREA), (w, h))
    wv = (.55 + .45 * streak)
    c.img = c.img * (1 - fall[..., None] * .85) + (waterc * wv[..., None] * (.7 if night else .95) + c.acc * (.3 if night else .0)) * (fall * .85)[..., None]
    c.flow = np.maximum(c.flow, fall); c.angle = np.where(fall > .05, math.pi / 2, c.angle)
    fph = (-(yy - lip) / (300 * k) + c.noise(150, (6, 12, 24)) * .35) % 1.0          # light running down the fall (Markus 22:21)
    c.pulse = np.maximum(c.pulse, fall * .2); c.phase = np.where(fall > .05, fph, c.phase)   # 22:23: half of it
    pool = c.below(np.full(w, fbot, np.float32), 2)
    pv = c.noise(147, (6, 12, 24)) * .3 + .85
    c.img = c.img * (1 - pool[..., None]) + poolc * pv[..., None] * pool[..., None]
    c.flow = np.maximum(c.flow, pool * .03); c.angle = np.where(pool > .5, 0.0, c.angle)          # Markus 21:22/21:25: the pool barely moves
    rings = np.zeros((h, w), np.float32)
    rcy = fbot + 4 * k                                                    # rings start where the fall hits the pool (Markus 21:19)
    for i in range(7):
        cv2.ellipse(rings, (int(w * .5 * 8), int(rcy * 8)), (int((110 + i * 100) * k * 8), int((16 + i * 13) * k * 8)), 0, 0, 360, 1 - i / 7, max(1, int(1.6 * k)), cv2.LINE_AA, 3)
    rings *= pool
    c.flow = np.maximum(c.flow, c.blur(rings, 3 * k) * .5)                       # 22:23: the circles move a bit
    c.img += (c.acc * .5 + waterc * .5) * (rings * .32)[..., None]
    c.pulse = np.maximum(c.pulse, rings * .6); c.phase = np.where(rings > .05, np.clip(np.sqrt(((xx - w * .5) / 5.5) ** 2 + (yy - rcy) ** 2) / (120 * k), 0, 1), c.phase)
    mist = np.exp(-((yy - fbot) / (70 * k)) ** 2) * np.exp(-((xx - w * .5) / (w * .22)) ** 2) * (.6 + .4 * c.noise(148, (6, 12)))
    c.img += (hx('#D8E6E4') * .7 + c.acc * .3) * (mist * (.45 if night else .6))[..., None]
    c.flow = np.maximum(c.flow, mist * .15)
    if not night:                                                          # sun shafts in the accent
        sh = np.clip(np.sin((xx - yy * .45) / (60 * k)) * 1.5 - .9, 0, 1) * np.clip(1 - yy / (h * .8), 0, 1) * np.exp(-((xx - w * .5) / (w * .3)) ** 2)
        c.img += (hx('#FFFFFF') * .5 + c.acc * .5) * (sh * .22)[..., None]; c.pulse = np.maximum(c.pulse, sh * .4)
    else:
        c.glow(w * .5, h * .05, 300 * k, 160 * k, c.acc, .14)
    watch = dict(cx=w * .5, cy=h * .14, r=78 * k, stars=False)                # in the open sky above the gorge
    c.living = dict(flow=dict(speed_px=115.0, amp_px=31.0, scale_px=100), pulse=dict(rate_hz=0.3, depth=.3))   # Markus 22:09: a bit stronger   # Markus 21:25: fall livelier, pool slower
    return watch, []


def river(c, night):
    """A river winding through a valley towards you. Night: under the moon, moonlight glints in the accent.
    Day: a clear morning, sunlight glinting in the accent. The river flows, the glints break and move on."""
    w, h, k, yy, xx = c.w, c.h, c.k, c.yy, c.xx
    if night:
        c.grad([(0, '#0A0F17'), (.5, '#1C2733'), (1, '#1C2733')], 1.0); c.stars(130, 380, h * .42, 190)
        mx, my = w * .52, h * .17; c.glow(mx, my, 220 * k, 220 * k, hx('#B8C4D0'), .45)
        cv2.circle(c.img, (int(mx * 8), int(my * 8)), int(32 * k * 8), (226, 230, 232), -1, cv2.LINE_AA, 3)
        cols = ('#151E27', '#10181E', '#0B1115'); rv0, rv1 = hx('#22303D'), hx('#0E1820')
    else:
        c.grad([(0, '#6B9CC8'), (.5, '#CFE2EE'), (1, '#CFE2EE')], 1.0)
        mx, my = w * .52, h * .2; c.glow(mx, my, 260 * k, 200 * k, hx('#FFF6E0'), .6)
        cols = ('#7C93A0', '#5F7F63', '#46663F'); rv0, rv1 = hx('#8FB4CC'), hx('#4F7C93')
    c.over(c.below(c.peaks(130, h * .47, 170 * k, 7)), hx(cols[0]))
    c.over(c.below(c.ridge(131, h * .54, 25 * k, 2)), hx(cols[1]))
    t = np.clip((yy - h * .545) / (h * .455), 0, 1); cxr = w * .5 + w * .16 * np.sin(t * 3.2) * t; wid = 4 * k + t ** 1.3 * w * .2
    riv = ((np.abs(xx - cxr) < wid) & (yy > h * .545)).astype(np.float32); riv = c.blur(riv, 1.2 * k)
    c.img = c.img * (1 - riv[..., None]) + (rv0 * (1 - t[..., None]) + rv1 * t[..., None]) * riv[..., None]
    banks = c.below(np.full(w, h * .9, np.float32) + 12 * k * np.sin(np.linspace(0, 9, w, dtype=np.float32)), 2) * (1 - riv)
    c.over(banks, hx(cols[2]))
    ripples = np.clip(np.sin((yy - h * .545) / ((1.2 + t * 4) * k) + 4 * c.noise(134, (30, 60))) * 1.8 - 1.1, 0, 1)
    gl = riv * np.exp(-((xx - cxr) / (6 * k + wid * .35)) ** 2) * ripples * (.4 + .6 * c.noise(132, (40, 80, 160)))
    c.img += (hx('#FFFFFF') * .4 + c.acc * .6) * (np.clip(gl, 0, 1) * (.9 if night else .6))[..., None]
    c.pulse = np.maximum(c.pulse, np.clip(gl * 1.3, 0, 1)); c.phase = np.where(gl > .05, c.noise(133, (60, 120)), c.phase)
    c.flow = np.maximum(c.flow, riv * .7); c.angle = np.where(riv > .05, math.pi / 2, c.angle)
    watch = dict(cx=w * .22, cy=h * .2, r=100 * k, stars=False)
    c.living = dict(flow=dict(speed_px=4.0, amp_px=3.2), pulse=dict(rate_hz=.16))   # 22:17: less and slower again   # Markus 22:10: less and slower
    return watch, []


def fog(c, night):
    """Dawn fog over a mountain lake. Night: the blue hour before dawn, the first light on the horizon in the accent.
    Day: the sun has risen, its warmth in the accent, the fog lifting and thinning."""
    w, h, k, yy, xx = c.w, c.h, c.k, c.yy, c.xx
    shore = h * .56
    if night:
        c.grad([(0, '#0E1424'), (.4, '#25304A'), (.56, '#3A4058'), (1, '#3A4058')], 1.0); c.stars(150, 260, h * .35, 170)
        c.glow(w * .6, shore, w * .5, 90 * k, c.acc, .45)
        cols = ('#2A3146', '#20263A'); fogc = hx('#9EA6BC'); fa = .55; tint = '#1C2234'
    else:
        c.grad([(0, '#6A7FA0'), (.4, '#E6CBB0'), (.56, '#F5DEC4'), (1, '#F5DEC4')], 1.1)
        c.glow(w * .6, shore - 50 * k, 320 * k, 220 * k, hx('#FFE2B5'), .6); c.glow(w * .6, shore - 50 * k, 300 * k, 200 * k, c.acc, .15)
        c.glow(w * .6, shore - 50 * k, 40 * k, 40 * k, hx('#FFFFFF'), .9)
        cols = ('#59647E', '#424C64'); fogc = hx('#FBF4EA'); fa = .8; tint = '#4A5570'
    c.over(c.below(c.peaks(150, shore - 5 * k, 230 * k, 6)), hx(cols[0]))
    c.over(c.below(c.peaks(151, shore, 120 * k, 9)), hx(cols[1]))
    c.reflect(shore, 5, 152, tint, .7)
    fogm = np.clip(c.noise(153, (2, 4, 8, 16)) * 1.7 - .55, 0, 1) * np.exp(-((yy - shore - 6 * k) / (65 * k)) ** 2)
    fogm2 = np.clip(c.noise(154, (2, 4, 8)) * 1.6 - .6, 0, 1) * np.exp(-((yy - shore + 70 * k) / (40 * k)) ** 2) * .6
    F = np.clip(fogm + fogm2, 0, 1)
    c.img = c.img * (1 - F[..., None] * fa) + (fogc * .85 + c.acc * .15) * (F * fa)[..., None]
    F2 = c.blur(F, 12 * k)
    c.flow = np.maximum(c.flow, np.clip(F2 * 1.3, 0, 1)); c.angle = np.where(F2 > .03, math.radians(-8), c.angle)   # drifting, slightly rising
    c.pulse = np.maximum(c.pulse, np.clip(F2 * 1.2, 0, 1) * .35); c.phase = np.where(F2 > .03, c.noise(155, (2, 4)), c.phase)  # thinning and thickening
    watch = dict(cx=w * .22, cy=h * .2, r=100 * k, stars=False)
    c.living = dict(flow=dict(speed_px=15.0, amp_px=15.0, scale_px=330), pulse=dict(rate_hz=0.15, depth=.25))       # Markus 21:20: the middle way
    return watch, []


def meteors(c, night):
    """A lone ash tree in winter, without leaves (Markus 21:15), on a hill. Night: the Milky Way touched with the accent,
    shooting stars now and then (live). Day: a crisp winter day, snow on the hill, the low sun's halo in the accent."""
    w, h, k, yy, xx = c.w, c.h, c.k, c.yy, c.xx
    if night:
        c.grad([(0, '#03050B'), (.7, '#121A2A'), (1, '#121A2A')], 1.0); c.stars(160, 1100, h * .75, 225)
        band = np.exp(-((yy - (xx * .42 * h / w * 16 / 9 * .9) - h * .05) / (h * .14)) ** 2)
        mw = np.clip(c.noise(161, (3, 6, 12, 24, 48)) * 1.6 - .4, 0, 1) * band
        c.img += (hx('#8A86B0') * .6) * (mw * .5)[..., None] + c.acc * (mw * .3)[..., None]
        dust = np.clip(c.noise(162, (40, 80, 160)) - .55, 0, 1) * 3 * band; c.img -= (dust * 12)[..., None]
        mwm = c.blur(np.clip(mw * 2.2, 0, 1), 8 * k)                      # Markus 21:24: the Milky Way moves like the fog
        c.flow = np.maximum(c.flow, mwm); c.angle = np.where(mwm > .03, math.atan2(.42 * 16 / 9 * .9 * h / w, 1), c.angle)
        c.pulse = np.maximum(c.pulse, mwm * .3); c.phase = np.where(mwm > .03, c.noise(167, (2, 4)), c.phase)
        c.living = dict(flow=dict(speed_px=6.0, amp_px=13.0, scale_px=330), pulse=dict(rate_hz=0.09, depth=.25))   # Markus 21:26: slower
        hillc, snowc, tree = '#080B10', None, hx('#06080B')
    else:
        c.grad([(0, '#5E8EC2'), (.6, '#C7DCEC'), (1, '#E9F0F5')], 1.0)
        sx, sy = w * .18, h * .62; c.glow(sx, sy, 300 * k, 200 * k, hx('#FFF2DC'), .6); c.glow(sx, sy, 260 * k, 180 * k, c.acc, .18)
        c.glow(sx, sy, 34 * k, 34 * k, hx('#FFFFFF'), .95)
        cl = np.clip(c.noise(163, (3, 6, 12, 24)) * 2 - 1.1, 0, 1) * np.clip(1 - yy / (h * .6), 0, 1)
        c.img = c.img * (1 - cl[..., None] * .7) + hx('#FFFFFF') * (cl * .7)[..., None]
        c.flow = np.maximum(c.flow, cl * .6)
        hillc, snowc, tree = '#DCE6EE', True, hx('#2E2A26')
    hill = c.ridge(164, h * .8, 22 * k, 1.2); c.over(c.below(hill, 2), hx(hillc))
    if not night:
        c.img *= (1 - np.clip((yy - hill[None, :]) / (400 * k), 0, 1) * .12)[..., None]
    # the ash (Markus 21:15): a straight trunk going on as a leader through an oval, open crown; limbs leave at a steep angle,
    # arch out and lift their tips again; fine twigs, all tapering. Drawn at 8x subpixel precision.
    tx = w * .68; ty = float(np.interp(tx, np.arange(w), hill)) + 4 * k
    r = np.random.default_rng(166); tm = np.zeros((h, w), np.float32)
    H = 400 * k                                                           # tree height

    def seg(x0, y0, x1, y1, wd):
        cv2.line(tm, (int(x0 * 8), int(y0 * 8)), (int(x1 * 8), int(y1 * 8)), 1.0, max(1, int(round(wd))), cv2.LINE_AA, 3)

    def limb(x, y, ang, L, wd, depth):
        n = max(4, int(L / (6 * k))); a = ang
        for i in range(n):
            t = i / n
            a += (-math.pi / 2 - a) * (.005 + .06 * t * t) + (r.random() - .5) * .08   # arch out, tips lift
            nx, ny = x + math.cos(a) * L / n, y + math.sin(a) * L / n
            seg(x, y, nx, ny, wd * (1 - .8 * t) + .6)
            if depth > 0 and i >= 2 and r.random() < (.16 if depth > 1 else .28):
                side = 1 if r.random() < .5 else -1
                limb(nx, ny, a + side * (.55 + .35 * r.random()), L * (.42 + .2 * r.random()) * (1 - .4 * t), wd * (1 - .8 * t) * .6, depth - 1)
            x, y = nx, ny

    # trunk + leader, tapering
    y = ty; n = 40
    for i in range(n):
        t = i / n; y1 = ty - H * (i + 1) / n; x0 = tx + math.sin(t * 3) * 3 * k; x1 = tx + math.sin((i + 1) / n * 3) * 3 * k
        seg(x0, ty - H * t, x1, y1, 29 * k * (1 - .78 * t) + 1.5)
    # limbs along the upper two thirds; longest in the middle of the crown, short at the top
    m = 9
    for j in range(m):
        t = .38 + .58 * j / (m - 1)
        side = -1 if j % 2 else 1
        L = H * (.75 * math.sin(math.pi * min(1, (t - .25) / .8)) + .1)
        ang = -math.pi / 2 + side * (.3 + 1.0 * (1 - t) + .12 * r.random())
        limb(tx + math.sin(t * 3) * 3 * k, ty - H * t, ang, L, 12 * k * (1.1 - .6 * t) + 1, 3)
    limb(tx + math.sin(3) * 3 * k, ty - H, -math.pi / 2, H * .22, 3 * k, 2)                  # the leader closes the dome
    c.over(np.clip(tm, 0, 1), tree)
    if not night:                                                         # a little snow on the branches
        sn = np.clip(tm - np.roll(tm, int(2 * k), axis=0), 0, 1) * .8; c.over(sn, hx('#F4F7FA'))
    c.flow = np.maximum(c.flow, c.blur(tm, 2 * k) * .25 * (yy < ty - H * .35))
    watch = dict(cx=w * .3, cy=h * .3, r=100 * k, stars=False) if night else dict(cx=w * .3, cy=h * .28, r=100 * k, stars=False)
    parts = [dict(kind='meteor', every_s=[6, 20], length=[120, 320], speed=[500, 580], duration_s=.9, width=3.2, angle_deg=[20, 40], colour='accent', area=[0, 0, .8, .33])] if night else []
    return watch, parts

SCENES = {'stones': stones, 'aurora': aurora, 'hills': hills, 'lake': lake, 'rain': rain, 'snow': snow, 'surf': surf, 'meadow': meadow, 'waterfall': waterfall, 'river': river, 'fog': fog, 'meteors': meteors}


# ------------------------------------------------------------------ the three pictures

def _paint(kind, mode, w, h, acc):
    c = Canvas(w, h, acc)
    watch, parts = SCENES[kind](c, mode == 'dark')
    return c, watch, parts


def living(kind, mode, w=320, h=180):
    """the scene's own motion settings (merged over the defaults in scene.json)"""
    return _paint(kind, mode, w, h, '#000000')[0].living


def layers(kind, mode, w, h):
    """-> base BGR uint8, layer grey uint8, watch dict, motion RGBA uint8 (quarter size), particles list"""
    c0, watch, parts = _paint(kind, mode, w, h, '#000000')
    c1, _, _ = _paint(kind, mode, w, h, '#808080')
    layer = np.clip((c1.img - c0.img).max(axis=2) * (255 / 128) + .5, 0, 255).astype(np.uint8)
    grain = np.random.default_rng(1).normal(0, .7, (h, w, 1)).astype(np.float32)
    base = np.clip(c0.img + grain + .5, 0, 255).astype(np.uint8)
    q = (max(1, w // 4), max(1, h // 4))
    sm = lambda a: cv2.resize(a, q, interpolation=cv2.INTER_AREA)
    ang = (np.mod(c0.angle, 2 * math.pi) / (2 * math.pi))
    motion = np.dstack([sm(np.clip(c0.flow, 0, 1)), sm(ang), sm(np.clip(c0.pulse, 0, 1)), sm(np.clip(c0.phase, 0, 1))])
    motion = np.clip(motion * 255 + .5, 0, 255).astype(np.uint8)            # RGBA order as in the doc (R flow …)
    return base, layer, watch, motion, parts


def compose(base, layer, accent):
    return np.clip(base.astype(np.float32) + hx(accent) * layer[..., None].astype(np.float32) / 255, 0, 255).astype(np.uint8)

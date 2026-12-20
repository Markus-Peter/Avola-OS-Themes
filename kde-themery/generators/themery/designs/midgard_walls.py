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

KINDS = ('stones', 'aurora', 'hills', 'lake')
NAMES = {'stones': 'Rune circle', 'aurora': 'Aurora over the fjord', 'hills': 'Misty hills', 'lake': 'Firefly lake'}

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

    def reflect(self, wy, amp, seed, tint, mix=.55):
        wy = int(wy); h = self.h - wy
        src = self.img[max(0, wy - h):wy][::-1].copy()
        if src.shape[0] < h:
            src = np.concatenate([src, np.repeat(src[-1:], h - src.shape[0], 0)], 0)
        n = self.noise(seed, (30, 60, 120, 240))
        sh = (n[wy:] - .5) * amp * self.k * (.3 + .7 * np.linspace(0, 1, h, dtype=np.float32)[:, None])
        mx = (self.xx[wy:] + sh).astype(np.float32); my = (self.yy[:h]).astype(np.float32)
        src = cv2.remap(src, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        self.img[wy:] = src * mix + hx(tint) * (1 - mix)
        self.flow[wy:] = np.maximum(self.flow[wy:], .35); self.angle[wy:] = 0.0          # water shimmers sideways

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
        c.flow = np.maximum(c.flow, np.clip(aur * 1.4, 0, 1)); c.angle = np.where(aur > .05, 0.0, c.angle)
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
    c.living = dict(pulse=dict(rate_hz=.035, depth=.45))
    parts = [dict(kind='snow', density=.45 if night else .25, size=[.6, 3.0], speed=[7, 18], drift=.2, colour='#F2F5F8', depth=3)]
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
        c.flow = np.maximum(c.flow, np.clip(A * 1.3, 0, 1)); c.angle = np.where(A > .05, 0.0, c.angle)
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
    c.reflect(shore + 4 * k, 12, 14, '#05090C' if night else '#5C7C92', .55 if night else .6)
    if not night:                                                        # light on the water, slightly in the accent
        gl = np.clip(c.noise(15, (40, 80, 160)) - .7, 0, 1) * 3 * (yy > shore + 10 * k) * np.exp(-((xx - w * .62) / (w * .2)) ** 2)
        c.img += (hx('#FFFFFF') * .6 + c.acc * .4) * (np.clip(gl, 0, 1) * .45)[..., None]
        c.pulse = np.maximum(c.pulse, np.clip(gl, 0, 1) * .6); c.phase = np.where(gl > .02, c.noise(16, (100, 200)), c.phase)
    watch = dict(cx=w * .5, cy=h * .14, r=95 * k, stars=False) if night else dict(cx=w * .82, cy=h * .16, r=105 * k, stars=False)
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
    c.flow = np.maximum(c.flow, np.clip(mists * 1.2, 0, 1)); c.angle = np.where(mists > .05, 0.0, c.angle)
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


SCENES = {'stones': stones, 'aurora': aurora, 'hills': hills, 'lake': lake}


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

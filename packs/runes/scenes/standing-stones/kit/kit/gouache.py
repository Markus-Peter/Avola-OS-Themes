"""Gouache painting of a rendered picture – the heavier painted set Markus picked (2026-12-13).
Flat opaque colour shapes from a small palette, broad brush strokes, a few dark outlines, matte paper.
Usage: python gouache.py in.png out.png   – needs numpy, OpenCV and cairo (pycairo or cairocffi)."""
import os, sys, math, random
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pylib'))
import numpy as np, cv2
try: import cairo
except ImportError: import cairocffi as cairo

def lum(im): return cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)

def strokes(src, radii, T=22, maxlen=14, minlen=3, fc=1.0, alpha=.92, jitter=0.0, bristles=False, seed=1, quant=None):
    """Return painted BGR canvas (float) and a height map of the strokes."""
    h, w = src.shape[:2]; rnd = random.Random(seed)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h); c = cairo.Context(surf)
    hs = cairo.ImageSurface(cairo.FORMAT_A8, w, h); hc = cairo.Context(hs)
    base = cv2.GaussianBlur(src, (0, 0), radii[0] * 2).astype(np.float32)
    c.set_source_rgb(*(base.reshape(-1, 3).mean(0)[::-1] / 255)); c.paint()
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    hc.set_line_cap(cairo.LINE_CAP_ROUND)
    for R in radii:
        ref = cv2.GaussianBlur(src, (0, 0), max(.5, fc * R)).astype(np.float32)
        if quant is not None: ref = quant(ref)
        L = lum(np.clip(ref, 0, 255).astype(np.uint8))
        gx = cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3)
        gx = cv2.GaussianBlur(gx, (0, 0), R); gy = cv2.GaussianBlur(gy, (0, 0), R)
        buf = np.frombuffer(surf.get_data(), np.uint8).reshape(h, surf.get_stride() // 4, 4)[:, :w, :3].astype(np.float32)
        diff = np.abs(buf - ref).sum(2) / 3
        err = cv2.blur(diff, (R * 2 + 1, R * 2 + 1))
        pts = []
        for y in range(R, h, R):
            for x in range(R, w, R):
                if err[y, x] > T:
                    pts.append((x + rnd.randint(-R // 2, R // 2), y + rnd.randint(-R // 2, R // 2)))
        rnd.shuffle(pts)
        for x0, y0 in pts:
            x0 = min(max(x0, 0), w - 1); y0 = min(max(y0, 0), h - 1)
            col = ref[y0, x0]
            path = [(x0, y0)]; x, y = float(x0), float(y0); ldx, ldy = 0.0, 0.0
            for i in range(maxlen):
                ix, iy = int(x), int(y)
                if i > minlen and np.abs(ref[iy, ix] - buf[iy, ix]).sum() / 3 < np.abs(ref[iy, ix] - col).sum() / 3: break
                g1, g2 = gx[iy, ix], gy[iy, ix]
                if g1 * g1 + g2 * g2 < 1e-4: break
                dx, dy = -g2, g1                       # along the edge, not across it
                if ldx * dx + ldy * dy < 0: dx, dy = -dx, -dy
                n = math.hypot(dx, dy); dx, dy = dx / n, dy / n
                dx, dy = .7 * dx + .3 * ldx, .7 * dy + .3 * ldy
                n = math.hypot(dx, dy) or 1; dx, dy = dx / n, dy / n
                x, y = x + R * dx, y + R * dy
                if not (0 <= x < w and 0 <= y < h): break
                ldx, ldy = dx, dy; path.append((x, y))
            cc = np.clip(col + (rnd.uniform(-jitter, jitter) if jitter else 0), 0, 255) / 255
            c.set_source_rgba(cc[2], cc[1], cc[0], alpha); c.set_line_width(R * 1.9)
            c.move_to(*path[0]); [c.line_to(*p) for p in path[1:]] if len(path) > 1 else c.line_to(path[0][0] + .5, path[0][1])
            c.stroke()
            hc.set_source_rgba(0, 0, 0, .5); hc.set_line_width(R * 1.9); hc.move_to(*path[0]); [hc.line_to(*p) for p in path[1:]] if len(path) > 1 else hc.line_to(path[0][0] + .5, path[0][1]); hc.stroke()
            if bristles and R >= 3:   # a few darker/lighter bristle lines inside the stroke
                for b in range(3):
                    off = (b - 1) * R * .55; sh = rnd.uniform(-.06, .06)
                    c.set_source_rgba(min(1, cc[2] + sh), min(1, cc[1] + sh), min(1, cc[0] + sh), .35); c.set_line_width(max(1, R * .35))
                    nx_, ny_ = (-(path[-1][1] - path[0][1]), path[-1][0] - path[0][0]) if len(path) > 1 else (0, 1)
                    nn = math.hypot(nx_, ny_) or 1
                    c.move_to(path[0][0] + nx_ / nn * off, path[0][1] + ny_ / nn * off)
                    for p in path[1:]: c.line_to(p[0] + nx_ / nn * off, p[1] + ny_ / nn * off)
                    c.stroke()
                    hc.set_source_rgba(0, 0, 0, .35); hc.set_line_width(max(1, R * .3)); hc.move_to(path[0][0] + nx_ / nn * off, path[0][1] + ny_ / nn * off)
                    for p in path[1:]: hc.line_to(p[0] + nx_ / nn * off, p[1] + ny_ / nn * off)
                    hc.stroke()
        surf.flush()
    out = np.frombuffer(surf.get_data(), np.uint8).reshape(h, surf.get_stride() // 4, 4)[:, :w, :3].astype(np.float32)
    hm = np.frombuffer(hs.get_data(), np.uint8).reshape(h, hs.get_stride())[:, :w].astype(np.float32) / 255
    return out, hm

def paper(h, w, seed=5):
    rng = np.random.default_rng(seed)
    fib = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 1.2)
    big = cv2.GaussianBlur(rng.standard_normal((h // 8 + 1, w // 8 + 1)).astype(np.float32), (0, 0), 2)
    big = cv2.resize(big, (w, h))
    return fib * .5 + big * .8

def gouache(src):
    """Gouache (picked 2026-12-13) – flat opaque colour shapes from a small palette, broad visible brush strokes, matte."""
    h, w = src.shape[:2]; k = w / 1200
    Z = cv2.GaussianBlur(src, (0, 0), 2.5 * k).reshape(-1, 3).astype(np.float32)
    _, _, cen = cv2.kmeans(Z[::11], 18, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 15, 1), 2, cv2.KMEANS_PP_CENTERS)
    def quant(ref):
        flat = ref.reshape(-1, 3); q = np.empty_like(flat)
        for i in range(0, len(flat), 1 << 20):          # in chunks, so a 4K picture needs little memory
            part = flat[i:i + (1 << 20)]
            q[i:i + (1 << 20)] = cen[((part[:, None, :] - cen[None]) ** 2).sum(2).argmin(1)]
        return q.reshape(ref.shape) * .8 + ref * .2
    base = cv2.pyrMeanShiftFiltering(src, int(6 * k), 24)
    out, hm = strokes(base, tuple(max(1, round(r * k)) for r in (11, 6, 3)), T=13, maxlen=8, minlen=2, fc=.6, alpha=1.0, jitter=5, bristles=False, seed=9, quant=quant)
    out = out * .93 + 12
    ed = cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(src, cv2.COLOR_BGR2GRAY), (0, 0), 2.2 * k ** .5), 50, 130).astype(np.float32) / 255
    out *= (1 - np.clip(cv2.GaussianBlur(ed, (0, 0), 1.0 * k ** .5) * .6, 0, .45))[..., None]          # a few dark brush outlines keep the shapes readable
    out *= (1 + paper(h, w, 8)[..., None] * .03)
    hot = np.clip((src.max(2).astype(np.float32) - 190) / 65, 0, 1)[..., None]
    s = src.astype(np.float32); out = out * (1 - hot) + s * hot + cv2.GaussianBlur(s * hot, (0, 0), 6 * k) * .5
    return np.clip(out, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    a, b = sys.argv[1:3]
    cv2.imwrite(b, gouache(cv2.imread(a)))

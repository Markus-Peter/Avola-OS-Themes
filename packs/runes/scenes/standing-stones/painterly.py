"""Painted versions of a render: oil (brush strokes + impasto), watercolour (washes on paper), gouache (flat opaque strokes).
Stroke painting after Hertzmann's layered curved-brush method; everything is generated here, no outside images.
usage: python3 painterly.py <style> <in.png> <out.png>
"""
import sys, math, random
import numpy as np, cv2, cairocffi as cairo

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

def canvas_weave(h, w, seed=3):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    weave = (np.sin(xx * 1.9) * np.sin(yy * 1.9) * .5 + .5)
    n = cv2.GaussianBlur(np.random.default_rng(seed).standard_normal((h, w)).astype(np.float32), (0, 0), .8)
    return weave * .6 + n * .2

def oil(src):
    h, w = src.shape[:2]; k = w / 1200
    out, hm = strokes(src, tuple(max(1, round(r * k)) for r in (8, 4, 2)), T=12, maxlen=7, minlen=2, fc=.5, alpha=.95, jitter=6, bristles=True, seed=7)
    # keep the fine structure of the scene (carvings, edges) under the paint
    L = lum(src); hp = L - cv2.GaussianBlur(L, (0, 0), 2.0)
    out = out + hp[..., None] * .55
    # impasto: light the stroke height map from the top-left
    hm = cv2.GaussianBlur(hm, (0, 0), 1.0) + canvas_weave(h, w) * .08
    gx = cv2.Sobel(hm, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(hm, cv2.CV_32F, 0, 1, ksize=3)
    shade = np.clip(1 + (-gx - gy) * .2, .85, 1.15)
    return np.clip(out * shade[..., None], 0, 255).astype(np.uint8)

def paper(h, w, seed=5):
    rng = np.random.default_rng(seed)
    fib = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 1.2)
    big = cv2.GaussianBlur(rng.standard_normal((h // 8 + 1, w // 8 + 1)).astype(np.float32), (0, 0), 2)
    big = cv2.resize(big, (w, h))
    return fib * .5 + big * .8

def watercolour(src):
    h, w = src.shape[:2]
    # brighten and soften like a wash; keep glowing lights
    sm = cv2.pyrMeanShiftFiltering(src, int(14 * w / 1200), 30)
    sm = cv2.bilateralFilter(sm, 9, 40, 9).astype(np.float32)
    # pigment: lighter, a bit transparent over warm paper
    paper_col = np.array([226, 236, 242], np.float32)  # BGR, warm white
    k = .82; out = sm * k + paper_col * (1 - k) * (sm / 255 * .4 + .6)
    # edge darkening (pigment pooling at the edge of each wash)
    L = lum(np.clip(sm, 0, 255).astype(np.uint8))
    edges = cv2.Laplacian(cv2.GaussianBlur(L, (0, 0), 1.5), cv2.CV_32F)
    pool = np.clip(np.abs(edges) / 12, 0, 1)
    out *= (1 - pool[..., None] * .22)
    # granulation and paper texture
    p = paper(h, w)
    gran = cv2.GaussianBlur(np.random.default_rng(11).standard_normal((h, w)).astype(np.float32), (0, 0), .7)
    out *= (1 + (p * .05 + gran * .04)[..., None] * (1 - L[..., None] / 255 * .6))
    # soft bleeding
    out = cv2.addWeighted(out, .75, cv2.GaussianBlur(out, (0, 0), 2.2), .25, 0)
    # fine ink lines along the main edges (ink-and-wash)
    ed = cv2.Canny(cv2.GaussianBlur(src, (0, 0), 1.2), 40, 110).astype(np.float32) / 255
    ed = cv2.GaussianBlur(ed, (0, 0), .6)
    out *= (1 - np.clip(ed * .7, 0, .6))[..., None]
    # keep lights (windows, carvings) bright and a little bloomed
    hot = np.clip((src.max(2).astype(np.float32) - 190) / 65, 0, 1)[..., None]
    bloom = cv2.GaussianBlur(src.astype(np.float32) * hot, (0, 0), 6)
    out = out * (1 - hot) + src * hot + bloom * .6
    return np.clip(out, 0, 255).astype(np.uint8)

def inkwash(src):
    """Round-12 ink and watercolour: same look as round 11, but keeps far more structure and texture,
    also in the dark night pictures (washes are built on a gamma-lifted copy, ink lines on local contrast)."""
    h, w = src.shape[:2]; k = w / 1200
    g = 0.55; lut = np.array([((i / 255) ** g) * 255 for i in range(256)], np.uint8); inv = np.array([((i / 255) ** (1 / g)) * 255 for i in range(256)], np.uint8)
    lift = cv2.LUT(src, lut)
    sm = cv2.pyrMeanShiftFiltering(lift, int(7 * k), 20)
    sm = cv2.bilateralFilter(sm, 7, 30, 7)
    sm = cv2.LUT(sm, inv).astype(np.float32)
    # put the surface texture back: a soft high-pass of the original (stone grain, grass, cracks)
    sf = src.astype(np.float32)
    hp = sf - cv2.GaussianBlur(sf, (0, 0), 2.5 * k)
    sm = sm + hp * .55
    paper_col = np.array([226, 236, 242], np.float32)
    kk = .84; out = sm * kk + paper_col * (1 - kk) * (np.clip(sm, 0, 255) / 255 * .4 + .6)
    L = lum(np.clip(sm, 0, 255).astype(np.uint8))
    edges = cv2.Laplacian(cv2.GaussianBlur(L, (0, 0), 1.5), cv2.CV_32F)
    pool = np.clip(np.abs(edges) / 12, 0, 1)
    out *= (1 - pool[..., None] * .22)
    p = paper(h, w)
    gran = cv2.GaussianBlur(np.random.default_rng(11).standard_normal((h, w)).astype(np.float32), (0, 0), .7)
    out *= (1 + (p * .06 + gran * .05)[..., None] * (1 - L[..., None] / 255 * .6))
    out = cv2.addWeighted(out, .8, cv2.GaussianBlur(out, (0, 0), 1.8), .2, 0)
    # ink lines on local contrast, so the darks get drawn too; lines thinner where busy (grass)
    Ll = cv2.createCLAHE(3.0, (8, 8)).apply(cv2.cvtColor(lift, cv2.COLOR_BGR2GRAY))
    ed = cv2.Canny(cv2.GaussianBlur(Ll, (0, 0), 1.1 * k ** .5), 45, 120).astype(np.float32) / 255
    busy = cv2.GaussianBlur(ed, (0, 0), 6 * k)
    ed = cv2.GaussianBlur(ed, (0, 0), .55) * np.clip(1.25 - busy * 3, .35, 1)
    out *= (1 - np.clip(ed * .75, 0, .6))[..., None]
    hot = np.clip((src.max(2).astype(np.float32) - 190) / 65, 0, 1)[..., None]
    bloom = cv2.GaussianBlur(sf * hot, (0, 0), 6 * k)
    out = out * (1 - hot) + sf * hot + bloom * .6
    return np.clip(out, 0, 255).astype(np.uint8)

def gouache(src):
    h, w = src.shape[:2]; k = w / 1200
    Z = cv2.GaussianBlur(src, (0, 0), 1.5).reshape(-1, 3).astype(np.float32)
    _, lab, cen = cv2.kmeans(Z[::7], 18, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 15, 1), 2, cv2.KMEANS_PP_CENTERS)
    def quant(ref):
        d = ((ref.reshape(-1, 1, 3) - cen[None]) ** 2).sum(2); q = cen[d.argmin(1)].reshape(ref.shape)
        return q * .7 + ref * .3
    out, hm = strokes(src, tuple(max(1, round(r * k)) for r in (8, 4, 2)), T=10, maxlen=6, minlen=1, fc=.6, alpha=1.0, jitter=3, bristles=False, seed=9, quant=quant)
    # matte, chalky finish: lift the darks a touch, fine paper tooth
    out = out * .94 + 10
    out *= (1 + paper(h, w, 8)[..., None] * .025)
    hot = np.clip((src.max(2).astype(np.float32) - 190) / 65, 0, 1)[..., None]
    out = out * (1 - hot) + src * hot + cv2.GaussianBlur(src.astype(np.float32) * hot, (0, 0), 5) * .5
    return np.clip(out, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    style, a, b = sys.argv[1:4]
    src = cv2.imread(a)
    cv2.imwrite(b, {'oil': oil, 'watercolour': watercolour, 'inkwash': inkwash, 'gouache': gouache}[style](src))

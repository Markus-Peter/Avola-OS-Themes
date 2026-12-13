"""Ink-and-watercolour painting of a rendered picture (the look Markus picked, round 12).
Usage: python paint.py in.png out.png   – needs numpy and OpenCV only."""
import os, sys
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pylib'))
import numpy as np, cv2

def lum(im): return cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)

def paper(h, w, seed=5):
    rng = np.random.default_rng(seed)
    fib = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 1.2)
    big = cv2.GaussianBlur(rng.standard_normal((h // 8 + 1, w // 8 + 1)).astype(np.float32), (0, 0), 2)
    big = cv2.resize(big, (w, h))
    return fib * .5 + big * .8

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

if __name__ == '__main__':
    a, b = sys.argv[1:3]
    cv2.imwrite(b, inkwash(cv2.imread(a)))

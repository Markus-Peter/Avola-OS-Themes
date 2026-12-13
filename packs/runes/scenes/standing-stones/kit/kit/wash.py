"""Loose watercolour painting of a rendered picture – soft washes, little detail (set picked 2026-12-13, 1080p).
Usage: python wash.py in.png out.png   – needs numpy and OpenCV only."""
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

def wash(src):
    """Loose watercolour (picked 2026-12-13) – big soft washes, only the main shapes inked, strong paper."""
    h, w = src.shape[:2]; k = w / 1200
    g = .6; lut = np.array([((i / 255) ** g) * 255 for i in range(256)], np.uint8); inv = np.array([((i / 255) ** (1 / g)) * 255 for i in range(256)], np.uint8)
    lift = cv2.LUT(src, lut)
    sm = cv2.pyrMeanShiftFiltering(lift, int(15 * k), 34)
    sm = cv2.pyrMeanShiftFiltering(sm, int(9 * k), 26)
    sm = cv2.bilateralFilter(sm, 9, 40, 9)
    sm = cv2.LUT(sm, inv).astype(np.float32)
    paper_col = np.array([224, 234, 241], np.float32)
    out = sm * .82 + paper_col * .18 * (np.clip(sm, 0, 255) / 255 * .4 + .6)
    L = lum(np.clip(sm, 0, 255).astype(np.uint8))
    pool = np.clip(np.abs(cv2.Laplacian(cv2.GaussianBlur(L, (0, 0), 2.5 * k ** .5), cv2.CV_32F)) / 9, 0, 1)
    out *= (1 - pool[..., None] * .28)
    p = paper(h, w)
    out *= (1 + (p * .09)[..., None] * (1 - L[..., None] / 255 * .5))
    out = cv2.addWeighted(out, .65, cv2.GaussianBlur(out, (0, 0), 2.5 * k), .35, 0)          # colours bleed into each other
    ed = cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(lift, cv2.COLOR_BGR2GRAY), (0, 0), 3 * k ** .5), 55, 140).astype(np.float32) / 255
    out *= (1 - np.clip(cv2.GaussianBlur(ed, (0, 0), .8) * .8, 0, .55))[..., None]
    hot = np.clip((src.max(2).astype(np.float32) - 190) / 65, 0, 1)[..., None]
    s = src.astype(np.float32); out = out * (1 - hot) + s * hot + cv2.GaussianBlur(s * hot, (0, 0), 7 * k) * .6
    return np.clip(out, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    a, b = sys.argv[1:3]
    cv2.imwrite(b, wash(cv2.imread(a)))

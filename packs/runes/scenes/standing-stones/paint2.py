"""Heavier painted looks (round 15): fewer details, broader paint. Built on painterly.py."""
import sys, numpy as np, cv2
from painterly import strokes, lum, paper, canvas_weave

def heavy_wash(src):
    """A: loose watercolour – big soft washes, only the main shapes inked, strong paper."""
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

def heavy_gouache(src):
    """B: gouache – flat opaque colour shapes from a small palette, broad visible brush strokes, matte."""
    h, w = src.shape[:2]; k = w / 1200
    Z = cv2.GaussianBlur(src, (0, 0), 2.5 * k).reshape(-1, 3).astype(np.float32)
    _, _, cen = cv2.kmeans(Z[::11], 18, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 15, 1), 2, cv2.KMEANS_PP_CENTERS)
    def quant(ref):
        d = ((ref.reshape(-1, 1, 3) - cen[None]) ** 2).sum(2); q = cen[d.argmin(1)].reshape(ref.shape)
        return q * .8 + ref * .2
    base = cv2.pyrMeanShiftFiltering(src, int(6 * k), 24)
    out, hm = strokes(base, tuple(max(1, round(r * k)) for r in (11, 6, 3)), T=13, maxlen=8, minlen=2, fc=.6, alpha=1.0, jitter=5, bristles=False, seed=9, quant=quant)
    out = out * .93 + 12
    ed = cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(src, cv2.COLOR_BGR2GRAY), (0, 0), 2.2 * k ** .5), 50, 130).astype(np.float32) / 255
    out *= (1 - np.clip(cv2.GaussianBlur(ed, (0, 0), 1.0 * k ** .5) * .6, 0, .45))[..., None]          # a few dark brush outlines keep the shapes readable
    out *= (1 + paper(h, w, 8)[..., None] * .03)
    hot = np.clip((src.max(2).astype(np.float32) - 190) / 65, 0, 1)[..., None]
    s = src.astype(np.float32); out = out * (1 - hot) + s * hot + cv2.GaussianBlur(s * hot, (0, 0), 6 * k) * .5
    return np.clip(out, 0, 255).astype(np.uint8)

def heavy_oil(src):
    """C: loose oil – large bristly strokes, thick paint catching the light, no fine detail."""
    h, w = src.shape[:2]; k = w / 1200
    base = cv2.pyrMeanShiftFiltering(src, int(5 * k), 22)
    out, hm = strokes(base, tuple(max(1, round(r * k)) for r in (12, 6, 3)), T=15, maxlen=9, minlen=3, fc=.55, alpha=.96, jitter=9, bristles=True, seed=7)
    hm = cv2.GaussianBlur(hm, (0, 0), 1.2 * k) + canvas_weave(h, w) * .1
    gx = cv2.Sobel(hm, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(hm, cv2.CV_32F, 0, 1, ksize=3)
    shade = np.clip(1 + (-gx - gy) * .28, .8, 1.2)
    L = lum(src); hp = L - cv2.GaussianBlur(L, (0, 0), 3 * k)
    out = out * shade[..., None] + hp[..., None] * .25                                                 # just enough form under the paint
    hot = np.clip((src.max(2).astype(np.float32) - 190) / 65, 0, 1)[..., None]
    s = src.astype(np.float32); out = out * (1 - hot * .7) + s * hot * .7 + cv2.GaussianBlur(s * hot, (0, 0), 6 * k) * .5
    return np.clip(out, 0, 255).astype(np.uint8)

STYLES = {'wash': heavy_wash, 'gouache': heavy_gouache, 'oil': heavy_oil}
if __name__ == '__main__':
    st, a, b = sys.argv[1:4]
    cv2.imwrite(b, STYLES[st](cv2.imread(a)))

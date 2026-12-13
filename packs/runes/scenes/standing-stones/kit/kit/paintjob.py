"""One painting job (runs in its own process): paint a finished 3D picture in one style.
Styles: painted = ink and watercolour (full size), gouache and loose-watercolour (1920 x 1080)."""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__))); sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pylib'))
SIZE = {'painted': None, 'gouache': (1920, 1080), 'loose-watercolour': (1920, 1080)}

def run(task):
    style, src, dst = task
    import time, cv2
    cv2.setNumThreads(1)
    if style == 'painted':
        import paint as P; f = P.inkwash
    elif style == 'gouache':
        import gouache as G; f = G.gouache
    else:
        import wash as W; f = W.wash
    t = time.time(); tmp = dst[:-4] + '.part.png'
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im = cv2.imread(src)
    if SIZE[style] and im.shape[1] > SIZE[style][0]: im = cv2.resize(im, SIZE[style], interpolation=cv2.INTER_AREA)
    cv2.imwrite(tmp, f(im)); os.replace(tmp, dst)
    return dst, time.time() - t

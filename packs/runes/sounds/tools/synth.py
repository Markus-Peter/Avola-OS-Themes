"""Runes system sounds: 9 candidate sets (3 x std1, 3 x std2, 3 x runes), all synthesised here.
No samples from elsewhere; the chant voices sing vowels only (no words)."""
import numpy as np, os, sys, subprocess
from scipy.signal import fftconvolve, lfilter, butter, sosfilt

SR = 48000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
rng = np.random.default_rng(7)

def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)
def t_(d): return np.arange(int(d * SR)) / SR

def env(n, a=0.005, r=None, d=None):
    """attack + exponential decay (d = time constant) or linear release r at the end"""
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    if d: e = e * np.exp(-np.maximum(t - a, 0) / d)
    if r:
        k = int(r * SR); k = min(k, n)
        e[-k:] *= np.linspace(1, 0, k)
    return e

def lp(x, f, order=2):
    return sosfilt(butter(order, f / (SR / 2), 'low', output='sos'), x)

def hp(x, f, order=2):
    return sosfilt(butter(order, f / (SR / 2), 'high', output='sos'), x)

# ---------------------------------------------------------------- reverb
_IR = {}
def ir(T, size, bright):
    key = (T, size, bright)
    if key in _IR: return _IR[key]
    n = int(T * 1.6 * SR); t = np.arange(n) / SR
    out = []
    for ch in range(2):
        w = rng.standard_normal(n) * np.exp(-6.9 * t / T)
        lo = lp(w, bright * 0.35); hi = w - lo
        w = lo + hi * np.exp(-t / (T * 0.25))          # highs die faster
        pre = int(size * SR); w = np.concatenate([np.zeros(pre), w])
        out.append(w / np.sqrt(np.sum(w ** 2)))
    _IR[key] = out; return out

def reverb(x, T=1.2, mix=0.25, size=0.01, bright=9000):
    L, R = ir(T, size, bright)
    wl = fftconvolve(x, L); wr = fftconvolve(x, R)
    dry = np.concatenate([x, np.zeros(len(wl) - len(x))])
    st = np.stack([dry * (1 - mix) + wl * mix * 2.2, dry * (1 - mix) + wr * mix * 2.2], 1)
    # trim silent tail
    a = np.abs(st).max(1); idx = np.where(a > 3e-3 * a.max())[0]
    return st[: idx[-1] + 1]

# ---------------------------------------------------------------- mixing notes
def place(notes, inst, extra=2.0):
    """notes: (time, midi, dur, vel) ; inst(freq, dur, vel) -> mono array"""
    end = max(t + d for t, m, d, v in notes) + extra
    buf = np.zeros(int(end * SR))
    for t, m, d, v in notes:
        y = inst(mtof(m), d, v); i = int(t * SR)
        y = y[: len(buf) - i]; buf[i:i + len(y)] += y
    return buf

# ---------------------------------------------------------------- instruments
def glass(f, d, v):                      # std1-A: glass bell
    n = int((d + 1.6) * SR); t = np.arange(n) / SR; y = 0
    for r, a, dc in ((1, 1, .9), (2.76, .35, .35), (5.4, .15, .15), (8.9, .06, .06)):
        y = y + a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / dc)
    return v * y * env(n, .002)

def marimba(f, d, v):                    # std1-B: wooden bar
    n = int((d + 1.0) * SR); t = np.arange(n) / SR; y = 0
    for r, a, dc in ((1, 1, .45), (3.93, .25, .08), (9.2, .08, .03)):
        y = y + a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / dc)
    y += .15 * lp(rng.standard_normal(n), 3000) * np.exp(-t / .004)
    return v * y * env(n, .001)

def epiano(f, d, v):                     # std1-C: soft FM electric piano
    n = int((d + 1.4) * SR); t = np.arange(n) / SR
    idx = 1.8 * np.exp(-t / .25)
    y = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t)) * np.exp(-t / .9)
    y += .25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / .3)
    return v * y * env(n, .004)

def stone(f, d, v):                      # std2-A: struck stone (lithophone)
    n = int((d + 1.2) * SR); t = np.arange(n) / SR; y = 0
    for r, a, dc in ((1, 1, .55), (2.32, .45, .25), (4.25, .25, .12), (6.63, .12, .06), (9.38, .06, .03)):
        y = y + a * np.sin(2 * np.pi * f * r * t + rng.random() * 6) * np.exp(-t / dc)
    click = lp(rng.standard_normal(n), 2500) * np.exp(-t / .006)
    return v * (y + .5 * click) * env(n, .001)

def lyre(f, d, v):                       # std2-B: plucked lyre / kantele (Karplus-Strong)
    n = int((d + 2.0) * SR); N = int(SR / f)
    x = np.zeros(n); x[:N] = lp(rng.uniform(-1, 1, N), 4000)
    g = 0.996
    a = np.zeros(N + 2); a[0] = 1; a[N] = -g / 2; a[N + 1] = -g / 2
    y = lfilter([1], a, x)
    y = lp(y, 5000)
    return v * y / (np.abs(y).max() + 1e-9) * env(n, .001)

def horn(f, d, v):                       # std2-C: soft horn
    n = int((d + .4) * SR); t = np.arange(n) / SR
    vib = 1 + .004 * np.sin(2 * np.pi * 5 * t) * np.minimum(1, t / .4)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR; y = 0
    for k in range(1, 12): y = y + np.sin(k * ph) / k ** 1.6
    y = lp(y, 1800)
    return v * .6 * y * env(n, .08, r=.35)

def drum(f, d, v):                       # frame drum thump
    n = int(1.0 * SR); t = np.arange(n) / SR
    fr = 70 + 60 * np.exp(-t / .03)
    y = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / .25)
    y += .3 * lp(rng.standard_normal(n), 800) * np.exp(-t / .03)
    return v * y

def bell(f, d, v):                       # bronze bell for runes-C
    n = int((d + 3.0) * SR); t = np.arange(n) / SR; y = 0
    for r, a, dc in ((.5, .6, 2.5), (1, 1, 1.8), (1.19, .5, 1.2), (1.5, .35, 1.0), (2.0, .3, .7), (2.51, .2, .5), (3.01, .12, .3)):
        y = y + a * np.sin(2 * np.pi * f * r * t + rng.random() * 6) * np.exp(-t / dc)
    return v * .5 * y * env(n, .002)

# ---------------------------------------------------------------- chant voice (formant synthesis)
VOW = {  # male formants (Hz) and bandwidths
    'a': ((730, 1090, 2440, 3300), (90, 110, 160, 200), (1, .5, .25, .12)),
    'o': ((520, 860, 2410, 3300), (80, 100, 160, 200), (1, .45, .12, .08)),
    'u': ((330, 780, 2240, 3300), (70, 90, 150, 200), (1, .25, .06, .04)),
    'e': ((500, 1750, 2480, 3400), (80, 110, 160, 200), (1, .4, .3, .12)),
    'm': ((250, 1200, 2400, 3300), (60, 300, 300, 300), (1, .03, .02, .01)),  # hum
}

def chant(line, base_dur_pad=0.3, breath=.03, vib=.004, seed=0, bright=1.0):
    """line: list of (time, midi, dur, vowel). Continuous legato voice with glides and vowel morphs."""
    r = np.random.default_rng(seed)
    end = max(t + d for t, m, d, v in line) + base_dur_pad
    n = int(end * SR); t = np.arange(n) / SR
    pitch = np.zeros(n); amp = np.zeros(n)
    F = np.zeros((n, 4)); B = np.zeros((n, 4)); G = np.zeros((n, 4))
    for (t0, m, d, vw) in line:
        i0, i1 = int(t0 * SR), min(n, int((t0 + d) * SR))
        pitch[i0:i1] = mtof(m); amp[i0:i1] = 1
        f, b, g = VOW[vw]; F[i0:i1] = f; B[i0:i1] = b; G[i0:i1] = g
    # fill gaps by holding previous values (so glides are smooth), then smooth curves
    for arr in (pitch, F, B, G):
        idx = np.where((arr if arr.ndim == 1 else arr[:, 0]) > 0, np.arange(n), 0)
        np.maximum.accumulate(idx, out=idx); arr[:] = arr[idx]
        if (arr if arr.ndim == 1 else arr[:, 0])[0] == 0:
            first = np.argmax((arr if arr.ndim == 1 else arr[:, 0]) > 0); arr[:first] = arr[first]
    k = int(.06 * SR); ker = np.hanning(k); ker /= ker.sum()
    pitch = np.exp(np.convolve(np.log(pitch), ker, 'same'))
    for arr in (F, B, G):
        for j in range(4): arr[:, j] = np.convolve(arr[:, j], ker, 'same')
    ka = int(.09 * SR); ka_ = np.hanning(ka); ka_ /= ka_.sum()
    amp = np.convolve(amp, ka_, 'same')
    # natural pitch: vibrato + slow drift + jitter
    vibr = 1 + vib * np.sin(2 * np.pi * (4.6 + .3 * r.random()) * t + r.random() * 6) * np.minimum(1, t / .5)
    drift = 1 + .003 * np.convolve(r.standard_normal(n), np.ones(4800) / 4800, 'same') * 30
    f0 = pitch * vibr * drift
    ph = 2 * np.pi * np.cumsum(f0) / SR
    y = np.zeros(n)
    H = int(5000 / f0.min())
    for h in range(1, H + 1):
        fh = f0 * h
        a = np.zeros(n)
        for j in range(4):
            a += G[:, j] / (1 + ((fh - F[:, j]) / (B[:, j] / 2)) ** 2)
        a *= (fh < 5000) / h ** .95
        y += a * np.sin(h * ph)
    y += breath * .5 * lp(hp(r.standard_normal(n), 300), 4000 * bright) * np.abs(y).max()
    y *= amp
    return y / (np.abs(y).max() + 1e-9)

def choir(line, voices=3, cents=9, spread=.025, seed=0, **kw):
    out = None
    for v in range(voices):
        sh = (v - (voices - 1) / 2) * cents / 100
        dt = v * spread
        l2 = [(t + dt * (1 if i == 0 else .3), m + sh, d, w) for i, (t, m, d, w) in enumerate(line)]
        y = chant(l2, seed=seed * 10 + v, **kw)
        out = y if out is None else (np.pad(out, (0, max(0, len(y) - len(out)))) + np.pad(y, (0, max(0, len(out) - len(y)))))
    return out / voices

def mix(*parts):
    n = max(len(p) for p in parts); y = np.zeros(n)
    for p in parts: y[:len(p)] += p
    return y

def delay(x, sec):
    return np.concatenate([np.zeros(int(sec * SR)), x])

# ---------------------------------------------------------------- phrases per event
EVENTS = ['login', 'logout', 'notify', 'warning', 'error']

def mel(seq, step, dur, vel=.8):
    return [(i * step, m, dur, vel) for i, m in enumerate(seq)]

def tonal_set(inst, root, scale='major', rv=(1.0, .2), step=.11):
    s = {'major': (0, 4, 7, 12), 'penta': (0, 2, 4, 7, 9, 12)}[scale]
    up = [root + x for x in s]
    ph = {
        'login': mel(up, step, .3) + [(len(up) * step + .05, root + 12, .6, .5), (len(up) * step + .05, root + 7, .6, .4)],
        'logout': mel(up[::-1], step * 1.2, .3, .7),
        'notify': mel([root + 7, root + 12], .09, .25, .8),
        'warning': mel([root + 3, root, root + 3, root], .13, .2, .8),
        'error': [(0, root - 5, .4, .9), (0, root - 4, .4, .7), (.18, root - 12, .5, .8)],
    }
    return {e: reverb(place(p, inst), T=rv[0], mix=rv[1]) for e, p in ph.items()}

def horn_set(root=50):
    def H(notes, drums=()):
        y = place(notes, horn, .5)
        if drums: y = mix(y, place([(t, 0, .3, v) for t, v in drums], drum, .5))
        return y
    ph = {
        'login': H([(0, root, .7, .7), (.55, root + 7, .7, .7), (1.1, root + 12, 1.3, .8)], [(0, .9), (1.1, .9)]),
        'logout': H([(0, root + 12, .6, .7), (.5, root + 7, .6, .7), (1.0, root, 1.1, .7)], [(1.0, .8)]),
        'notify': H([(0, root + 7, .35, .7), (.25, root + 12, .5, .7)]),
        'warning': H([(0, root + 3, .3, .8), (.32, root + 3, .3, .8)], [(0, .7), (.32, .7)]),
        'error': H([(0, root - 1, .6, .8), (0, root + 5, .6, .5)], [(0, 1.0)]),
    }
    return {e: reverb(y, T=1.6, mix=.25) for e, y in ph.items()}

# chant phrases: D dorian around D3 (50) for male voices; vowels only, no words
D = 50
def runes_A():   # solo cantor with two doublers, melismatic
    L = {
        'login': [(0, D, .45, 'a'), (.45, D + 2, .3, 'a'), (.75, D + 3, .35, 'o'), (1.1, D + 5, .4, 'o'), (1.5, D + 7, .5, 'a'), (2.0, D + 5, .35, 'e'), (2.35, D + 7, 1.2, 'a')],
        'logout': [(0, D + 7, .45, 'a'), (.45, D + 5, .4, 'o'), (.85, D + 3, .4, 'o'), (1.25, D + 2, .4, 'u'), (1.65, D, 1.1, 'u')],
        'notify': [(0, D + 5, .25, 'a'), (.25, D + 7, .55, 'a')],
        'warning': [(0, D + 3, .32, 'o'), (.36, D + 3, .45, 'o')],
        'error': [(0, D + 1, .35, 'u'), (.35, D, .7, 'u')],
    }
    return {e: reverb(choir(l, voices=3, cents=7, spread=.02, seed=i), T=3.2, mix=.38, size=.03, bright=6000) for i, (e, l) in enumerate(L.items())}

def runes_B():   # organum: melody + parallel fourth below + octave drone, more voices
    L = {
        'login': [(0, D + 7, .5, 'a'), (.5, D + 9, .4, 'a'), (.9, D + 10, .45, 'o'), (1.35, D + 12, .5, 'a'), (1.85, D + 10, .35, 'e'), (2.2, D + 12, 1.3, 'a')],
        'logout': [(0, D + 12, .5, 'a'), (.5, D + 10, .45, 'o'), (.95, D + 9, .45, 'o'), (1.4, D + 7, 1.2, 'u')],
        'notify': [(0, D + 9, .25, 'a'), (.25, D + 12, .6, 'a')],
        'warning': [(0, D + 8, .32, 'o'), (.36, D + 8, .5, 'o')],
        'error': [(0, D + 6, .35, 'u'), (.35, D + 5, .75, 'u')],
    }
    out = {}
    for i, (e, l) in enumerate(L.items()):
        top = choir(l, voices=3, cents=8, seed=20 + i)
        fourth = choir([(t, m - 5, d, w) for t, m, d, w in l], voices=3, cents=8, seed=40 + i)
        end = max(t + d for t, m, d, w in l)
        drone = choir([(0, D - 12 + (0 if e != 'error' else -1), end, 'o')], voices=2, cents=5, seed=60 + i) * .6
        out[e] = reverb(mix(top, .8 * fourth, drone), T=3.8, mix=.42, size=.035, bright=5500)
    return out

def runes_C():   # hummed drone + short chant phrase + bronze bell
    L = {
        'login': [(0.5, D + 5, .5, 'a'), (1.0, D + 7, .45, 'o'), (1.45, D + 10, .4, 'a'), (1.85, D + 7, 1.1, 'a')],
        'logout': [(0.2, D + 7, .5, 'o'), (.7, D + 5, .5, 'o'), (1.2, D + 3, 1.0, 'u')],
        'notify': [(0, D + 7, .5, 'a')],
        'warning': [(0, D + 3, .3, 'o'), (.34, D + 3, .45, 'o')],
        'error': [(0, D + 1, .3, 'u'), (.3, D, .6, 'u')],
    }
    bells = {'login': [(0, D + 31, 1, .6)], 'logout': [(1.2, D + 24, 1, .5)], 'notify': [(0, D + 31, .5, .55)],
             'warning': [(0, D + 27, .3, .4)], 'error': [(0, D + 18, .5, .55)]}
    out = {}
    for i, (e, l) in enumerate(L.items()):
        end = max(t + d for t, m, d, w in l)
        voice = choir(l, voices=2, cents=6, seed=80 + i)
        hum = choir([(0, D - 12, end + .2, 'm')], voices=2, cents=4, seed=90 + i, breath=.01) * .55
        b = place(bells[e], bell, 2.5) * .5
        out[e] = reverb(mix(voice, hum, b), T=3.0, mix=.35, size=.03, bright=6500)
    return out

SETS = {
    'std1-a': ('Glass bells', lambda: tonal_set(glass, 84, rv=(1.0, .18))),
    'std1-b': ('Marimba', lambda: tonal_set(marimba, 72, rv=(.8, .15), step=.1)),
    'std1-c': ('Soft keys', lambda: tonal_set(epiano, 72, rv=(1.2, .2), step=.12)),
    'std2-a': ('Struck stone', lambda: tonal_set(stone, 67, rv=(1.4, .22), step=.13)),
    'std2-b': ('Lyre', lambda: tonal_set(lyre, 62, 'penta', rv=(1.3, .2), step=.1)),
    'std2-c': ('Horn and drum', horn_set),
    'runes-a': ('Cantor', runes_A),
    'runes-b': ('Choir in fifths', runes_B),
    'runes-c': ('Hum, chant and bell', runes_C),
}

def finish(st):
    # fades, loudness match (RMS of the loud part), peak limit
    st = st.copy(); k = int(.02 * SR); st[-k:] *= np.linspace(1, 0, k)[:, None]
    rms = np.sqrt(np.mean(st[: int(1.2 * SR)] ** 2) + 1e-12)
    st *= 10 ** (-20 / 20) / rms
    pk = np.abs(st).max()
    if pk > .89: st *= .89 / pk
    return st

def write(st, path):
    pcm = (np.clip(st, -1, 1) * 32767).astype('<i2').tobytes()
    for ext, args in (('.oga', ['-c:a', 'libvorbis', '-q:a', '6']), ('.mp3', ['-c:a', 'libmp3lame', '-b:a', '192k'])):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-', *args, path + ext], input=pcm, check=True)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[1:] or list(SETS)
    for sid in only:
        name, fn = SETS[sid]
        res = fn()
        for e in EVENTS:
            write(finish(res[e]), f'{OUT}/{sid}-{e}')
        print(sid, name, {e: round(len(res[e]) / SR, 1) for e in EVENTS}, flush=True)

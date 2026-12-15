"""Synthesised instruments. Nothing here uses recordings or samples – every sound is computed."""
import numpy as np
from scipy.signal import lfilter, resample_poly

from . import dsp as D
from .dsp import SR, env, hp, lp, mtof, peq


# ---------------------------------------------------------------- struck / plucked
def glass(f, d, v):
    n = int((d + 1.6) * SR); t = np.arange(n) / SR; y = 0
    for r, a, dc in ((1, 1, .9), (2.76, .35, .35), (5.4, .15, .15), (8.9, .06, .06)):
        y = y + a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / dc)
    return v * y * env(n, .002)


def marimba(f, d, v):
    n = int((d + 1.0) * SR); t = np.arange(n) / SR; y = 0
    for r, a, dc in ((1, 1, .45), (3.93, .25, .08), (9.2, .08, .03)):
        y = y + a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / dc)
    y += .15 * lp(D.rng.standard_normal(n), 3000) * np.exp(-t / .004)
    return v * y * env(n, .001)


def stone(f, d, v):
    n = int((d + 1.2) * SR); t = np.arange(n) / SR; y = 0
    for r, a, dc in ((1, 1, .55), (2.32, .45, .25), (4.25, .25, .12), (6.63, .12, .06), (9.38, .06, .03)):
        y = y + a * np.sin(2 * np.pi * f * r * t + D.rng.random() * 6) * np.exp(-t / dc)
    click = lp(D.rng.standard_normal(n), 2500) * np.exp(-t / .006)
    return v * (y + .5 * click) * env(n, .001)


def lyre(f, d, v):
    """plucked lyre / kantele (Karplus-Strong)"""
    n = int((d + 2.0) * SR); N = int(SR / f)
    x = np.zeros(n); x[:N] = lp(D.rng.uniform(-1, 1, N), 4000)
    g = 0.996
    a = np.zeros(N + 2); a[0] = 1; a[N] = -g / 2; a[N + 1] = -g / 2
    y = lp(lfilter([1], a, x), 5000)
    return v * y / (np.abs(y).max() + 1e-9) * env(n, .001)


def bell(f, d, v):
    """bronze bell (inharmonic partials)"""
    n = int((d + 3.0) * SR); t = np.arange(n) / SR; y = 0
    for r, a, dc in ((.5, .6, 2.5), (1, 1, 1.8), (1.19, .5, 1.2), (1.5, .35, 1.0), (2.0, .3, .7), (2.51, .2, .5), (3.01, .12, .3)):
        y = y + a * np.sin(2 * np.pi * f * r * t + D.rng.random() * 6) * np.exp(-t / dc)
    return v * .5 * y * env(n, .002)


def cosmic(f, d, v):
    """soft space tone: a pure sine with faint detuned octave and fifth partials, slow shimmer"""
    n = int((d + 2.2) * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * f * t) + .22 * np.sin(2 * np.pi * f * 2.004 * t + 1) + .08 * np.sin(2 * np.pi * f * 3.01 * t + 2)
    y *= 1 + .12 * np.sin(2 * np.pi * 5.5 * t)
    a = np.minimum(1, t / .025) * np.exp(-t / (.55 + d))
    return v * .8 * y * a * env(n, .001, r=.6)


def pulse(f, d, v):
    """minimal digital blip: a soft triangle, low-passed, very short"""
    n = int((d + .4) * SR); t = np.arange(n) / SR
    ph = (f * t) % 1
    y = 4 * np.abs(ph - .5) - 1
    y = lp(y, min(6000, f * 5))
    a = np.minimum(1, t / .003) * np.exp(-t / (.07 + d * .5))
    return v * y * a * env(n, .001, r=.2)


INSTRUMENTS = {"glass": glass, "marimba": marimba, "stone": stone, "lyre": lyre, "bell": bell, "cosmic": cosmic, "pulse": pulse}


# ---------------------------------------------------------------- electric guitar
def gstring(f, d, v, mute=False, r=None, bright=.5):
    """Tuned Karplus-Strong string: integer delay + allpass fractional tuning + one-zero loss filter,
    pick-position comb on the excitation, bridge-pickup comb on the output."""
    r = r or D.rng
    P = SR / f; N = int(P - .5); frac = min(max(P - N - .5, .05), .95); c = (1 - frac) / (1 + frac)
    s = .5 if mute else (.5 - .35 * bright) * min(1, (220 / f) ** .5)
    g = .93 if mute else 1 - .0012 * (82.4 / f) ** .5
    n = int((d + (.25 if mute else 3.0)) * SR)
    den = np.zeros(N + 3); den[0] = 1; den[1] += c
    den[N] -= g * (1 - s) * c; den[N + 1] -= g * ((1 - s) + s * c); den[N + 2] -= g * s
    exc = lp(r.uniform(-1, 1, int(P)), 2500 if mute else 6000 + 3000 * bright)
    k = max(1, int(.13 * P)); exc = exc - np.concatenate([np.zeros(k), exc[:-k]])
    x = np.zeros(n); x[:len(exc)] = exc
    y = lfilter([1, c], den, x)
    kb = max(1, int(.09 * P)); y = y - np.concatenate([np.zeros(kb), y[:-kb]])
    if not mute:
        rel = np.ones(n); i = int(d * SR); m = n - i
        if m > 0:
            rel[i:] = np.exp(-np.arange(m) / SR / .08)
        y *= rel
    return v * y


def guitar_di(notes, take=0):
    """notes: (t, midi, dur, vel, mute) → the pickup signal of all strings together."""
    r = np.random.default_rng(100 + take + int(D.rng.integers(0, 10 ** 6)))
    end = max(n[0] + n[2] for n in notes) + 3.2
    buf = np.zeros(int(end * SR))
    for (t0, m, d, v, mu) in notes:
        jt = t0 + (r.normal(0, .006) if take else 0)
        y = gstring(mtof(m + (r.normal(0, .04) if take else 0)), d, v, mute=mu, r=r)
        i = max(0, int(jt * SR)); y = y[:len(buf) - i]; buf[i:i + len(y)] += y
    return buf / (np.abs(buf).max() + 1e-9)


def amp(x, gain, mids=0, tight=0):
    """Overdrive (oversampled, asymmetric) + 4x12-style cabinet."""
    x = hp(x, 80 + 300 * tight)
    if mids:
        x = peq(x, 800, mids, .8)
    u = resample_poly(x, 4, 1)
    u = np.tanh(gain * u + .15) - np.tanh(.15)
    if gain > 6:
        u = np.tanh(2.2 * u)
    y = resample_poly(u, 1, 4)
    y = hp(y, 75, 2); y = peq(y, 110, 3, .9); y = peq(y, 450, -3 - 2 * tight, .9); y = peq(y, 2600, 3, 1.2)
    y = lp(lp(y, 5200, 4), 7000, 2)
    return y / (np.abs(y).max() + 1e-9)


def guitar(notes, gain, mids=0, tight=0, stereo=True, room=(.9, .14)):
    if not stereo:
        return D.reverb(amp(guitar_di(notes), gain, mids, tight), T=room[0], mix=room[1])
    L = amp(guitar_di(notes, 1), gain, mids, tight)
    R = amp(guitar_di(notes, 2), gain, mids, tight)
    n = max(len(L), len(R)); L = np.pad(L, (0, n - len(L))); R = np.pad(R, (0, n - len(R)))
    st = np.stack([.9 * L + .1 * R, .1 * L + .9 * R], 1)
    return D.reverb(st, T=room[0], mix=room[1])


# ---------------------------------------------------------------- chant voice (formant synthesis)
VOW = {  # male formants (Hz), bandwidths, gains – vowels only, no words
    'a': ((730, 1090, 2440, 3300), (90, 110, 160, 200), (1, .5, .25, .12)),
    'o': ((520, 860, 2410, 3300), (80, 100, 160, 200), (1, .45, .12, .08)),
    'u': ((330, 780, 2240, 3300), (70, 90, 150, 200), (1, .25, .06, .04)),
    'e': ((500, 1750, 2480, 3400), (80, 110, 160, 200), (1, .4, .3, .12)),
    'm': ((250, 1200, 2400, 3300), (60, 300, 300, 300), (1, .03, .02, .01)),
}


def chant(line, pad=0.3, breath=.03, vib=.004, seed=0, bright=1.0):
    """line: (time, midi, dur, vowel) – one legato voice with glides and vowel morphs."""
    r = np.random.default_rng(seed)
    end = max(t + d for t, m, d, v in line) + pad
    n = int(end * SR); t = np.arange(n) / SR
    pitch = np.zeros(n); amp_ = np.zeros(n)
    F = np.zeros((n, 4)); B = np.zeros((n, 4)); G = np.zeros((n, 4))
    for (t0, m, d, vw) in line:
        i0, i1 = int(t0 * SR), min(n, int((t0 + d) * SR))
        pitch[i0:i1] = mtof(m); amp_[i0:i1] = 1
        f, b, g = VOW[vw]; F[i0:i1] = f; B[i0:i1] = b; G[i0:i1] = g
    for arr in (pitch, F, B, G):
        col = arr if arr.ndim == 1 else arr[:, 0]
        idx = np.where(col > 0, np.arange(n), 0)
        np.maximum.accumulate(idx, out=idx); arr[:] = arr[idx]
        col = arr if arr.ndim == 1 else arr[:, 0]
        if col[0] == 0:
            first = np.argmax(col > 0); arr[:first] = arr[first]
    k = np.hanning(int(.06 * SR)); k /= k.sum()
    pitch = np.exp(np.convolve(np.log(pitch), k, 'same'))
    for arr in (F, B, G):
        for j in range(4):
            arr[:, j] = np.convolve(arr[:, j], k, 'same')
    ka = np.hanning(int(.09 * SR)); ka /= ka.sum()
    amp_ = np.convolve(amp_, ka, 'same')
    vibr = 1 + vib * np.sin(2 * np.pi * (4.6 + .3 * r.random()) * t + r.random() * 6) * np.minimum(1, t / .5)
    drift = 1 + .003 * np.convolve(r.standard_normal(n), np.ones(4800) / 4800, 'same') * 30
    f0 = pitch * vibr * drift
    ph = 2 * np.pi * np.cumsum(f0) / SR
    y = np.zeros(n)
    for h in range(1, int(5000 / f0.min()) + 1):
        fh = f0 * h
        a = np.zeros(n)
        for j in range(4):
            a += G[:, j] / (1 + ((fh - F[:, j]) / (B[:, j] / 2)) ** 2)
        a *= (fh < 5000) / h ** .95
        y += a * np.sin(h * ph)
    y += breath * .5 * lp(hp(r.standard_normal(n), 300), 4000 * bright) * np.abs(y).max()
    y *= amp_
    return y / (np.abs(y).max() + 1e-9)


def choir(line, voices=3, cents=9, spread=.025, seed=0, **kw):
    out = None
    for v in range(voices):
        sh = (v - (voices - 1) / 2) * cents / 100
        l2 = [(t + v * spread * (1 if i == 0 else .3), m + sh, d, w) for i, (t, m, d, w) in enumerate(line)]
        y = chant(l2, seed=seed * 10 + v, **kw)
        out = y if out is None else D.mix(out, y)
    return out / voices


# ---------------------------------------------------------------- natural horn (cow horn, lur)
def horn(f, d, v, bright=1.0, nasal=0.0, attack=.06, scoop=35, breath=.04, vib=.003, r=None):
    """Lip-buzzed natural horn, computed: harmonic partials whose upper ones swell in later and fade
    sooner than the low ones (the brass "bloom"), a small pitch scoop into each note, a breath burst
    at the start, gentle vibrato on long notes. bright: how far the spectrum opens when loud;
    nasal: a narrow mid resonance (small cow horn) instead of the round bronze bell of a lur."""
    r = r or D.rng
    rel = .16
    n = int((d + rel + .05) * SR); t = np.arange(n) / SR
    # amplitude: soft swell, a little overshoot, steady, then a breathy release
    a = np.clip(t / attack, 0, 1) ** 1.6
    a *= 1 + .12 * np.exp(-np.maximum(t - attack, 0) / .08) * (t > attack)
    a *= np.where(t < d, 1, np.exp(-(t - d) / (rel / 3)))
    a *= (1 - .06 * t / max(d, .2)).clip(.8, 1)          # slight fade while held
    # pitch: scoop up into the note, vibrato after a quarter second
    cents = -scoop * np.exp(-t / .045)
    cents += 100 * vib * 12 * np.sin(2 * np.pi * (5.0 + r.random() * .4) * t + r.random() * 6) * np.clip((t - .25) / .3, 0, 1)
    f0 = f * 2 ** (cents / 1200)
    ph = 2 * np.pi * np.cumsum(f0) / SR + r.random() * 6
    y = np.zeros(n)
    H = max(2, int(6000 / f))
    L = a * (.35 + .55 * v)                                # playing level: softer notes are darker
    for h in range(1, H + 1):
        k = 1 + bright * .55 * (h - 1)                     # higher partials follow a steeper power of the level
        y += (L ** k) * h ** -.9 * np.sin(h * ph + r.random() * .3)
    # bore/bell colour
    y = lp(y, 1800 + 2200 * bright)
    y = peq(y, 2 * f if nasal else 650, 3 + 4 * nasal, 1.6 + 3 * nasal)
    if nasal:
        y = peq(y, 1400, 4 * nasal, 3.0)
    # breath at the start and a whisper of air throughout
    nz = r.standard_normal(n)
    air = lp(hp(nz, 700), 3500) * (np.exp(-t / .05) * .9 + .15) * np.clip(t / .01, 0, 1) * (t < d + rel)
    y = y / (np.abs(y).max() + 1e-9) + breath * air
    return v * y * env(n, .002, r=.02)


def echo(x, delays=((.34, .30), (.71, .14)), cut=2500):
    """Mountain echo: delayed, darker copies (time s, gain), alternating left/right."""
    st = np.stack([x, x], 1) if x.ndim == 1 else x
    out = np.pad(st, ((0, int((max(t for t, g in delays) + .1) * SR)), (0, 0)))
    for i, (tt, g) in enumerate(delays):
        k = int(tt * SR)
        dk = lp(st.mean(1), cut) * g
        ch = i % 2
        out[k:k + len(dk), ch] += dk
        out[k:k + len(dk), 1 - ch] += dk * .4
    return out

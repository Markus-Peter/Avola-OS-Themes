"""Small DSP toolkit for the sound themes: filters, reverb, note placement, loudness, encoding."""
import shutil
import subprocess

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

SR = 48000
rng = np.random.default_rng(0)


def seed(n):
    """Every clip is rendered from its own seed, so a build is reproducible."""
    global rng
    rng = np.random.default_rng(n)


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env(n, a=0.005, r=None, d=None):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    if d:
        e = e * np.exp(-np.maximum(t - a, 0) / d)
    if r:
        k = min(int(r * SR), n)
        e[-k:] *= np.linspace(1, 0, k)
    return e


def lp(x, f, order=2):
    return sosfilt(butter(order, f / (SR / 2), "low", output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f / (SR / 2), "high", output="sos"), x)


def peq(x, f0, gain_db, q=1.0):
    A = 10 ** (gain_db / 40)
    w = 2 * np.pi * f0 / SR
    al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A])
    a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return lfilter(b / a[0], a / a[0], x)


_IR = {}


def _ir(T, size, bright):
    key = (T, size, bright)
    if key not in _IR:
        r = np.random.default_rng(12345)
        n = int(T * 1.6 * SR)
        t = np.arange(n) / SR
        out = []
        for _ in range(2):
            w = r.standard_normal(n) * np.exp(-6.9 * t / T)
            lo = lp(w, bright * 0.35)
            w = lo + (w - lo) * np.exp(-t / (T * 0.25))
            w = np.concatenate([np.zeros(int(size * SR)), w])
            out.append(w / np.sqrt(np.sum(w ** 2)))
        _IR[key] = out
    return _IR[key]


def reverb(x, T=1.2, mix=0.25, size=0.01, bright=9000):
    """mono or stereo in → stereo out, silent tail trimmed (-50 dB)."""
    L, R = _ir(T, size, bright)
    if x.ndim == 1:
        xl = xr = x
    else:
        xl, xr = x[:, 0], x[:, 1]
    wl, wr = fftconvolve(xl, L), fftconvolve(xr, R)
    n = len(wl)
    dl = np.pad(xl, (0, n - len(xl)))
    dr = np.pad(xr, (0, n - len(xr)))
    st = np.stack([dl * (1 - mix) + wl * mix * 2.2, dr * (1 - mix) + wr * mix * 2.2], 1)
    a = np.abs(st).max(1)
    idx = np.where(a > 3e-3 * a.max())[0]
    return st[: idx[-1] + 1]


def place(notes, inst, extra=2.0):
    """notes: (time, midi, dur, vel); inst(freq, dur, vel) → mono array."""
    end = max(t + d for t, m, d, v in notes) + extra
    buf = np.zeros(int(end * SR))
    for t, m, d, v in notes:
        y = inst(mtof(m), d, v)
        i = int(t * SR)
        y = y[: len(buf) - i]
        buf[i:i + len(y)] += y
    return buf


def mix(*parts):
    n = max(len(p) for p in parts)
    y = np.zeros((n,) + parts[0].shape[1:])
    for p in parts:
        y[: len(p)] += p
    return y


def finish(st, gain_db=0.0):
    """Fade-out, loudness match (RMS of the first 1.2 s → -20 dBFS), peak limit."""
    st = np.asarray(st, dtype=float)
    if st.ndim == 1:
        st = np.stack([st, st], 1)
    st = st.copy()
    k = min(int(0.02 * SR), len(st))
    st[-k:] *= np.linspace(1, 0, k)[:, None]
    rms = np.sqrt(np.mean(st[: int(1.2 * SR)] ** 2) + 1e-12)
    st *= 10 ** ((-20 + gain_db) / 20) / rms
    pk = np.abs(st).max()
    if pk > 0.89:
        st *= 0.89 / pk
    return st


def encode(st, path, codec="vorbis"):
    """Write stereo float audio with ffmpeg: codec 'vorbis' (.oga, what KDE plays) or 'mp3' (review copies)."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is needed to write the sound files")
    args = {"vorbis": ["-c:a", "libvorbis", "-q:a", "6"], "mp3": ["-c:a", "libmp3lame", "-b:a", "192k"]}[codec]
    pcm = (np.clip(st, -1, 1) * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", *args, str(path)],
                   input=pcm, check=True)

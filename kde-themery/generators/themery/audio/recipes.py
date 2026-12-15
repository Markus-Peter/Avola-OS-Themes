"""Sound recipes: how one sound family plays each kind of event.

A recipe turns a *kind* (login, notify, warning …) into stereo audio. Events of the freedesktop
sound-naming spec are mapped to kinds in EVENTS, so a recipe only has to know ~15 kinds.
New recipes: add a function that returns {kind: audio} for KINDS and register it in RECIPES.
"""
import zlib

import numpy as np

from . import dsp as D
from . import instruments as I

KINDS = ["login", "logout", "notify", "message", "question", "warning", "error", "success", "failure",
         "plug", "unplug", "click", "trash", "alarm", "battery"]

# freedesktop sound-naming spec names that KDE (knotify / Plasma) plays → kind
EVENTS = {
    "desktop-login": "login", "desktop-logout": "logout", "theme-demo": "login",
    "service-login": "success", "service-logout": "unplug",
    "dialog-information": "notify", "dialog-warning": "warning", "dialog-error": "error", "dialog-question": "question",
    "message-new-instant": "message", "message-new-email": "message", "message-attention": "notify",
    "complete": "success", "outcome-success": "success", "outcome-failure": "failure",
    "device-added": "plug", "device-removed": "unplug", "power-plug": "plug", "power-unplug": "unplug",
    "battery-low": "battery", "battery-caution": "warning",
    "trash-empty": "trash", "bell": "click", "audio-volume-change": "click", "alarm-clock-elapsed": "alarm",
}
GAIN = {"click": -6.0, "battery": -2.0}   # quieter kinds (dB)

# --------------------------------------------------------------- tonal templates (semitones over the root)
# (time in steps, semitone, duration s, velocity)
TONAL = {
    "login":   [(0, 0, .3, .8), (1, 4, .3, .8), (2, 7, .3, .8), (3, 12, .3, .8), (4.4, 12, .6, .5), (4.4, 7, .6, .4)],
    "logout":  [(0, 12, .3, .7), (1.2, 7, .3, .7), (2.4, 4, .3, .7), (3.6, 0, .5, .7)],
    "notify":  [(0, 7, .25, .8), (.8, 12, .3, .8)],
    "message": [(0, 4, .2, .75), (.7, 7, .2, .75), (1.4, 12, .35, .8)],
    "question": [(0, 7, .25, .75), (.9, 9, .4, .75)],
    "warning": [(0, 3, .2, .8), (1.2, 0, .2, .8), (2.4, 3, .2, .8), (3.6, 0, .3, .8)],
    "error":   [(0, -5, .4, .9), (0, -4, .4, .7), (1.6, -12, .5, .8)],
    "success": [(0, 0, .2, .75), (.7, 4, .2, .75), (1.4, 7, .2, .75), (2.1, 12, .45, .8)],
    "failure": [(0, 7, .25, .75), (1.1, 6, .25, .75), (2.2, 0, .5, .75)],
    "plug":    [(0, 0, .2, .7), (.8, 7, .35, .75)],
    "unplug":  [(0, 7, .2, .7), (.8, 0, .35, .7)],
    "click":   [(0, 12, .12, .6)],
    "trash":   [(0, 12, .15, .6), (.6, 9, .15, .6), (1.2, 7, .15, .6), (1.8, 4, .15, .6), (2.4, 0, .3, .6)],
    "battery": [(0, 3, .25, .6), (1.4, 0, .4, .6)],
}
TONAL["alarm"] = [(t + o, m, d, v) for o in (0, 5, 10) for (t, m, d, v) in TONAL["notify"]]


def tonal(inst, root, step=.11, room=(1.0, .2)):
    def render(kind):
        notes = [(t * step, root + m, d, v) for t, m, d, v in TONAL[kind]]
        T, mix = room
        if kind == "click":          # the volume click stays short in every recipe
            T, mix = min(T, .6), min(mix, .12)
        return D.reverb(D.place(notes, I.INSTRUMENTS[inst]), T=T, mix=mix)
    return render


# --------------------------------------------------------------- electric guitar riffs
def _chord(t, ms, d, v=.9, gap=.011, mute=False):
    return [(t + i * gap, m, d, v * (1 - .05 * i), mute) for i, m in enumerate(ms)]


def _note(t, m, d, v=.9, mute=False):
    return [(t, m, d, v, mute)]


E5, G5, A5 = (40, 47, 52), (43, 50, 55), (45, 52, 57)
_chug = lambda n, t0=0: sum([_chord(t0 + i * .15, E5[:2], .12, .9, gap=.004, mute=True) for i in range(n)], [])
RIFFS = {
    "login":   _chord(0, E5, .22) + _chord(.26, G5, .22) + _chord(.52, A5, 1.6),
    "logout":  _chord(0, A5, .22) + _chord(.26, G5, .22) + _chord(.52, E5, 1.4),
    "notify":  _note(0, 71, .16) + _note(.17, 76, .9),
    "message": _note(0, 64, .14) + _note(.15, 67, .14) + _note(.3, 71, .8),
    "question": _note(0, 71, .2) + _note(.22, 73, .9),
    "warning": _chug(4) + _chord(.62, E5, .6),
    "error":   _chord(0, (40, 46, 52), 1.2),
    "success": _chord(0, E5, .2) + _chord(.24, A5, 1.0),
    "failure": _chord(0, A5, .25) + _chord(.3, (40, 46, 52), 1.0),
    "plug":    _note(0, 64, .14) + _note(.15, 71, .7),
    "unplug":  _note(0, 71, .14) + _note(.15, 64, .7),
    "click":   _note(0, 76, .12, .7),
    "trash":   _note(0, 76, .1) + _note(.11, 74, .1) + _note(.22, 71, .1) + _note(.33, 69, .1) + _note(.44, 64, .5),
    "battery": _chug(2) + _note(.35, 52, .5, .8),
}
RIFFS["alarm"] = [(t + o, m, d, v, mu) for o in (0, .9, 1.8) for (t, m, d, v, mu) in RIFFS["notify"]]


def guitar(gain, mids, tight, stereo=True, room=(.9, .14)):
    def render(kind):
        return I.guitar(RIFFS[kind], gain, mids, tight, stereo=stereo, room=room)
    return render


# --------------------------------------------------------------- chant (organum: melody, fourth below, drone)
DD = 50  # D3
CHANT = {
    "login":   [(0, DD + 7, .5, 'a'), (.5, DD + 9, .4, 'a'), (.9, DD + 10, .45, 'o'), (1.35, DD + 12, .5, 'a'), (1.85, DD + 10, .35, 'e'), (2.2, DD + 12, 1.3, 'a')],
    "logout":  [(0, DD + 12, .5, 'a'), (.5, DD + 10, .45, 'o'), (.95, DD + 9, .45, 'o'), (1.4, DD + 7, 1.2, 'u')],
    "notify":  [(0, DD + 9, .25, 'a'), (.25, DD + 12, .6, 'a')],
    "message": [(0, DD + 9, .22, 'a'), (.22, DD + 10, .22, 'a'), (.44, DD + 12, .5, 'a')],
    "question": [(0, DD + 9, .3, 'o'), (.3, DD + 10, .55, 'e')],
    "warning": [(0, DD + 8, .32, 'o'), (.36, DD + 8, .5, 'o')],
    "error":   [(0, DD + 6, .35, 'u'), (.35, DD + 5, .75, 'u')],
    "success": [(0, DD + 7, .25, 'a'), (.25, DD + 9, .25, 'a'), (.5, DD + 12, .6, 'a')],
    "failure": [(0, DD + 10, .3, 'o'), (.3, DD + 7, .6, 'u')],
    "plug":    [(0, DD + 7, .25, 'a'), (.25, DD + 12, .45, 'a')],
    "unplug":  [(0, DD + 12, .25, 'o'), (.25, DD + 7, .45, 'u')],
    "battery": [(0, DD + 8, .3, 'u'), (.35, DD + 5, .5, 'u')],
}
CHANT["alarm"] = [(t + o, m, d, v) for o in (0, .9, 1.8) for (t, m, d, v) in CHANT["notify"]]
BELLS = {"click": [(0, DD + 34, .3, .5)], "trash": [(0, DD + 31, .2, .45), (.18, DD + 27, .2, .45), (.36, DD + 24, .6, .45)]}


def chant_fifths():
    def render(kind):
        if kind in BELLS:   # very short system sounds: a small bronze bell, no voices
            return D.reverb(D.place(BELLS[kind], I.bell, 2.0) * .5, T=2.4, mix=.3, size=.02, bright=6500)
        line = CHANT[kind]
        s = zlib.crc32(kind.encode()) % 1000
        top = I.choir(line, voices=3, cents=8, seed=20 + s)
        fourth = I.choir([(t, m - 5, d, w) for t, m, d, w in line], voices=3, cents=8, seed=40 + s)
        end = max(t + d for t, m, d, w in line)
        drone = I.choir([(0, DD - 12 + (-1 if kind == "error" else 0), end, 'o')], voices=2, cents=5, seed=60 + s) * .6
        return D.reverb(D.mix(top, .8 * fourth, drone), T=3.8, mix=.42, size=.035, bright=5500)
    return render


# --------------------------------------------------------------- natural horn (cow horn, lur): only the notes a
# horn without valves or holes can blow – partials of one fundamental (3 = fifth, 4 = octave, 5 = third …)
# (time s, partial, duration s, velocity)
HORN = {
    "login":   [(0, 3, .22, .7), (.24, 4, .22, .75), (.48, 5, .22, .8), (.72, 6, .95, .85)],
    "logout":  [(0, 6, .24, .75), (.28, 5, .24, .75), (.56, 4, .24, .75), (.84, 3, .85, .7)],
    "notify":  [(0, 4, .16, .7), (.19, 6, .45, .8)],
    "message": [(0, 4, .13, .7), (.15, 5, .13, .72), (.3, 6, .42, .8)],
    "question": [(0, 4, .2, .72), (.24, 5, .5, .8)],
    "warning": [(0, 3, .24, .85), (.34, 3, .45, .85)],
    "error":   [(0, 3, .3, .85), (.36, 2, .75, .8)],
    "success": [(0, 4, .13, .7), (.15, 5, .13, .72), (.3, 6, .13, .75), (.45, 8, .55, .8)],
    "failure": [(0, 4, .28, .78), (.34, 3, .65, .75)],
    "plug":    [(0, 3, .15, .7), (.18, 4, .4, .75)],
    "unplug":  [(0, 4, .15, .7), (.18, 3, .4, .7)],
    "click":   [(0, 6, .07, .6)],
    "trash":   [(0, 8, .07, .6), (.09, 6, .07, .6), (.18, 5, .07, .6), (.27, 4, .3, .6)],
    "battery": [(0, 3, .25, .6), (.35, 2, .5, .6)],
}
HORN["alarm"] = [(t + o, p, d, v) for o in (0, .9, 1.8) for (t, p, d, v) in HORN["notify"]]


def _horn_line(line, root, **kw):
    end = max(t + d for t, p, d, v in line) + .4
    buf = np.zeros(int(end * D.SR))
    for t, p, d, v in line:
        f = D.mtof(root) * p
        y = I.horn(f, d, v, attack=min(.06, d * .3), **kw)
        i = int(t * D.SR)
        y = y[: len(buf) - i]
        buf[i:i + len(y)] += y
    return buf


def horn(root, bright, nasal, room, mountain=False, drone=0.0):
    def render(kind):
        line = HORN[kind]
        y = _horn_line(line, root, bright=bright, nasal=nasal)
        if drone and kind not in ("click", "trash"):
            end = max(t + d for t, p, d, v in line)
            y = D.mix(y, drone * _horn_line([(0, 2, end, .6)], root, bright=bright * .6, nasal=nasal, vib=0))
        if mountain:
            y = I.echo(y)
        T, m = room[0], room[1]
        if kind in ("click", "trash"):          # short system sounds: a small room, so they don't ring on
            T, m = min(T, .8), min(m, .12)
        return D.reverb(y, T=T, mix=m, size=room[2] if len(room) > 2 else .01, bright=7000)
    return render


RECIPES = {
    "glass-bells": (tonal("glass", 84, step=.11, room=(1.0, .18)), "Clear glass bell tones."),
    "marimba": (tonal("marimba", 72, step=.10, room=(.8, .15)), "Short wooden mallet tones."),
    "struck-stone": (tonal("stone", 67, step=.13, room=(1.4, .22)), "Tuned stones struck with a mallet."),
    "lyre": (tonal("lyre", 62, step=.10, room=(1.3, .2)), "A plucked lyre / kantele."),
    "guitar-light": (guitar(2.2, 4, 0, stereo=False, room=(1.1, .16)), "Electric guitar, light overdrive."),
    "guitar-crunch": (guitar(9, 5, .2), "Electric guitar, classic crunch, double-tracked."),
    "guitar-high-gain": (guitar(45, 6, .6, room=(.8, .1)), "Electric guitar, high gain, double-tracked."),
    "chant-fifths": (chant_fifths(), "Vowel-only monk chant in fifths over a drone, stone-church reverb."),
    "cosmic": (tonal("cosmic", 79, step=.13, room=(3.2, .38)), "Soft space tones with a long shimmering echo."),
    "pulse": (tonal("pulse", 76, step=.075, room=(.5, .1)), "Minimal digital blips, short and dry."),
    "horn-cow": (horn(52, .6, .6, (.7, .1), mountain=True), "Small cow horn (bukkehorn), mountain echo."),
    "horn-lur": (horn(38, .9, 0, (1.6, .2)), "Bronze lur, warm and round."),
    "horn-hall": (horn(33, .7, 0, (3.2, .36, .03), drone=.45), "Deep horn over a low held note, stone-hall reverb."),
}


def render(recipe, kind):
    """One finished clip (stereo, loudness-matched) for a recipe and kind; reproducible."""
    fn, _ = RECIPES[recipe]
    D.seed(zlib.crc32(f"{recipe}/{kind}".encode()))
    return D.finish(fn(kind), GAIN.get(kind, 0.0))

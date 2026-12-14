"""Runes icon art for the KDE-Themery generators (kde-themery/generators/themery/parts/icons.py).

The pack-specific part of the icon build: which apps, what each app's engraving looks like (traced from its own
icon, a hand drawing or a picked variant) and how it is carved into a stone. The generator does sizes, styles,
theme files and names. Same logic as build_full.py.

Needs RUNES_ICON_SRC = folder with the apps' original icons (Package-Icon-List, not in git).
"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_cwd = os.getcwd()
sys.path.insert(0, HERE)
from defs2 import items as _items, picks, KIND, STEPS, HAND, VAR, hand, icon, lines   # noqa: E402  (chdir()s into ../data)
FP = json.load(open('final_picks.json'))
NAMES = json.load(open('icon_names.json'))
os.chdir(_cwd)
IDX = {a['slug']: i for i, a in enumerate(_items)}


def apps():
    """[(slug, display name, [icon names – first is the file, the rest become symlinks])]"""
    return [(a['slug'], a['name'], NAMES[a['slug']]) for a in _items]


def engraving(s):
    """The app's symbol as a float map 0..1 (512 px) and its scale inside the stone."""
    o = FP.get(s, FP.get('default', 2))
    if s in VAR:
        return hand(VAR[s][o - 1][1], STEPS[1][0]), STEPS[1][1]
    if s == 'vscodium':
        from extract import load
        al = load(s, 512)[..., 3].astype(np.float32) / 255
        sil = cv2.erode((al > .5).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
        return cv2.GaussianBlur(sil, (0, 0), 1.5), STEPS[o - 1][1]
    w, sc = STEPS[o - 1]
    return (hand(HAND[s], w) if s in HAND else lines(s, width=w)[0]), sc


def stone(s, e, sc, dark):
    """The full runes icon: the engraving cut through the stone shape picked for the app (BGRA, large)."""
    k = KIND[picks.get(s, {}).get('pick') or 'A']
    return icon(e, dark, '#000000', k, IDX[s] + 3, sc, FP.get('dark_mode' if dark else 'light_mode', 'cut'))

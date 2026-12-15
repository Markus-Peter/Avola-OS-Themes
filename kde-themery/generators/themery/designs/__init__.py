"""Designs drawn as SVG (with filters) and rendered to pictures with rsvg-convert – used by the style-kit parts."""
import sys
from pathlib import Path

_kit = str(Path(__file__).resolve().parents[3] / 'colour-maker')
if _kit not in sys.path:
    sys.path.insert(0, _kit)

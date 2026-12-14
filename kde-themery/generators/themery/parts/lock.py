"""Part: lock screen – a look-and-feel package; see lnf.py for the levels and the layout."""
from . import lnf

KIND = lnf.KIND


def build(spec, out, only=None, preview=False):
    lnf.build_part(spec, out, 'lock', only=only, preview=preview)

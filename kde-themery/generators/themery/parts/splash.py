"""Part: splash after login – a look-and-feel package; see lnf.py for the levels and the layout."""
from . import lnf

KIND = lnf.KIND


def build(spec, out, only=None, preview=False):
    lnf.build_part(spec, out, 'splash', only=only, preview=preview)

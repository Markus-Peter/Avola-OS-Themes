"""Registry of the parts the generators can build. Each module has build(spec, out, only=None, preview=False)."""
from . import colours, decoration, icons, kvantum, plasma, sounds

PARTS = {
    "sounds": sounds,
    "colours": colours,
    "plasma": plasma,
    "icons": icons,
    "decoration": decoration,
    "kvantum": kvantum,
}

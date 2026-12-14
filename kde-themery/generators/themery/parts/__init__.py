"""Registry of the parts the generators can build. Each module has build(spec, out, only=None, preview=False)."""
from . import colours, sounds

PARTS = {
    "sounds": sounds,
    "colours": colours,
}

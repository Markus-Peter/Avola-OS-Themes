"""Registry of the parts the generators can build. Each module has build(spec, out, only=None, preview=False)."""
from . import colours, cursors, decoration, grub, icons, kit, kit_extras, kit_startup, kvantum, lock, plymouth, plasma, sddm, splash, sounds

PARTS = {
    "sounds": sounds,
    "colours": colours,
    "plasma": plasma,
    "icons": icons,
    "decoration": decoration,
    "kvantum": kvantum,
    "cursors": cursors,
    "grub": grub,
    "plymouth": plymouth,
    "sddm": sddm,
    "lock": lock,
    "splash": splash,
    "kit": kit,
    "kit-extras": kit_extras,
    "kit-startup": kit_startup,
}

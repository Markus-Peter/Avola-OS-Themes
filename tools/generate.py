#!/usr/bin/env python3
"""Gladsheim themes: palettes/*.json  →  dist/ (ready-made files for each desktop).

  python3 tools/generate.py           write dist/
  python3 tools/generate.py --check   fail if dist/ is not what the palettes give

Every palette has a dark and a light variant. For each one this writes:
  dist/kde/<Id>.colors                 KDE colour scheme (Plasma, Qt/KDE apps)
  dist/konsole/<Id>.colorscheme        Konsole terminal colours
  dist/gtk/<slug>-<mode>/gtk-4.0.css   GTK4 / libadwaita named colours (Nautilus, …)
  dist/gtk/<slug>-<mode>/gtk-3.0.css   GTK3 named colours
  dist/env/<slug>-<mode>.env           the colours as shell variables
  dist/index.tsv                       slug, mode, id, name – one line per variant

<Id> is the name without spaces + Dark/Light, e.g. GladsheimDark, GladsheimEmberLight.
Only the standard library; same input → byte-identical output.
dist/avola/ is not made here: tools/avola.py makes it (it needs Qt), and this script leaves it alone.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAL = ROOT / "palettes"
DIST = ROOT / "dist"
OWN = lambda rel: not rel.startswith("avola/")    # dist/avola/ belongs to tools/avola.py


# --- colour helpers ---------------------------------------------------------
def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexc(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in c)


def mix(a, b, t):
    """t=0 → a, t=1 → b"""
    a, b = rgb(a), rgb(b)
    return hexc(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))


def lum(h):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def on(bg, dark="#11141f", light="#ffffff"):
    """readable text colour on bg"""
    lb = lum(bg)
    c_light = (1.05) / (lb + 0.05)
    c_dark = (lb + 0.05) / (lum(dark) + 0.05)
    return light if c_light >= c_dark else dark


def kde(h):
    return ",".join(str(v) for v in rgb(h))


# --- roles: one place that decides what each colour is used for --------------
def roles(p, mode):
    v = p[mode]
    dark = mode == "dark"
    bg = v["bg_color"]
    r = {
        "bg": bg,                                   # windows
        "view": mix(bg, "#000000", 0.25) if dark else v["primary_container_bg"],  # lists, text areas
        "card": v["primary_container_bg"],          # buttons, cards, popovers
        "card2": v["secondary_container_bg"],       # hover, alternate rows
        "fg": v["text_tint"],
        "dim": v["neutral_tint"],
        "accent": v["accent"],
        "accent2": v["window_hint"],                # second accent (active window, visited links)
        "red": v["destructive"],
        "green": v["success"],
        "yellow": v["warning"],
    }
    r["accent_fg"] = on(r["accent"], dark="#11141f" if dark else v["text_tint"])
    r["header"] = bg if dark else mix(bg, v["secondary_container_bg"], 0.35)
    return r


# --- writers ------------------------------------------------------------------
def kde_scheme(ident, name, r, dark):
    def group(section, back, alt, fore):
        return (f"[Colors:{section}]\n"
                f"BackgroundAlternate={kde(alt)}\n"
                f"BackgroundNormal={kde(back)}\n"
                f"DecorationFocus={kde(r['accent'])}\n"
                f"DecorationHover={kde(r['accent'])}\n"
                f"ForegroundActive={kde(r['accent'])}\n"
                f"ForegroundInactive={kde(r['dim'])}\n"
                f"ForegroundLink={kde(r['accent'])}\n"
                f"ForegroundNegative={kde(r['red'])}\n"
                f"ForegroundNeutral={kde(r['yellow'])}\n"
                f"ForegroundNormal={kde(fore)}\n"
                f"ForegroundPositive={kde(r['green'])}\n"
                f"ForegroundVisited={kde(r['accent2'])}\n\n")
    alt_view = mix(r["view"], r["card"], 0.35)
    s = ""
    s += group("Button", r["card"], r["card2"], r["fg"])
    s += group("Complementary", r["view"], r["bg"], r["fg"])
    s += group("Header", r["header"], r["bg"], r["fg"])
    s += group("Header][Inactive", r["header"], r["bg"], r["fg"])
    s += group("Selection", r["accent"], mix(r["accent"], r["accent2"], 0.5), r["accent_fg"])
    s += group("Tooltip", r["card"], r["card2"], r["fg"])
    s += group("View", r["view"], alt_view, r["fg"])
    s += group("Window", r["bg"], r["card"], r["fg"])
    s += ("[ColorEffects:Disabled]\nColor=" + kde(r["bg"]) + "\nColorAmount=0.3\nColorEffect=2\n"
          "ContrastAmount=0.65\nContrastEffect=1\nIntensityAmount=0.1\nIntensityEffect=2\n\n"
          "[ColorEffects:Inactive]\nChangeSelectionColor=true\nColor=" + kde(r["dim"]) + "\n"
          "ColorAmount=0.025\nColorEffect=2\nContrastAmount=0.1\nContrastEffect=2\nEnable=false\n"
          "IntensityAmount=0\nIntensityEffect=0\n\n")
    s += f"[General]\nColorScheme={ident}\nName={name}\nshadeSortColumn=true\n\n"
    s += "[KDE]\ncontrast=4\n\n"
    s += ("[WM]\n"
          f"activeBackground={kde(r['header'])}\n"
          f"activeBlend={kde(r['accent2'])}\n"
          f"activeForeground={kde(r['fg'])}\n"
          f"inactiveBackground={kde(r['header'])}\n"
          f"inactiveBlend={kde(r['dim'])}\n"
          f"inactiveForeground={kde(r['dim'])}\n")
    return s


def konsole_scheme(name, r, dark):
    black = r["card2"] if dark else r["fg"]
    white = r["fg"] if dark else r["dim"]
    cyan = mix(r["accent"], r["green"], 0.5)
    base = [black, r["red"], r["green"], r["yellow"], r["accent"], r["accent2"], cyan, white]
    lift = "#ffffff" if dark else "#000000"
    s = ""
    s += f"[Background]\nColor={kde(r['view'])}\n\n[BackgroundIntense]\nColor={kde(r['bg'])}\n\n"
    s += f"[BackgroundFaint]\nColor={kde(r['view'])}\n\n"
    for i, c in enumerate(base):
        s += f"[Color{i}]\nColor={kde(c)}\n\n"
        s += f"[Color{i}Intense]\nColor={kde(mix(c, lift, 0.2))}\n\n"
        s += f"[Color{i}Faint]\nColor={kde(mix(c, r['view'], 0.35))}\n\n"
    s += f"[Foreground]\nColor={kde(r['fg'])}\n\n[ForegroundIntense]\nColor={kde(mix(r['fg'], lift, 0.3))}\n\n"
    s += f"[ForegroundFaint]\nColor={kde(r['dim'])}\n\n"
    s += f"[General]\nBlur=false\nColorRandomization=false\nDescription={name}\nOpacity=1\nWallpaper=\n"
    return s


def gtk4(name, r):
    c = {
        "accent_color": r["accent"], "accent_bg_color": r["accent"], "accent_fg_color": r["accent_fg"],
        "destructive_color": r["red"], "destructive_bg_color": r["red"], "destructive_fg_color": on(r["red"]),
        "success_color": r["green"], "success_bg_color": r["green"], "success_fg_color": on(r["green"]),
        "warning_color": r["yellow"], "warning_bg_color": r["yellow"], "warning_fg_color": on(r["yellow"]),
        "error_color": r["red"], "error_bg_color": r["red"], "error_fg_color": on(r["red"]),
        "window_bg_color": r["bg"], "window_fg_color": r["fg"],
        "view_bg_color": r["view"], "view_fg_color": r["fg"],
        "headerbar_bg_color": r["header"], "headerbar_fg_color": r["fg"],
        "headerbar_border_color": r["card"], "headerbar_backdrop_color": r["bg"],
        "sidebar_bg_color": r["bg"], "sidebar_fg_color": r["fg"], "sidebar_backdrop_color": r["bg"],
        "secondary_sidebar_bg_color": r["bg"], "secondary_sidebar_fg_color": r["fg"],
        "card_bg_color": r["card"], "card_fg_color": r["fg"],
        "dialog_bg_color": r["card"], "dialog_fg_color": r["fg"],
        "popover_bg_color": r["card"], "popover_fg_color": r["fg"],
        "thumbnail_bg_color": r["card"], "thumbnail_fg_color": r["fg"],
    }
    s = f"/* Gladsheim – {name}. Generated by themes/tools/generate.py – do not edit. */\n"
    s += "".join(f"@define-color {k} {v};\n" for k, v in c.items())
    return s


def gtk3(name, r):
    c = {
        "theme_bg_color": r["bg"], "theme_fg_color": r["fg"],
        "theme_base_color": r["view"], "theme_text_color": r["fg"],
        "theme_selected_bg_color": r["accent"], "theme_selected_fg_color": r["accent_fg"],
        "insensitive_bg_color": r["bg"], "insensitive_fg_color": r["dim"],
        "borders": r["card2"], "warning_color": r["yellow"], "error_color": r["red"],
        "success_color": r["green"],
    }
    s = f"/* Gladsheim – {name}. Generated by themes/tools/generate.py – do not edit. */\n"
    s += "".join(f"@define-color {k} {v};\n" for k, v in c.items())
    return s


def env(p, mode, ident, r):
    lines = [f"SLUG={p['slug']}", f"MODE={mode}", f"ID={ident}", f"NAME='{p[mode]['name']}'"]
    lines += [f"{k.upper()}='{v}'" for k, v in sorted(r.items())]
    # Backdrop colours (wallpapers, login screen): glow in the middle, mid, outer edge, halo
    w = p.get("wallpaper", {})
    for k in ("glow", "mid", "outer", "halo"):
        if k in w:
            lines.append(f"WALL_{k.upper()}='{w[k]}'")
    return "\n".join(lines) + "\n"


def build():
    files = {}
    index = []
    default = (PAL / "DEFAULT").read_text().strip()
    slugs = sorted(f.stem for f in PAL.glob("*.json"))
    if default not in slugs:
        sys.exit(f"palettes/DEFAULT names '{default}', which has no palette file")
    slugs.remove(default)
    slugs.insert(0, default)                   # default first in the index
    for slug in slugs:
        p = json.loads((PAL / f"{slug}.json").read_text())
        if p["slug"] != slug:
            sys.exit(f"palettes/{slug}.json: slug is '{p['slug']}'")
        for mode in ("dark", "light"):
            name = p[mode]["name"]
            ident = name.replace(" ", "")
            r = roles(p, mode)
            dark = mode == "dark"
            files[f"kde/{ident}.colors"] = kde_scheme(ident, name, r, dark)
            files[f"konsole/{ident}.colorscheme"] = konsole_scheme(name, r, dark)
            files[f"gtk/{slug}-{mode}/gtk-4.0.css"] = gtk4(name, r)
            files[f"gtk/{slug}-{mode}/gtk-3.0.css"] = gtk3(name, r)
            files[f"env/{slug}-{mode}.env"] = env(p, mode, ident, r)
            index.append(f"{slug}\t{mode}\t{ident}\t{name}")
    files["index.tsv"] = "slug\tmode\tid\tname\n" + "\n".join(index) + "\n"
    return files


def main():
    files = build()
    if "--check" in sys.argv:
        bad = [k for k, v in files.items() if not (DIST / k).is_file() or (DIST / k).read_text() != v]
        extra = [str(f.relative_to(DIST)) for f in DIST.rglob("*") if f.is_file()
                 and OWN(f.relative_to(DIST).as_posix()) and str(f.relative_to(DIST)) not in files]
        if bad or extra:
            print("dist/ is out of date – run: python3 tools/generate.py", file=sys.stderr)
            for k in bad + extra:
                print(f"  {k}", file=sys.stderr)
            sys.exit(1)
        print(f"dist/ up to date ({len(files)} files)")
        return
    if DIST.exists():
        for f in sorted(DIST.rglob("*"), reverse=True):
            rel = f.relative_to(DIST).as_posix()
            if rel == "avola" or not OWN(rel):
                continue
            f.unlink() if f.is_file() else f.rmdir()
    for k, v in files.items():
        (DIST / k).parent.mkdir(parents=True, exist_ok=True)
        (DIST / k).write_text(v)
    print(f"wrote {len(files)} files to dist/")


if __name__ == "__main__":
    main()

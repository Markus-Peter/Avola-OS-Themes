"""Part: colour schemes with the text-colour switch.

The standard KDE colour schemes come from the themes repo's dist/kde/<Id>.colors (tools/generate.py).
This part writes, for every palette variant, a second scheme whose *interface* text takes the theme
colour: the foregrounds of Window, Button, Header (+ inactive), Tooltip and Complementary, and the
title-bar text ([WM] activeForeground). View (documents, editors, file lists, web pages) is untouched.
The colour is the palette accent, made lighter (dark mode) or darker (light mode) until it reaches
WCAG contrast 4.5:1 on that area's background.

Output: <out>/colours/<Id><suffix>.colors     Switch: plasma-apply-colorscheme <Id><suffix>
"""
import json

from .. import spec as S

KIND = "kde-colour-scheme"
TINT = ("Colors:Window", "Colors:Button", "Colors:Header", "Colors:Header][Inactive", "Colors:Tooltip", "Colors:Complementary")
MIN_CONTRAST = 4.5


def rgb(s):
    if s.startswith("#"):
        s = s.lstrip("#"); return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in s.split(","))


def lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in c)
    return .2126 * r + .7152 * g + .0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + .05) / (lb + .05)


def mixc(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def readable(accent, bg, dark):
    """accent, moved towards white (dark mode) or black (light mode) just enough for MIN_CONTRAST."""
    target = (255, 255, 255) if dark else (0, 0, 0)
    for k in range(0, 101):
        c = mixc(accent, target, k / 100)
        if contrast(c, bg) >= MIN_CONTRAST:
            return c, k / 100
    return target, 1.0


def parse(text):
    """→ list of (section or None, line) keeping order, and {section: {key: value}}."""
    sec, rows, data = None, [], {}
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            sec = s[1:-1]; data.setdefault(sec, {})
        elif "=" in s and sec is not None:
            k, v = s.split("=", 1); data[sec][k] = v
        rows.append((sec, line))
    return rows, data


def tinted(text, accent, dark, cid, name):
    rows, data = parse(text)
    new, report = {}, {}
    for sec in TINT:
        if sec in data and "BackgroundNormal" in data[sec]:
            c, k = readable(accent, rgb(data[sec]["BackgroundNormal"]), dark)
            new[(sec, "ForegroundNormal")] = c; report[sec] = k
    if "WM" in data:
        c, k = readable(accent, rgb(data["WM"]["activeBackground"]), dark)
        new[("WM", "activeForeground")] = c; report["WM"] = k
    out = []
    for sec, line in rows:
        s = line.strip()
        if "=" in s and sec is not None and not s.startswith("["):
            k = s.split("=", 1)[0]
            if (sec, k) in new:
                line = f"{k}=" + ",".join(str(v) for v in new[(sec, k)])
            elif sec == "General" and k == "ColorScheme":
                line = f"ColorScheme={cid}"
            elif sec == "General" and k == "Name":
                line = f"Name={name}"
        out.append(line)
    return "\n".join(out) + "\n", new, report


def build(spec, out, only=None, preview=False):
    cfg = spec["parts"]["colours"]
    suffix, name_suffix = cfg["suffix"], cfg["name_suffix"]
    odir = out / "colours"; odir.mkdir(parents=True, exist_ok=True)
    made, previews = [], []
    for slug, mode, cid, name in S.palettes():
        if only and cid not in only:
            continue
        pal = json.loads((S.ROOT / "palettes" / f"{slug}.json").read_text())
        accent = rgb(pal[mode]["accent"])
        base = (S.DIST / "kde" / f"{cid}.colors").read_text()
        tid = cid + suffix
        text, new, report = tinted(base, accent, mode == "dark", tid, name + name_suffix)
        (odir / f"{tid}.colors").write_text(text)
        moved = max(report.values())
        print(f"[colours] {tid}: accent {pal[mode]['accent']}, lightened/darkened up to {moved:.0%} for {MIN_CONTRAST}:1", flush=True)
        made.append({"palette": slug, "mode": mode, "standard": cid, "theme-text": tid})
        previews.append((slug, mode, cid, name, base, text))
    if preview:
        from ..preview import colours as P
        P.sheets(previews, out / "preview" / "colours")
    path = spec["_dir"] / "pack.json"
    pj = json.loads(path.read_text())
    pj.setdefault("parts", {})["colours"] = {
        "kind": KIND, "per": "palette",
        "about": "text-colour switch: 'standard' = the palette's own scheme (dist/kde), 'theme-text' = interface text in the theme colour",
        "variants": {"standard": "<Id>", "theme-text": "<Id>" + suffix},
        "schemes": made if not only else pj.get("parts", {}).get("colours", {}).get("schemes", made),
    }
    path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + "\n")

"""Review sheets for the colour part: a small app window per scheme, standard vs theme text."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ..parts.colours import parse, rgb

FONT = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
FONTB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def window(text, w=520, h=168):
    _, d = parse(text)
    c = lambda sec, key: rgb(d[sec][key])
    im = Image.new("RGB", (w, h), c("Colors:Window", "BackgroundNormal"))
    g = ImageDraw.Draw(im)
    f, fb = _font(FONT, 13), _font(FONTB, 13)
    g.rectangle([0, 0, w, 28], fill=c("WM", "activeBackground"))
    g.text((12, 7), "Dolphin – Documents", font=fb, fill=c("WM", "activeForeground"))
    g.rectangle([0, 28, w, 56], fill=c("Colors:Header", "BackgroundNormal"))
    for i, t in enumerate(("File", "Edit", "View", "Go", "Help")):
        g.text((12 + i * 52, 35), t, font=f, fill=c("Colors:Header", "ForegroundNormal"))
    for i, t in enumerate(("Home", "Documents", "Pictures")):
        g.text((14, 64 + i * 22), t, font=f, fill=c("Colors:Window", "ForegroundNormal"))
    g.rounded_rectangle([12, 134, 92, 158], 6, fill=c("Colors:Button", "BackgroundNormal"))
    g.text((32, 139), "Open", font=f, fill=c("Colors:Button", "ForegroundNormal"))
    g.rectangle([120, 56, w, h], fill=c("Colors:View", "BackgroundNormal"))
    g.text((134, 68), "report.odt", font=fb, fill=c("Colors:View", "ForegroundNormal"))
    for i, t in enumerate(("Document text, file names, web pages and", "terminals keep the standard colour.")):
        g.text((134, 88 + i * 18), t, font=f, fill=c("Colors:View", "ForegroundNormal"))
    g.rounded_rectangle([330, 130, 506, 158], 6, fill=c("Colors:Tooltip", "BackgroundNormal"))
    g.text((342, 136), "Tooltip: open the file", font=f, fill=c("Colors:Tooltip", "ForegroundNormal"))
    return im


def sheets(items, outdir):
    """items: (slug, mode, id, name, standard_text, tinted_text). One sheet per mode."""
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        rows = [it for it in items if it[1] == mode]
        if not rows:
            continue
        W, H, pad, lab = 520, 168, 16, 26
        bg = (20, 22, 28) if mode == "dark" else (236, 238, 244)
        fg = (230, 232, 238) if mode == "dark" else (30, 32, 40)
        sheet = Image.new("RGB", (pad * 3 + W * 2, pad + len(rows) * (H + lab + pad) + 30), bg)
        g = ImageDraw.Draw(sheet)
        fb = _font(FONTB, 15)
        g.text((pad, 10), "Standard text", font=fb, fill=fg)
        g.text((pad * 2 + W, 10), "Theme colour text", font=fb, fill=fg)
        y = 36
        for slug, m, cid, name, std, tin in rows:
            g.text((pad, y), name, font=fb, fill=fg)
            sheet.paste(window(std), (pad, y + lab))
            sheet.paste(window(tin), (pad * 2 + W, y + lab))
            y += H + lab + pad
        sheet.save(outdir / f"colours-{mode}.png")

# themes

Colour themes for Markus's image builds – one source, usable by every desktop
and distro (Gladsheim/KDE now; others later).

| Theme | Dark accent | Dark background | Light background |
|---|---|---|---|
| **Gladsheim** (default, blue) | `#4C6EF5` | `#161B29` | `#EEF0FF` |
| Ember | `#F97316` | `#1C1614` | `#FFF5EF` |
| Moss | `#22C55E` | `#121A18` | `#F0FBF4` |
| Glacier | `#38BDF8` | `#0F172A` | `#F1FAFF` |
| Blood Moon | `#E11D48` | `#1A1420` | `#FDEFF2` |
| Copper | `#F59E0B` | `#1C1814` | `#FEF8EE` |
| Aurora | `#2DD4BF` | `#11182A` | `#F0FCFB` |

The colours and the Yggdrasil logo come from the Valhalla builds (renamed);
icons, cursors and wallpapers start from scratch and will be added here later.

Formats, folders and how a change reaches an image: **[docs/HANDBOOK.md](docs/HANDBOOK.md)**.

## Layout

| Path | What |
|---|---|
| `palettes/<slug>.json` | **the source**: one theme, dark + light |
| `palettes/DEFAULT` | slug of the default theme |
| `branding/gladsheim-logo-yggdrasil.svg` | the Yggdrasil logo (boot menu, boot splash, OS logo); colour = `currentColor` |
| `tools/generate.py` | turns the palettes into `dist/` (standard library only) |
| `dist/kde/*.colors` | KDE colour schemes |
| `dist/konsole/*.colorscheme` | Konsole terminal colours |
| `dist/gtk/<slug>-<mode>/gtk-4.0.css`, `gtk-3.0.css` | GTK4/libadwaita and GTK3 named colours (Nautilus, GNOME apps) |
| `dist/env/<slug>-<mode>.env` | the colours as shell variables, for scripts |
| `dist/index.tsv` | every variant: slug, mode, id, name (default first) |

## Change a colour

1. Edit `palettes/<slug>.json`.
2. `python3 tools/generate.py` and commit `dist/` with it (the CI fails if
   `dist/` doesn't match the palettes).
3. An image picks the change up when its pinned commit of this repo is bumped.

Colour roles (which palette value becomes window, list, button, selection …)
are decided in one place: `roles()` in `tools/generate.py`.

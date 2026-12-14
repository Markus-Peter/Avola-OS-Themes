# KDE-Themery

Everything for building KDE themes, shared by all packs.

| Folder | What |
|---|---|
| `generators/` | the reusable theme generators (Python package `themery`) – build ready-to-install KDE parts from a pack's `theme.json` |
| `app/` | the KDE-Themery desktop app (Windows `.exe` + Linux AppImage) – runs render jobs, checks, packs and delivers (planned) |

## Generators

```sh
cd kde-themery/generators
python3 -m themery list
python3 -m themery build runes --part sounds [--only runes-glass,...] [--preview] [--out DIR]
```

- Input: `packs/<pack>/theme.json` – one entry per part with the levels `std1`, `std2`, `runes` (+ `extras`).
- Output: `build/<pack>/` (not in git) – e.g. `sounds/<id>/index.theme` + `stereo/*.oga`; `--preview` also writes mp3 review copies.
- Each build records the part in `packs/<pack>/pack.json` → `parts.<part>` (`kind`, ids and names per level). Gladsheim Settings reads that map; theme ids are never hard-coded in the shell.
- Same input → same output (every clip / picture has its own seed).
- Needs Python 3 with numpy, scipy and Pillow (previews), and ffmpeg (sounds).

### Parts so far
| Part | Kind | Notes |
|---|---|---|
| `colours` | KDE colour scheme | the text-colour switch: for every palette × dark/light a `<Id>ThemeText` scheme whose interface text (window, buttons, header, tooltips, complementary, title bar) uses the accent, lightened/darkened to ≥ 4.5:1 contrast; documents and web pages (View) untouched. Standard schemes stay in `dist/kde`. Switch: `plasma-apply-colorscheme <Id>ThemeText` |
| `sounds` | freedesktop sound theme | ~25 events of the sound-naming spec mapped to 15 kinds; recipes in `themery/audio/recipes.py` (glass bells, marimba, struck stone, lyre, three guitar grades, monk chant). All synthesised – no third-party samples. Switch: `kwriteconfig6 --file kdeglobals --group Sounds --key Theme <id>` |

Adding a part: a module in `themery/parts/` with `build(spec, out, only=None, preview=False)`, registered in `themery/parts/__init__.py`.

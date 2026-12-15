# Colour-maker (style kit)

Bakes a theme's colour-dependent parts for any preset or own colour mix – standard library only, about 0.1 s.

- **Shell entry point:** `python3 -I colour_maker.py --input job.json --out ~/.local/share` (interface in the
  project doc `claude/kde-shell-handover-supernova.md`, section 5a). Prints one JSON line with the ids, the
  folder-icon theme, the wallpaper picture of the `from` preset (if installed) and the colour roles.
- **Command line for tests:** `python3 -m themekit list <theme dir>` · `python3 -m themekit apply <theme dir> --preset <id> | --own <file> …`
- `themekit/` – roles (colour rules), KDE colour scheme, Plasma style, Kvantum (hairline/soft/glow), Aurorae
  border, folder icons; `make.py` ties them together.
- `styles/<theme>/` – **generated** copies of `packs/<theme>/theme.json`, `presets.json` (and the tasks SVG),
  written by `python3 -m themery build <pack> --part kit`; used when the shell passes no theme folder. Don't edit.

A new theme = `packs/<name>/theme.json` (the `style` block) + `presets.json`; then build the parts
`kit`, `kit-extras`, `kit-startup` and run `python3 -m themery.check <name>` (see `packs/midgard`).

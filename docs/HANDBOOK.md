# Themes handbook – where everything goes and in what format

For the **Themes** project: making colour themes, logos, wallpapers, icons and
cursors for Markus's image builds **Avola** (Fedora Atomic, KDE Plasma) and
**Starhaven** (planned: Arch-based, immutable, Omarchy/Hyprland).
State: 2026-12-08. Sections marked **(planned)** describe a format agreed in
advance that no build reads yet.

---

## 1. The big picture

| Repo (GitHub, owner `Markus-Peter`) | Role |
|---|---|
| **`themes`** – this repo | **The single source of every theme asset.** Distro- and desktop-neutral. |
| `Avola` | The Fedora KDE image. Pins a commit of `themes` and installs it. |
| `Avola-OS-KDE-Shell` | How KDE *applies* a theme (`avola-theme`, layouts, switches). Defines no colours. |
| `Starhaven` (not created yet) | The Arch/Omarchy image. Will pin `themes` the same way. |

**Golden rule:** a colour, logo, wallpaper or icon exists **once**, here.
Desktop-specific files are *generated* from it into `dist/<desktop>/` by
`tools/generate.py`. How a desktop applies those files belongs in that
desktop's own repo, not here.

**How a change reaches a laptop:**
1. Edit the source in `themes` (`palettes/`, `branding/`, …).
2. Run `python3 tools/generate.py` and commit source **and** `dist/` together.
   The CI (`.github/workflows/check.yml`) fails if `dist/` doesn't match.
3. Push (only after Markus's OK).
4. Bump the pin in the image repo: `Avola/build_files/versions.env` →
   `THEMES_COMMIT=<full commit hash>`. That push starts an image build (~15 min).
5. On the machine: `sudo bootc upgrade && systemctl reboot`.

Nothing changes on any image until step 4 – the pin protects the builds.

**Local copies:** Markus keeps his clones on the encrypted second disk:
`/run/media/yggdrasil/500er/GITbuilds/themes` (ext4, mounted by hand).

---

## 2. Repo layout

```
themes/
├── palettes/<slug>.json      ← SOURCE: one theme (dark + light)
├── palettes/DEFAULT          ← slug of the default theme (one line)
├── branding/                 ← SOURCE: logos (SVG, single colour)
│   └── yggdrasil-logo.svg
├── wallpapers/               ← SOURCE (planned): wallpaper designs
├── icons/                    ← SOURCE (planned): app icon drawings
├── cursors/                  ← SOURCE (planned): cursor drawings
├── packs/<name>/             ← SOURCE (in progress): theme packs, e.g. packs/runes/ (section 10)
├── tools/generate.py         ← palettes (+ later the rest) → dist/
├── dist/                     ← GENERATED – never edit by hand
│   ├── index.tsv             slug, mode, id, name (default first)
│   ├── env/<slug>-<mode>.env colours as shell variables
│   ├── kde/<Id>.colors       KDE colour schemes
│   ├── konsole/<Id>.colorscheme
│   └── gtk/<slug>-<mode>/gtk-4.0.css, gtk-3.0.css
└── docs/HANDBOOK.md          ← this file
```

Names: **slug** = lowercase, no spaces (`bloodmoon`); **mode** = `dark` |
`light`; **Id** = display name without spaces (`AvolaBloodMoonDark`).

---

## 3. Palettes – `palettes/<slug>.json` (in use)

Nine themes exist: `avola` (blue, **default**), `ember`, `moss`,
`glacier`, `bloodmoon`, `copper`, `aurora` – the Valhalla colours, renamed –
plus `gold` and `silver` (added 2026-12-13).
To add a theme: copy a file, change `slug` (= file name), names and colours,
run the generator. To change the default: edit `palettes/DEFAULT`.

### Format

All colours are `"#RRGGBB"` (6 hex digits; case doesn't matter).

```jsonc
{
  "slug": "bloodmoon",                 // = file name, lowercase, no spaces
  "title": "Blood Moon",               // short name for menus
  "name": "Avola Blood Moon",      // full name
  "dark": {                            // REQUIRED – every key below
    "name": "Avola Blood Moon Dark",   // → Id AvolaBloodMoonDark
    "bg_color": "#1A1420",             // window background
    "primary_container_bg": "#2A2030", // buttons, cards, popovers
    "secondary_container_bg": "#3A2D42", // hover, alternate rows, borders
    "text_tint": "#F1E8F2",            // normal text
    "neutral_tint": "#7A6E80",         // inactive / secondary text
    "accent": "#E11D48",               // selection, focus, links, buttons
    "window_hint": "#7C3AED",          // second accent: active window, visited links
    "success": "#7FB38A", "warning": "#F6C453", "destructive": "#E07A5F"
  },
  "light": { /* same keys as dark */ },
  "wallpaper": {                       // backdrop colours (login screen, wallpapers)
    "glow": "#3d1430", "mid": "#251022", "outer": "#120d16",
    "halo": "#fbbf24",                 // logo / gold mark on backdrops
    "halo_opacity": 0.07
  },
  "icons":  { "main", "end", "mark", "shadow", "body", "edge" },  // for icon drawings
  "cursor": { "edge", "detail" },                                 // for cursors
  "avatar": { "disc", "logo" },                                   // profile picture
  "accents_dark":  [["Blue", "#4c6ef5"], …],   // optional: extra accent swatches
  "accents_light": [["Blue", "#4c6ef5"], …]
}
```

`dark.palette` / `light.palette` (COSMIC-only leftovers) are ignored.

### What each colour becomes (decided in `roles()` in `tools/generate.py`)

| Role | Dark mode | Light mode | Used for |
|---|---|---|---|
| `BG` | `bg_color` | `bg_color` | window background, title bars (dark) |
| `VIEW` | `bg_color` darkened 25 % | `primary_container_bg` | lists, text areas, terminal background |
| `CARD` | `primary_container_bg` | same | buttons, cards, popovers, menus |
| `CARD2` | `secondary_container_bg` | same | hover, alternate rows, borders |
| `HEADER` | `bg_color` | `bg_color` mixed 35 % toward `secondary_container_bg` | header bars, window titles |
| `FG` / `DIM` | `text_tint` / `neutral_tint` | same | text / inactive text |
| `ACCENT` / `ACCENT2` | `accent` / `window_hint` | same | selection, focus / active window, visited |
| `ACCENT_FG` | computed: white or dark, whichever reads better on `ACCENT` | | text on accent |
| `RED` `GREEN` `YELLOW` | destructive, success, warning | | states |
| `WALL_GLOW/MID/OUTER/HALO` | from `wallpaper` | | login backdrop, wallpapers |

**Readability targets** (please keep when designing): `FG` on `BG` ≥ 7:1,
`DIM` on `BG` ≥ 3:1, `ACCENT` must be clearly visible on `BG`/`CARD`.

### Where Avola uses them today

| Generated file | Avola puts it in | Used by |
|---|---|---|
| `dist/kde/*.colors` | `/usr/share/color-schemes/` | Plasma + all KDE/Qt apps |
| `dist/konsole/*.colorscheme` | `/usr/share/konsole/` | Konsole (profile "Avola") |
| `dist/gtk/<slug>-<mode>/*.css` | copied per user into `~/.config/gtk-{3,4}.0/gtk.css` (marked block) | GTK3/GTK4/libadwaita apps, Flatpaks |
| `dist/env/*.env` | `/usr/share/avola/themes/env/` | `avola-theme`, login-screen colours, scripts |
| whole `dist/` | `/usr/share/avola/themes/` | `avola-theme list/set` |
| default dark scheme | `/etc/xdg/kdeglobals` | colours before the first login |

User command on Avola: `avola-theme set <slug> [dark|light]`.

---

## 4. Logos – `branding/` (in use)

`branding/yggdrasil-logo.svg` – the Yggdrasil ring. Markus loves it:
it is the boot logo and the OS logo. **Keep it as it is** unless he asks.

Rules for any logo here:
- SVG, **single colour via `currentColor`** (stroke and/or fill), transparent
  background, square `viewBox` (the Yggdrasil one is `0 0 200 200`).
- No text, no embedded bitmaps, no fonts – it is rendered by ImageMagick and Qt.
- Must still read at 32 px and at 1100 px.
- Name: `<project>-logo-<name>.svg`.

Where Avola uses the Yggdrasil logo:

| Place | How it's drawn |
|---|---|
| GRUB boot menu | `avola-grub-sync` renders it at **every boot** to a **baseline JPEG** (Fedora's signed GRUB reads no PNG), 220 px, on the menu background |
| Boot splash (Plymouth) | white, 240 px PNG, in the initramfs |
| Login screen (SDDM astronaut theme) | as the user icon (tinted `WALL_HALO`), and large + faint (16 %) on the backdrop |
| OS logo (`os-release` `LOGO=avola-logo`) | `/usr/share/icons/hicolor/scalable/apps/avola-logo.svg` |

A Starhaven logo would go here as `starhaven-logo-<name>.svg`.

---

## 5. Wallpapers – `wallpapers/` (planned)

Not built yet. The login backdrop is currently drawn during the Avola build
(radial gradient `WALL_GLOW` → `WALL_OUTER` + faint Yggdrasil). Agreed format
for designed wallpapers:

- **Source:** `wallpapers/<name>.svg`, vector, using **colour placeholders**
  instead of fixed colours, so one design serves all nine themes:
  `@WALL_GLOW@ @WALL_MID@ @WALL_OUTER@ @WALL_HALO@ @ACCENT@ @ACCENT2@ @BG@ @FG@`
  (same names as in the env files). A design that must stay fixed-colour goes in
  `wallpapers/fixed/<slug>/<name>.svg`.
- `viewBox` 16:9 (e.g. `0 0 3840 2160`); keep important content in the centre
  ~60 % – the TUXEDO's built-in screen is **16:10 (2880×1800)** and gets cropped.
- The generator will render `dist/wallpapers/<slug>/<name>-<mode>.jpg` at
  3840×2160 (JPEG, quality ~90, under ~2 MB) and a 2880×1800 crop.
- A wallpaper meant for the login screen is named `login.svg`.

---

## 6. App icons – `icons/` (planned)

**Start fresh** – the old Valhalla icon sets are not to be reused (Markus's
decision). Agreed format:

- **Source:** one SVG per drawing: `icons/src/<drawing>.svg`, `viewBox="0 0 128 128"`,
  colours only through placeholders from the palette's `icons` block and roles:
  `@MAIN@ @END@` (gradient), `@MARK@` (gold accent), `@SHADOW@ @BODY@ @EDGE@`,
  plus `@FG@ @ACCENT@` if needed. No text, no bitmaps.
- **Mapping:** `icons/apps.tsv` – `drawing<TAB>icon names it serves`. Icon names
  are what apps ask for in their `.desktop` file's `Icon=` key (e.g.
  `org.mozilla.firefox`, `org.kde.dolphin`, `md.obsidian.Obsidian`). One drawing
  can serve several names.
- **Output:** per theme a freedesktop icon theme
  `dist/icons/Avola-<Title>/` (`index.theme` + `scalable/apps/*.svg`),
  `Inherits=breeze-dark,hicolor` so anything not drawn falls back cleanly.
- **Lessons from Valhalla:** check the *real* `Icon=` names of installed apps
  (Flatpaks use their app id; Claude Desktop's desktop file is
  `claude-desktop-unofficial.desktop`); only replace an app's **main** icon, not
  the icons of its settings sub-pages; simple, serious Nordic style, theme
  colour plus at most one extra colour; very iconic apps keep their recognisable
  shape.

---

## 7. Cursors – `cursors/` (planned)

Source SVGs with `@EDGE@ @DETAIL@` (palette `cursor` block) plus `@ACCENT@`;
built into an Xcursor theme per palette (`dist/cursors/Avola-<Title>/`).
Lesson from Valhalla: animated (busy) cursors need every frame rendered.

---

## 8. Starhaven (planned)

Starhaven will be Omarchy/Hyprland-based. Omarchy themes are folders with one
config file per app (Hyprland, terminal, bar, …). When Starhaven starts, add a
generator target `dist/omarchy/<slug>-<mode>/` from the **same palettes** –
check Omarchy's current theme folder format first, it changes between
releases. Everything in sections 3–7 is meant to serve Starhaven too; nothing
there may be KDE-only.

---

## 9. Rules for working on this repo

- Explain a change before pushing; push only after Markus's OK.
- Never edit `dist/` by hand; source and `dist/` are committed together.
- Desktop-neutral: no KDE- or Hyprland-specific logic here beyond generated
  files under `dist/<desktop>/`.
- The look starts fresh: no Valhalla icon sets. Colours and the Yggdrasil logo
  are kept.
- New asset type? Write its format into this handbook first, then build the
  generator, then the image change.

---

## 10. Theme packs – `packs/<name>/` (in progress, first pack: Runes)

Decided 2026-12-13: Avola-KDE separates the **engine** (`Avola-OS-KDE-Shell`:
panel widgets, the wallpaper plugin Avola Desktop, `avola-theme`, the
theme manager) from the **looks**. A *theme pack* is a complete look – icons,
Plasma style, scenes (wallpapers), later cursors, sounds, login and boot – that
users download on demand from Avola Settings. All packs live in this repo,
one folder each; the nine palettes stay shared by every pack.

```
packs/<name>/
├── README.md, pack.json        what the pack contains (manifest, draft)
├── icons/                      icon pipeline + picks (Runes: stone carvings, see below)
├── plasma/ …                   desktop-specific parts of the pack (planned)
└── scenes/<scene>/             scene.json (+ the tools that make its pictures)
```

Rules:
- **Big pictures never go into git.** A scene's rendered sets (e.g. the
  standing-stones scene: 4 seasons × 48 pictures per set) are built into
  packages and uploaded as **GitHub release assets**, tagged per pack:
  `<name>-<version>` (e.g. `runes-1.0.0`). `scene.json` lists the sets,
  resolutions, sizes and – once built – checksums. Avola Settings reads it
  and shows the **set selection table** (set, resolution, whole year or one
  season, size, installed or not).
- Masters (lossless renders) stay with Markus as the backup.
- Third-party originals (app icons the Runes tracer reads) are not committed.
- A pack may hold desktop-specific parts (Runes: a Plasma style with the
  task-manager halo). They stay inside the pack folder; nothing in
  `palettes/`, `branding/` or `dist/` depends on a pack.

**Runes differs from section 6 on purpose:** its icons are rendered stone
carvings (PNG, 16–256 px), not palette-coloured SVGs. They are the same for all
nine palettes – the accent colour comes from the halo of the Runes Plasma
style shining through the cut. Section 6 stays the format for palette-coloured
icon themes.


---

## 11. Avola OS start-up look – `branding/avola/` → `dist/avola/`

The distro family is **Avola OS** ("A Vault Of Lovely Apps", renamed 19 Dec 2026; the KDE edition is Avola OS KDE – "Gladsheim" is retired).
The logo, boot menu, boot splash and default login belong to the **image**. Themes can't change them, except the login.

| Step | Command | Needs |
|---|---|---|
| Logo drawings (only when the logo changes) | `python3 tools/avola_logo.py --fonts <dir>` → `branding/avola/*.svg` | fontTools, Yellowtail + Inter fonts |
| Everything for the image | `python3 tools/avola.py [--preview]` → `dist/avola/` | PySide6 (Qt 6 + QtSvg) |

- `tools/generate.py` leaves `dist/avola/` alone, and its `--check` ignores it.
- Run `tools/avola.py` by hand after changing `branding/avola/` or the script, and commit `dist/avola/` with it. Same input gives byte-identical output.
- `dist/avola/README.md` says where each folder goes in the image, and which GRUB fonts the image must make.
- The picks are recorded in the project doc `claude/avola-startup-and-logo.md`:
  - logo: Doorway + Yellowtail "Avola" + Inter "OS", in gold;
  - tagline: Quiet;
  - boot menu, boot splash and login: layout A;
  - wallpapers (`tools/avola_wallpapers.py`): Arches, Gold thread, Ripples, Folded light – dark + light, 5 screen shapes.

---

## 12. Glow – the same for every theme (colour-maker 3, Markus 19 Dec 2026)

Every kit theme's panel glow is **light bleeding**, the same as Avola's own panels (shell `avola-glow`):
- It is dense in the accent colour right at the panel's edge and thins out to nothing.
- Its reach is `intensity` × 7.5 mm (45 px at scale 1).
- `glow` < 0 gives the same falloff in black; 0 gives no glow.

It is drawn as the panel frame's `shadow-*` pieces (`themekit/plasma_style.py` → `bleed()`), so it lies outside the panel. Pop-ups get a soft black shadow.

Job keys: `glow`, `intensity` (default `style.intensity_default`, else 35) and `radius` (px; default: the style's own radius). Future themes get this automatically, because every theme's panel style comes from the colour-maker.

---

## 13. Splash after login – every theme, with the Avola logo (Markus 20 Dec 2026, option C)
KDE's splash (the KDE/Plasma logo) never shows.
- **Avola** uses `avola-afterlogin` (`dist/avola/lookandfeel/`).
- **Every kit theme** brings its own `<theme>-afterlogin` (Look-and-Feel package, `contents/splash/`), with the small **Avola logo at the bottom**. The kit copies `branding/avola/avola-logo-{dark,light}.svg` in, and the splash picks the version by the colour scheme's background. It is never recoloured.
- **The shell** switches the splash with the theme. A theme without one falls back to `avola-afterlogin`.

## 14. Colour lists, pointer template, no boot/login parts – colour-maker 4 (Markus 20 Dec 2026, Supernova 2026.12.4)

**Colour lists (B1).** A theme can replace fixed presets with `theme.json` `"colours"` (`colour-lists-1`): backgrounds
(`surfaces`: `s`/`t`/`l` per mode, plus `accent` = the background's **own accent**) and `accents` (one colour per mode;
the light one darkened to about 3:1 on a light background). The shell's rule: picking a background sets its own accent;
any other accent can be picked after; switching the background goes back to its own accent; "Use" = `default`.
The colour-maker job sends `"surface"` + `"accent"`; old preset ids still work through `old_presets`.
`presets.json` is **made from the lists** by the kit part (one preset per background with its own accent, default first)
– never edit it by hand for such a theme. `themery.check` tests the contrast of every background × accent × mode.

**Pointer template.** `style.pointer` with `"shapes"` and `"busy"` lists → the kit-extras part writes ONE template
(`cursors/<theme>-pointer-template/`: `pointers.json` + zlib `pointers.bin`) instead of one Xcursor theme per preset ×
mode (Supernova: 109 MB → 0.5 MB). Pixels hold weights (contrast line, body, accent, alpha); the colour-maker
(`themekit/cursors.py`, standard library) paints them in the user's colours and writes the Xcursor theme to
`~/.local/share/icons/<theme>-cursor-<hash>/` – the id comes back as `"cursor"`. Job key `"pointer": {"shape", "busy"}`.
Supernova: shapes Classic (default) and Wing; busy Pulsar (default) and Shockwave. Designs live in `designs/pointer.py`.

**No boot menu, boot splash or login in themes any more.** `style.startup.boot_login: false` – Avola brings its own
(§11); the theme keeps only its splash after login (§13). Midgard gets the same later.

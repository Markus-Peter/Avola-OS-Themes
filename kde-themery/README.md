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
- Needs Python 3 with numpy, scipy, opencv (cv2) and Pillow; PySide6 for the Plasma previews; ffmpeg (sounds); rsvg-convert (icon tracing of SVG originals).

### Parts so far
| Part | Kind | Notes |
|---|---|---|
| `colours` | KDE colour scheme | the text-colour switch: for every palette × dark/light a `<Id>ThemeText` scheme whose interface text (window, buttons, header, tooltips, complementary, title bar) uses the accent, lightened/darkened to ≥ 4.5:1 contrast; documents and web pages (View) untouched. Standard schemes stay in `dist/kde`. Switch: `plasma-apply-colorscheme <Id>ThemeText` |
| `plasma` | Plasma desktop theme | std1 = Breeze (built in); std2 `runes-smooth` = pure vector, colours from the colour scheme (one style for every palette, dark and light): bevelled panel with a carved groove glowing in the accent, pop-ups with a top-edge glow; runes `runes-dark` / `runes-light` = the same shapes on granite. Switch: `plasma-apply-desktoptheme <id>`. Previews are drawn with QtSvg (needs PySide6) |
| `icons` | icon theme | the pack supplies the art (`parts.icons.art`, e.g. `packs/runes/icons/tools/art.py`: apps, engraving, stone); std1 = Breeze / Breeze Dark; std2 `runes-symbols-dark/-light` = the carved symbol alone; runes `runes-dark/-light` = symbol cut through stone (16/22 px symbol only). Needs `RUNES_ICON_SRC` (original app icons, not in git). Switch: `kwriteconfig6 --file kdeglobals --group Icons --key Theme <id>` |
| `decoration` | Aurorae SVG window decoration | std1 = Breeze (built in); std2 `runes-smooth-<palette>-<mode>` (bar in the window colour, glowing groove on top, glowing glyph buttons, accent hairline + glow); runes `runes-stone-<palette>-<mode>` (granite bar, groove at its foot, carved stone buttons, granite rim). One theme per palette × mode (accent and title-text colour baked in) – 36 themes, ~0.5 MB each. Buttons: close, minimize, maximize, restore, keep above/below, all desktops, shade; states active/hover/pressed (halo)/deactivated × inactive. Switch: kwinrc `[org.kde.kdecoration2] library=org.kde.kwin.aurorae theme=__aurorae__svg__<id>` + `qdbus6 org.kde.KWin /KWin reconfigure`. **Untested in KWin** – check in the VM |
| `kvantum` | Kvantum theme (controls in Qt/KDE apps) | std1 = Breeze widget style; std2 `runes-smooth-<palette>-<mode>` (carved controls in the palette colours, accent glow on hover/focus/selection); runes `runes-stone-<palette>-<mode>` (granite buttons, tabs, menus, tool bars, tooltips). Colours from the generated KDE scheme; one theme per palette × mode, ~160 KB each. Switch: `kvantummanager --set <id>` + kdeglobals `[KDE] widgetStyle=kvantum` (std1: `Breeze`). GTK apps and Firefox are not reached by Kvantum. **Untested in a real session** |
| `cursors` | Xcursor theme | std1 = Breeze; std2 `runes-cursor-glow-<palette>-<mode>` (glass body, glowing outline); runes `runes-cursor-stone-<palette>-<mode>` (granite, glowing carved outline). 15 pointers + ~80 alias names, sizes 24/32/48/64, busy = ring of (clean) runes lighting up in turn (8 frames). Written straight in the Xcursor format (checked with libXcursor). Switch: `plasma-apply-cursortheme <id>` |
| `sounds` | freedesktop sound theme | ~25 events of the sound-naming spec mapped to 15 kinds; recipes in `themery/audio/recipes.py` (glass bells, marimba, struck stone, lyre, three guitar grades, monk chant, natural horns: cow horn, bronze lur, deep hall horn). Runes uses glass bells (std1), classic crunch + lyre (std2) and the horn as `runes-horn` (runes; the chant is no longer part of Runes). All synthesised – no third-party samples. Switch: `kwriteconfig6 --file kdeglobals --group Sounds --key Theme <id>` |
| `grub` | boot menu (GRUB theme) | gold; the Yggdrasil logo and the three entries on granite or standing stones (both backgrounds ship; `background.jpg` is the active one). Baseline JPEG only (Fedora's signed GRUB reads no PNG). Needs the font "Unifont Regular 16" on the system. Written to `/boot/grub2/themes/<id>/` by `gladsheim-grub-sync`. **Untested in a VM** |
| `plymouth` | boot splash (Plymouth script theme) | gold; logo + progress: std1 three dots, std2/runes a rune ring that lights up with the boot progress. Both backgrounds ship, PNG. Needs the theme in the initramfs. **Untested in a VM** |
| `sddm` | login screen (SDDM QML theme) | gold, dark; one `Main.qml` for all levels, the look is `theme.conf`'s `look`. Pictures per level (card, fields, button). Login calls `sddm.login` with `userModel.lastUser` and `sessionModel.lastIndex`. **Untested in a greeter** |
| `lock` | lock screen (look-and-feel package) | follows the theme colour at run time (`PlasmaCore.Theme`), one package per level for every palette. The password check is the signal `unlockRequested`; wire it to the lock screen's authenticator in the VM. **Untested in Plasma** |
| `splash` | splash after login (look-and-feel package) | logo in the accent colour; std1 thin progress bar, std2/runes rune ring as progress (`stage` 0…6). **Untested in Plasma** |

The start-up and login parts share `themery/parts/startup_art.py` (the drawing: granite, the logo, carved stones, rune rings, panels). Their backgrounds are rendered from the palette-independent granite (theme.json `plasma.runes.stone`) and the standing-stones preview; their gold is `startup_art.GOLD`.

Adding a part: a module in `themery/parts/` with `build(spec, out, only=None, preview=False)`, registered in `themery/parts/__init__.py`.

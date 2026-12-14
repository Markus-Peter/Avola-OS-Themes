# Runes – theme pack (work in progress)

The first theme pack for **Gladsheim-KDE**: carved stone, Norse runes, the
Yggdrasil logo. Decisions and the full plan live in the Claude project
"Linux immutable" (`claude/runes-icon-theme.md`,
`claude/runes-standing-stones-final.md`, `claude/gladsheim-kde-architecture.md`).
How packs fit into this repo: `docs/HANDBOOK.md`, section 10.

| Path | What | State |
|---|---|---|
| `pack.json` | what the pack contains (draft manifest) | draft |
| `icons/tools/` | icon pipeline: trace the app's own symbol (`extract*.py`), carve it into a stone (`render.py`), batch (`batch2.py`, `defs2.py`), KDE test package (`build_test.py`) | works; full build pending |
| `icons/data/` | per-app picks (`final_picks.json`: stone shape, engraving size, special drawings) and the app lists | final selection 2026-12-13 |
| `icons/kde-test/` | test package: halo `widgets/tasks.svg` + 5 icons, user folders only, `install.sh` / `uninstall.sh` | to be tested in the VM |
| `plasma/` | Plasma style **Runes Dark** / **Runes Light** (`runes-dark/`, `runes-light/` = ready desktoptheme folders): granite panel with carved groove glowing in the accent colour, granite pop-ups with a top-edge glow, carved lines, task halo. `tools/build_style.py <out> 1.0` rebuilds them (1.0 = texture strength picked 2026-12-13), `tools/mockup.py` draws a preview the way KDE tiles the SVGs; `previews/` | built; VM test pending |
| `scenes/yggdrasil/` | carved Yggdrasil scene: dark + light base, one glow layer per palette | prototype, played by Gladsheim Desktop |
| `scenes/standing-stones/` | landscape scene: `scene.json` (sets, packages, sizes, sha256), `kit/` (Blender scene + painting + Windows render kit), `tools/build_dynamic.py` (48 pictures → KDE solar dynamic wallpaper), `previews/` | rendered 2026-12-14 (clean runes, halfway nights); 24 packages in release `runes-scenes-2026.12` |

**Not in git:** the original app icons the tracer reads (third-party; set
`RUNES_ICON_SRC`), the rendered wallpaper sets (4K PNG masters, 4.6 GB, kept by
Markus) and anything built from them – those ship as release assets.

The wallpaper plugin **Gladsheim Desktop** (`org.gladsheim.desktop`) is engine
code and belongs in `Gladsheim-KDE-shell`, not here.

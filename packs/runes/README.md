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
| `scenes/yggdrasil/` | carved Yggdrasil scene: dark + light base, one glow layer per palette | prototype, played by Gladsheim Desktop |
| `scenes/standing-stones/` | landscape scene: `scene.json` (sets, resolutions, sizes), `kit/` (Blender scene + painting + Windows render kit), dev painting scripts, `previews/` | full 3D + ink-and-watercolour set rendered 2026-12-13 |

**Not in git:** the original app icons the tracer reads (third-party; set
`RUNES_ICON_SRC`), the rendered wallpaper sets (4K PNG masters, 4.6 GB, kept by
Markus) and anything built from them – those ship as release assets.

The wallpaper plugin **Gladsheim Desktop** (`org.gladsheim.desktop`) is engine
code and belongs in `Gladsheim-KDE-shell`, not here.

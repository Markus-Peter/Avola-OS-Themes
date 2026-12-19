# themes – notes for Claude

Distro-independent themes for Markus's images (Avola OS KDE = Fedora Atomic KDE;
Starhaven = planned Arch/Omarchy spin). Gladsheim was the KDE edition's old name (retired 19 Dec 2026). Images pin a commit of this repo.

**Read `docs/HANDBOOK.md` first** – where every asset goes and in what format.

- `palettes/*.json` is the source. Never edit `dist/` by hand: change a
  palette or `tools/generate.py`, run `python3 tools/generate.py`, commit both.
- Keep it desktop-neutral: files for a desktop go under `dist/<desktop>/`; how
  a desktop *applies* them belongs in that desktop's repo
  (e.g. `Markus-Peter/Avola-OS-KDE-Shell` → `avola-theme`).
- The Valhalla icon sets are not to be brought back; the look starts fresh.
- Signing: namespace `avola-theme`, identity `themes@avola` (image 45.20261219.4 and later; the key line
  still allows the old `gladsheim-theme` for older files).
- Working rules: explain before pushing, push only after Markus's OK.

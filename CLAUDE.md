# themes – notes for Claude

Distro-independent colour themes for Markus's images (Gladsheim = Fedora
Atomic KDE; an Arch-based spin later). Images pin a commit of this repo.

- `palettes/*.json` is the source. Never edit `dist/` by hand: change a
  palette or `tools/generate.py`, run `python3 tools/generate.py`, commit both.
- Keep it desktop-neutral: files for a desktop go under `dist/<desktop>/`; how
  a desktop *applies* them belongs in that desktop's repo
  (e.g. `Markus-Peter/Gladsheim-KDE-shell` → `gladsheim-theme`).
- The Valhalla icon sets are not to be brought back; the look starts fresh.
- Working rules: explain before pushing, push only after Markus's OK.

"""Loading a pack's theme spec and keeping its pack.json in step."""
import json
from pathlib import Path

GEN = Path(__file__).resolve().parent.parent          # kde-themery/generators
ROOT = GEN.parent.parent                               # repo root (themes)
PACKS = ROOT / "packs"
DIST = ROOT / "dist"
LEVELS = ("std1", "std2", "runes")


class SpecError(Exception):
    pass


def packs():
    return sorted(p.name for p in PACKS.iterdir() if (p / "theme.json").is_file())


def load(pack):
    path = PACKS / pack / "theme.json"
    if not path.is_file():
        raise SpecError(f"no theme spec: {path.relative_to(ROOT)} (packs with a spec: {', '.join(packs()) or 'none'})")
    spec = json.loads(path.read_text())
    if spec.get("id") != pack:
        raise SpecError(f"{path.relative_to(ROOT)}: id is {spec.get('id')!r}, expected {pack!r}")
    spec["_dir"] = path.parent
    return spec


def palettes():
    """(slug, mode, id, name) for every palette variant, from dist/index.tsv – never hard-coded."""
    rows = (DIST / "index.tsv").read_text().splitlines()[1:]
    return [tuple(r.split("\t")) for r in rows if r.strip()]


def part_entries(spec, part):
    """All theme variants of one part: [(level, entry, is_extra)]."""
    p = spec["parts"].get(part)
    if not p:
        return []
    out = [(lv, p[lv], False) for lv in spec.get("levels", LEVELS) if isinstance(p.get(lv), dict)]
    for lv, extra in p.get("extras", {}).items():
        out += [(lv, e, True) for e in extra]
    return out


def record_part(spec, part, kind, built):
    """Write parts.<part> into the pack's pack.json – the contract the shell extension reads.

    built: [(level, entry, is_extra)] of what was generated."""
    path = spec["_dir"] / "pack.json"
    pj = json.loads(path.read_text())
    rec = {"kind": kind, "per": "none"}
    for lv, e, extra in built:
        item = {"id": e["id"], "name": e["name"]}
        if extra:
            rec.setdefault("extras", {}).setdefault(lv, []).append(item)
        else:
            rec[lv] = item
    pj.setdefault("parts", {})[part] = rec
    path.write_text(json.dumps(pj, indent=2, ensure_ascii=False) + "\n")

import argparse
import sys
import time
from pathlib import Path

from . import spec as S
from .parts import PARTS


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m themery", description="Build KDE theme parts from a pack's theme.json")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="build parts of a pack")
    b.add_argument("pack")
    b.add_argument("--part", default="all", help="one of: " + ", ".join(PARTS) + ", all")
    b.add_argument("--out", default=None, help="output folder (default: build/<pack> in the repo)")
    b.add_argument("--only", default=None, help="comma-separated theme ids to build (default: all of the part)")
    b.add_argument("--preview", action="store_true", help="also write review copies (e.g. mp3 for sounds)")
    sub.add_parser("list", help="list packs and parts")
    a = ap.parse_args(argv)

    if a.cmd == "list":
        print("parts:", ", ".join(PARTS))
        for p in S.packs():
            sp = S.load(p)
            print(f"{p}: {', '.join(sp['parts']) or '(nothing yet)'}")
        return 0

    try:
        spec = S.load(a.pack)
    except S.SpecError as e:
        print("error:", e, file=sys.stderr)
        return 2
    out = Path(a.out) if a.out else S.ROOT / "build" / a.pack
    parts = [p for p in PARTS if p in spec["parts"]] if a.part == "all" else [a.part]
    for part in parts:
        if part not in PARTS:
            print(f"error: unknown part {part!r}", file=sys.stderr)
            return 2
        if part not in spec["parts"]:
            print(f"error: {a.pack}/theme.json has no {part!r} entry", file=sys.stderr)
            return 2
        t0 = time.time()
        only = set(a.only.split(",")) if a.only else None
        PARTS[part].build(spec, out, only=only, preview=a.preview)
        print(f"[{part}] done in {time.time() - t0:.0f} s → {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

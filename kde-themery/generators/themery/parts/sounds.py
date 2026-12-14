"""Part: system sounds → freedesktop sound themes (what KDE's notifications and Plasma play).

Output per theme:  <out>/sounds/<id>/index.theme  +  stereo/<event>.oga
Installed to /usr/share/sounds/<id>/ (image) or ~/.local/share/sounds/<id>/ (user).
Switch: kwriteconfig6 --file kdeglobals --group Sounds --key Theme <id>
"""
import shutil

from .. import spec as S
from ..audio import dsp as D
from ..audio import recipes as R

KIND = "freedesktop-sound-theme"


def index_theme(entry, recipe, inherits):
    return (
        "[Sound Theme]\n"
        f"Name={entry['name']}\n"
        f"Comment={R.RECIPES[recipe][1]} Made with KDE-Themery.\n"
        f"Inherits={inherits}\n"
        "Directories=stereo\n"
        "\n[stereo]\n"
        "OutputProfile=stereo\n"
    )


def build(spec, out, only=None, preview=False):
    part = spec["parts"]["sounds"]
    entries = S.part_entries(spec, "sounds")
    todo = [e for e in entries if only is None or e[1]["id"] in only]
    for lv, e, extra in todo:
        recipe = e["recipe"]
        if recipe not in R.RECIPES:
            raise SystemExit(f"[sounds] {e['id']}: unknown recipe {recipe!r} (known: {', '.join(R.RECIPES)})")
        tdir = out / "sounds" / e["id"]
        if tdir.exists():
            shutil.rmtree(tdir)
        (tdir / "stereo").mkdir(parents=True)
        (tdir / "index.theme").write_text(index_theme(e, recipe, part.get("inherits", "freedesktop")))
        pdir = out / "preview" / "sounds" / e["id"]
        if preview:
            pdir.mkdir(parents=True, exist_ok=True)
        kinds = sorted(set(R.EVENTS.values()))
        for k in kinds:
            st = R.render(recipe, k)
            first = None
            for ev, kk in sorted(R.EVENTS.items()):
                if kk != k:
                    continue
                dst = tdir / "stereo" / f"{ev}.oga"
                if first is None:
                    D.encode(st, dst, "vorbis"); first = dst
                else:
                    shutil.copyfile(first, dst)
            if preview:
                D.encode(st, pdir / f"{k}.mp3", "mp3")
            print(f"[sounds] {e['id']}: {k}", flush=True)
    S.record_part(spec, "sounds", KIND, entries)

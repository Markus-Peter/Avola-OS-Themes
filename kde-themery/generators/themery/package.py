"""Theme files for download (format 2) and the theme list.

  python3 -m themery.package build <pack> [--version V] [--out DIR]   → DIR/<id>-<version>.gtheme.tar.gz (+ .sha256, card.webp)
  python3 -m themery.package index <base-url> <package> … [--out DIR] → DIR/index.json
  python3 -m themery.package verify <package> …                         (the engine's checks after the signature)

Contract: project doc claude/theme-downloads-handover.md. Style-kit themes (Supernova, Midgard) only for now; the
package holds pictures, colours and settings – never program code (QML only in splash/ and sddm/ packages; no lock screens since Plasma 6.1).
The colour-maker that bakes the colours lives in the image (/usr/share/avola/colour-maker), not in the package.
Signing is not done here: the release workflow signs <file> → <file>.sig and index.json → index.json.sig."""
import argparse
import datetime as dt
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from . import spec as S
from . import designs  # noqa: F401
import themekit  # noqa: E402

FORMAT = 2
# part (pack.json name) → folder under build/<pack>/, install target class
PART_DIRS = {'cursors': ('cursors', 'user'), 'wallpaper': ('wallpapers', 'user'), 'sounds': ('sounds', 'user'),
             'lock': ('lock', 'user'), 'splash': ('splash', 'user'), 'grub': ('grub', 'system'), 'sddm': ('sddm', 'system'),
             'plymouth': ('plymouth', 'image-only')}
STYLE_KIT_FEATURES = ['presets', 'own-presets', 'colour-maker', 'glow', 'transparency']
FORBIDDEN_SUFFIX = {'.sh', '.py', '.js', '.so', '.desktop.in', '.service', '.exe'}


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def git_commit():
    try:
        return subprocess.run(['git', '-C', str(S.ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return ''


def _preview(pack, theme, presets, tmp):
    """card.webp (theme list), dark.webp, light.webp – review desktops of the first preset."""
    from .preview import kit as PK
    import cv2
    pid = presets[0]['id']; out = {}
    for mode in ('dark', 'light'):
        png = tmp / f'{mode}.png'; PK.desktop(pack, pid, mode, png)
        im = cv2.imread(str(png)); w = tmp / f'{mode}.webp'
        cv2.imwrite(str(w), cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 82]); out[mode] = w
        if mode == 'dark':
            c = tmp / 'card.webp'
            cv2.imwrite(str(c), cv2.resize(im, (480, 270), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 80]); out['card'] = c
    return out


def build(pack, version=None, out=None):
    pdir = S.ROOT / 'packs' / pack; bdir = S.ROOT / 'build' / pack
    theme = json.loads((pdir / 'theme.json').read_text()); presets = json.loads((pdir / 'presets.json').read_text())
    pj = json.loads((pdir / 'pack.json').read_text())
    if 'style' not in theme:
        raise SystemExit(f'{pack}: not a style-kit theme (no "style" in theme.json) – levels themes are not packaged yet')
    tid = theme['id']; version = version or theme.get('version') or dt.date.today().strftime('%Y.%m.1')
    out = Path(out or S.ROOT / 'build' / 'packages'); out.mkdir(parents=True, exist_ok=True)
    files = {}                                     # path inside the package → source path (or bytes)
    for name in ('theme.json', 'presets.json', 'pack.json'):
        files[name] = pdir / name
    tasks = theme['style'].get('tasks_svg')
    if tasks:
        files[tasks] = pdir / tasks
    parts, system, image_only = [], [], []
    for part, (folder, where) in PART_DIRS.items():
        src = bdir / folder
        if part not in pj.get('parts', {}) or not src.is_dir():
            continue
        if where == 'image-only':
            image_only.append(part); continue           # boot splash: only from the image (initramfs)
        parts.append(part)
        if where == 'system':
            system.append(part)
        for f in sorted(src.rglob('*')):
            if f.is_symlink() or f.is_file():
                files[f'parts/{folder}/{f.relative_to(src)}'] = f
    bad = [k for k in files if Path(k).suffix in FORBIDDEN_SUFFIX]
    if bad:
        raise SystemExit(f'{pack}: forbidden files in the package: {bad[:5]}')
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for k, v in _preview(pack, theme, presets, tmp).items():
            files[f'preview/{k}.webp'] = v
        features = list(STYLE_KIT_FEATURES)
        if 'grub' in parts or 'sddm' in parts:
            features.append('boot-login')
        if 'wallpaper' in parts:
            features.append('accent-wallpapers' if theme['style'].get('wallpapers') else 'wallpaper-per-preset')
        cl = theme.get('colours') if isinstance(theme.get('colours'), dict) else None
        if cl:                                     # colour lists (B1): backgrounds × accents
            features = [f for f in features if f != 'presets'] + ['colour-lists']
            if cl.get('switches'):                 # e.g. Midgard's contrast switch (job key "contrast")
                features.append('colour-switches')
        if 'wallpaper' in parts and (theme['style'].get('wallpapers') or {}).get('motion'):
            features.append('living-wallpapers')   # motion-1 layer; optional – without it the picture stays still
        if pj.get('parts', {}).get('cursors', {}).get('kind') == 'pointer-template':
            features.append('pointer-template')
        tp = {
            'format': FORMAT, 'id': tid, 'name': theme['name'], 'version': version,
            'description': theme.get('description', ''),
            'created': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'themes_commit': git_commit(), 'built_by': 'kde-themery generators',
            'kind': 'style-kit',
            'features': features,
            'requires_features': ['colour-lists' if cl else 'presets', 'colour-maker'] + (['pointer-template'] if 'pointer-template' in features else []),
            'controls': theme.get('controls', ['presets', 'mode', 'glow', 'transparency', 'unlock']),
            'requires': {'engine': '>=1', 'plasma': '>=6.0', 'colour_maker': '>=' + str(theme.get('colour_maker_min', '1'))},
            'parts': parts, 'system_parts': system, 'image_only': image_only,
            'presets': len(presets), 'default_preset': presets[0]['id'],
            **({'colours': {'surfaces': len(cl['surfaces']), 'accents': len(cl['accents']), 'default': cl['default']}} if cl else {}),
            'extras': [],
        }
        listing = []
        for k, v in sorted(files.items()):
            if not v.is_symlink():
                listing.append(f'{sha256(v)}  {tid}/{k}')
        tp['bytes_unpacked'] = sum(v.stat().st_size for v in files.values() if not v.is_symlink())
        name = f'{tid}-{version}.gtheme.tar.gz'; dst = out / name

        def add_bytes(tar, arc, data):
            ti = tarfile.TarInfo(arc); ti.size = len(data); ti.mtime = 0; ti.mode = 0o644; tar.addfile(ti, io.BytesIO(data))

        def norm(ti):
            ti.uid = ti.gid = 0; ti.uname = ti.gname = ''; ti.mtime = 0
            ti.mode = 0o755 if ti.isdir() else 0o644 if ti.isfile() else ti.mode
            return ti
        with tarfile.open(dst, 'w:gz', compresslevel=9) as tar:
            add_bytes(tar, f'{tid}/theme-package.json', (json.dumps(tp, indent=2, ensure_ascii=False) + '\n').encode())
            add_bytes(tar, f'{tid}/FILES.sha256', ('\n'.join(listing) + '\n').encode())
            for k, v in sorted(files.items()):
                if v.is_symlink():
                    target = os.readlink(v)
                    if '/' in target or target.startswith('..'):
                        raise SystemExit(f'{pack}: link leaves its folder: {k} → {target}')
                tar.add(str(v), arcname=f'{tid}/{k}', recursive=False, filter=norm)
        (out / f'{name}.sha256').write_text(f'{sha256(dst)}  {name}\n')
        card = out / f'{tid}-{version}-card.webp'; card.write_bytes((tmp / 'card.webp').read_bytes())
    print(f'[package] {dst.name}: {dst.stat().st_size / 1e6:.1f} MB packed, {tp["bytes_unpacked"] / 1e6:.0f} MB unpacked, '
          f'{len(files)} files, parts {", ".join(parts)}')
    return dst


def index(base, pkgs, out=None, merge=None):
    """base: release download base, e.g. https://github.com/Markus-Peter/themes/releases/download – the release tag is
    <id>-<version>. Reads theme-package.json from each package."""
    themes = []
    for p in map(Path, pkgs):
        with tarfile.open(p) as tar:
            m = next(x for x in tar.getmembers() if x.name.endswith('/theme-package.json') and x.name.count('/') == 1)
            tp = json.loads(tar.extractfile(m).read())
        tag = f'{tp["id"]}-{tp["version"]}'; url = f'{base.rstrip("/")}/{tag}'
        themes.append({k: tp[k] for k in ('id', 'name', 'version', 'description', 'kind', 'features', 'requires_features',
                                          'controls', 'requires', 'extras')} | {
            'preview': f'{url}/{tag}-card.webp', 'package': f'{url}/{p.name}', 'signature': f'{url}/{p.name}.sig',
            'bytes': p.stat().st_size, 'bytes_unpacked': tp['bytes_unpacked'], 'sha256': sha256(p)})
    if merge and Path(merge).is_file():                 # keep the other themes of the published list
        new = {t['id'] for t in themes}
        themes = [t for t in json.loads(Path(merge).read_text()).get('themes', []) if t['id'] not in new] + themes
    themes.sort(key=lambda t: t['name'].lower())
    idx = {'format': FORMAT, 'updated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'themes': themes}
    o = Path(out or S.ROOT / 'build' / 'packages'); o.mkdir(parents=True, exist_ok=True)
    (o / 'index.json').write_text(json.dumps(idx, indent=2, ensure_ascii=False) + '\n')
    print(f'[index] {len(themes)} themes → {o / "index.json"}')


def verify(pkg):
    """What the engine does after the signature check: safe unpack to a temp folder, FILES.sha256, links, format."""
    p = Path(pkg); ok = True
    with tempfile.TemporaryDirectory() as t, tarfile.open(p) as tar:
        tops = {m.name.split('/')[0] for m in tar.getmembers()}
        if len(tops) != 1:
            print('BAD more than one top folder'); return False
        top = tops.pop()
        for m in tar.getmembers():
            if m.name.startswith('/') or '..' in m.name.split('/') or not (m.isfile() or m.isdir() or m.issym()):
                print('BAD unsafe member', m.name); return False
            if m.issym() and ('/' in m.linkname or m.linkname.startswith('..')):
                print('BAD link leaves its folder', m.name, m.linkname); return False
        tar.extractall(t, filter='data')
        root = Path(t) / top
        tp = json.loads((root / 'theme-package.json').read_text())
        if tp.get('format') != FORMAT:
            print('BAD unknown format', tp.get('format')); ok = False
        n = 0
        for line in (root / 'FILES.sha256').read_text().splitlines():
            h, name = line.split('  ', 1); f = Path(t) / name; n += 1
            if not f.is_file() or sha256(f) != h:
                print('BAD checksum', name); ok = False
        listed = {line.split('  ', 1)[1] for line in (root / 'FILES.sha256').read_text().splitlines()}
        extra = [str(f.relative_to(t)) for f in root.rglob('*') if f.is_file() and not f.is_symlink()
                 and str(f.relative_to(t)) not in listed and f.name not in ('theme-package.json', 'FILES.sha256')]
        if extra:
            print('BAD files not in FILES.sha256', extra[:3]); ok = False
        print(f'{"OK " if ok else "BAD"} {p.name}: format {tp["format"]}, kind {tp["kind"]}, {n} files checked, '
              f'parts {", ".join(tp["parts"])}, features {", ".join(tp["features"])}')
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -m themery.package')
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build'); b.add_argument('pack'); b.add_argument('--version'); b.add_argument('--out')
    i = sub.add_parser('index'); i.add_argument('base'); i.add_argument('packages', nargs='+'); i.add_argument('--out'); i.add_argument('--merge', help='published index.json to update')
    v = sub.add_parser('verify'); v.add_argument('packages', nargs='+')
    a = ap.parse_args(argv)
    if a.cmd == 'build':
        build(a.pack, a.version, a.out)
    elif a.cmd == 'verify':
        return 0 if all([verify(x) for x in a.packages]) else 1
    else:
        index(a.base, a.packages, a.out, a.merge)
    return 0


if __name__ == '__main__':
    sys.exit(main())

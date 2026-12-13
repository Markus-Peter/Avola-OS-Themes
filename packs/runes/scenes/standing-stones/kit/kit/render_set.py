"""Runes – standing-stones wallpaper set: renders every picture with Blender on the graphics card and paints it.

Run by the .bat files next to the kit folder, with Blender's own Python:
  --check        check packages and the graphics card
  --test         3 test pictures into out\\test (summer 14:00, winter 22:00, autumn 16:00)
  (no option)    the whole set: 4 seasons x 48 pictures (every 30 minutes) into out\\3d and out\\painted
  --sheets       only make the overview sheets again
  --paint-only gouache,loose-watercolour   paint the finished 3D pictures in these styles, using all processor cores
It skips pictures that are already finished, so it can be stopped (close the window) and started again.
"""
import argparse, os, subprocess, sys, time, threading, shutil
from concurrent.futures import ThreadPoolExecutor

KIT = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(KIT)
OUT = os.path.join(ROOT, 'out')
sys.path.append(os.path.join(KIT, 'pylib'))

SEASONS = ['spring', 'summer', 'autumn', 'winter']
TESTS = [('summer', 14.0), ('winter', 22.0), ('autumn', 16.0)]

ap = argparse.ArgumentParser()
ap.add_argument('--blender', required=True)
ap.add_argument('--check', action='store_true')
ap.add_argument('--test', action='store_true')
ap.add_argument('--sheets', action='store_true')
ap.add_argument('--width', type=int, default=3840)
ap.add_argument('--height', type=int, default=2160)
ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--float', type=float, default=1.6)
ap.add_argument('--step', type=int, default=30, help='minutes between pictures')
ap.add_argument('--parallel', type=int, default=2, help='pictures worked on at the same time')
ap.add_argument('--seasons', default=','.join(SEASONS))
ap.add_argument('--cpu', action='store_true', help='render on the CPU instead of the graphics card')
ap.add_argument('--night', type=int, default=0, help='brighter green-season nights: 4 halfway (picked), 1 soft moon, 2 bright moon, 3 blue night')
ap.add_argument('--nights-only', action='store_true', help='only the night pictures of spring, summer and autumn (re-render them)')
ap.add_argument('--paint-only', help='painted, gouache, loose-watercolour – several with commas')
ap.add_argument('--workers', type=int, default=0, help='processes for --paint-only (0 = cores - 2, at most 12)')
args = ap.parse_args()

LOCK = threading.Lock()
def say(*a):
    with LOCK: print(*a, flush=True)

def keep_awake():
    """Stop Windows from going to sleep while this runs (the screen may still turn off)."""
    if os.name == 'nt':
        try:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
        except Exception: pass

def blender_cmd(script, extra):
    b = args.blender
    pre = [sys.executable, b] if b.endswith('.py') else [b]          # (a .py stand-in is only used for testing the kit)
    return pre + ['-b', '--factory-startup', '-noaudio', '-P', os.path.join(KIT, script), '--'] + extra

def env():
    e = dict(os.environ); e['PYTHONIOENCODING'] = 'utf-8'; e['OAKV'] = 'B'; e['RUNES_GPU'] = '0' if args.cpu else '1'; e['NIGHTV'] = str(args.night); return e

def sun_elevation(season, hour):
    import math
    day = {'spring': 80, 'summer': 172, 'autumn': 266, 'winter': 355}[season]; lat = math.radians(48.2)
    dec = math.radians(23.44) * math.sin(2 * math.pi * (284 + day) / 365); ha = math.radians(15 * (hour - 12))
    return math.degrees(math.asin(math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(ha)))

def name_of(season, hour):
    m = int(round(hour * 60)); return f'{season}-{m // 60:02d}{m % 60:02d}'

def render(season, hour, png, log):
    tmp = png[:-4] + '.part.png'
    if os.path.exists(tmp): os.remove(tmp)
    cmd = blender_cmd('scene.py', [season, f'{hour:.4f}', tmp, str(args.width), str(args.height), str(args.samples), str(args.float)])
    t = time.time()
    with open(log, 'w', encoding='utf-8', errors='replace') as f:
        r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=env())
    if r.returncode != 0 or not os.path.exists(tmp):
        tail = ''
        try:
            lines = [l.rstrip() for l in open(log, encoding='utf-8', errors='replace') if l.strip()]
            err = [l for l in lines if 'Error' in l or 'Traceback' in l]
            tail = ' | '.join((err[-2:] if err else lines[-2:]))
        except OSError: pass
        raise RuntimeError(f'Blender made no picture (code {r.returncode}) – {tail} – see {log}')
    os.replace(tmp, png)
    return time.time() - t

STYLES = ['painted', 'gouache', 'loose-watercolour']   # painted = ink and watercolour (4K); gouache and loose watercolour are 1080p

def paint(src, dst, style='painted'):
    import paintjob
    return paintjob.run((style, src, dst))[1]

def preview(src, dst, w=1920):
    import cv2
    im = cv2.imread(src); h = int(im.shape[0] * w / im.shape[1])
    cv2.imwrite(dst, cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])

def device_of(log):
    try:
        for line in open(log, encoding='utf-8', errors='replace'):
            if line.startswith('DEVICE'): return line.strip()[7:]
    except OSError: pass
    return '?'

def fmt(sec):
    sec = int(sec); h, m = divmod(sec // 60, 60)
    return f'{h} h {m:02d} min' if h else f'{m} min {sec % 60:02d} s'

def run_jobs(jobs, test=False):
    os.makedirs(os.path.join(OUT, 'logs'), exist_ok=True)
    todo = []
    for season, hour in jobs:
        n = name_of(season, hour)
        if test:
            p3 = os.path.join(OUT, 'test', n + '-3d.png'); pp = {st: os.path.join(OUT, 'test', f'{n}-{st}.png') for st in STYLES}
        else:
            p3 = os.path.join(OUT, '3d', season, n + '.png'); pp = {st: os.path.join(OUT, st, season, n + '.png') for st in STYLES}
        for p in [p3] + list(pp.values()): os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p3) and all(os.path.exists(p) for p in pp.values()): continue
        todo.append((season, hour, n, p3, pp))
    total = len(todo); done = [0]; spent = []; t0 = time.time()
    say(f'{len(jobs) - total} of {len(jobs)} pictures already finished, {total} to do. Working on {args.parallel} at a time.')
    if not total: return
    csv = os.path.join(OUT, 'timing.csv'); new = not os.path.exists(csv)
    with open(csv, 'a', encoding='utf-8') as f:
        if new: f.write('picture,render_s,paint_s,device\n')

    def work(job):
        season, hour, n, p3, pp = job
        log = os.path.join(OUT, 'logs', n + '.log')
        try:
            tr = 0.0 if os.path.exists(p3) else render(season, hour, p3, log)
            tp = sum(paint(p3, p, st) for st, p in pp.items() if not os.path.exists(p))
            if test:
                preview(p3, p3.replace('.png', '.jpg'))
                for p in pp.values(): preview(p, p.replace('.png', '.jpg'))
        except Exception as e:
            with LOCK:
                with open(os.path.join(OUT, 'errors.txt'), 'a', encoding='utf-8') as f: f.write(f'{n}: {e}\n')
            say(f'  !! {n}: {e}'); return
        dev = device_of(log)
        with LOCK:
            done[0] += 1; spent.append(time.time())
            with open(csv, 'a', encoding='utf-8') as f: f.write(f'{n},{tr:.1f},{tp:.1f},{dev}\n')
            rate = (time.time() - t0) / done[0]; left = rate * (total - done[0])
            print(f'[{done[0]}/{total}] {n}: render {fmt(tr)}, paint {fmt(tp)} on {dev} – about {fmt(left)} left', flush=True)

    with ThreadPoolExecutor(max_workers=max(1, args.parallel)) as ex:
        list(ex.map(work, todo))
    bad = total - done[0]
    say(f'Finished in {fmt(time.time() - t0)}: {done[0]} pictures done' + (f', {bad} failed (see out\\errors.txt) – run it again to retry them.' if bad else '.'))

def sheets():
    import cv2, numpy as np
    os.makedirs(os.path.join(OUT, 'sheets'), exist_ok=True)
    for style in STYLES + ['3d']:
        for season in SEASONS:
            d = os.path.join(OUT, style, season)
            if not os.path.isdir(d): continue
            files = sorted(f for f in os.listdir(d) if f.endswith('.png') and not f.endswith('.part.png'))
            if not files: continue
            tw, th, cols = 480, 270, 8; rows = (len(files) + cols - 1) // cols
            sheet = np.full((rows * (th + 34) + 10, cols * (tw + 10) + 10, 3), 24, np.uint8)
            for i, f in enumerate(files):
                im = cv2.resize(cv2.imread(os.path.join(d, f)), (tw, th), interpolation=cv2.INTER_AREA)
                y = 10 + (i // cols) * (th + 34); x = 10 + (i % cols) * (tw + 10)
                sheet[y:y + th, x:x + tw] = im
                hhmm = f[:-4].split('-')[-1]
                cv2.putText(sheet, f'{hhmm[:2]}:{hhmm[2:]}', (x + 4, y + th + 24), cv2.FONT_HERSHEY_SIMPLEX, .7, (230, 230, 230), 2, cv2.LINE_AA)
            out = os.path.join(OUT, 'sheets', f'{season}-{style}.jpg')
            cv2.imwrite(out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88]); say('sheet:', out)

def paint_only(style):
    """Paint every finished 3D picture in one style, many at once (one per processor core)."""
    from concurrent.futures import ProcessPoolExecutor, as_completed
    import paintjob
    tasks = []
    for season in SEASONS:
        d = os.path.join(OUT, '3d', season)
        if not os.path.isdir(d): continue
        for f in sorted(os.listdir(d)):
            if f.endswith('.png') and not f.endswith('.part.png'):
                dst = os.path.join(OUT, style, season, f)
                if not os.path.exists(dst): tasks.append((style, os.path.join(d, f), dst))
    n = args.workers or max(1, min(12, (os.cpu_count() or 4) - 2))
    say(f'{len(tasks)} pictures to paint in style "{style}", {n} at a time.')
    if not tasks: return
    t0 = time.time(); done = 0
    with ProcessPoolExecutor(max_workers=n) as ex:
        futs = [ex.submit(paintjob.run, t) for t in tasks]
        for fu in as_completed(futs):
            try:
                dst, sec = fu.result(); done += 1
                left = (time.time() - t0) / done * (len(tasks) - done)
                say(f'[{done}/{len(tasks)}] {os.path.basename(dst)} in {fmt(sec)} – about {fmt(left)} left')
            except Exception as e:
                say('  !!', e)
                with open(os.path.join(OUT, 'errors.txt'), 'a', encoding='utf-8') as f: f.write(f'paint {style}: {e}\n')
    say(f'Finished in {fmt(time.time() - t0)}.')

def check():
    ok = True
    for mod in ('numpy', 'scipy', 'cv2', 'cairo'):
        try:
            m = __import__(mod); say(f'  {mod:6s} {getattr(m, "__version__", "?")}  ok')
        except Exception as e:
            ok = False; say(f'  {mod:6s} MISSING ({e})')
    try:
        r = subprocess.run(blender_cmd('check_gpu.py', []), capture_output=True, text=True, encoding='utf-8', errors='replace', env=env(), timeout=300)
        lines = [l for l in r.stdout.splitlines() if l.startswith(('GPU', 'BLENDER'))]
        for l in lines: say('  ' + l)
        if not any('OPTIX' in l or 'CUDA' in l for l in lines): say('  !! no NVIDIA card seen by Blender – update the NVIDIA driver'); ok = False
    except Exception as e:
        ok = False; say('  !! could not start Blender:', e)
    os.makedirs(OUT, exist_ok=True)
    free = shutil.disk_usage(OUT).free / 1e9
    say(f'  free space on the disk: {free:.0f} GB (the full set needs about 12 GB)')
    say('All good – run 2-test.bat next.' if ok else 'Something is missing – see the lines marked !! above.')

if __name__ == '__main__':
    keep_awake()
    if args.check: check()
    elif args.paint_only:
        for st in args.paint_only.split(','):
            if st not in STYLES: say('unknown style', st); continue
            paint_only(st)
        sheets()
    elif args.sheets: sheets()
    elif args.test:
        run_jobs(TESTS, test=True)
        say('Test pictures are in out\\test – upload the .jpg files and out\\timing.csv to Claude.')
    else:
        seasons = [s for s in args.seasons.split(',') if s in SEASONS]
        jobs = [(s, m / 60) for s in seasons for m in range(0, 24 * 60, args.step)]
        if args.nights_only:     # re-render: move the old night pictures aside first, so they are made again
            jobs = [(s, h) for s, h in jobs if s != 'winter' and sun_elevation(s, h) < 2]
            old = os.path.join(OUT, f'old-nights'); n = 0
            for s, h in jobs:
                nm = name_of(s, h)
                for st in ['3d'] + STYLES:
                    p = os.path.join(OUT, st, s, nm + '.png')
                    if os.path.exists(p):
                        os.makedirs(os.path.join(old, st, s), exist_ok=True); os.replace(p, os.path.join(old, st, s, nm + '.png')); n += 1
            say(f'{len(jobs)} night pictures to render again ({n} old files moved to out\\old-nights).')
        run_jobs(jobs); sheets()
        say('All done. Copy the folder "out" to the USB stick.')

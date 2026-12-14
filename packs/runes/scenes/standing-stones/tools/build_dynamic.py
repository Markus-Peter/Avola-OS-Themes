"""Pack one season of a wallpaper set into a KDE dynamic wallpaper (plasma-wallpapers-dynamic, "solar" type).

python3 build_dynamic.py <season_dir> <out.avif> [--height 2160|1080] [--quality 62] [--speed 6]

<season_dir> holds the 48 pictures <season>-HHMM.png (every 30 minutes). The result is the same file format
kdynamicwallpaperbuilder writes: an AVIF image sequence (8-bit, 4:4:4) whose XMP carries
plasma:dynamic-wallpaper-solar = base64(JSON list of {CrossFade, Time, Index, Elevation, Azimuth}).
Time = fraction of the day; Elevation/Azimuth = where the sun stood for that picture (48.2 N, local solar
time, the same sun the Blender scene used), so Plasma shows the picture that matches the real sun at the
user's location, and by time of day where no location is set. Gladsheim Desktop reads the same file."""
import os, sys, re, json, math, base64, argparse
from PIL import Image

XMP = '''<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
  <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
    <rdf:Description xmlns:plasma="http://ns.kde.org/xmp/1.0/plasma/" rdf:about="" plasma:dynamic-wallpaper-solar="{b64}"/>
  </rdf:RDF>
</x:xmpmeta>
<?xpacket end="w"?>'''
DAY = {'spring': 80, 'summer': 172, 'autumn': 266, 'winter': 355}
LAT = math.radians(48.2)

def sun(season, hour):
    """Elevation and azimuth (degrees, azimuth clockwise from north) – same formula as the render kit."""
    dec = math.radians(23.44) * math.sin(2 * math.pi * (284 + DAY[season]) / 365)
    ha = math.radians(15 * (hour - 12))
    el = math.asin(math.sin(LAT) * math.sin(dec) + math.cos(LAT) * math.cos(dec) * math.cos(ha))
    az = math.atan2(math.sin(ha), math.cos(ha) * math.sin(LAT) - math.tan(dec) * math.cos(LAT))
    return math.degrees(el), (math.degrees(az) + 180) % 360

def build(season_dir, out, height=None, quality=62, speed=6):
    files = sorted(f for f in os.listdir(season_dir) if re.match(r'^[a-z]+-\d{4}\.png$', f))
    if len(files) != 48: raise SystemExit(f'{season_dir}: expected 48 pictures, found {len(files)}')
    season = files[0].split('-')[0]
    meta, frames = [], []
    for i, f in enumerate(files):
        hh, mm = int(f[-8:-6]), int(f[-6:-4]); hour = hh + mm / 60
        el, az = sun(season, hour)
        meta.append({'CrossFade': True, 'Time': round(hour / 24, 6), 'Index': i, 'Elevation': round(el, 3), 'Azimuth': round(az, 3)})
        im = Image.open(os.path.join(season_dir, f)).convert('RGB')
        if height and im.height != height:
            im = im.resize((round(im.width * height / im.height), height), Image.LANCZOS)
        frames.append(im)
    b64 = base64.b64encode(json.dumps(meta, separators=(',', ':')).encode()).decode()
    tmp = out + '.part'
    frames[0].save(tmp, 'AVIF', save_all=True, append_images=frames[1:], quality=quality, speed=speed,
                   subsampling='4:4:4', xmp=XMP.format(b64=b64).encode())
    os.replace(tmp, out)
    return out

if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('season_dir'); a.add_argument('out')
    a.add_argument('--height', type=int); a.add_argument('--quality', type=int, default=62); a.add_argument('--speed', type=int, default=6)
    x = a.parse_args()
    build(x.season_dir, x.out, x.height, x.quality, x.speed)
    print(x.out, round(os.path.getsize(x.out) / 1e6, 1), 'MB')

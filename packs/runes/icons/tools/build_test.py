import os,sys,json,shutil,cv2,numpy as np; sys.path.insert(0,'.')
from dock import get
from sample_light import eng,KIND,picks,idx
from render import icon
from PIL import Image
OUT='kde-test/runes-kde-test'; shutil.rmtree('kde-test',ignore_errors=True)
# ---------- Plasma style: only widgets/tasks.svg, everything else falls back to Breeze ----------
S=100; B=8   # centre 100x100, 8 px transparent borders (keep icon padding like Breeze)
LEVEL={  # prefix: (peak opacity, radius as fraction of half-size, colour class, core)
 '':                 (.55,.80,'ColorScheme-Highlight',0),   # pinned, not running
 'launcher-hover':   (.75,.95,'ColorScheme-Highlight',.25),
 'normal':           (.85,1.0,'ColorScheme-Highlight',.55),
 'minimized':        (.70,.95,'ColorScheme-Highlight',.35),
 'focus':            (.92,1.0,'ColorScheme-Highlight',.75),
 'attention':        (.90,1.0,'ColorScheme-NegativeText',.6),
 'hover':            (.95,1.0,'ColorScheme-Highlight',.9),  # any running app under the mouse
}
def frame(prefix,x0,a,R,cls,core):
    p=(prefix+'-') if prefix else ''
    g=[]; W=S+2*B; cx=x0+B+S/2; cy=B+S/2
    pos={'topleft':(0,0,B,B),'top':(B,0,S,B),'topright':(B+S,0,B,B),'left':(0,B,B,S),'right':(B+S,B,B,S),
         'bottomleft':(0,B+S,B,B),'bottom':(B,B+S,S,B),'bottomright':(B+S,B+S,B,B)}
    for k,(x,y,w,h) in pos.items():
        g.append(f'<rect id="{p}{k}" x="{x0+x}" y="{y}" width="{w}" height="{h}" fill="#000" fill-opacity="0"/>')
    N=30; o=1-(1-a)**(1/N); circ=[]
    for k in range(N,0,-1): circ.append(f'<circle cx="{cx}" cy="{cy}" r="{S/2*R*k/N:.2f}" class="{cls}" style="fill:currentColor;fill-opacity:{o:.4f}"/>')
    if core:
        M=8; oc=1-(1-core)**(1/M)
        for k in range(M,0,-1): circ.append(f'<circle cx="{cx}" cy="{cy}" r="{S/2*.5*k/M:.2f}" class="{cls}" style="fill:currentColor;fill-opacity:{oc:.4f}"/>')
    g.append(f'<g id="{p}center"><rect x="{x0+B}" y="{B}" width="{S}" height="{S}" fill="#000" fill-opacity="0"/>'+''.join(circ)+'</g>')
    return '\n'.join(g)
parts=[frame(pf,i*(S+2*B+10),*v) for i,(pf,v) in enumerate(LEVEL.items())]
Wt=len(LEVEL)*(S+2*B+10)
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="{Wt}" height="{S+2*B}" viewBox="0 0 {Wt} {S+2*B}">
<style type="text/css" id="current-color-scheme">.ColorScheme-Highlight{{color:#3daee9;}} .ColorScheme-NegativeText{{color:#da4453;}}</style>
{chr(10).join(parts)}
</svg>'''
d=f'{OUT}/plasma/desktoptheme/runes-test'; os.makedirs(d+'/widgets')
open(d+'/widgets/tasks.svg','w').write(svg)
json.dump({"KPlugin":{"Id":"runes-test","Name":"Runes halo (test)","Description":"Runes task-manager halo; everything else from Breeze","License":"CC-BY-SA-4.0","Version":"0.1","Authors":[{"Name":"Markus"}]},"X-Plasma-API":"5.0"},open(d+'/metadata.json','w'),indent=1)
# ---------- icon themes: 5 apps, dark + light, inheriting Breeze ----------
NAMES={'konsole':['org.kde.konsole','utilities-terminal'],'systemsettings':['systemsettings','preferences-system'],
       'systemmonitor':['org.kde.plasma-systemmonitor','utilities-system-monitor'],'nautilus':['org.gnome.Nautilus'],'virt-manager':['virt-manager']}
SIZES=[16,22,24,32,48,64,96,128,256]
def qz(im):
    p=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGRA2RGBA)).quantize(256,method=Image.Quantize.FASTOCTREE,dither=Image.Dither.FLOYDSTEINBERG)
    return p
for dark in (True,False):
    th=f"runes-{'dark' if dark else 'light'}-test"; base=f'{OUT}/icons/{th}'
    for s,names in NAMES.items():
        e,sc=eng(s); k=KIND[picks.get(s,{}).get('pick') or 'A']
        big=icon(e,dark,'#000000',k,idx[s]+3,sc,'cut' if dark else 'void')
        for z in SIZES:
            os.makedirs(f'{base}/{z}x{z}/apps',exist_ok=True)
            p=qz(cv2.resize(big,(z,z),interpolation=cv2.INTER_AREA))
            for n in names: p.save(f'{base}/{z}x{z}/apps/{n}.png',optimize=True)
    dirs=','.join(f'{z}x{z}/apps' for z in SIZES)
    idxt=f"[Icon Theme]\nName=Runes {'dark' if dark else 'light'} (test)\nComment=Runes test set, 5 apps\nInherits={'breeze-dark' if dark else 'breeze'},hicolor\nDirectories={dirs}\n\n"
    idxt+=''.join(f'[{z}x{z}/apps]\nSize={z}\nContext=Applications\nType=Fixed\n\n' for z in SIZES)
    open(f'{base}/index.theme','w').write(idxt)
open(f'{OUT}/install.sh','w').write('''#!/usr/bin/env bash
# Runes KDE test: installs into your user folders only (nothing system-wide). Undo with ./uninstall.sh
set -e; cd "$(dirname "$0")"
mkdir -p ~/.local/share/plasma/desktoptheme ~/.local/share/icons
cp -r plasma/desktoptheme/runes-test ~/.local/share/plasma/desktoptheme/
cp -r icons/runes-dark-test icons/runes-light-test ~/.local/share/icons/
plasma-apply-desktoptheme runes-test
/usr/libexec/plasma-changeicons "${1:-runes-dark-test}"
echo "Done. Pin Konsole, System Settings, System Monitor, Files (Nautilus) and Virtual Machines to the panel."
echo "Light icons:  /usr/libexec/plasma-changeicons runes-light-test"
''')
open(f'{OUT}/uninstall.sh','w').write('''#!/usr/bin/env bash
plasma-apply-desktoptheme default
/usr/libexec/plasma-changeicons breeze-dark
rm -rf ~/.local/share/plasma/desktoptheme/runes-test ~/.local/share/icons/runes-dark-test ~/.local/share/icons/runes-light-test
echo "Back to Breeze."
''')
os.chmod(f'{OUT}/install.sh',0o755); os.chmod(f'{OUT}/uninstall.sh',0o755)

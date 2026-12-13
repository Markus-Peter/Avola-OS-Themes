import os
import json,os,sys,cv2,numpy as np,math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data'))
from render import icon
from extract2 import lines
import cairocffi as cairo
items=json.load(open('items.json')); picks=json.load(open('picks.json'))
KIND={'A':'slab','B':'round','C':'broken'}
STEPS=[(.032,1.0),(.048,1.17),(.064,1.32)]
def rect(x0,y0,x1,y1): return [(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]
def circ(cx,cy,r,n=36): return [(cx+r*math.cos(2*math.pi*i/n),cy+r*math.sin(2*math.pi*i/n)) for i in range(n+1)]
def gear():
    p=[]
    for i in range(32):
        a=2*math.pi*i/32-math.pi/2; r=.72 if i%4 in(0,1) else .5; p.append((r*math.cos(a),r*math.sin(a)))
    return [p+[p[0]],circ(0,0,.2)]
HAND={'konsole':[rect(-.8,-.62,.8,.62),[(-.8,-.34),(.8,-.34)],[(-.48,-.08),(-.18,.12),(-.48,.32)],[(-.02,.34),(.38,.34)]],
 'systemsettings':gear(),
 'systemmonitor':[rect(-.8,-.62,.8,.62),[(-.62,.1),(-.3,.1),(-.15,-.35),(.05,.4),(.22,-.1),(.62,-.1)]],
 'virt-manager':[rect(-.85,-.6,.85,.45),[(0,.45),(0,.7)],[(-.4,.74),(.4,.74)],
   [(-.62,-.32),(-.4,.2),(-.18,-.32)],[(-.02,.2),(-.02,-.32),(.22,-.02),(.46,-.32),(.46,.2)]]}
VAR={ # redraws asked for: 3 drawings each
 'handbrake':[('Film camera with play',[rect(-.85,-.35,.35,.5),[(.35,-.05),(.85,-.35),(.85,.55),(.35,.25)],circ(-.5,-.62,.24),circ(0,-.62,.24),[(-.45,-.15),(-.45,.3),(-.05,.075),(-.45,-.15)]]),
   ('Play in a lens',[circ(0,0,.82,48),circ(0,0,.58,48),[(-.2,-.32),(-.2,.32),(.32,0),(-.2,-.32)]]),
   ('Clapperboard with play',[rect(-.8,-.3,.8,.7),[(-.8,-.3),(-.72,-.75),(.78,-.55),(.8,-.3)],[(-.4,-.68),(-.3,-.36)],[(0,-.63),(.1,-.33)],[(.4,-.58),(.5,-.31)],[(-.18,.0),(-.18,.5),(.27,.25),(-.18,0)]])],
 'bazaar':[('Shop front with awning',[[(-.85,-.4),(-.7,-.8),(.7,-.8),(.85,-.4)],[(-.85,-.4),(.85,-.4)],[(-.85,-.4),(-.85,-.25)]+[(x,-.25+.0*0) for x in []],[(-.425,-.8),(-.425,-.4)],[(0,-.8),(0,-.4)],[(.425,-.8),(.425,-.4)],rect(-.75,-.4,.75,.8),rect(-.2,.2,.2,.8),rect(-.62,-.1,-.32,.3),rect(.32,-.1,.62,.3)]),
   ('Market stall',[[(-.85,-.3),(-.85,-.55),(0,-.85),(.85,-.55),(.85,-.3)],[(-.85,-.3),(-.64,-.18),(-.42,-.3),(-.21,-.18),(0,-.3),(.21,-.18),(.42,-.3),(.64,-.18),(.85,-.3)],[(-.75,-.25),(-.75,.8)],[(.75,-.25),(.75,.8)],rect(-.75,.25,.75,.45),circ(-.35,.1,.12),circ(0,.08,.12),circ(.35,.1,.12)]),
   ('Shopping bag',[[(-.65,-.3),(.65,-.3),(.78,.8),(-.78,.8),(-.65,-.3)],[(-.3,-.3),(-.3,-.55)]+[(-.3+.6*(1-math.cos(math.pi*t/10))/2,-.55-.3*math.sin(math.pi*t/10)) for t in range(11)]+[(.3,-.3)],[(-.25,.25),(0,.45),(.25,.25)]])]}
def hand(strokes,w,N=512):
    s=cairo.ImageSurface(cairo.FORMAT_A8,N,N); c=cairo.Context(s); c.set_line_cap(1); c.set_line_join(1)
    for st in strokes:
        if not st: continue
        c.move_to(N/2+st[0][0]*N*.4,N/2+st[0][1]*N*.4)
        for p in st[1:]: c.line_to(N/2+p[0]*N*.4,N/2+p[1]*N*.4)
    c.set_line_width(N*w); c.stroke()
    return np.ndarray((N,s.get_stride()),np.uint8,s.get_data())[:,:N].astype(np.float32)/255

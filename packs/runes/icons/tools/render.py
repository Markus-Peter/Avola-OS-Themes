import numpy as np, cv2, math, random
N=384
def hx(h): h=h.lstrip('#'); return np.array([int(h[i:i+2],16) for i in (4,2,0)],np.float32)
_cache={}
def noise(seed,octs=((4,1),(12,.5),(36,.25),(108,.12))):
    k=(seed,octs)
    if k in _cache: return _cache[k]
    rng=np.random.default_rng(seed); o=np.zeros((N,N),np.float32)
    for s,a in octs: o+=a*cv2.resize(rng.random((s,s)).astype(np.float32),(N,N),interpolation=cv2.INTER_CUBIC)
    o-=o.min(); o/=o.max(); _cache[k]=o; return o
def shape_poly(kind,rnd):
    pts=[]
    if kind=='round':
        n=40; ph=[rnd.uniform(0,6.28) for _ in range(3)]
        for i in range(n):
            a=2*math.pi*i/n; r=.43+.025*math.sin(2*a+ph[0])+.015*math.sin(3*a+ph[1])+.01*math.sin(5*a+ph[2])
            pts.append((.5+r*math.cos(a)*1.04,.5+r*math.sin(a)*.96))
    else:
        cs=[(.08,.07),(.92,.08),(.93,.92),(.07,.93)]
        cs=[(x+rnd.uniform(-.02,.02),y+rnd.uniform(-.02,.02)) for x,y in cs]
        broken=-1
        for i in range(4):
            p=np.array(cs[i]); q=np.array(cs[(i+1)%4]); prev=np.array(cs[i-1])
            if i==broken:
                # big jagged break across the corner
                a=p+(prev-p)*rnd.uniform(.38,.52); b=p+(q-p)*rnd.uniform(.38,.52)
                for t in np.linspace(0,1,7):
                    m=a+(b-a)*t; nrm=np.array([-(b-a)[1],(b-a)[0]]); nrm/=np.linalg.norm(nrm)+1e-9
                    pts.append(tuple(m+nrm*rnd.uniform(-.045,.045)*(0<t<1)))
                start=(b-p)/(q-p+1e-9)
                t0=.55
            else:
                c=rnd.uniform(.04,.1); pts.append(tuple(p+(prev-p)*c)); pts.append(tuple(p+(q-p)*c)); t0=.15
            nj=.012 if kind=='broken' else .006
            for t in np.linspace(t0,.85,6): pts.append(tuple(p+(q-p)*t+np.array([rnd.gauss(0,nj),rnd.gauss(0,nj)])))
    return np.array(pts)*N
def comp_dark(acc):
    import colorsys
    b,gc,r=[float(x)/255 for x in acc]  # acc is BGR
    h,l,sat=colorsys.rgb_to_hls(r,gc,b); r2,g2,b2=colorsys.hls_to_rgb((h+.5)%1,.19,min(1,sat*.85+.1))
    return np.array([b2*255,g2*255,r2*255])
def icon(eng,dark,accent,kind='slab',seed=3,scale=1.0,lmode='ink'):
    rnd=random.Random(seed*31+len(kind)); rng=np.random.default_rng(seed)
    m=np.zeros((N,N),np.uint8); cv2.fillPoly(m,[shape_poly(kind,rnd).astype(np.int32)],255,cv2.LINE_AA)
    if kind=='broken':
        c=rnd.randrange(4); cx_,cy_=[(0,0),(1,0),(1,1),(0,1)][c]
        A=np.array([cx_,cy_+(rnd.uniform(.42,.55) if cy_==0 else -rnd.uniform(.42,.55))]); B=np.array([cx_+(rnd.uniform(.42,.55) if cx_==0 else -rnd.uniform(.42,.55)),cy_])
        cut=[tuple(A*N),tuple(np.array([cx_,cy_])*N)]
        cut=[tuple(np.array([cx_,cy_])*N)]
        for t in np.linspace(0,1,9):
            p=A+(B-A)*t; nrm=np.array([-(B-A)[1],(B-A)[0]]); nrm/=np.linalg.norm(nrm)
            cut.append(tuple((p+nrm*rnd.uniform(-.05,.05)*(0<t<1))*N))
        cv2.fillPoly(m,[np.array(cut,np.int32)],0,cv2.LINE_AA)
        if rnd.random()<.7:
            c2=(c+2)%4; cx_,cy_=[(0,0),(1,0),(1,1),(0,1)][c2]; r=rnd.uniform(.12,.18)
            A=np.array([cx_,cy_+(r if cy_==0 else -r)]); B=np.array([cx_+(r if cx_==0 else -r),cy_]); cut=[tuple(np.array([cx_,cy_])*N)]
            for t in np.linspace(0,1,5): cut.append(tuple((A+(B-A)*t+np.array([rnd.uniform(-.02,.02),rnd.uniform(-.02,.02)])*(0<t<1))*N))
            cv2.fillPoly(m,[np.array(cut,np.int32)],0,cv2.LINE_AA)
    edgeN=noise(seed+50,((30,1),(90,.6)))
    mf=cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),2)
    amp=.45 if kind=='broken' else (.15 if kind=='round' else .3)
    mask=np.clip((mf-.5+(edgeN-.5)*amp)*6+.5,0,1)
    dist=cv2.distanceTransform((mask>.5).astype(np.uint8),cv2.DIST_L2,5)
    h=np.clip(dist/(30 if kind=='round' else 18),0,1)**(.5 if kind=='round' else .6)
    tex=noise(seed); h+=(tex-.5)*.22
    for _ in range(10):
        cx,cy=rng.integers(40,N-40,2); r=int(rng.integers(4,15)); d=np.zeros((N,N),np.float32); cv2.circle(d,(int(cx),int(cy)),r,1,-1)
        h-=cv2.GaussianBlur(d,(0,0),r/2)*.3
    crack=np.zeros((N,N),np.float32)
    for _ in range(2 if kind=='round' else 3):
        x,y=rng.uniform(.15,.85)*N,rng.choice([.06,.94])*N; a=math.atan2(N/2-y,N/2-x)+rng.normal(0,.5)
        for _ in range(int(rng.integers(8,18))):
            nx,ny=x+math.cos(a)*11,y+math.sin(a)*11; cv2.line(crack,(int(x),int(y)),(int(nx),int(ny)),1,1,cv2.LINE_AA); x,y=nx,ny; a+=rng.normal(0,.45)
    h-=crack*.45
    # engraving: place into central area
    inner=int(N*min(.8,(.58 if kind!='round' else .55)*scale))
    ys_,xs_=np.where(eng>.05); y0,y1,x0,x1=ys_.min(),ys_.max()+1,xs_.min(),xs_.max()+1
    crop=eng[y0:y1,x0:x1]; sc=inner/max(crop.shape); w_,h_=max(1,int(crop.shape[1]*sc)),max(1,int(crop.shape[0]*sc))
    e=cv2.resize(crop,(w_,h_),interpolation=cv2.INTER_AREA)
    base=np.zeros((N,N),np.float32); oy,ox=(N-h_)//2,(N-w_)//2; base[oy:oy+h_,ox:ox+w_]=e
    gn=noise(seed+9,((40,1),(120,.7)))
    groove=np.clip((cv2.GaussianBlur(base,(0,0),1.5)-.5+(gn-.5)*.5)*5+.5,0,1)*mask
    ys,xs=np.where((groove>.3)&(groove<.7))
    if len(xs)>20:
        for k in rng.choice(len(xs),min(10,len(xs)),replace=False): cv2.circle(groove,(int(xs[k]),int(ys[k])),int(rng.integers(2,4)),1,-1,cv2.LINE_AA)
    gd=cv2.distanceTransform((groove>.5).astype(np.uint8),cv2.DIST_L2,5)
    h-=groove*.55+np.clip(gd/7,0,1)*.3; h*=mask
    hb=cv2.GaussianBlur(h,(0,0),1.0)
    gx=cv2.Sobel(hb,cv2.CV_32F,1,0,ksize=3); gy=cv2.Sobel(hb,cv2.CV_32F,0,1,ksize=3); nz=.12
    nl=np.sqrt(gx**2+gy**2+nz**2); L=np.array([-.55,-.65,.52]); L/=np.linalg.norm(L)
    shade=np.clip((-gx*L[0]-gy*L[1]+nz*L[2])/nl,0,1)[...,None]
    fl=(noise(seed+77,((150,1),))>.86).astype(np.float32)[...,None]*.35
    if dark: albedo=np.dstack([tex*30+48]*3)+fl*90
    else: albedo=np.dstack([tex*18+214,tex*20+220,tex*20+226])-fl*25
    col=albedo*(.25+.95*shade); acc=hx(accent); g=groove[...,None]
    cut=None
    if lmode=='cut':  # gap cut clean through: rim wall, then transparent so the halo behind shines through
        wall=albedo*.38*(.25+.9*shade); d2=(np.clip((gd-.6)/2.2,0,1)**.9)[...,None]
        col=col*(1-g)+g*wall; cut=(g*d2)[...,0]
    elif dark:
        heat=(np.clip((gd-1.5)/4.5,0,1)**1.3)[...,None]; crust=np.clip(1-gd/2.5,0,1)[...,None]
        wall=albedo*.35*(.3+shade); molten=acc*(.25+.95*heat)+np.minimum(acc*.5,90)*heat**2
        col=col*(1-g)+g*(wall*crust+molten*(1-crust))
        col+=cv2.GaussianBlur(groove,(0,0),5)[...,None]*mask[...,None]*acc*.3
    else:
        depth=np.clip(gd/4.5,0,1)[...,None]
        if lmode=='void':   # cut clean through: lit wall at the rim, then a near-black shadow gap
            wall=albedo*.42*(.25+.9*shade); deep=np.array([16,15,18.])
            d2=np.clip(gd/2.6,0,1)[...,None]**.8
            col=col*(1-g)+g*(wall*(1-d2)+deep*d2)
        elif lmode=='comp': # dark complementary colour of the accent
            ink=comp_dark(acc); col=col*(1-g)+g*(albedo*.5*(.35+.8*shade)*(1-depth)+ink*depth*(.75+.45*shade))
        else:
            ink=acc*.35+np.array([40,40,44])*.65
            col=col*(1-g)+g*(albedo*.55*(.35+.8*shade)*(1-depth)+ink*depth*(.7+.4*shade))
    a=mask if cut is None else mask*(1-cut)
    out=np.dstack([np.clip(col,0,255),a*255]).astype(np.uint8)
    return cv2.resize(out,(256,256),interpolation=cv2.INTER_AREA)

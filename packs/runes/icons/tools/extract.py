import numpy as np, cv2, json, os, subprocess
ICD=os.environ.get('RUNES_ICON_SRC', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'originals'))   # the apps' original icons (Package-Icon-List), not kept in git
files={os.path.splitext(f)[0]:f for f in os.listdir(ICD)}
def load(slug,N=512):
    f=os.path.join(ICD,files[slug])
    if f.endswith('.svg'):
        subprocess.run(['rsvg-convert','-w',str(N),'-h',str(N),'--keep-aspect-ratio','-o','/tmp/x.png',f],capture_output=True); f='/tmp/x.png'
    im=cv2.imread(f,cv2.IMREAD_UNCHANGED)
    if im.ndim==2: im=cv2.cvtColor(im,cv2.COLOR_GRAY2BGRA)
    if im.shape[2]==3: im=np.dstack([im,np.full(im.shape[:2],255,np.uint8)])
    h,w=im.shape[:2]; s=N/max(h,w); im=cv2.resize(im,(int(w*s),int(h*s)),interpolation=cv2.INTER_CUBIC)
    out=np.zeros((N,N,4),np.uint8); y=(N-im.shape[0])//2; x=(N-im.shape[1])//2; out[y:y+im.shape[0],x:x+im.shape[1]]=im
    return out
def engrave(slug,N=512,k=5):
    im=load(slug,N); a=im[...,3].astype(np.float32)/255
    lab=cv2.cvtColor(im[...,:3],cv2.COLOR_BGR2LAB).astype(np.float32)
    pts=lab[a>.5]
    if len(pts)<50: return None
    K=min(k,len(pts)); crit=(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,20,1.0)
    _,lbl,cent=cv2.kmeans(pts,K,None,crit,3,cv2.KMEANS_PP_CENTERS)
    seg=np.full((N,N),-1,np.int32); seg[a>.5]=lbl.ravel()
    seg=cv2.medianBlur((seg+1).astype(np.uint8),9).astype(np.int32)
    edges=np.zeros((N,N),np.uint8)
    for v in np.unique(seg):
        m=(seg==v).astype(np.uint8)*255
        if m.sum()/255 < N*N*0.002: continue
        cnts,_=cv2.findContours(m,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
        for c in cnts:
            if cv2.arcLength(c,True)<N*0.12: continue
            c=cv2.approxPolyDP(c,N*0.006,True)
            cv2.polylines(edges,[c],True,255,int(N*0.022),cv2.LINE_AA)
    return edges.astype(np.float32)/255, im
if __name__=='__main__':
    import sys
    tiles=[]
    for s in sys.argv[1:]:
        r=engrave(s); e,im=r
        t=np.zeros((256,512,3),np.uint8); t[:,:256]=cv2.resize(im[...,:3],(256,256)); t[:,256:]=cv2.resize((e*255).astype(np.uint8),(256,256))[...,None]
        tiles.append(t)
    cv2.imwrite('ext.png',np.vstack([np.hstack(tiles[i:i+3]) for i in range(0,len(tiles),3)]))

import numpy as np, cv2, os
from skimage.morphology import skeletonize
from extract import load
def lines(slug,N=512,k=5,minlen=.12,eps=.006,merge=9,width=.032,minobj=400):
    im=load(slug,N); a=im[...,3].astype(np.float32)/255
    lab=cv2.cvtColor(im[...,:3],cv2.COLOR_BGR2LAB).astype(np.float32)
    pts=lab[a>.5]
    crit=(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,20,1.0)
    _,lbl,_=cv2.kmeans(pts,min(k,len(pts)),None,crit,3,cv2.KMEANS_PP_CENTERS)
    seg=np.zeros((N,N),np.uint8); seg[a>.5]=lbl.ravel()+1
    seg=cv2.medianBlur(seg,11)
    ed=np.zeros((N,N),np.uint8)
    for v in np.unique(seg)[np.unique(seg)>0]:
        m=(seg==v).astype(np.uint8)*255
        if (m>0).sum()<N*N*0.003: continue
        cnts,_=cv2.findContours(m,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
        for c in cnts:
            if cv2.arcLength(c,True)<N*minlen: continue
            cv2.polylines(ed,[cv2.approxPolyDP(c,N*eps,True)],True,255,3)
    ed=cv2.morphologyEx(ed,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(merge,merge)))
    sk=skeletonize(ed>0)
    n,lab,st,_=cv2.connectedComponentsWithStats(sk.astype(np.uint8),connectivity=8)
    keep=np.zeros(n,bool); keep[1:]=st[1:,cv2.CC_STAT_AREA]>=minobj*0.15
    sk=keep[lab]
    out=cv2.dilate(sk.astype(np.uint8)*255,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(N*width),)*2))
    out=cv2.GaussianBlur(out,(0,0),1.2)
    return out.astype(np.float32)/255, im
if __name__=='__main__':
    import sys
    tiles=[]
    for s in sys.argv[1:]:
        e,im=lines(s); e2,_=lines(s,k=3,minlen=.2,merge=15,width=.034,minobj=700)
        t=np.zeros((200,600,3),np.uint8); t[:,:200]=cv2.resize(im[...,:3],(200,200)); t[:,200:400]=cv2.resize((e*255).astype(np.uint8),(200,200))[...,None]; t[:,400:]=cv2.resize((e2*255).astype(np.uint8),(200,200))[...,None]
        tiles.append(t)
    cv2.imwrite('ext2.png',np.vstack([np.hstack(tiles[i:i+2]) for i in range(0,len(tiles),2)]))

import sys,pickle,json,re,math,numpy as np; sys.path.insert(0,'/home/claude/fix')
from edit import *
from scipy import ndimage as ndi
B=Board('/home/claude/fix/stage4a.kicad_pcb').build()
D=ndi.distance_transform_edt(B.lab['F.Cu']==0)*RES
u22=[p for p in B.pads if p['ref']=='U10' and p['num']=='22'][0]
def rectfilt(w,h):
    return ndi.minimum_filter(D,size=(int(round(h/RES))+1,int(round(w/RES))+1),mode='nearest')
F={}
cands=[]
for rot in (0,90,180,270):
    for x in np.arange(40.5,48.5,0.05):
        for y in np.arange(12.3,16.5,0.05):
            pads=fp_pads('R0603',x,y,rot); ok=True
            for pd in pads:
                key=(round(pd['w'],3),round(pd['h'],3))
                if key not in F: F[key]=rectfilt(*key)
                i,j=B.idx(pd['x'],pd['y'])
                if F[key][j,i]<0.22: ok=False;break
            if ok:
                dd=min(math.dist((pd['x'],pd['y']),(u22['x'],u22['y'])) for pd in pads)
                cands.append((dd+0.01*abs(x-44.2),round(x,2),round(y,2),rot))
cands.sort()
print('feasible',len(cands)); print(cands[:10])
pickle.dump(cands[:300],open('/home/claude/fix/r20_cands.pkl','wb'))

import sys,collections; sys.path.insert(0,'/home/claude/fix')
from geo import *
from scipy import ndimage as ndi
def pairs(path):
    B=Board(path).build()
    inv={v:k for k,v in B.netids.items()}
    res={}
    for l in LAYERS:
        L=B.lab[l]
        for nid in np.unique(L[L>0]):
            m=(L==nid); other=(L!=0)&(L!=nid)
            d=ndi.distance_transform_edt(~other)*RES
            # cells of net nid near other copper
            dd=np.where(m,d,9e9)
            if dd.min()<0.2:
                j,i=np.unravel_index(np.argmin(dd),dd.shape)
                res[(l,inv[nid])]=(round(float(dd.min()),3),round(X0+i*RES,2),round(Y0+j*RES,2))
    return B,res
if __name__=='__main__':
    A='/home/claude/fc01/FC01-RevA-Complete/simulations/electrical/corrected-candidate/hardware/kicad/FC01-RevA.kicad_pcb'
    C=sys.argv[1]
    BA,ra=pairs(A); BC,rc=pairs(C)
    print('raster conflicts (shorts) original/new:',len(BA.conf),len(BC.conf))
    for c in BC.conf[:10]: print('  SHORT?',c)
    worse=[(k,v,ra.get(k)) for k,v in rc.items() if k not in ra or v[0]<ra[k][0]-0.02]
    print('layer/net pairs with clearance <0.2 mm (raster, conservative): original',len(ra),'new',len(rc))
    for w in worse: print('  NEW/WORSE',w)

import heapq, math, numpy as np
from scipy import ndimage as ndi
import sys; sys.path.insert(0,'/home/claude/fix')
from geo import *

STEP=2  # coarse step in fine cells (0.1 mm)
CLR=0.20

def _coarse(a): return a[::STEP,::STEP]

class Router:
    def __init__(self,B,net,width=0.2,layers=('F.Cu','In2.Cu','B.Cu'),via_pen=10.0,own_is_obstacle=False,carve_pads=(),clr=CLR):
        """net: net name whose own copper is free. own_is_obstacle=True treats ALL copper as obstacle except cells listed in carve (list of (x,y,r))."""
        self.B=B; self.net=net; self.w=width; self.layers=list(layers); self.via_pen=via_pen
        hw=width/2
        self.D={}
        for l in LAYERS:
            if own_is_obstacle:
                obs=(B.lab[l]!=0)
                for p in carve_pads:
                    if l in p['layers']:
                        ci,cj=B.idx(p['x'],p['y']); cw=int(p['w']/2/RES)+2; hh=int(p['h']/2/RES)+2
                        obs[cj-hh:cj+hh+1,ci-cw:ci+cw+1]=False
                self.D[l]=ndi.distance_transform_edt(~obs)*RES
            else:
                self.D[l]=B.dist(net,l)
        # edge margin
        xs=X0+np.arange(NX)*RES; ys=Y0+np.arange(NY)*RES
        ex0,ey0,ex1,ey1=B.edge
        inside=((xs[None,:]>=ex0+0.5)&(xs[None,:]<=ex1-0.5)&(ys[:,None]>=ey0+0.5)&(ys[:,None]<=ey1-0.5))
        self.free={l:_coarse((self.D[l]>=hw+clr)&inside) for l in self.layers}
        via_ok=inside.copy()
        padm=np.zeros((NY,NX),bool)
        XXg,YYg=np.meshgrid(xs,ys)
        for p in B.pads:
            padm|=(abs(XXg-p['x'])<=p['w']/2+0.15)&(abs(YYg-p['y'])<=p['h']/2+0.15) if (abs(p['x']-X0)<200) else False
        via_ok&=~padm
        for l in LAYERS: via_ok&=(self.D[l]>=0.3+clr)
        self.viaok=_coarse(via_ok)
        self.shape=self.viaok.shape
    def route(self,start,goal_mask_fn,start_layers,max_nodes=2_000_000,goal_point=None):
        """start=(x,y). goal_mask_fn(layer)->fine bool mask of goal cells (will be coarse-sampled). Returns list of (layer,x,y) points or None."""
        B=self.B
        goals={l:_coarse(goal_mask_fn(l)) for l in self.layers}
        gi,gj=None,None
        si,sj=B.idx(*start); si//=STEP; sj//=STEP
        H,W=self.shape
        # heuristic target: nearest goal cell centroid (coarse) for speed
        pts=[np.argwhere(goals[l]) for l in self.layers]
        allg=np.concatenate([p for p in pts if len(p)]) if any(len(p) for p in pts) else None
        if allg is None: return None
        cent=allg.mean(axis=0)
        def h(j,i): return 0.0  # plain Dijkstra-ish with mild bias
        L=len(self.layers)
        dist={}
        pq=[]
        for l in start_layers:
            li=self.layers.index(l)
            dist[(li,sj,si)]=0.0; heapq.heappush(pq,(0.0,li,sj,si,None))
        prev={}
        nbrs=[(-1,0,1),(1,0,1),(0,-1,1),(0,1,1),(-1,-1,1.4142),(-1,1,1.4142),(1,-1,1.4142),(1,1,1.4142)]
        n=0
        found=None
        while pq:
            d,li,j,i,pd=heapq.heappop(pq)
            if d>dist.get((li,j,i),1e18): continue
            n+=1
            if n>max_nodes: break
            lname=self.layers[li]
            if goals[lname][j,i] and (li,j,i) not in [(self.layers.index(l),sj,si) for l in start_layers]:
                found=(li,j,i); break
            fr=self.free[lname]
            for dj,di,c in nbrs:
                nj,ni=j+dj,i+di
                if 0<=nj<H and 0<=ni<W and (fr[nj,ni] or goals[lname][nj,ni]):
                    if dj!=0 and di!=0 and not (fr[j+dj,i] and fr[j,i+di]): continue
                    turn=0.0
                    if pd is not None and (dj,di)!=pd: turn=0.3
                    nd=d+c+turn
                    k=(li,nj,ni)
                    if nd<dist.get(k,1e18):
                        dist[k]=nd; prev[k]=(li,j,i); heapq.heappush(pq,(nd,li,nj,ni,(dj,di)))
            if self.viaok[j,i]:
                for lj in range(L):
                    if lj==li: continue
                    if not (self.free[self.layers[lj]][j,i] or goals[self.layers[lj]][j,i]): continue
                    nd=d+self.via_pen
                    k=(lj,j,i)
                    if nd<dist.get(k,1e18):
                        dist[k]=nd; prev[k]=(li,j,i); heapq.heappush(pq,(nd,lj,j,i,None))
        if found is None: return None
        path=[];k=found
        while True:
            path.append(k)
            if k not in prev: break
            k=prev[k]
        path.reverse()
        pts=[(self.layers[li],X0+(i*STEP)*RES,Y0+(j*STEP)*RES) for (li,j,i) in path]
        return pts

def path_to_objects(pts,start_xy,end_xy,net,width):
    """convert grid path into segments + vias. start_xy/end_xy replace first/last point."""
    pts=list(pts)
    pts[0]=(pts[0][0],)+tuple(start_xy)
    if end_xy is not None: pts[-1]=(pts[-1][0],)+tuple(end_xy)
    segs=[];vias=[]
    # split by layer changes
    cur=[pts[0]]
    for p in pts[1:]:
        if p[0]!=cur[-1][0]:
            vias.append((cur[-1][1],cur[-1][2]))
            segs+= _simplify(cur,net,width)
            cur=[p]
            # same xy as via; fine
        else: cur.append(p)
    segs+=_simplify(cur,net,width)
    return segs,vias

def _simplify(poly,net,width):
    out=[]
    if len(poly)<2: return out
    # drop collinear
    pts=[poly[0]]
    for k in range(1,len(poly)-1):
        a=pts[-1]; b=poly[k]; c=poly[k+1]
        cross=(b[1]-a[1])*(c[2]-b[2])-(b[2]-a[2])*(c[1]-b[1])
        if abs(cross)>1e-9: pts.append(b)
    pts.append(poly[-1])
    for a,b in zip(pts[:-1],pts[1:]):
        if abs(a[1]-b[1])<1e-6 and abs(a[2]-b[2])<1e-6: continue
        out.append(dict(net=net,layer=a[0],a=(round(a[1],4),round(a[2],4)),b=(round(b[1],4),round(b[2],4)),w=width))
    return out

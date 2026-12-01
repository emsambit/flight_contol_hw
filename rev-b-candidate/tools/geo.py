import re, math, numpy as np
from scipy import ndimage as ndi
import sys; sys.path.insert(0,'/home/claude')
from sx import parse

RES=0.05
X0,Y0,X1,Y1=-1.0,-1.0,57.0,53.0
NX=int(round((X1-X0)/RES)); NY=int(round((Y1-Y0)/RES))
LAYERS=['F.Cu','In2.Cu','In3.Cu','B.Cu']
def g(l,k):
    for x in l:
        if isinstance(x,list) and x and x[0]==k: return x
def netof(x):
    n=g(x,'net')
    if n is None: return None
    return n[-1]

class Board:
    def __init__(self,path):
        self.path=path
        self.tree=parse(open(path,encoding='utf8').read())
        self.pads=[];self.segs=[];self.vias=[];self.fps={}
        self.edge=None
        for f in self.tree:
            if not isinstance(f,list): continue
            if f[0]=='footprint': self._fp(f)
            elif f[0]=='segment':
                s=g(f,'start');e=g(f,'end')
                self.segs.append(dict(net=netof(f),a=(float(s[1]),float(s[2])),b=(float(e[1]),float(e[2])),w=float(g(f,'width')[1]),layer=g(f,'layer')[1],uuid=g(f,'uuid')[1] if g(f,'uuid') else None))
            elif f[0]=='via':
                a=g(f,'at'); self.vias.append(dict(net=netof(f),p=(float(a[1]),float(a[2])),size=float(g(f,'size')[1]),drill=float(g(f,'drill')[1])))
        xs=[];ys=[]
        for f in self.tree:
            if isinstance(f,list) and f[0]=='gr_line' and 'Edge.Cuts' in str(g(f,'layer')):
                for k in ('start','end'):
                    p=g(f,k); xs.append(float(p[1])); ys.append(float(p[2]))
        self.edge=(min(xs),min(ys),max(xs),max(ys)) if xs else (0,0,56,52)
        self.netids={None:0}
        for n in sorted({p['net'] for p in self.pads}|{s['net'] for s in self.segs}|{v['net'] for v in self.vias}, key=lambda s:str(s)):
            if n not in self.netids: self.netids[n]=len(self.netids)
    def _fp(self,f):
        at=g(f,'at'); x,y=float(at[1]),float(at[2]); rot=float(at[3]) if len(at)>3 else 0
        layer=g(f,'layer')[1]; ref=None
        for p in f:
            if isinstance(p,list) and p[0]=='property' and p[1]=='Reference': ref=p[2]
        self.fps[ref]=dict(x=x,y=y,rot=rot,layer=layer)
        th=math.radians(rot)
        for p in f:
            if not(isinstance(p,list) and p[0]=='pad'): continue
            pa=g(p,'at'); px,py=float(pa[1]),float(pa[2]); pr=float(pa[3]) if len(pa)>3 else rot
            ax=x+px*math.cos(th)+py*math.sin(th); ay=y-px*math.sin(th)+py*math.cos(th)
            sz=g(p,'size'); w,h=float(sz[1]),float(sz[2])
            if int(round(pr))%180==90: w,h=h,w
            ls=g(p,'layers')[1:]
            cu=set()
            for l in ls:
                if l=='*.Cu': cu|=set(LAYERS)
                elif l in LAYERS: cu.add(l)
            dr=g(p,'drill')
            self.pads.append(dict(ref=ref,num=p[1],net=netof(p),x=ax,y=ay,w=w,h=h,shape=p[3] if len(p)>3 else 'rect',layers=cu,tht=p[2] in('thru_hole','np_thru_hole'),drill=dr is not None))
    # ---- raster
    def idx(self,x,y): return (int(round((x-X0)/RES)),int(round((y-Y0)/RES)))
    def _grid(self):
        xs=X0+np.arange(NX)*RES; ys=Y0+np.arange(NY)*RES
        return np.meshgrid(xs,ys)  # arrays [NY,NX]
    def build(self):
        self.lab={l:np.zeros((NY,NX),np.int16) for l in LAYERS}
        self.conf=[]
        XX,YY=self._grid(); self.XX,self.YY=XX,YY
        def stamp(layer,mask,nid,tag):
            L=self.lab[layer]
            bad=mask&(L!=0)&(L!=nid)
            if bad.any(): self.conf.append((layer,tag,int(bad.sum())))
            L[mask]=nid
        def bbox(cx,cy,r):
            i0=max(0,int((cx-r-X0)/RES)-1); i1=min(NX,int((cx+r-X0)/RES)+2)
            j0=max(0,int((cy-r-Y0)/RES)-1); j1=min(NY,int((cy+r-Y0)/RES)+2)
            return slice(j0,j1),slice(i0,i1)
        for s in self.segs:
            nid=self.netids[s['net']]
            ax,ay=s['a'];bx,by=s['b'];r=s['w']/2
            sl=(slice(max(0,int((min(ax,bx)-r-X0)/RES)-1),min(NX,int((max(ax,bx)+r-X0)/RES)+2)))
            sj=(slice(max(0,int((min(ay,by)-r-Y0)/RES)-1),min(NY,int((max(ay,by)+r-Y0)/RES)+2)))
            X=XX[sj,sl];Y=YY[sj,sl]
            dx,dy=bx-ax,by-ay;L2=dx*dx+dy*dy
            t=np.clip(((X-ax)*dx+(Y-ay)*dy)/L2,0,1) if L2>0 else 0
            d=np.hypot(X-(ax+t*dx),Y-(ay+t*dy))
            m=np.zeros((NY,NX),bool); m[sj,sl]=d<=r+RES/2
            stamp(s['layer'],m,nid,('seg',s['net'],s['a']))
        for v in self.vias:
            nid=self.netids[v['net']]; r=v['size']/2
            sj,sl=bbox(v['p'][0],v['p'][1],r)
            d=np.hypot(XX[sj,sl]-v['p'][0],YY[sj,sl]-v['p'][1])
            m=np.zeros((NY,NX),bool); m[sj,sl]=d<=r+RES/2
            for l in LAYERS: stamp(l,m,nid,('via',v['net'],v['p']))
        for p in self.pads:
            nid=self.netids[p['net']]
            hw,hh=p['w']/2,p['h']/2
            sj,sl=bbox(p['x'],p['y'],max(hw,hh)+0.1)
            X=XX[sj,sl];Y=YY[sj,sl]
            if p['shape']=='circle': m1=np.hypot(X-p['x'],Y-p['y'])<=hw+RES/2
            else: m1=(abs(X-p['x'])<=hw+RES/2)&(abs(Y-p['y'])<=hh+RES/2)
            m=np.zeros((NY,NX),bool); m[sj,sl]=m1
            for l in p['layers']: stamp(l,m,nid,('pad',p['ref'],p['num']))
        return self
    def dist(self,net,layer):
        """distance (mm) from every cell to nearest copper of any OTHER net on layer"""
        nid=self.netids.get(net,-1)
        L=self.lab[layer]; obs=(L!=0)&(L!=nid)
        return ndi.distance_transform_edt(~obs)*RES

# ---------------- rendering ----------------
def render(B,bbox,out,layers=('F.Cu',),title='',scale=40,extra=None):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle,Circle
    x0,y0,x1,y1=bbox
    fig,ax=plt.subplots(figsize=((x1-x0)*scale/100,(y1-y0)*scale/100),dpi=100)
    col={'F.Cu':'#c83434','In2.Cu':'#c8a034','In3.Cu':'#34a0c8','B.Cu':'#3464c8'}
    for l in layers:
        for s in B.segs:
            if s['layer']!=l: continue
            ax.plot([s['a'][0],s['b'][0]],[s['a'][1],s['b'][1]],color=col[l],lw=s['w']*scale*0.72,solid_capstyle='round',alpha=.8,zorder=2)
        for p in B.pads:
            if l in p['layers']:
                ax.add_patch(Rectangle((p['x']-p['w']/2,p['y']-p['h']/2),p['w'],p['h'],fc=col[l],ec='k',lw=.3,alpha=.55,zorder=3))
    for v in B.vias:
        ax.add_patch(Circle(v['p'],v['size']/2,fc='#ddd',ec='k',lw=.5,zorder=4)); ax.add_patch(Circle(v['p'],v['drill']/2,fc='k',zorder=5))
    for p in B.pads:
        if any(l in p['layers'] for l in layers) and x0<=p['x']<=x1 and y0<=p['y']<=y1:
            ax.text(p['x'],p['y'],f"{p['ref']}.{p['num']}",fontsize=4.5,ha='center',va='center',zorder=6)
    if extra: extra(ax)
    ax.set_xlim(x0,x1); ax.set_ylim(y1,y0); ax.set_aspect('equal'); ax.set_title(title,fontsize=8)
    ax.grid(True,lw=.2,alpha=.4)
    fig.savefig(out,bbox_inches='tight'); plt.close(fig)

# ---------- exact (analytic) clearance of new objects against a Board ----------
def _pt_rect(px,py,p):
    dx=max(abs(px-p['x'])-p['w']/2,0); dy=max(abs(py-p['y'])-p['h']/2,0)
    return math.hypot(dx,dy)
def _samples(a,b,step=0.02):
    L=math.dist(a,b); n=max(1,int(L/step))
    return [(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n) for k in range(n+1)]
def exact_clearance_seg(B,seg,ignore_net=None,exclude_pads=()):
    """min copper-to-copper distance (mm) from a track capsule to copper of other nets, same layer; also returns offender"""
    best=(9e9,None)
    hw=seg['w']/2; pts=_samples(seg['a'],seg['b'])
    for p in B.pads:
        if p['net']==seg['net'] and ignore_net is None: continue
        if p['net']==ignore_net: continue
        if (p['ref'],p['num']) in exclude_pads: continue
        if seg['layer'] not in p['layers']: continue
        d=min(_pt_rect(x,y,p) for x,y in pts)-hw
        if d<best[0]: best=(d,('pad',p['ref'],p['num']))
    for s in B.segs:
        if s['layer']!=seg['layer'] or s['net']==seg['net']: continue
        pts2=_samples(s['a'],s['b'],0.05)
        d=min(math.hypot(x-u,y-v) for x,y in pts[::2] for u,v in pts2)-hw-s['w']/2
        if d<best[0]: best=(d,('seg',s['net'],s['a']))
    for v in B.vias:
        if v['net']==seg['net']: continue
        d=min(math.hypot(x-v['p'][0],y-v['p'][1]) for x,y in pts)-hw-v['size']/2
        if d<best[0]: best=(d,('via',v['net'],v['p']))
    return best
def exact_clearance_via(B,pos,net,size=0.6):
    best=(9e9,None)
    for p in B.pads:
        if p['net']==net: continue
        d=_pt_rect(pos[0],pos[1],p)-size/2
        if d<best[0]: best=(d,('pad',p['ref'],p['num']))
    for s in B.segs:
        if s['net']==net: continue
        pts2=_samples(s['a'],s['b'],0.05)
        d=min(math.hypot(pos[0]-u,pos[1]-v) for u,v in pts2)-size/2-s['w']/2
        if d<best[0]: best=(d,('seg',s['net'],s['a']))
    for v in B.vias:
        if v['net']==net: continue
        d=math.dist(pos,v['p'])-size/2-v['size']/2
        if d<best[0]: best=(d,('via',v['net'],v['p']))
    return best

# ---- rect helpers for candidate footprint checks ----
def rect_gap(r1,r2):
    gx=max(abs(r1['x']-r2['x'])-(r1['w']+r2['w'])/2,0); gy=max(abs(r1['y']-r2['y'])-(r1['h']+r2['h'])/2,0)
    return math.hypot(gx,gy)
def rect_clearance(B,rect,net,layer='F.Cu',skip_refs=()):
    """min distance from an axis-aligned pad rect to other-net copper on `layer` (same-net pads/segs ignored)"""
    best=9e9;who=None
    for p in B.pads:
        if p['ref'] in skip_refs or layer not in p['layers']: continue
        if p['net']==net and net is not None: continue
        d=rect_gap(rect,p)
        if d<best: best,who=d,('pad',p['ref'],p['num'])
    for s in B.segs:
        if s['layer']!=layer or (s['net']==net and net is not None): continue
        for (x,y) in _samples(s['a'],s['b'],0.05):
            d=_pt_rect(x,y,rect)-s['w']/2
            if d<best: best,who=d,('seg',s['net'],s['a'])
    for v in B.vias:
        if v['net']==net and net is not None: continue
        d=_pt_rect(v['p'][0],v['p'][1],rect)-v['size']/2
        if d<best: best,who=d,('via',v['net'],v['p'])
    return best,who
def fp_pads(kind,x,y,rot):
    """absolute pad rects for 0603 / 0805 two-terminal footprints (pad1,pad2)"""
    off,w,h={'R0603':(0.83,0.8,0.95),'C0603':(0.775,0.9,0.95),'C0805':(0.95,1.0,1.45)}[kind]
    th=math.radians(rot); out=[]
    for num,px in (('1',-off),('2',off)):
        ax=x+px*math.cos(th); ay=y-px*math.sin(th)
        ww,hh=(w,h) if int(round(rot))%180==0 else (h,w)
        out.append(dict(num=num,x=ax,y=ay,w=ww,h=hh))
    return out

import sys,pickle,heapq,collections,math,time; sys.path.insert(0,'/home/claude/fix')
from edit import *
IN=sys.argv[1]; OUT=sys.argv[2]; M=float(sys.argv[3])
B=Board(IN).build(); doc=Doc(IN)
HW=0.125; STUB_W=0.25
Dg={l:B.dist('GND',l) for l in LAYERS}
xs=X0+np.arange(NX)*RES; ys=Y0+np.arange(NY)*RES
ex0,ey0,ex1,ey1=B.edge
inside=((xs[None,:]>=ex0+0.8)&(xs[None,:]<=ex1-0.8)&(ys[:,None]>=ey0+0.8)&(ys[:,None]<=ey1-0.8))
XXg,YYg=np.meshgrid(xs,ys)
padm=np.zeros((NY,NX),bool)
for p in B.pads:
    x0=max(0,int((p['x']-p['w']/2-0.3-X0)/RES)); x1=min(NX,int((p['x']+p['w']/2+0.3-X0)/RES)+2)
    y0=max(0,int((p['y']-p['h']/2-0.3-Y0)/RES)); y1=min(NY,int((p['y']+p['h']/2+0.3-Y0)/RES)+2)
    sub=(abs(XXg[y0:y1,x0:x1]-p['x'])<=p['w']/2+0.15)&(abs(YYg[y0:y1,x0:x1]-p['y'])<=p['h']/2+0.15)
    padm[y0:y1,x0:x1]|=sub
viafree=inside&~padm
for l in LAYERS: viafree&=(Dg[l]>=0.3+M)
gnd_vias=[tuple(v['p']) for v in B.vias if v['net']=='GND']
new_vias=[];new_segs=[]
def block_via(p):
    i,j=B.idx(*p); r=int(0.75/RES)
    jj,ii=np.ogrid[:NY,:NX]
    sl=(slice(max(0,j-r),j+r+1),slice(max(0,i-r),i+r+1))
    d=np.hypot(XXg[sl]-p[0],YYg[sl]-p[1]); viafree[sl]&=(d>0.8)
for v in gnd_vias: pass
for v in gnd_vias: block_via(v)

gpads=[p for p in B.pads if p['net']=='GND']
gsegs=[s for s in B.segs if s['net']=='GND']
def pad_dist():
    LAY=LAYERS
    adj=collections.defaultdict(list)
    def key(l,pt): return (l,round(pt[0],2),round(pt[1],2))
    def edge(a,b,w): adj[a].append((b,w)); adj[b].append((a,w))
    allsegs=gsegs+new_segs
    for s in allsegs: edge(key(s['layer'],s['a']),key(s['layer'],s['b']),math.dist(s['a'],s['b']))
    ks=list(adj)
    byl=collections.defaultdict(list)
    for k in ks: byl[k[0]].append(k)
    for l,lst in byl.items():
        arr=np.array([(k[1],k[2]) for k in lst])
        for a in range(len(lst)):
            dd=np.hypot(arr[:,0]-arr[a,0],arr[:,1]-arr[a,1])
            for b in np.nonzero((dd<0.03)&(np.arange(len(lst))>a))[0]: edge(lst[a],lst[b],0)
    taps=[]
    for v in gnd_vias+new_vias:
        node=('V',v); taps.append(node)
        for l in LAY: edge(node,key(l,v),0)
        for k in ks:
            if abs(k[1]-v[0])<0.03 and abs(k[2]-v[1])<0.03: edge(node,k,0)
    for p in gpads:
        if p['tht']: 
            node=('T',p['x'],p['y']); taps.append(node)
            for k in ks:
                if abs(k[1]-p['x'])<=p['w']/2+0.03 and abs(k[2]-p['y'])<=p['h']/2+0.03: edge(node,k,0)
    dist={t:0 for t in taps}; pq=[(0,t) for t in taps]; heapq.heapify(pq)
    while pq:
        d,n=heapq.heappop(pq)
        if d>dist.get(n,1e9): continue
        for m,w in adj[n]:
            if d+w<dist.get(m,1e9): dist[m]=d+w; heapq.heappush(pq,(d+w,m))
    out={}
    for p in gpads:
        lay=B.fps[p['ref']]['layer']
        if p['tht']: out[(p['ref'],p['num'],round(p['x'],2),round(p['y'],2))]=0; continue
        best=1e9
        for k in byl.get(lay,[]):
            if abs(k[1]-p['x'])<=p['w']/2+0.03 and abs(k[2]-p['y'])<=p['h']/2+0.03: best=min(best,dist.get(k,1e9))
        out[(p['ref'],p['num'],round(p['x'],2),round(p['y'],2))]=best
    return out
def find_spot(p,maxr=3.6,avoid=()):
    lay=B.fps[p['ref']]['layer'] if not p['tht'] else 'F.Cu'
    i0,j0=B.idx(p['x'],p['y']); R=int(maxr/RES)
    sl=(slice(max(0,j0-R),j0+R+1),slice(max(0,i0-R),i0+R+1))
    ok=viafree[sl]
    jj,ii=np.nonzero(ok)
    if len(jj)==0: return None
    cx=XXg[sl][jj,ii]; cy=YYg[sl][jj,ii]
    d=np.hypot(cx-p['x'],cy-p['y']); order=np.argsort(d)
    for k in order[:4000]:
        if d[k]>maxr: break
        c=(float(cx[k]),float(cy[k]))
        if any(math.dist(c,a)<1.0 for a in avoid): continue
        # stub clearance on pad layer
        n=max(2,int(d[k]/0.05)); good=True
        for q in range(n+1):
            x=p['x']+(c[0]-p['x'])*q/n; y=p['y']+(c[1]-p['y'])*q/n
            i,j=B.idx(x,y)
            if Dg[lay][j,i]<HW+M and not (math.hypot(x-p['x'],y-p['y'])<min(p['w'],p['h'])/2): good=False;break
        if good: return c,lay
    return None
TRIG=1.6
fails=[]; t0=time.time()
two={('U3','4'),('C12','2'),('C13','2'),('C28','2'),('J5','2'),('C7','2'),('C8','2')}
it=0
while time.time()-t0<240:
    pd_=pad_dist()
    cand=sorted([(v,k) for k,v in pd_.items() if v>TRIG and k not in fails],reverse=True)
    if not cand: break
    v,k=cand[0]; p=[q for q in gpads if (q['ref'],q['num'],round(q['x'],2),round(q['y'],2))==k][0]
    sp=find_spot(p)
    if not sp: fails.append(k); continue
    c,lay=sp
    c=(round(c[0],3),round(c[1],3))
    new_vias.append(c); block_via(c)
    new_segs.append(dict(net='GND',layer=lay,a=(round(p['x'],3),round(p['y'],3)),b=c,w=STUB_W))
    it+=1
    if (p['ref'],p['num']) in two:
        sp2=find_spot(p,avoid=[c])
        if sp2:
            c2=(round(sp2[0][0],3),round(sp2[0][1],3)); new_vias.append(c2); block_via(c2)
            new_segs.append(dict(net='GND',layer=lay,a=(round(p['x'],3),round(p['y'],3)),b=c2,w=STUB_W))
pd_=pad_dist()
print('iterations',it,'new vias',len(new_vias),'failures',len(fails))
print('remaining pads > %.1f mm:'%TRIG,sorted([(round(v,1),k[:2]) for k,v in pd_.items() if v>TRIG],reverse=True)[:25])
print('failed placement:',fails)
add=[Doc.seg_text('GND',s['layer'],s['a'],s['b'],s['w']) for s in new_segs]+[Doc.via_text('GND',v) for v in new_vias]
doc.append('\n'.join(add)); doc.save(OUT)
pickle.dump((new_vias,new_segs,fails),open('/home/claude/fix/stage5_objs.pkl','wb'))

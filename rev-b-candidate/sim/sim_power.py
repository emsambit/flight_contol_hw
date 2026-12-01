"""FC-01 power-path simulation from board geometry (Rev A vs Rev B candidate).
Nodal copper-resistance extraction (numpy) + DC operating point + hot-plug transient (scipy).
Assumptions: 1 oz outer (35 um), inner copper thickness as INNER_OZ, via 1.2 mOhm, planes ideal."""
import sys, math, json, collections, numpy as np
sys.path.insert(0,'/home/claude/fix')
from geo import Board
from scipy.integrate import solve_ivp
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
RHO=1.72e-8; VIA_R=1.2e-3
REV_A='/home/claude/fc01/FC01-RevA-Complete/simulations/electrical/corrected-candidate/hardware/kicad/FC01-RevA.kicad_pcb'
REV_B='/home/claude/fix/final.kicad_pcb'
def thick(layer,inner_oz): return 35e-6 if layer in('F.Cu','B.Cu') else 35e-6*inner_oz
def extract(B,net,inner_oz=0.5):
    """returns nodes dict, edges list (n1,n2,R,seg) for one net"""
    key=lambda l,p:(l,round(p[0],2),round(p[1],2))
    nid={}; 
    def node(k):
        if k not in nid: nid[k]=len(nid)
        return nid[k]
    edges=[]
    segs=[s for s in B.segs if s['net']==net]
    for s in segs:
        L=math.dist(s['a'],s['b']); R=RHO*L*1e-3/(s['w']*1e-3*thick(s['layer'],inner_oz)) if L>0 else 0
        edges.append((node(key(s['layer'],s['a'])),node(key(s['layer'],s['b'])),max(R,1e-6),s))
    keys=list(nid)
    # merge coincident endpoints (<0.03 mm) on a layer
    parent=list(range(len(nid)))
    def f(a):
        while parent[a]!=a: parent[a]=parent[parent[a]]; a=parent[a]
        return a
    rad={}
    for s in segs:
        for p in (s['a'],s['b']):
            k=key(s['layer'],p); rad[k]=max(rad.get(k,0),s['w']/2)
    for i,a in enumerate(keys):
        for b in keys[i+1:]:
            if a[0]==b[0]:
                d=math.hypot(a[1]-b[1],a[2]-b[2])
                if d<0.03 or d<max(rad.get(a,0),rad.get(b,0))*0.9: parent[f(nid[a])]=f(nid[b])
    # vias: connect layers (series via resistance modelled as small edge)
    vedges=[]
    for v in B.vias:
        if v['net']!=net: continue
        ks=[k for k in keys if abs(k[1]-v['p'][0])<0.03 and abs(k[2]-v['p'][1])<0.03]
        for k in ks[1:]: vedges.append((nid[ks[0]],nid[k],VIA_R,None))
    # pads
    pad_node={}
    for p in B.pads:
        if p['net']!=net: continue
        lay=B.fps[p['ref']]['layer']; pn=('pad',p['ref'],p['num'])
        nid.setdefault(pn,len(nid)); parent.append(nid[pn]) if len(parent)<=nid[pn] else None
        for k in keys:
            if (k[0]==lay or p['tht']) and abs(k[1]-p['x'])<=p['w']/2+0.03 and abs(k[2]-p['y'])<=p['h']/2+0.03:
                parent[f(nid[pn])]=f(nid[k])
        pad_node[(p['ref'],p['num'])]=nid[pn]
    return nid,edges+vedges,f,pad_node
def solve(B,net,src,snk,I=1.0,inner_oz=0.5):
    nid,edges,f,pad_node=extract(B,net,inner_oz)
    n=len(nid); idx={}
    for k,v in nid.items(): idx.setdefault(f(v),len(idx))
    N=len(idx); G=np.zeros((N,N))
    for a,b,R,_ in edges:
        i,j=idx[f(a)],idx[f(b)]
        if i==j: continue
        g=1/R; G[i,i]+=g;G[j,j]+=g;G[i,j]-=g;G[j,i]-=g
    s=idx[f(pad_node[src])]; t=idx[f(pad_node[snk])]
    keep=[k for k in range(N) if k!=t]
    # drop disconnected components
    A=G[np.ix_(keep,keep)]; b=np.zeros(len(keep)); b[keep.index(s)]=I
    A=A+np.eye(len(keep))*1e-12
    V=np.zeros(N); V[keep]=np.linalg.solve(A,b)
    return V,idx,f,edges,pad_node,s,t
def R_between(B,net,src,snk,inner_oz=0.5):
    V,idx,f,edges,pn,s,t=solve(B,net,src,snk,1.0,inner_oz); return V[s]
def branch_dT(B,net,src,snk,I,inner_oz=0.5):
    V,idx,f,edges,pn,s,t=solve(B,net,src,snk,I,inner_oz); worst=(0,None)
    for a,b,R,seg in edges:
        if seg is None: continue
        i,j=idx[f(a)],idx[f(b)]
        if i==j: continue
        cur=abs(V[i]-V[j])/R
        th=thick(seg['layer'],inner_oz)*1e6/35
        area=(seg['w']/0.0254)*(1.378*th); k=0.048 if seg['layer'] in('F.Cu','B.Cu') else 0.024
        dT=(cur/(k*area**0.725))**(1/0.44) if cur>0 else 0
        if dT>worst[0]: worst=(dT,(seg['layer'],seg['a'],seg['b'],seg['w'],round(cur,2)))
    return worst
def plane_R(B,pad,inner_oz=0.5):
    """resistance from a GND pad to the plane (plane+vias+THT pads = ideal ground node)"""
    nid,edges,f,pad_node=extract(B,'GND',inner_oz)
    idx={}
    for k,v in nid.items(): idx.setdefault(f(v),len(idx))
    N=len(idx)+1; G=np.zeros((N,N)); P=N-1   # extra node = plane
    for a,b,R,_ in edges:
        i,j=idx[f(a)],idx[f(b)]
        if i==j: continue
        g=1/R; G[i,i]+=g;G[j,j]+=g;G[i,j]-=g;G[j,i]-=g
    # plane taps: vias (already merged nodes) and THT pads connect to plane with 1 mOhm
    for v in B.vias:
        if v['net']!='GND': continue
        for k,vv in nid.items():
            if isinstance(k,tuple) and k[0]!='pad' and abs(k[1]-v['p'][0])<0.03 and abs(k[2]-v['p'][1])<0.03:
                i=idx[f(vv)]; g=1/VIA_R; G[i,i]+=g;G[P,P]+=g;G[i,P]-=g;G[P,i]-=g
    for p in B.pads:
        if p['net']=='GND' and p['tht']:
            i=idx[f(pad_node[(p['ref'],p['num'])])]; g=1/1e-3; G[i,i]+=g;G[P,P]+=g;G[i,P]-=g;G[P,i]-=g
    s=idx[f(pad_node[pad])]; keep=[k for k in range(N) if k!=P]
    A=G[np.ix_(keep,keep)]+np.eye(N-1)*1e-12; b=np.zeros(N-1); b[keep.index(s)]=1.0
    return float(np.linalg.solve(A,b)[keep.index(s)])
def run(inner_oz):
    out={}
    for rev,path in (('A',REV_A),('B',REV_B)):
        B=Board(path); r={}
        r['bench']=R_between(B,'BENCH_5V',('J5','1'),('F1','1'),inner_oz)
        r['fused']=R_between(B,'FUSED_5V',('F1','2'),('D3','2'),inner_oz)
        r['shunt_hi']=R_between(B,'SHUNT_HI',('D3','1'),('R10','1'),inner_oz)
        r['vin']=R_between(B,'VIN_5V',('R10','2'),('C12','1'),inner_oz)
        r['series_total']=r['bench']+r['fused']+r['shunt_hi']+r['vin']
        r['gnd_J5.2']=plane_R(B,('J5','2'),inner_oz)
        r['gnd_U3.4']=plane_R(B,('U3','4'),inner_oz); r['gnd_C13.2']=plane_R(B,('C13','2'),inner_oz)
        r['gnd_C12.2']=plane_R(B,('C12','2'),inner_oz)
        # INA226 sense error: potential of U5.9 relative to R10.2 with 1A through R10.2->C12.1
        V,idx,f,edges,pn,s,t=solve(B,'VIN_5V',('R10','2'),('C12','1'),1.0,inner_oz)
        r['ina_sense_err_ohm']=V[idx[f(pn[('U5','9')])]]-V[s]
        r['dT']={n:branch_dT(B,n,a,b,0.9,inner_oz) for n,a,b in [('BENCH_5V',('J5','1'),('F1','1')),('FUSED_5V',('F1','2'),('D3','2')),('SHUNT_HI',('D3','1'),('R10','1')),('VIN_5V',('R10','2'),('C12','1'))]}
        out[rev]=r
    return out
def chain(Vs,Iload,env,Rtrace,eta=None):
    p={'nom':dict(Rs=0.05,Rf=0.09,Vd=0.38,rd=0.02,eta=0.85),'str':dict(Rs=0.15,Rf=0.20,Vd=0.50,rd=0.02,eta=0.80)}[env]
    Rsh=0.05; P=3.3*Iload/p['eta']; Vin=Vs
    for _ in range(200):
        I=P/max(Vin,3.8)    # package convention: 3.8 V denominator floor
        Vin=Vs-I*(p['Rs']+p['Rf']+p['rd']+Rsh+Rtrace)-p['Vd']
    return Vin,I
if __name__=='__main__':
    res={}
    for oz in (0.5,1.0):
        res[oz]=run(oz)
    json.dump({str(k):v for k,v in res.items()},open('/mnt/user-data/outputs/sim/geometry_results.json','w'),indent=1,default=str)
    print('=== copper resistance from geometry (inner layers 0.5 oz) mOhm')
    for k in ['bench','fused','shunt_hi','vin','series_total','gnd_J5.2','gnd_U3.4','gnd_C13.2','gnd_C12.2']:
        a,b=res[0.5]['A'][k]*1e3,res[0.5]['B'][k]*1e3
        print(f'{k:14s} RevA {a:8.1f}   RevB {b:8.1f}')
    print('INA226 sense error (mOhm in series with 50 mOhm shunt): A %.1f  B %.1f'%(res[0.5]['A']['ina_sense_err_ohm']*1e3,res[0.5]['B']['ina_sense_err_ohm']*1e3))
    print('=== copper temperature rise at 0.9 A (IPC-2221 on branch currents), worst segment per net')
    for n in res[0.5]['A']['dT']:
        print(f'{n:9s} RevA {res[0.5]["A"]["dT"][n][0]:6.1f} C  {res[0.5]["A"]["dT"][n][1]}\n{"":9s} RevB {res[0.5]["B"]["dT"][n][0]:6.1f} C  {res[0.5]["B"]["dT"][n][1]}')
    rows=[]
    print('=== buck input voltage (V) at U3 VIN; datasheet min 3.8 V; 2 columns: package board-path guess / geometry')
    print('env   Vs   Iload | pkg-assumed | RevA geom | RevB geom |  margin to 3.8V (A,B)')
    for env,Rpkg in (('nom',0.04),('str',0.08)):
        for Vs in (4.40,4.75,5.00,5.25):
            for Il in (0.15,0.50,0.85):
                ra=res[0.5]['A']['series_total']; rb=res[0.5]['B']['series_total']
                # series_total already includes bench..vin copper; board path Rtrace = copper only
                vp,_=chain(Vs,Il,env,Rpkg); va,ia=chain(Vs,Il,env,ra); vb,ib=chain(Vs,Il,env,rb)
                rows.append((env,Vs,Il,vp,va,vb,ia))
                print(f'{env}  {Vs:4.2f}  {Il:4.2f} |   {vp:5.3f}     |  {va:5.3f}   |  {vb:5.3f}   |  {va-3.8:+.2f} {vb-3.8:+.2f}')
    json.dump(rows,open('/mnt/user-data/outputs/sim/dc_envelope.json','w'))
    # ---- hot-plug transient: cable L, series diode blocks reverse current
    def hotplug(Rtot,L,C,Vs=5.25,Vf=0.5):
        def f(t,y):
            i,v=y
            di=(Vs-Vf-i*Rtot-v)/L if (i>0 or Vs-Vf-v>0) else 0
            if i<=0 and di<0: di=0
            return [di,(i)/C]
        sol=solve_ivp(f,[0,60e-6],[0,0],max_step=2e-8,rtol=1e-6,atol=1e-9,method='RK45')
        return sol.t,sol.y[1],sol.y[0]
    ra=res[0.5]['A']['series_total']+0.05+0.09+0.05; rb=res[0.5]['B']['series_total']+0.05+0.09+0.05
    fig,ax=plt.subplots(figsize=(7,3.6))
    print('=== hot-plug at 5.25 V into C12 (cold PPTC 0.09 ohm, source 0.05, shunt 0.05)')
    for L in (0.5e-6,1e-6,2e-6):
        for C,lab in ((10e-6,'10uF'),(5e-6,'5uF')):
            ta,va,_=hotplug(ra,L,C); tb,vb,_=hotplug(rb,L,C)
            print(f'L={L*1e6:.1f}uH C={lab:5s} peak at C12: RevA {va.max():.2f} V  RevB {vb.max():.2f} V')
            if L==1e-6 and lab=='5uF': ax.plot(ta*1e6,va,label='Rev A'); ax.plot(tb*1e6,vb,'--',label='Rev B')
    ax.set_xlabel('us'); ax.set_ylabel('V on C12'); ax.set_title('Hot-plug, 1 uH cable, 5 uF effective C12, 5.25 V'); ax.legend(); ax.grid(alpha=.3)
    fig.savefig('/mnt/user-data/outputs/sim/hotplug.png',dpi=130,bbox_inches='tight')

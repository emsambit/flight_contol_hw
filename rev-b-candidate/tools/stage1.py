import sys,pickle; sys.path.insert(0,'/home/claude/fix')
from edit import *
SRC='/home/claude/fc01/FC01-RevA-Complete/simulations/electrical/corrected-candidate/hardware/kicad/FC01-RevA.kicad_pcb'
OUT='/home/claude/fix/stage1.kicad_pcb'
B0=Board(SRC); doc=Doc(SRC)
def seg_by_prefix(p):
    m=[s for s in B0.segs if s['uuid'].startswith(p)]; assert len(m)==1,p; return m[0]
# --- A. deletions (old IN- tap on trunk + inner-layer detour)
dele=['0eee4757','12355b3d','79b4eb0c','74bafd47','7b13deb9','34e751ec','c94d5651']
for p in dele: doc.remove(seg_by_prefix(p)['uuid'])
# via at (45.4014,29.7636)
t=doc.text
i=t.find('(at 45.4014 29.7636)'); assert i>0
s=t.rfind('\n\t(via',0,i); e=t.find('\n\t)',i)+3
doc.text=t[:s]+t[e:]
# --- B. new 0.6mm bypass
W,segs,vias=pickle.load(open('/home/claude/fix/vin_route.pkl','rb'))
add=[]
for s in segs: add.append(Doc.seg_text('VIN_5V',s['layer'],s['a'],s['b'],s['w']))
for v in vias: add.append(Doc.via_text('VIN_5V',(round(v[0],4),round(v[1],4))))
doc.append('\n'.join(add))
doc.save(OUT)
# --- C. widening
B=Board(OUT).build()
inv={}
sel={}
keep_thin={'965fc0d0','ed9c2ce1'}      # IN+ Kelvin sense branch
vin_skip={'92efe593','76e86b55','880dc8c5','b30193ca','c6e39cc5'}  # pin8/9 link, TP3 branch
for s in B.segs:
    u=s['uuid'][:8]; n=s['net']
    if n in('BENCH_5V','FUSED_5V'): sel[s['uuid']]=1.0
    elif n=='SHUNT_HI' and u not in keep_thin: sel[s['uuid']]=1.0
    elif n=='VIN_5V' and u not in vin_skip and s['w']<0.6: sel[s['uuid']]=0.6
    elif n=='VDD_3V3': sel[s['uuid']]=0.5
bynet={}
for s in B.segs:
    if s['uuid'] in sel: bynet.setdefault(s['net'],[]).append(s)
changes=[]
for net,ss in bynet.items():
    D={l:B.dist(net,l) for l in LAYERS}
    for s in ss:
        ax,ay=s['a'];bx,by=s['b']; L=math.hypot(bx-ax,by-ay); n=max(2,int(L/0.05)+1)
        dmin=1e9
        for k in range(n+1):
            x=ax+(bx-ax)*k/n; y=ay+(by-ay)*k/n; i,j=B.idx(x,y)
            dmin=min(dmin,D[s['layer']][j,i])
        wmax=2*(dmin-0.20)           # keep 0.20 true clearance (obstacles already inflated by raster)
        wmax=math.floor(wmax/0.05+1e-9)*0.05
        new=min(sel[s['uuid']],wmax)
        if new>s['w']+0.049: changes.append((s,round(new,2)))
for s,new in changes: doc.set_width(s['uuid'],new)
doc.save(OUT)
import collections
c=collections.defaultdict(list)
for s,new in changes: c[s['net']].append((s['w'],new,round(math.dist(s['a'],s['b']),1)))
for n,v in c.items(): print(n,len(v),'segments widened;', 'by (old,new,len):',v[:14])
print('total changes',len(changes))

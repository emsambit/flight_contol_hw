import sys,pickle; sys.path.insert(0,'/home/claude/fix')
from edit import *
from router import *
IN='/home/claude/fix/stage1.kicad_pcb'; OUT='/home/claude/fix/stage2.kicad_pcb'
B0=Board(IN); doc=Doc(IN)
# delete old BENCH_5V path and SHUNT_HI power path (keep IN+ sense branch 965fc0d0, ed9c2ce1)
keep={'965fc0d0','ed9c2ce1'}
for s in B0.segs:
    if s['net']=='BENCH_5V' or (s['net']=='SHUNT_HI' and s['uuid'][:8] not in keep and not (abs(s['a'][1]-30.3)<1e-3 and abs(s['b'][1]-30.3)<1e-3 and s['a'][0]>49 and s['b'][0]>49 and False)):
        doc.remove(s['uuid'])
doc.save('/home/claude/fix/_tmp.kicad_pcb')
B=Board('/home/claude/fix/_tmp.kicad_pcb').build()
def padmask(ref,num,shrink=0.15):
    p=[q for q in B.pads if q['ref']==ref and q['num']==num][0]
    def f(l):
        m=np.zeros((NY,NX),bool)
        if l not in p['layers']: return m
        ci,cj=B.idx(p['x'],p['y']); hw=max(1,int((p['w']/2-shrink)/RES)); hh=max(1,int((p['h']/2-shrink)/RES))
        m[cj-hh:cj+hh+1,ci-hw:ci+hw+1]=True; return m
    return p,f
newobjs=[]
for net,(r1,n1),(r2,n2) in [('BENCH_5V',('J5','1'),('F1','1')),('SHUNT_HI',('D3','1'),('R10','1'))]:
    p1,_=padmask(r1,n1); p2,gf=padmask(r2,n2)
    done=None
    for W in (1.0,0.9,0.8,0.7,0.6,0.5,0.4):
        R=Router(B,net,width=W,layers=('F.Cu','B.Cu'),via_pen=15)
        pts=R.route((p1['x'],p1['y']),gf,['F.Cu'])
        if pts: done=(W,pts); break
    if not done: print('FAILED',net); continue
    W,pts=done
    segs,vias=path_to_objects(pts,(p1['x'],p1['y']),(p2['x'],p2['y']),net,W)
    print(net,'routed W=',W,'segments',len(segs),'vias',vias, 'length',round(sum(math.dist(s['a'],s['b']) for s in segs),1))
    newobjs+= [('seg',s) for s in segs]+[('via',(net,v)) for v in vias]
    # stamp so later routes see it: rebuild quickly via text round trip
    add=[Doc.seg_text(net,s['layer'],s['a'],s['b'],s['w']) for s in segs]+[Doc.via_text(net,(round(v[0],4),round(v[1],4))) for v in vias]
    doc.append('\n'.join(add)); doc.save('/home/claude/fix/_tmp.kicad_pcb'); B=Board('/home/claude/fix/_tmp.kicad_pcb').build()
doc.save(OUT)
pickle.dump(newobjs,open('/home/claude/fix/stage2_objs.pkl','wb'))
B=Board(OUT)
render(B,(42,28,56,52),'/home/claude/fix/stage2_F.png',layers=('F.Cu',),title='stage2 F.Cu',scale=50)
render(B,(42,28,56,52),'/home/claude/fix/stage2_B.png',layers=('B.Cu',),title='stage2 B.Cu',scale=50)

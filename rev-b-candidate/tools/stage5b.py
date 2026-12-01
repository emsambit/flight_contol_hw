import sys,pickle,math,time; sys.path.insert(0,'/home/claude/fix')
from edit import *
from router import *
IN=sys.argv[1]; OUT=sys.argv[2]; M=float(sys.argv[3])
new_vias,new_segs,fails=pickle.load(open('/home/claude/fix/stage5_objs.pkl','rb'))
doc=Doc(IN)
todo=[(k[0],k[1]) for k in fails if (k[0],k[1]) not in (('C8','2'),('U9','5'))]
added=[]
for ref,num in todo:
    B=Board(IN if not added else OUT).build()
    pads=[p for p in B.pads if p['ref']==ref and p['num']==num and p['net']=='GND']
    p=pads[0]; lay=B.fps[ref]['layer']
    R=Router(B,'GND',width=0.2,layers=(lay,'In2.Cu') if lay=='F.Cu' else (lay,'In2.Cu'),via_pen=6,clr=M-0.01)
    # candidate via spots: viaok cells (coarse) within 7mm, sorted by distance
    ci,cj=B.idx(p['x'],p['y']); si,sj=ci//STEP,cj//STEP
    jj,ii=np.nonzero(R.viaok); 
    cx=X0+ii*STEP*RES; cy=Y0+jj*STEP*RES
    d=np.hypot(cx-p['x'],cy-p['y']); order=np.argsort(d)
    # avoid spots too close to existing GND vias (<0.9)
    gv=[v['p'] for v in B.vias if v['net']=='GND']
    done=False
    for k in order[:600]:
        if d[k]>7: break
        c=(float(cx[k]),float(cy[k]))
        if any(math.dist(c,g)<0.9 for g in gv): continue
        def goal(l,c=c):
            m=np.zeros((NY,NX),bool)
            if l!=lay: return m
            i,j=B.idx(*c); m[j-1:j+2,i-1:i+2]=True; return m
        pts=R.route((p['x'],p['y']),goal,[lay],max_nodes=300000)
        if pts and len(pts)>0:
            segs,vias=path_to_objects(pts,(p['x'],p['y']),c,'GND',0.2)
            if vias: continue
            L=sum(math.dist(s['a'],s['b']) for s in segs)
            print(ref,num,'-> via at',tuple(round(t,2) for t in c),'stub len',round(L,2))
            doc.append('\n'.join([Doc.seg_text('GND',s['layer'],s['a'],s['b'],0.2) for s in segs]+[Doc.via_text('GND',(round(c[0],3),round(c[1],3)))]))
            doc.save(OUT); added.append((ref,num)); done=True; break
    if not done: print(ref,num,'STILL NO SPOT')

# --- pads that still have no free via spot: route to an existing/new GND via instead
for ref,num in []:
    B=Board(OUT).build()
    p=[q for q in B.pads if q['ref']==ref and q['num']==num and q['net']=='GND'][0]; lay=B.fps[ref]['layer']
    gv=[v['p'] for v in B.vias if v['net']=='GND' and math.dist(v['p'],(p['x'],p['y']))<6.0]
    gv.sort(key=lambda c:math.dist(c,(p['x'],p['y'])))
    R=Router(B,'GND',width=0.2,layers=(lay,),via_pen=99)
    ok=False
    for c in gv[:6]:
        def goal(l,c=c):
            m=np.zeros((NY,NX),bool)
            if l!=lay: return m
            i,j=B.idx(*c); m[j-2:j+3,i-2:i+3]=True; return m
        pts=R.route((p['x'],p['y']),goal,[lay],max_nodes=300000)
        if pts:
            segs,vias=path_to_objects(pts,(p['x'],p['y']),c,'GND',0.2)
            L=sum(math.dist(s['a'],s['b']) for s in segs)
            print(ref,num,'-> existing via',c,'len',round(L,2))
            doc.append('\n'.join(Doc.seg_text('GND',s['layer'],s['a'],s['b'],0.2) for s in segs)); doc.save(OUT); ok=True; break
    if not ok: print(ref,num,'no route to a via')
print('added',len(added))

import sys,pickle,json,re,math,time; sys.path.insert(0,'/home/claude/fix')
src=open('/home/claude/fix/stage4.py').read()
head=src.split("# ---- A.")[0]
head=head.replace("doc=Doc(IN); B=Board(IN)","doc=None; B=None").replace("ids={r:str(uuid.uuid4()) for r in ('R19','R20','C30','C31')}\njson.dump(ids,open('/home/claude/fix/new_symbol_uuids.json','w'))","ids=json.load(open('/home/claude/fix/new_symbol_uuids.json'))")
exec(head)
BASE='/home/claude/fix/stage4a.kicad_pcb'
cands=pickle.load(open('/home/claude/fix/r20_cands.pkl','rb'))
t0=time.time(); tried=0; best=None
for sc,x,y,rot in cands:
    if time.time()-t0>200: break
    tried+=1
    doc=Doc(BASE)
    doc.set_pad_net('U10','22',NET8)
    fp=clone_fp(doc,'R17','R20',float(x),float(y),float(rot),{'/ESP32-C3 local diagnostics/ESP_EN':NET8})
    doc.append(fp.strip('\n')); doc.save('/home/claude/fix/_t.kicad_pcb')
    B=Board('/home/claude/fix/_t.kicad_pcb').build()
    r2=[p for p in B.pads if p['ref']=='R20' and p['num']=='2'][0]; r1=[p for p in B.pads if p['ref']=='R20' and p['num']=='1'][0]
    u22=[p for p in B.pads if p['ref']=='U10' and p['num']=='22'][0]
    def mask(pad,shrink=0.12):
        def f(l):
            m=np.zeros((NY,NX),bool)
            if l not in pad['layers']: return m
            ci,cj=B.idx(pad['x'],pad['y']); hw=max(1,int((pad['w']/2-shrink)/RES)); hh=max(1,int((pad['h']/2-shrink)/RES))
            m[cj-hh:cj+hh+1,ci-hw:ci+hw+1]=True; return m
        return f
    R=Router(B,NET8,width=0.2,layers=('F.Cu',),via_pen=99)
    p2=R.route((r2['x'],r2['y']),mask(u22),['F.Cu'])
    if not p2: continue
    nid=B.netids['VDD_3V3']
    def g3(l):
        m=(B.lab[l]==nid)
        # exclude vicinity of R20.1 itself
        xs=X0+np.arange(NX)[None,:]*RES; ys=Y0+np.arange(NY)[:,None]*RES
        m=m&((abs(xs-r1['x'])>1.2)|(abs(ys-r1['y'])>1.2))
        return ndi.binary_erosion(m,iterations=1)
    R3=Router(B,'VDD_3V3',width=0.3,layers=('F.Cu',),via_pen=99)
    p1=R3.route((r1['x'],r1['y']),g3,['F.Cu'])
    if not p1: continue
    s2,_=path_to_objects(p2,(r2['x'],r2['y']),(u22['x'],u22['y']),NET8,0.2)
    s1,_=path_to_objects(p1,(r1['x'],r1['y']),None,'VDD_3V3',0.3)
    L=sum(math.dist(s['a'],s['b']) for s in s1+s2)
    print('cand',x,y,rot,'ok len',round(L,2),'segs',len(s1),len(s2))
    if best is None or L<best[0]: best=(L,x,y,rot,s1,s2)
    if L<4.0: break
print('tried',tried)
L,x,y,rot,s1,s2=best
print('BEST',x,y,rot,L)
pickle.dump(best,open('/home/claude/fix/r20_best.pkl','wb'))

import sys,re,math,pickle,subprocess; sys.path.insert(0,'/home/claude/fix')
from edit import *
A='/home/claude/fc01/FC01-RevA-Complete/simulations/electrical/corrected-candidate/hardware/kicad/FC01-RevA.kicad_pcb'
CUR=sys.argv[1]; OUT=sys.argv[2]
def load(): return Board(CUR),Doc(CUR)
BA=Board(A)
oa={(round(s['a'][0],3),round(s['a'][1],3),round(s['b'][0],3),round(s['b'][1],3),s['layer'],s['w']) for s in BA.segs}
ou={s['uuid'] for s in BA.segs}; ov={tuple(v['p']) for v in BA.vias}
def remove_via(doc,pos):
    t=doc.text
    m=re.search(r'\n\t\(via\n\t\t\(at %s %s\)'%(re.escape(f'{pos[0]:g}'),re.escape(f'{pos[1]:g}')),t)
    assert m,pos
    s=m.start(); e=t.find('\n\t)',s)+3; doc.text=t[:s]+t[e:]
BC,doc=load()
# 0. trim first bypass segment that crowds U5.10
for s in BC.segs:
    if s['net']=='VIN_5V' and s['layer']=='F.Cu' and abs(s['a'][0]-45.5719)<1e-3 and abs(s['b'][0]-45.4)<1e-3: doc.remove(s['uuid']); print('removed bypass first segment')
doc.save(OUT); CUR=OUT
for rnd in range(3):
    BC,doc=load()
    flagged_via=[];flagged_stub=[];shrunk=0
    for s in BC.segs:
        isnew=s['uuid'] not in ou
        chg=(not isnew) and (round(s['a'][0],3),round(s['a'][1],3),round(s['b'][0],3),round(s['b'][1],3),s['layer'],s['w']) not in oa
        if not(isnew or chg): continue
        d,who=exact_clearance_seg(BC,s)
        if d>=0.195: continue
        if chg:
            w=s['w']
            while w>0.2 and d<0.195:
                w=round(w-0.05,2); s2=dict(s); s2['w']=w; d,who=exact_clearance_seg(BC,s2)
            doc.set_width(s['uuid'],w); shrunk+=1
        else:
            if s['net']=='GND': flagged_stub.append(s)
            else: print('  UNFIXED new non-GND seg',s['net'],s['a'],s['b'],round(d,3),who)
    for v in BC.vias:
        if tuple(v['p']) in ov or v['net']!='GND': continue
        d,who=exact_clearance_via(BC,v['p'],'GND')
        if d<0.195: flagged_via.append(v['p'])
    # delete flagged vias and stubs (stubs ending at flagged via, plus flagged stubs and their end vias)
    kill_vias=set(flagged_via)
    kill_segs=[]
    for s in flagged_stub:
        kill_segs.append(s)
        for e in (s['a'],s['b']):
            for v in BC.vias:
                if v['net']=='GND' and tuple(v['p']) not in ov and math.dist(v['p'],e)<0.01: kill_vias.add(tuple(v['p']))
    for s in BC.segs:
        if s['uuid'] in ou or s['net']!='GND': continue
        if any(math.dist(v,s['b'])<0.01 or math.dist(v,s['a'])<0.01 for v in kill_vias) and s not in kill_segs: kill_segs.append(s)
    seen=set()
    for s in kill_segs:
        if s['uuid'] in seen: continue
        seen.add(s['uuid']); doc.remove(s['uuid'])
    for v in kill_vias: remove_via(doc,v)
    print(f'round {rnd}: widths reduced {shrunk}, vias removed {len(kill_vias)}, stub segs removed {len(seen)}')
    doc.save(OUT); CUR=OUT
    if not kill_vias and not seen: break
    # re-place ground vias with stricter margin
    subprocess.run(['python3','/home/claude/fix/stage5.py',OUT,'/home/claude/fix/_r5.kicad_pcb','0.25'],check=True,capture_output=True)
    subprocess.run(['python3','/home/claude/fix/stage5b.py','/home/claude/fix/_r5.kicad_pcb',OUT,'0.25'],check=True,capture_output=True)
    CUR=OUT
print('done')

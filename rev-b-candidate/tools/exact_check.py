import sys; sys.path.insert(0,'/home/claude/fix')
from geo import *
A='/home/claude/fc01/FC01-RevA-Complete/simulations/electrical/corrected-candidate/hardware/kicad/FC01-RevA.kicad_pcb'
C=sys.argv[1]
BA=Board(A); BC=Board(C)
ou={s['uuid'] for s in BA.segs}
oa={(round(s['a'][0],3),round(s['a'][1],3),round(s['b'][0],3),round(s['b'][1],3),s['layer'],s['w']) for s in BA.segs}
ov={tuple(v['p']) for v in BA.vias}
new=[s for s in BC.segs if s['uuid'] not in ou]
# widened/changed segments keep uuid -> compare width
chg=[s for s in BC.segs if s['uuid'] in ou and (round(s['a'][0],3),round(s['a'][1],3),round(s['b'][0],3),round(s['b'][1],3),s['layer'],s['w']) not in oa]
newv=[v for v in BC.vias if tuple(v['p']) not in ov]
print('new segs',len(new),'changed(width) segs',len(chg),'new vias',len(newv))
bad=0
for s in new+chg:
    # same-net pads/segs are ignored by function; other nets only
    d,who=exact_clearance_seg(BC,s)
    if d<0.195:
        bad+=1; print(f"  seg {s['net'][-14:]:14s} {s['layer']} {s['a']}->{s['b']} w={s['w']} clearance={d:.3f} to {who}")
for v in newv:
    d,who=exact_clearance_via(BC,v['p'],v['net'])
    if d<0.195:
        bad+=1; print(f"  via {v['net']} {v['p']} clearance={d:.3f} to {who}")
    ex0,ey0,ex1,ey1=BC.edge
    e=min(v['p'][0]-ex0,ex1-v['p'][0],v['p'][1]-ey0,ey1-v['p'][1])-0.3
    if e<0.5: print('  via edge dist',v['p'],round(e,2))
print('violations (<0.195 mm):',bad)

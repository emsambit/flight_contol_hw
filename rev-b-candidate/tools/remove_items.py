import sys,re,math; sys.path.insert(0,'/home/claude/fix')
from edit import *
A='/home/claude/fc01/FC01-RevA-Complete/simulations/electrical/corrected-candidate/hardware/kicad/FC01-RevA.kicad_pcb'
IN,OUT=sys.argv[1],sys.argv[2]; vias=[tuple(map(float,v.split(','))) for v in sys.argv[3:]]
BA=Board(A); ou={s['uuid'] for s in BA.segs}
B=Board(IN); doc=Doc(IN)
new=[s for s in B.segs if s['uuid'] not in ou and s['net']=='GND']
def inpad(pt):
    return any(p['net']=='GND' and abs(pt[0]-p['x'])<=p['w']/2+0.01 and abs(pt[1]-p['y'])<=p['h']/2+0.01 for p in B.pads)
kill=set()
for v in vias:
    frontier=[v]; seen=[v]
    while frontier:
        q=frontier.pop()
        for s in new:
            if s['uuid'] in kill: continue
            for a,b in ((s['a'],s['b']),(s['b'],s['a'])):
                if math.dist(a,q)<0.02:
                    kill.add(s['uuid'])
                    if not inpad(b): frontier.append(b)
for u in kill: doc.remove(u)
for v in vias:
    t=doc.text
    m=re.search(r'\n\t\(via\n\t\t\(at %s %s\)'%(re.escape(f'{v[0]:g}'),re.escape(f'{v[1]:g}')),t)
    if m:
        s=m.start(); e=t.find('\n\t)',s)+3; doc.text=t[:s]+t[e:]
print('removed segs',len(kill),'vias',len(vias))
doc.save(OUT)

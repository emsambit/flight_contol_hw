import sys,pickle,json,re,uuid; sys.path.insert(0,'/home/claude/fix')
from edit import *
from router import *
IN='/home/claude/fix/stage3.kicad_pcb'; OUT='/home/claude/fix/stage4.kicad_pcb'
NET2='/ESP32-C3 local diagnostics/ESP_GPIO2_STRAP'; NET8='/ESP32-C3 local diagnostics/ESP_GPIO8_STRAP'
doc=Doc(IN); B=Board(IN)
# ---- new schematic symbol uuids (shared with schematic script)
ids={r:str(uuid.uuid4()) for r in ('R19','R20','C30','C31')}
json.dump(ids,open('/home/claude/fix/new_symbol_uuids.json','w'))

def clone_fp(doc,src_ref,newref,x,y,rot,netmap=None):
    t=doc.text
    i=t.find(f'(property "Reference" "{src_ref}"'); s=t.rfind('\n\t(footprint',0,i); e=t.find('\n\t(footprint',i)
    if e<0: e=t.rfind('\n)')
    blk=t[s:e]
    m=re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)',blk); r0=float(m.group(3) or 0)
    blk=blk.replace(m.group(0),f'(at {x:g} {y:g}'+(f' {rot:g}' if rot else '')+')',1)
    d=rot-r0
    if abs(d)>1e-9:
        head=blk[:blk.find(f'(at {x:g} {y:g}')+10]; rest=blk[len(head):]
        def fix(mm):
            ang=(float(mm.group(3) or 0)+d)%360
            return f'(at {mm.group(1)} {mm.group(2)}'+(f' {ang:g}' if abs(ang)>1e-9 else '')+')'
        rest=re.sub(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)',fix,rest); blk=head+rest
    blk=re.sub(r'\(uuid "[0-9a-f-]+"\)',lambda m_:f'(uuid "{newid()}")',blk)
    blk=blk.replace(f'(property "Reference" "{src_ref}"',f'(property "Reference" "{newref}"',1)
    pm=re.search(r'\(path "([^"]+)/[0-9a-f-]+"\)',blk)
    blk=blk.replace(pm.group(0),f'(path "{pm.group(1)}/{ids[newref]}")',1)
    if netmap:
        for old,new in netmap.items(): blk=blk.replace(f'(net "{old}")',f'(net "{new}")')
    return blk

# ---- A. relocate 3V3 feed trace to x=33.0 ; add caps + R19
for p in ('d9440c69','f24a4950','7da8fec9'):
    s=[q for q in B.segs if q['uuid'].startswith(p)][0]; doc.remove(s['uuid'])
add=[Doc.seg_text('VDD_3V3','F.Cu',(35.1,4.5),(33.0,4.5),0.5),
     Doc.seg_text('VDD_3V3','F.Cu',(33.0,4.5),(33.0,14.1),0.5),
     Doc.seg_text(NET2,'F.Cu',(33.975,6.1),(35.1,6.1),0.2),     # R19.2 -> U10.5
     Doc.seg_text('VDD_3V3','F.Cu',(33.975,7.76),(33.0,7.76),0.3),   # R19.1 -> trunk
     Doc.seg_text('VDD_3V3','F.Cu',(32.05,5.9),(33.0,5.9),0.3),      # C30.1 -> trunk
     Doc.seg_text('VDD_3V3','F.Cu',(32.0,9.4),(33.0,9.4),0.3)]       # C31.1 -> trunk
doc.set_pad_net('U10','5',NET2)
parts=[clone_fp(doc,'R17','R19',33.975,6.93,90,{'/ESP32-C3 local diagnostics/ESP_EN':NET2}),
       clone_fp(doc,'C26','C30',31.275,5.9,180),
       clone_fp(doc,'C27','C31',31.05,9.4,180)]
doc.append('\n'.join(add)); 
# footprints must be appended as top-level blocks too
doc.append('\n'.join(p.strip('\n') for p in parts))
doc.save('/home/claude/fix/_tmp4.kicad_pcb')
B1=Board('/home/claude/fix/_tmp4.kicad_pcb')
print('new pads:',[(p['ref'],p['num'],p['net'],round(p['x'],2),round(p['y'],2),p['w'],p['h']) for p in B1.pads if p['ref'] in('R19','C30','C31')])
# exact checks of new tracks
for s in B1.segs:
    if s['uuid'] and any(abs(s['a'][0]-a)<1e-6 and abs(s['a'][1]-b)<1e-6 for a,b in [(35.1,4.5),(33.0,4.5),(33.975,6.1),(33.975,7.76),(32.05,5.9),(32.0,9.4)]) and s['layer']=='F.Cu' and s['w'] in(0.5,0.3,0.2):
        pass
doc.save('/home/claude/fix/stage4a.kicad_pcb')

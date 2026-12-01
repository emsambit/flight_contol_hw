import re,json,uuid,sys
sys.path.insert(0,'/home/claude')
from sx import parse
SRC='/home/claude/fc01/FC01-RevA-Complete/simulations/electrical/corrected-candidate/hardware/kicad/wireless.kicad_sch'
t=open(SRC,encoding='utf8',newline='').read()
nl='\r\n' if '\r\n' in t else '\n'
ids=json.load(open('new_symbol_uuids.json'))
u=lambda:str(uuid.uuid4())
def blk(t,start):
    d=0
    for i in range(start,len(t)):
        if t[i]=='(': d+=1
        elif t[i]==')':
            d-=1
            if d==0: return t[start:i+1]
# 1. remove no_connect on U10 pins 5 and 22
for y in ('30.48','60.96'):
    m=re.search(r'\(no_connect \(at 83\.82 %s\)[^\n]*?\)\)?'%re.escape(y),t)
    assert m,y
    blk_nc=blk(t,m.start()); t=t.replace(blk_nc,'',1)
# 2. lib symbols
def libcopy(src,new):
    s=t.find(f'(symbol "FC01:{src}"'); b=blk(t,s)
    return b.replace(f'FC01:{src}',f'FC01:{new}').replace(f'"{src}_0_1"',f'"{new}_0_1"').replace(f'"{src}_1_1"',f'"{new}_1_1"')
libs=[libcopy('R17','R19'),libcopy('R17','R20'),libcopy('C26','C30'),libcopy('C27','C31')]
ins=t.find('(symbol "FC01:R17"')
t=t[:ins]+nl.join(libs)+nl+t[ins:]
# 3. instances + wiring
SHEETPATH='/fac028cd-c0f3-4fe9-ae07-85b39bb297f5/0360ff61-7130-4298-ac0d-b9b3d73c265c'
def inst(ref,libid,val,fp,x,y):
    return (f'(symbol (lib_id "FC01:{ref}") (at {x} {y} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {ids[ref]})\n'
     f'    (property "Reference" "{ref}" (at {x-5.08:g} {y-3.81:g} 0) (effects (font (size 1 1)) (justify left))) (property "Value" "{val}" (at {x-5.08:g} {y-1.27:g} 0) (effects (font (size 1 1)) (justify left))) (property "Footprint" "{fp}" (at {x} {y} 0) (effects (font (size 1 1)) (hide yes))) (property "Datasheet" "" (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))\n'
     f'    (property "MPN" "" (at {x} {y} 0) (effects (font (size 1 1)) (hide yes))) (pin "1" (uuid {u()})) (pin "2" (uuid {u()}))\n'
     f'    (instances (project "FC01-RevA" (path "{SHEETPATH}" (reference "{ref}") (unit 1)))))')
def wire(x0,y0,x1,y1): return f'(wire (pts (xy {x0:g} {y0:g}) (xy {x1:g} {y1:g})) (stroke (width 0) (type default)) (uuid {u()}))'
def glabel(n,x,y,j='right'): return f'(global_label "{n}" (shape passive) (at {x:g} {y:g} 0) (effects (font (size .8 .8)) (justify {j})) (uuid {u()}))'
def label(n,x,y): return f'(label "{n}" (at {x:g} {y:g} 0) (effects (font (size .8 .8)) (justify left bottom)) (uuid {u()}))'
new=[]
# U10 strap pins
new+=[wire(83.82,30.48,93.98,30.48),label('ESP_GPIO2_STRAP',93.98,30.48),wire(83.82,60.96,93.98,60.96),label('ESP_GPIO8_STRAP',93.98,60.96)]
parts=[('R19','10 k','Resistor_SMD:R_0603_1608Metric',111.76,'ESP_GPIO2_STRAP'),('R20','10 k','Resistor_SMD:R_0603_1608Metric',124.46,'ESP_GPIO8_STRAP'),
       ('C30','100 nF','Capacitor_SMD:C_0603_1608Metric',137.16,None),('C31','10 uF','Capacitor_SMD:C_0805_2012Metric',149.86,None)]
for ref,val,fp,y,net in parts:
    new.append(inst(ref,ref,val,fp,149.86,y))
    new+=[wire(142.24,y+2.54,132.08,y+2.54),glabel('VDD_3V3',132.08,y+2.54),wire(142.24,y+5.08,132.08,y+5.08)]
    new.append(label(net,132.08,y+5.08) if net else glabel('GND',132.08,y+5.08))
end=t.rfind('(sheet_instances')
t=t[:end]+nl.join(new)+nl+'    '+t[end:]
parse(t)   # balanced-paren sanity check
open('wireless.kicad_sch','w',encoding='utf8',newline='').write(t)
print('schematic edited; new items',len(new))

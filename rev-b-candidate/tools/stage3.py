import sys,pickle; sys.path.insert(0,'/home/claude/fix')
from edit import *
from router import *
IN='/home/claude/fix/stage2.kicad_pcb'; OUT='/home/claude/fix/stage3.kicad_pcb'
doc=Doc(IN); B0=Board(IN)
link=[s for s in B0.segs if s['uuid'].startswith('92efe593')][0]
doc.remove(link['uuid']); doc.save('/home/claude/fix/_tmp3.kicad_pcb')
B=Board('/home/claude/fix/_tmp3.kicad_pcb').build()
P=lambda r,n:[q for q in B.pads if q['ref']==r and q['num']==n][0]
u9=P('U5','9'); r102=P('R10','2')
def gf(l):
    m=np.zeros((NY,NX),bool)
    if l not in r102['layers']: return m
    ci,cj=B.idx(r102['x'],r102['y']); hw=max(1,int((r102['w']/2-0.15)/RES)); hh=max(1,int((r102['h']/2-0.15)/RES))
    m[cj-hh:cj+hh+1,ci-hw:ci+hw+1]=True; return m
res=None
for pen,clr in ((10,0.20),(10,0.18),(6,0.16)):
    R=Router(B,'KELVIN',width=0.2,layers=('F.Cu','In2.Cu','B.Cu'),via_pen=pen,own_is_obstacle=True,carve_pads=[u9,r102],clr=clr)
    pts=R.route((u9['x'],u9['y']),gf,['F.Cu'])
    print('via_pen',pen,'clr',clr,None if pts is None else len(pts))
    if pts: res=pts; break
segs,vias=path_to_objects(res,(u9['x'],u9['y']),(r102['x'],r102['y']),'VIN_5V',0.2)
print(vias)
for s in segs: print(s['layer'],s['a'],s['b'])
for s in segs:
    s2=dict(s); s2['net']='KELVIN_NEW'
    print('  exact clearance',s['layer'],s['a'],s['b'],[round(x,3) if isinstance(x,float) else x for x in exact_clearance_seg(B,s2)])
for v in vias: print('  via exact clearance',v,exact_clearance_via(B,v,'KELVIN_NEW'))
add=[Doc.seg_text('VIN_5V','F.Cu',(46.65,29.8),(46.65,30.3),0.2)]+[Doc.seg_text('VIN_5V',s['layer'],s['a'],s['b'],s['w']) for s in segs]+[Doc.via_text('VIN_5V',(round(v[0],4),round(v[1],4))) for v in vias]
doc.append('\n'.join(add)); doc.save(OUT)
B2=Board(OUT)
def extra(ax):
    for s in segs: ax.plot([s['a'][0],s['b'][0]],[s['a'][1],s['b'][1]],color='lime',lw=0.2*60*.72,solid_capstyle='round',zorder=9,alpha=.9)
render(B2,(41,26,56,36),'/home/claude/fix/stage3_F.png',layers=('F.Cu',),title='Kelvin F.Cu',scale=60,extra=extra)
render(B2,(41,26,56,36),'/home/claude/fix/stage3_I.png',layers=('In2.Cu','B.Cu'),title='Kelvin In2/B',scale=60,extra=extra)

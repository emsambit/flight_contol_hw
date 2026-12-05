from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import hashlib
import heapq
import itertools
import json
import math
import subprocess

import pcbnew as k

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PCB = ROOT / "kicad/FC01-RevC.kicad_pcb"
PROJECT = PCB.with_suffix(".kicad_pro")
board = k.LoadBoard(str(PCB))
layers = [k.F_Cu, k.In1_Cu, k.In2_Cu, k.In3_Cu, k.In4_Cu, k.B_Cu]
name = board.GetLayerName
outer = {k.F_Cu, k.B_Cu}
z_mm = dict(zip(layers, (0, .10, .65, .95, 1.50, 1.60)))
rho = 1.724e-8
temp_ratio = 1 + .00393 * 65
drill_plating = .020
parts = {f.GetReference(): f for f in board.GetFootprints()}
tracks = list(board.GetTracks())
vias = [t for t in tracks if isinstance(t, k.PCB_VIA)]
nets = defaultdict(list)
pads = defaultdict(list)
for t in tracks:
    nets[t.GetNetname()].append(t)
for ref, f in parts.items():
    for a in f.Pads():
        pads[a.GetNetname()].append((ref, a))

def xy(v):
    return (v.x / 1e6, v.y / 1e6)

def point(q):
    return k.VECTOR2I(*(round(i * 1e6) for i in q))

def uid(t):
    return t.m_Uuid.AsString()

def closest(q, a, b):
    vec = (b[0]-a[0], b[1]-a[1])
    denom = sum(x*x for x in vec)
    if not denom:
        return a
    f = max(0, min(1, sum((x-y)*v for x,y,v in zip(q,a,vec))/denom))
    return tuple(round(x+f*v, 6) for x,v in zip(a,vec))

def refpad(ref):
    f, num = ref.split(".", 1)
    return parts[f].FindPadByNumber(num)

def ll(t):
    return k.ToMM(t.GetLength())

def width(t):
    return k.ToMM(t.GetWidth())

def segments(t):
    if isinstance(t, k.PCB_ARC):
        raise ValueError("PCB_ARC requires arc-aware extraction")
    return xy(t.GetStart()), xy(t.GetEnd())

def conductor(a, b, l, t):
    length, w = math.dist(a,b), width(t)
    thick = .035 if l in outer else .0175
    r = rho * 1000 * length / (w * thick)
    h = min(abs(z_mm[l] - z_mm[j]) for j in (k.In1_Cu,k.In4_Cu) if j != l)
    u = (w + thick) / h
    # Quasi-static thin microstrip external inductance with an effective width correction.
    inductance = length * (.2 * math.log(8/u + u/4) if u <= 1 else
                           .2 * math.pi / (u + 1.393 + .667 * math.log(u + 1.444)))
    return dict(kind="track", uuid=uid(t), layer=name(l), start_mm=a, end_mm=b,
                length_mm=length, width_mm=w, copper_mm=thick, r20_ohm=r,
                r85_ohm=r*temp_ratio, conditional_L_nH=inductance, assumed_return_height_mm=h)

def barrel(v, a, b):
    h = abs(z_mm[a]-z_mm[b])
    drill = k.ToMM(v.GetDrillValue())
    area = math.pi/4 * (drill**2-(drill-2*drill_plating)**2)
    r = rho * 1000 * h / area
    return dict(kind="via", uuid=uid(v), position_mm=xy(v.GetPosition()), from_layer=name(a),
                to_layer=name(b), length_mm=h, drill_mm=drill, r20_ohm=r,
                r85_ohm=r*temp_ratio, conditional_L_nH=.2*h*(1+math.log(max(1,4*h/drill))))

@lru_cache(None)
def graph(net):
    wires = [t for t in nets[net] if not isinstance(t,k.PCB_VIA)]
    barrels = [t for t in nets[net] if isinstance(t,k.PCB_VIA)]
    joins = defaultdict(set)
    for t in wires:
        joins[t.GetLayer()].update(segments(t))
    for v in barrels:
        for l in layers:
            if v.IsOnLayer(l):
                joins[l].add(xy(v.GetPosition()))
    for _, a in pads[net]:
        for l in layers:
            if a.IsOnLayer(l):
                joins[l].add(xy(a.GetPosition()))
    adjacency = defaultdict(list)
    def link(a,b,w,data=None):
        if a != b:
            adjacency[a].append((b,w,data))
            adjacency[b].append((a,w,data))
    for t in wires:
        a,b = segments(t)
        l = t.GetLayer()
        split = {a,b}
        for q in joins[l]:
            c = closest(q,a,b)
            if math.dist(q,c) <= .000003:
                split.add(q)
        ordered = sorted(split,key=lambda q:math.dist(a,q))
        for c,d in zip(ordered,ordered[1:]):
            link((l,c),(l,d),math.dist(c,d),conductor(c,d,l,t))
    for v in barrels:
        q = xy(v.GetPosition())
        for a,b in itertools.combinations([l for l in layers if v.IsOnLayer(l)],2):
            d = barrel(v,a,b)
            link((a,q),(b,q),d["length_mm"],d)
    # Join endpoints that actually touch lands (including off-center track launches).
    for _, a in pads[net]:
        for l in layers:
            if not a.IsOnLayer(l):
                continue
            shape = a.GetEffectiveShape(l)
            if shape:
                center = xy(a.GetPosition())
                for q in joins[l]:
                    if (l,q) in adjacency and k.SHAPE.Collide(shape,point(q),1):
                        link(("pad",uid(a)),(l,q),0)
    return adjacency

def route(a,b):
    pa,pb=refpad(a),refpad(b)
    entry=dict(source=a,destination=b,nets=[pa.GetNetname(),pb.GetNetname()])
    if pa.GetNetCode()!=pb.GetNetCode():
        return dict(entry,status="different_nets")
    adjacency=graph(pa.GetNetname())
    src,dst=("pad",uid(pa)),("pad",uid(pb))
    counter=itertools.count()
    queue=[(0,next(counter),src)]
    dist={src:0}
    prev={}
    while queue:
        cost,_,u=heapq.heappop(queue)
        if cost!=dist[u]:
            continue
        if u==dst:
            break
        for v,w,data in adjacency[u]:
            if cost+w < dist.get(v, math.inf):
                dist[v]=cost+w
                prev[v]=(u,data)
                heapq.heappush(queue,(cost+w,next(counter),v))
    if dst not in dist:
        return dict(entry,status="no_discrete_path",source_mm=xy(pa.GetPosition()),
                    destination_mm=xy(pb.GetPosition()))
    path=[]
    v=dst
    while v!=src:
        u,data=prev[v]
        if data:
            data=dict(data)
            if data["kind"]=="track":
                data.update(start_mm=u[1],end_mm=v[1])
            else:
                data.update(from_layer=name(u[0]),to_layer=name(v[0]))
            path.append(data)
        v=u
    path.reverse()
    linear=[s for s in path if s["kind"]=="track"]
    length=sum(s["length_mm"] for s in linear)
    return dict(entry,status="routed",path=path,track_length_mm=length,
                min_width_mm=min((s["width_mm"] for s in linear),default=None),
                effective_width_mm=length/sum(s["length_mm"]/s["width_mm"] for s in linear) if length else None,
                via_count=len({s["uuid"] for s in path if s["kind"]=="via"}),
                r20_ohm=sum(s["r20_ohm"] for s in path),r85_ohm=sum(s["r85_ohm"] for s in path),
                conditional_L_nH=sum(s["conditional_L_nH"] for s in path))

def pad_refs(net,ref):
    return sorted({f"{ref}.{a.GetNumber()}" for f,a in pads[net] if f==ref})

def matches(net,*refs):
    return [a for ref in refs for a in pad_refs(net,ref)]

def one(net,ref):
    result=matches(net,ref)
    assert len(result)==1,(net,ref,result)
    return result[0]

power=[]
def add(net,a,ends):
    for b in ends:
        power.append(dict(route(a,b),label=net))
def branch(net,a,*refs):
    add(net,a,matches(net,*refs))

add("VBAT_IN (requested Q1.2)", "J3.1", ["Q1.2"])
add("VBAT_IN", "J3.1", ["Q1.3","J17.1"])
add("VBAT (requested Q1.3)", "Q1.3", ["U10.2"])
add("VBAT", "Q1.2", ["U10.2","U10.3","U10.4"])
branch("VBAT","U10.2","C5","C6")
for n, a in [("BB_L1","U10.1"),("BB_L2","U10.10")]:
    branch(n,a,"L1")
branch("+5V","U10.9","C7","C8","C9","U3","J7","J8","J9","J15","U10")
branch("+5V","U3.3","C12")
branch("BUCK_SW","U3.5","L2","C11")
branch("BUCK_BST","U3.6","C11")
source=one("+3V3","L2")
branch("+3V3", source,"C13","C14","U1","U7","U8","U9","U11","R37")
for cap in ("C13","C14"):
    branch("+3V3",one("+3V3",cap),"U1","U7","U8","U9","U11","R37")
branch("SERVO_V","J17.2","C15","C16","D6","J11","J12","J13","J14")
for n,a,refs in [("VBAT_SNUB","C1.2",("R2",)),("VBAT","C1.1",("D1","Q1")),
                 ("GND","R2.2",("D1",))]:
    branch(n,a,*refs)

zones = [(z,l,z.GetFilledPolysList(l)) for z in board.Zones()
         if not z.GetIsRuleArea() for l in layers if z.IsOnLayer(l)]

def covered(q, layer, allowed=("GND",)):
    return any(l==layer and z.GetNetname() in allowed and fill.Contains(point(q))
               for z,l,fill in zones)

def ground_report(ref):
    a = refpad(ref)
    q = xy(a.GetPosition())
    l = parts[ref.split(".")[0]].GetLayer()
    g = sorted(((math.dist(q,xy(v.GetPosition())), uid(v), v) for v in vias if v.GetNetname()=="GND"),
               key=lambda x:x[0])
    return dict(pad=ref,position_mm=q,layer=name(l),
                nearest_GND_via=dict(distance_mm=g[0][0],uuid=g[0][1],position_mm=xy(g[0][2].GetPosition())),
                local_filled_ground_at_center=[name(j) for j in layers if covered(q,j)])

def via_intersections():
    hits=[]
    for ref,f in parts.items():
        for a in f.Pads():
            if a.GetAttribute()!=k.PAD_ATTRIB_SMD:
                continue
            for l in outer:
                if not a.IsOnLayer(l):
                    continue
                shape=a.GetEffectiveShape(l)
                if not shape:
                    continue
                for v in vias:
                    if not v.IsOnLayer(l):
                        continue
                    center=v.GetPosition()
                    copper=k.SHAPE_CIRCLE(center,v.GetWidth(l)//2)
                    if not k.SHAPE.Collide(shape,copper,0):
                        continue
                    drill=k.SHAPE_CIRCLE(center,v.GetDrillValue()//2)
                    hits.append(dict(pad=f"{ref}.{a.GetNumber()}",pad_uuid=uid(a),pad_net=a.GetNetname(),
                                     via_net=v.GetNetname(),layer=name(l),via_uuid=uid(v),
                                     position_mm=xy(center),drill_mm=k.ToMM(v.GetDrillValue()),
                                     diameter_mm=k.ToMM(v.GetWidth(l)),
                                     drill_intersects=bool(k.SHAPE.Collide(shape,drill,0)),
                                     via_center_inside=bool(k.SHAPE.Collide(shape,center,1))))
    return hits

def trace_geometry(net, references):
    lines=[]
    reference_pairs=[(layer,"GND") for layer in references]
    if net.startswith("USB_"):reference_pairs.append((k.In2_Cu,"+3V3"))
    for t in nets[net]:
        if isinstance(t,k.PCB_VIA):
            continue
        a,b = segments(t)
        distance=ll(t)
        if not distance:
            continue
        count=max(1,math.ceil(distance/.05))
        l=t.GetLayer()
        row=dict(uuid=uid(t),layer=name(l),start_mm=a,end_mm=b,length_mm=distance,width_mm=width(t))
        for ref, reference_net in reference_pairs:
            key=f"{name(ref)}_{reference_net}"
            if ref==l:
                row[key]={"status":"same_as_signal_layer"}
                continue
            normal=(-(b[1]-a[1])/distance,(b[0]-a[0])/distance)
            missing=[]
            center_hits=full_hits=0
            for i in range(count):
                u=(i+.5)/count
                p0=tuple(x+u*(y-x) for x,y in zip(a,b))
                center=covered(p0,ref,(reference_net,))
                edges=all(covered(tuple(q+e*n*width(t)/2 for q,n in zip(p0,normal)),ref,(reference_net,)) for e in (-1,1))
                center_hits+=center
                full_hits+=center and edges
                if not (center and edges):
                    if missing and missing[-1][1]==i:
                        missing[-1][1]=i+1
                    else:
                        missing.append([i,i+1])
            row[key]=dict(samples=count,center_samples_covered=center_hits,three_point_samples_covered=full_hits,
                          sampled_full_length_fraction=full_hits/count,all_sample_locations_covered=full_hits==count,
                          interrupted_intervals_mm=[[x*distance/count,y*distance/count] for x,y in missing])
        lines.append(row)
    summary={}
    for l in layers:
        rows=[r for r in lines if r["layer"]==name(l)]
        if not rows:
            continue
        summary[name(l)]=dict(length_mm=sum(r["length_mm"] for r in rows),
                               widths_mm=sorted({r["width_mm"] for r in rows}),segment_count=len(rows))
        for ref, reference_net in reference_pairs:
            key=f"{name(ref)}_{reference_net}"
            if ref!=l:
                length=summary[name(l)]["length_mm"]
                summary[name(l)][key]=dict(centerline_fraction=sum(r["length_mm"]*r[key]["center_samples_covered"]/r[key]["samples"] for r in rows)/length,
                    transverse_three_point_fraction=sum(r["length_mm"]*r[key]["sampled_full_length_fraction"] for r in rows)/length,
                    all_samples_covered=all(r[key]["all_sample_locations_covered"] for r in rows))
    via_list=[dict(uuid=uid(v),position_mm=xy(v.GetPosition()),drill_mm=k.ToMM(v.GetDrillValue()),
                   span=[name(l) for l in layers if v.IsOnLayer(l)])
              for v in nets[net] if isinstance(v,k.PCB_VIA)]
    return dict(layers=summary,segments=lines,via_count=len(via_list),vias=via_list)

def gaps(one,two):
    """For same-layer parallel segments, report positive longitudinal overlap."""
    out=[]
    for a,b in itertools.product(one,two):
        if a["layer"]!=b["layer"]:
            continue
        s,e=a["start_mm"],a["end_mm"]
        u,v=b["start_mm"],b["end_mm"]
        ln=a["length_mm"]
        dx,dy=((e[0]-s[0])/ln,(e[1]-s[1])/ln)
        c,d=(v[0]-u[0],v[1]-u[1])
        if abs(dx*d-dy*c)>b["length_mm"]*1e-5:
            continue
        pr=sorted((q[0]-s[0])*dx+(q[1]-s[1])*dy for q in (u,v))
        overlap=min(ln,pr[1])-max(0,pr[0])
        if overlap<=.00001:
            continue
        lateral=abs(dx*(u[1]-s[1])-dy*(u[0]-s[0]))
        out.append(dict(layer=a["layer"],segments=[a["uuid"],b["uuid"]],
                        overlap_mm=overlap,center_spacing_mm=lateral,
                        gap_mm=lateral-(a["width_mm"]+b["width_mm"])/2))
    return out

def ground_routes(sources, sinks):
    out=[]
    for a in sources:
        paths=[route(a,b) for b in sinks]
        valid=[r for r in paths if r["status"]=="routed"]
        near=[]
        # For plane-fed returns show direct sampled copper between candidate stitching vias.
        def local(ref):
            q=xy(refpad(ref).GetPosition())
            return sorted((math.dist(q,xy(v.GetPosition())),xy(v.GetPosition()))
                          for v in vias if v.GetNetname()=="GND")[:5]
        for b in sinks:
            for (d1,u),(d2,v) in itertools.product(local(a),local(b)):
                ln=math.dist(u,v)
                n=max(1,math.ceil(ln/.05))
                for l in (k.In1_Cu,k.In4_Cu):
                    if all(covered(tuple(x+(i/n)*(y-x) for x,y in zip(u,v)),l) for i in range(n+1)):
                        near.append(dict(vss=b,layer=name(l),from_via_mm=u,to_via_mm=v,
                                         pad_to_via_distance_mm=d1,vss_to_via_distance_mm=d2,
                                         straight_plane_screen_mm=ln))
        out.append(dict(source=a,trace_only=min(valid,key=lambda r:r["track_length_mm"]) if valid else None,
                        local_pad=ground_report(a),
                        geometric_plane_candidate=min(near,key=lambda r:r["pad_to_via_distance_mm"]+r["vss_to_via_distance_mm"]+r["straight_plane_screen_mm"]) if near else None))
    return out

def thermal(ref,hits):
    entry=ground_report(ref)
    inside=[v for v in hits if v["pad"]==ref and v["via_net"]=="GND" and v["via_center_inside"]]
    entry.update(ground_via_centers_inside=len(inside),ground_vias=inside)
    return entry

def crossing_under(ref):
    f=parts[ref]
    # Use F.Fab body outlines, with pad/local footprint bbox fallback.
    graphics=[g.GetBoundingBox() for g in f.GraphicalItems()
              if g.GetLayer()==k.F_Fab and isinstance(g,k.PCB_SHAPE)]
    if not graphics:
        graphics=[a.GetBoundingBox() for a in f.Pads()]
    x0=min(q.GetX() for q in graphics)/1e6
    y0=min(q.GetY() for q in graphics)/1e6
    x1=max(q.GetRight() for q in graphics)/1e6
    y1=max(q.GetBottom() for q in graphics)/1e6
    shape=k.SHAPE_RECT(point((x0,y0)),point((x1-x0,y1-y0)))
    rows=[]
    for t in tracks:
        if isinstance(t,k.PCB_VIA) or t.GetNetname()=="GND":
            continue
        l=t.GetLayer()
        a,b=segments(t)
        copper=k.SHAPE_SEGMENT(point(a),point(b),t.GetWidth())
        if k.SHAPE.Collide(shape,copper,0):
            rows.append(dict(net=t.GetNetname(), layer=name(l), uuid=uid(t),start_mm=a,end_mm=b,
                             length_mm=ll(t),width_mm=width(t)))
    return dict(body_bounds_mm=[x0,y0,x1,y1],intersecting_tracks=rows)

def esd(net):
    j=matches(net,"J1")
    m=one(net,"U1")
    u=matches(net,"U2")
    trunks=[route(a,m) for a in j]
    branches=[route(pad,a) for pad in u for a in j]
    best=next((r for r in trunks if ".A" in r["source"] and r["status"]=="routed"),None)
    stubs=[r for r in branches if ".A" in r["destination"] and r["status"]=="routed"]
    stub=min(stubs,key=lambda r:r["track_length_mm"]) if stubs else None
    result=dict(connector_to_MCU=trunks,ESD_to_connector=branches,ESD_to_MCU=[route(pad,m) for pad in u])
    if best and stub:
        trunk_ids={s["uuid"] for s in best["path"]}
        exclusive=list(itertools.takewhile(lambda s:s["uuid"] not in trunk_ids,stub["path"]))
        result["exclusive_ESD_branch"]=dict(track_length_mm=sum(s["length_mm"] for s in exclusive if s["kind"]=="track"),
                    vias=len({s["uuid"] for s in exclusive if s["kind"]=="via"}),
                    pad=stub["source"],method="Shortest landing path from U2 to first shared track/via UUID on A-side shortest path",
                    path=exclusive)
    return result

def loops():
    # Discrete copper legs only, excluding active devices, capacitors, connectors and winding.
    specs=[]
    for c in ("C5","C6"):
        specs.append((f"TPS63061 input bypass {c}",[("U10.2",f"{c}.1"),(f"{c}.2","U10.11")]))
    for c in ("C7","C8","C9"):
        specs.append((f"TPS63061 output bypass {c}",[("U10.9",f"{c}.1"),(f"{c}.2","U10.11")]))
    specs.extend([("TPS63061 inductor copper legs",[("U10.1","L1.1"),("L1.2","U10.10")]),
                  ("AP63203 input bypass",[("U3.3","C12.1"),("C12.2","U3.4")]),
                  ("AP63203 bootstrap",[("U3.6","C11.1"),("C11.2","U3.5")]),
                  ("Battery snubber versus TVS",[("D1.1","C1.1"),("C1.2","R2.1"),("R2.2","D1.2")])])
    for c in ("C13","C14"):
        specs.append((f"AP63203 output copper {c}",[("U3.5","L2.1"),("L2.2",f"{c}.1"),(f"{c}.2","U3.4")]))
    for c in ("C15","C16","D6","J11","J12","J13","J14"):
        return_pad=one("GND",c)
        # J17 ground can have more than one land in future revisions.
        return_source=matches("GND","J17")[0]
        specs.append((f"Servo path {c}",[("J17.2",one("SERVO_V",c)),(return_pad,return_source)]))
    result=[]
    for label,pairs in specs:
        legs=[route(*r) for r in pairs]
        valid=[r for r in legs if r["status"]=="routed"]
        missing_ground=[r for r in legs if r["status"]!="routed" and r["nets"]==["GND","GND"]]
        result.append(dict(label=label,legs=legs,
                           discrete_leg_L_nH=sum(r["conditional_L_nH"] for r in valid),
                           complete_discrete_copper= len(valid)==len(legs),
                           estimated_copper_loop_L_nH=sum(r["conditional_L_nH"] for r in valid) if len(valid)==len(legs) else None,
                           unsolved_ground_legs=[dict(source=ground_report(r["source"]),destination=ground_report(r["destination"])) for r in missing_ground]))
    return result

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

drc=read_json(OUT/"drc.json")
erc=read_json(OUT/"erc.json")
project=read_json(PROJECT)
lookup={uid(t):t for t in tracks}
dangling=[]
for v in drc["violations"]:
    if v["type"] not in ("track_dangling","via_dangling"):
        continue
    for i in v["items"]:
        t=lookup.get(i["uuid"])
        if t is None:
            dangling.append(dict(rule=v["type"],severity=v["severity"],drc_item=i,status="uuid_not_in_saved_PCB"))
            continue
        via=isinstance(t,k.PCB_VIA)
        ls=[l for l in layers if t.IsOnLayer(l)]
        dangling.append(dict(rule=v["type"],severity=v["severity"],net=t.GetNetname(),
                             layers=[name(l) for l in ls],uuid=uid(t),position_mm=i["pos"],
                             length_mm=abs(z_mm[ls[-1]]-z_mm[ls[0]]) if via else ll(t),
                             length_kind="assumed barrel span" if via else "trace centerline"))
intersections=via_intersections()
si={n:trace_geometry(n,[k.In1_Cu,k.In2_Cu] if n.startswith("USB_") else [k.In1_Cu])
    for n in ("USB_DP","USB_DM","RF_ANT","RF_P","RF_N","RF_XQ1","RF_XQ2","HSE_IN","HSE_OUT")}
usb={n:esd(n) for n in ("USB_DP","USB_DM")}
esd_lengths=[usb[n].get("exclusive_ESD_branch",{}).get("track_length_mm") for n in usb]
hse_paths=[route(one(net,"U1"),one(net,ref)) for net,ref in
           (("HSE_IN","Y1"),("HSE_IN","C28"),("HSE_OUT","Y1"),("HSE_OUT","C29"))]
report=dict(source=dict(commit=subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip(),
                        pcb_sha256=hashlib.sha256(PCB.read_bytes()).hexdigest(),
                        project_sha256=hashlib.sha256(PROJECT.read_bytes()).hexdigest(),
                        kicad_version=drc["kicad_version"], kicad_project_rules=project["board"]["design_settings"]["rules"],
                        thickness_mm=board.GetDesignSettings().GetBoardThickness()/1e6,
                        filled_zones=[dict(net=z.GetNetname(),layer=name(l)) for z,l,_ in zones]),
            assumptions=dict(outer_copper_um=35,inner_copper_um=17.5,via_plating_um=20,
                             z_mm={name(l):z for l,z in z_mm.items()},
                             resistivity_20_ohm_m=rho,temperature_coefficient_per_C=.00393,
                             routing_model="Shortest discrete centerline plus via barrel span, pad and plane spreading excluded. Same-net topology inferred from routed centerline junctions and land overlap.",
                             inductance_model="Conditional microstrip + via proxy, no measured production stackup, unknown mutual and on-die inductance, no field solution.",
                             coverage_model="Saved filled copper. Sample at most 0.05 mm apart, at center and both edges, with GND-only reporting; does not prove continuous return across transitions."),
            power_paths=power,power_loops=loops(),net_geometry=si,
            usb=dict(paths=usb,parallel_edge_gaps=gaps(si["USB_DP"]["segments"],si["USB_DM"]["segments"]),
                     abs_ESD_branch_length_delta_mm=abs(esd_lengths[0]-esd_lengths[1]) if None not in esd_lengths else None),
            rf=dict(U11_ground=ground_report("U11.21"),
                    RF_P_N_parallel_edge_gaps=gaps(si["RF_P"]["segments"],si["RF_N"]["segments"]),
                    RF_XQ1_XQ2_parallel_edge_gaps=gaps(si["RF_XQ1"]["segments"],si["RF_XQ2"]["segments"]),
                    dangling=[r for r in dangling if r.get("net","").startswith("RF_")]),
            hse=dict(paths=hse_paths,ground_returns=ground_routes(["C28.2","C29.2","Y1.2","Y1.4"],matches("GND","U1")),
                     under_components={r:crossing_under(r) for r in ("Y1","C28","C29")}),
            dfm=dict(smd_via_intersections=intersections,dangling=dangling,
                     drc_counts={s:sum(r["severity"]==s for r in drc["violations"]) for s in ("error","warning")},
                     unconnected=len(drc["unconnected_items"]),schematic_parity=len(drc["schematic_parity"]),
                     erc_count=sum(len(sheet["violations"]) for sheet in erc["sheets"]),
                     U10_thermal=thermal("U10.11",intersections),U11_thermal=thermal("U11.21",intersections)))

from plane_returns import return_corridor, raster_return

ground_vias=[xy(v.GetPosition()) for v in vias if v.GetNetname()=="GND"]
def pad_site(ref):
    return xy(refpad(ref).GetPosition()), parts[ref.split(".")[0]].GetLayer()

def screen_return(a,b):
    candidate=return_corridor(pad_site(a),pad_site(b),ground_vias,covered,(k.In1_Cu,k.In4_Cu))
    if candidate:
        for leg in candidate["path"]:
            leg["layer"]=name(leg["layer"])
    return candidate

ground_shapes=defaultdict(list)
for obj in [*nets["GND"],*(a for _,a in pads["GND"])]:
    for l in (k.F_Cu,k.In1_Cu,k.In4_Cu):
        if not obj.IsOnLayer(l):
            continue
        shape=obj.GetEffectiveShape(l)
        if shape is None:
            continue
        box=shape.BBox(0)
        for x in range(box.GetX()//1000000,box.GetRight()//1000000+1):
            for y in range(box.GetY()//1000000,box.GetBottom()//1000000+1):
                ground_shapes[l,x,y].append(shape)

@lru_cache(maxsize=200000)
def ground_copper(q,l):
    if covered(q,l):
        return True
    probe=point(q)
    return any(k.SHAPE.Collide(s,probe,1) for s in ground_shapes[l,probe.x//1000000,probe.y//1000000])

for r in report["hse"]["ground_returns"]:
    origin=r["source"]
    vss=sorted(matches("GND","U1"),key=lambda ref:math.dist(pad_site(origin)[0],pad_site(ref)[0]))[:3]
    candidates=[(ref,screen_return(origin,ref)) for ref in vss]
    candidates=[dict(vss=ref,**candidate) for ref,candidate in candidates if candidate is not None]
    if not candidates:
        for ref in vss[:2]:
            result=raster_return(pad_site(origin),pad_site(ref),ground_vias,ground_copper,(k.F_Cu,k.In1_Cu,k.In4_Cu))
            if result:
                for leg in result["path"]:
                    leg["layer"]=name(leg["layer"])
                candidates.append(dict(vss=ref,**result))
                break
    r["sampled_filled_copper_return"]=min(candidates,key=lambda c:c["length_mm"]) if candidates else None

for loop in report["power_loops"]:
    for ground in loop["unsolved_ground_legs"]:
        a,b=ground["source"]["pad"],ground["destination"]["pad"]
        ground["sampled_filled_copper_return"]=screen_return(a,b)

(OUT/"parasitics.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+chr(10),encoding="utf-8")
print("Extracted",len(power),"power paths and",len(report["power_loops"]),"loops")

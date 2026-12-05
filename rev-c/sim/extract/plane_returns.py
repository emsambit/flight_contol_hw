"""Geometric screening of return corridors in the saved, filled copper."""
import itertools
import math

def return_corridor(a, b, ground_vias, covered, layers):
    source, source_layer = a
    dest, dest_layer = b
    def direct(start, finish, layer):
        length = math.dist(start,finish)
        count = max(1,math.ceil(length/.06))
        if all(covered(tuple(x+(i/count)*(y-x) for x,y in zip(start,finish)),layer) for i in range(count+1)):
            return length
        return None

    def reach(start, finish, layer):
        d=direct(start,finish,layer)
        if d is not None:
            return dict(layer=layer,path_mm=[start,finish],length_mm=d)
        center=tuple((x+y)*.5 for x,y in zip(start,finish))
        delta=math.dist(start,finish)
        if delta<.01:
            return None
        normal=((start[1]-finish[1])/delta,(finish[0]-start[0])/delta)
        for step in (.35,-.35,.7,-.7,1.2,-1.2,2.0,-2.0):
            mid=tuple(x+step*y for x,y in zip(center,normal))
            distances=(direct(start,mid,layer),direct(mid,finish,layer))
            if None not in distances:
                return dict(layer=layer,path_mm=[start,mid,finish],length_mm=sum(distances))
        return None

    def access(start, layer):
        picks=[]
        for q in sorted(ground_vias,key=lambda q:math.dist(start,q))[:10]:
            if leg:=reach(start,q,layer):
                picks.append((q,leg))
                if len(picks)==3:
                    break
        return picks

    choices=[]
    if source_layer==dest_layer and (leg:=reach(source,dest,source_layer)):
        choices.append(dict(path=[leg],length_mm=leg["length_mm"],via_count=0))
    for (q,first),(r,last) in itertools.product(access(source,source_layer),access(dest,dest_layer)):
        for layer in layers:
            middle=reach(q,r,layer)
            if middle is None:
                continue
            choices.append(dict(path=[first,middle,last],length_mm=first["length_mm"]+middle["length_mm"]+last["length_mm"],
                                via_count=len({q,r}),via_centers_mm=[q,r]))
    return min(choices,key=lambda c:c["length_mm"]+c["via_count"]*.25) if choices else None

def raster_return(a, b, ground_vias, copper, surface_layers):
    """Search explicit copper and fill at 0.10 mm pitch for a feasible corridor."""
    import heapq
    from functools import lru_cache
    from collections import defaultdict
    pitch=.10
    start,sl=a
    end,el=b
    def coord(q): return tuple(round(v*pitch,6) for v in q)
    def nearby(q):
        x,y=(round(t/pitch) for t in q)
        return [(x+i,y+j) for i,j in itertools.product(range(-1,2),repeat=2)]
    @lru_cache(None)
    def clear(l,q):
        return copper(coord(q),l)
    def bridge(p,q,l):
        return all(copper(tuple(a+t*(b-a) for a,b in zip(p,q)),l) for t in (0,.25,.5,.75,1))
    starts={(sl,*n):math.dist(start,coord(n)) for n in nearby(start) if bridge(start,coord(n),sl)}
    ends={(el,*n):math.dist(end,coord(n)) for n in nearby(end) if bridge(end,coord(n),el)}
    if not starts or not ends:
        return None
    transitions=defaultdict(list)
    origin_x,origin_y=(math.floor((min(s,e)-4.5)/pitch) for s,e in zip(start,end))
    limit_x,limit_y=(math.ceil((max(s,e)+4.5)/pitch) for s,e in zip(start,end))
    for v in ground_vias:
        if math.dist(v,start)+math.dist(v,end)>math.dist(start,end)+10:
            continue
        ports=[(l,*n) for l in surface_layers for n in nearby(v) if bridge(v,coord(n),l)]
        for p,q in itertools.combinations(ports,2):
            if p[0]!=q[0]:
                transitions[p].append((q,v))
                transitions[q].append((p,v))
    ds=dict(starts)
    history={}
    queue=[(math.dist(coord(u[1:]),end),c,u) for u,c in starts.items()]
    heapq.heapify(queue)
    expanded=0
    while queue and expanded<5000:
        _,cost,u=heapq.heappop(queue)
        if ds[u]!=cost:
            continue
        expanded+=1
        l,x,y=u
        if u in ends:
            nodes=[u]
            joints=[]
            while u in history:
                u,v=history[u]
                nodes.append(u)
                if v is not None: joints.append(v)
            nodes.reverse()
            legs=[dict(layer=sl,path_mm=[start,coord(nodes[0][1:])],length_mm=starts[nodes[0]])]
            for p,q in zip(nodes,nodes[1:]):
                aa,bb=coord(p[1:]),coord(q[1:])
                joint=history[q][1]
                if joint is None and legs[-1]["layer"]==p[0]:
                    legs[-1]["path_mm"].append(bb)
                    legs[-1]["length_mm"]+=math.dist(aa,bb)
                else:
                    if joint is not None:
                        legs[-1]["path_mm"].append(joint)
                        legs[-1]["length_mm"]+=math.dist(aa,joint)
                    legs.append(dict(layer=q[0],path_mm=[joint or aa,bb],length_mm=math.dist(joint or aa,bb)))
            q=nodes[-1]
            legs[-1]["path_mm"].append(end)
            legs[-1]["length_mm"]+=ends[q]
            return dict(path=legs,length_mm=sum(r["length_mm"] for r in legs),via_count=len(set(joints)),
                        via_centers_mm=list(dict.fromkeys(joints)),method="0.10 mm raster through GND fill and routed GND copper")
        neighbors=[(n,v,.40) for n,v in transitions.get(u,())]
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(-1,1),(1,-1)):
            a,b=x+dx,y+dy
            if origin_x<=a<=limit_x and origin_y<=b<=limit_y and clear(l,(a,b)) and bridge(coord((x,y)),coord((a,b)),l):
                neighbors.append(((l,a,b),None,pitch*math.hypot(dx,dy)))
        for n,v,w in neighbors:
            nc=cost+w
            if nc<ds.get(n,math.inf):
                ds[n]=nc
                history[n]=(u,v)
                heapq.heappush(queue,(nc+math.dist(coord(n[1:]),end),nc,n))
    return None

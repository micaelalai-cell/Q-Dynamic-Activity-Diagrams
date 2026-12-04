"""Experimental obstacle-aware orthogonal routing, Python standard library only."""
from collections import defaultdict
from heapq import heappush, heappop
from itertools import count


def segments(points):
    return list(zip(points, points[1:]))


def hits_box(a, b, box):
    """True if an axis-aligned segment enters the open interior of a box."""
    x1, y1, x2, y2 = box
    if a[0] == b[0]:
        return x1 < a[0] < x2 and max(min(a[1], b[1]), y1) < min(max(a[1], b[1]), y2)
    if a[1] == b[1]:
        return y1 < a[1] < y2 and max(min(a[0], b[0]), x1) < min(max(a[0], b[0]), x2)
    raise ValueError('Non-orthogonal segment')


def rect(box, padding=0):
    x, y, w, h = box['x'], box['y'], box['width'], box['height']
    return x-padding, y-padding, x+w+padding, y+h+padding


def interaction(a, b, c, d):
    """Return (perpendicular contact, collinear overlap length)."""
    av, cv = a[0] == b[0], c[0] == d[0]
    if av == cv:
        axis = 1 if av else 0
        if a[1-axis] != c[1-axis]:
            return 0, 0
        overlap = min(max(a[axis], b[axis]), max(c[axis], d[axis])) - max(min(a[axis], b[axis]), min(c[axis], d[axis]))
        return 0, max(0, overlap)
    if not av:
        a, b, c, d = c, d, a, b
    # Include endpoints as a routing penalty, not an exact crossing count.
    return int(min(a[1], b[1]) <= c[1] <= max(a[1], b[1]) and min(c[0], d[0]) <= a[0] <= max(c[0], d[0])), 0


def simplify(points):
    out = []
    for p in points:
        if out and p == out[-1]:
            continue
        if len(out) >= 2:
            a, b = out[-2:]
            if ((a[0] == b[0] == p[0] and min(a[1], p[1]) <= b[1] <= max(a[1], p[1])) or
                (a[1] == b[1] == p[1] and min(a[0], p[0]) <= b[0] <= max(a[0], p[0]))):
                out.pop()
        out.append(p)
    return out


def route_edges(nodes, edges, back_edges=(), clearance=8, bend_cost=20,
                contact_cost=24, overlap_cost=3):
    """Return one ordered list of (x,y) points per edge, in input order.

    Coordinates are global; boxes must be disjoint and have adequate spacing.
    Forward edges use bottom/top ports; DFS back edges use right/right ports.
    Raises ValueError if a route cannot be found. Never deletes or reverses edges.
    """
    edges = list(edges)
    if not edges:
        return []
    back = set(back_edges)
    groups = defaultdict(list)
    for i, (u, v) in enumerate(edges):
        sides = ('right', 'right') if (u, v) in back or u == v else ('bottom', 'top')
        for end, (node, other, side) in enumerate(zip((u, v), (v, u), sides)):
            box = nodes[other]
            center = box['y'] + box['height']/2 if side == 'right' else box['x'] + box['width']/2
            groups[node, side].append((center, i, end))
    ports = {}
    for (node, side), requests in groups.items():
        b = nodes[node]
        x, y, w, h = (b[k] for k in ('x', 'y', 'width', 'height'))
        for j, (_, i, end) in enumerate(sorted(requests), 1):
            frac = j / (len(requests) + 1)
            if side == 'right':
                p = (x+w, y+h*frac)
                q = (p[0]+clearance, p[1])
            elif side == 'bottom':
                p = (x+w*frac, y+h)
                q = (p[0], p[1]+clearance)
            else:
                p = (x+w*frac, y)
                q = (p[0], p[1]-clearance)
            ports[i, end] = (p, q)
    boxes = {n: rect(b, clearance) for n, b in nodes.items()}
    obstacles = list(boxes.values())
    xs, ys = set(), set()
    for x1,y1,x2,y2 in obstacles:
        xs.update((x1, x2)); ys.update((y1,y2))
    for _, (x,y) in ports.values():
        xs.add(x); ys.add(y)
    # Add extra channels between obstacle boundaries and outside the diagram.
    def channels(values):
        vals = sorted(values)
        return sorted(set(vals + [(a+b)/2 for a,b in zip(vals,vals[1:])] + [vals[0]-16, vals[-1]+16]))
    xs,ys = channels(xs), channels(ys)
    # Keep coordinates in visible canvas, assuming the usual nonnegative layout.
    xs = [x for x in xs if x >= 0]; ys = [y for y in ys if y >= 0]
    adjacency = defaultdict(list)
    def free(p):
        return not any(x1<p[0]<x2 and y1<p[1]<y2 for x1,y1,x2,y2 in obstacles)
    valid = {(x,y) for x in xs for y in ys if free((x,y))}
    def connect(a,b,axis):
        if a in valid and b in valid and not any(hits_box(a,b,r) for r in obstacles):
            length = abs(a[axis]-b[axis])
            adjacency[a].append((b,axis,length)); adjacency[b].append((a,axis,length))
    for y in ys:
        for x1,x2 in zip(xs,xs[1:]):
            connect((x1,y),(x2,y),0)
    for x in xs:
        for y1,y2 in zip(ys,ys[1:]):
            connect((x,y1),(x,y2),1)
    occupied = []
    # The grid stays fixed during this routing run. Reuse accumulated
    # penalties, adding only segments from newly routed edges.
    penalty_history = {}
    routes = [None]*len(edges)
    for i in sorted(range(len(edges)), key=lambda i: edges[i] in back):
        source,target = edges[i]
        p,start = ports[i,0]; end,q = ports[i,1][1],ports[i,1][0]
        if any(hits_box(p,start,r) for n,r in boxes.items() if n != source) or any(hits_box(end,q,r) for n,r in boxes.items() if n != target):
            raise ValueError(f'Port clearance blocked for edge {i}: {edges[i]}')
        if start not in valid or end not in valid:
            raise ValueError(f'No valid port for edge {i}: {edges[i]}')
        start_axis = 0 if p[1] == start[1] else 1
        end_axis = 0 if q[1] == end[1] else 1
        initial = (start,start_axis)
        dist = {initial:0}; prev = {}; seq = count()
        heap = [(0,next(seq),initial)]
        goal = None; goal_cost = float('inf')
        while heap:
            cost,_,state = heappop(heap)
            if cost != dist[state]: continue
            if cost >= goal_cost: break
            at,old_axis = state
            if at == end:
                total = cost + bend_cost*(old_axis != end_axis)
                if total < goal_cost: goal,goal_cost = state,total
            for nxt,axis,length in adjacency[at]:
                key = (at,nxt) if at < nxt else (nxt,at)
                seen, contacts, overlap, penalty = penalty_history.get(key, (0,0,0,0))
                if seen != len(occupied):
                    for c,d in occupied[seen:]:
                        hit, shared = interaction(at,nxt,c,d)
                        contacts += hit; overlap += shared
                    penalty = contact_cost*contacts + overlap_cost*overlap
                    penalty_history[key] = (len(occupied),contacts,overlap,penalty)
                value = cost+length+bend_cost*(axis != old_axis)+penalty
                ns = (nxt,axis)
                if value < dist.get(ns,float('inf')):
                    dist[ns]=value; prev[ns]=state
                    heappush(heap,(value,next(seq),ns))
        if goal is None:
            raise ValueError(f'No route for edge {i}: {edges[i]}')
        path=[]; state=goal
        while state != initial:
            path.append(state[0]); state=prev[state]
        path.append(start); path.reverse()
        route = simplify([p]+path+[q])
        routes[i] = route
        occupied.extend(segments(route))
    return routes


def check_routes(nodes, edges, routes):
    """Check counts, boundary endpoints, orthogonality and no node penetration."""
    assert len(edges)==len(routes)
    def boundary(p,b):
        x1,y1,x2,y2=rect(b); x,y=p
        return ((x in (x1,x2) and y1<=y<=y2) or (y in (y1,y2) and x1<=x<=x2))
    for (u,v),path in zip(edges,routes):
        assert len(path)>=2 and boundary(path[0],nodes[u]) and boundary(path[-1],nodes[v])
        for a,b in segments(path):
            assert a!=b and (a[0]==b[0] or a[1]==b[1])
            assert not any(hits_box(a,b,rect(box)) for box in nodes.values()), (u,v,a,b)


if __name__=='__main__':
    nodes={'A':dict(x=80,y=40,width=100,height=40), 'X':dict(x=80,y=150,width=100,height=40), 'B':dict(x=80,y=260,width=100,height=40)}
    edges=[('A','B')]
    routes=route_edges(nodes,edges)
    check_routes(nodes,edges,routes)
    assert len(routes[0])>2
    print('Obstacle test passed:',routes[0])
    edges=[('A','X'),('A','B'),('X','B'),('B','A'),('X','X')]
    routes=route_edges(nodes,edges,[('B','A'),('X','X')])
    check_routes(nodes,edges,routes)
    assert len({p[0] for p in routes[:2]})==2
    print('Branches, return edge, self-loop and distinct ports: passed')

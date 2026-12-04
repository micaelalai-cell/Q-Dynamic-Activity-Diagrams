"""Long-edge-aware layout experiment. Private dummy IDs never leave the engine."""
from itertools import permutations
from graph_analysis import separate_back_edges
from layout_engine import assign_layers
from lane_optimizer import calculate_lane_cost
from crossing_optimizer import optimize_crossings
from coordinate_assignment import assign_coordinates
from edge_router import route_edges, check_routes
from metrics import measure_layout
from balanced_layout import optimize_layout as balanced_optimize, balanced_key, refine_routes


def expand_long_edges(layers, edges, node_lanes, lane_order):
    """Split forward edges into adjacent segments, using unique private IDs."""
    expanded = dict(layers)
    membership = dict(node_lanes)
    segments = []
    dummies = set()
    ranks = {lane: i for i, lane in enumerate(lane_order)}
    for i, (u, v) in enumerate(edges):
        span = layers[v] - layers[u]
        if span <= 0:
            raise ValueError('Expected a forward edge: ' + str((u, v)))
        prev = u
        for k in range(1, span):
            dummy = ('__layout_dummy__', i, k)
            while dummy in expanded:
                dummy = dummy + (0,)
            expanded[dummy] = layers[u] + k
            a, b = ranks[node_lanes[u]], ranks[node_lanes[v]]
            membership[dummy] = lane_order[int(a + (b-a)*k/span + 0.5)]
            dummies.add(dummy)
            segments.append((prev, dummy))
            prev = dummy
        segments.append((prev, v))
    return expanded, segments, membership, dummies


def optimize_with_dummies(nodes, edges, lanes, node_lanes, *, balanced_budget=8, dummy_budget=4, node_sizes=None):
    """Try extra long-edge-aware layouts, retaining previous best if needed."""
    if balanced_budget < 1 or dummy_budget < 0:
        raise ValueError('Invalid candidate budget')
    baseline, previous, attempted, valid = balanced_optimize(
        nodes, edges, lanes, node_lanes, max_candidates=balanced_budget, node_sizes=node_sizes)
    limit = baseline['metrics']['shared_length']
    key = lambda m: balanced_key(m, limit)
    best = previous
    normal, back = separate_back_edges(nodes, edges)
    layers = assign_layers(nodes, normal)
    long_edges = sum(layers[v]-layers[u]>1 for u,v in normal)
    info = dict(long_edges=long_edges, dummy_nodes=sum(layers[v]-layers[u]-1 for u,v in normal),
                balanced_tried=attempted, balanced_valid=valid, dummy_tried=0, dummy_valid=0,
                selected='balanced fallback')
    if not long_edges or not dummy_budget:
        return baseline, previous, best, info
    preferred = tuple(previous['lane_order'])
    alternatives = [preferred, tuple(lanes), tuple(reversed(preferred))]
    if len(lanes)<=6:
        alternatives += sorted(permutations(lanes), key=lambda p: calculate_lane_cost(p,node_lanes,edges))
    else:
        for i in range(len(preferred)-1):
            p=list(preferred); p[i],p[i+1]=p[i+1],p[i]; alternatives.append(tuple(p))
    proposals=[]
    for order in dict.fromkeys(alternatives):
        expanded, links, membership, dummies = expand_long_edges(layers,normal,node_lanes,order)
        rows, _, proxy = optimize_crossings(expanded,links,membership,order)
        real_rows = {level:[n for n in row if n not in dummies] for level,row in rows.items()}
        proposals.append((order,rows,real_rows,membership,dummies,proxy))
    proposals.sort(key=lambda p:(p[-1],calculate_lane_cost(p[0],node_lanes,edges),p[0]!=preferred))
    preferred_proposal=next(p for p in proposals if p[0]==preferred)
    proposals=[preferred_proposal]+[p for p in proposals if p[0]!=preferred]
    for order, rows, real_rows, membership, dummies, proxy in proposals:
        for reserve in (True,False):
            if info['dummy_tried']>=dummy_budget: break
            info['dummy_tried']+=1
            try:
                if reserve:
                    boxes,lane_boxes=assign_coordinates(rows,membership,order,{**(node_sizes or {}), **{n:(12,1) for n in dummies}})
                    boxes={n:b for n,b in boxes.items() if n not in dummies}
                else:
                    boxes,lane_boxes=assign_coordinates(real_rows,node_lanes,order,node_sizes)
                routes=route_edges(boxes,edges,back,contact_cost=12,overlap_cost=20)
                check_routes(boxes,edges,routes)
                routes=refine_routes(boxes,edges,routes,key=key)
                m=measure_layout(boxes,routes)
                assert set(boxes)==set(nodes)
                assert m['node_overlaps']==m['node_penetrations']==0
                for n,b in boxes.items():
                    l=lane_boxes[node_lanes[n]]
                    assert l['x']<=b['x'] and b['x']+b['width']<=l['x']+l['width']
                    assert l['y']+36<=b['y'] and b['y']+b['height']<=l['y']+l['height']
            except (AssertionError,ValueError) as exc:
                print('Dummy candidate rejected:',exc)
                continue
            info['dummy_valid']+=1
            if key(m)<key(best['metrics']):
                strategy='dummy spacing' if reserve else 'dummy ordering'
                best=dict(nodes=boxes,lanes=lane_boxes,edges=list(edges),routes=routes,back=back,
                          metrics=m,lane_order=list(order),strategy=strategy)
                info['selected']=strategy
        if info['dummy_tried']>=dummy_budget: break
    return baseline,previous,best,info


if __name__=='__main__':
    layers={'A':0,'B':1,'C':2,'D':3}
    edges=[('A','B'),('B','C'),('C','D'),('A','D'),('A','D')]
    memberships={'A':'L1','B':'L1','C':'L2','D':'L2'}
    expanded,links,member,dummies=expand_long_edges(layers,edges,memberships,['L1','L2'])
    assert len(dummies)==4 and len(links)==9
    assert all(expanded[v]==expanded[u]+1 for u,v in links)
    assert all(member[n]==memberships[n] for n in layers)
    assert len(layers)==4 and len(edges)==5
    assert not set(layers)&dummies
    print('Dummy expansion: 4 virtual nodes, 9 adjacent segments; parallel edges preserved.')

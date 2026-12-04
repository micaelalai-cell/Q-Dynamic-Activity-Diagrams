"""Bounded multi-candidate layout experiment. Keeps the original preview intact."""
from itertools import permutations
from time import perf_counter
from coordinate_assignment import assign_coordinates
from edge_router import route_edges, check_routes, hits_box, rect, segments, simplify
from routing_preview import export_svg
from metrics import measure_layout, quality_key


def refine_routes(boxes, edges, routes, clearance=8, passes=2):
    """Try shifting a middle segment of an orthogonal dogleg.

    Endpoints are unchanged. Keep only strict quality improvements.
    """
    current = [list(path) for path in routes]
    score = quality_key(measure_layout(boxes,current))
    for _ in range(passes):
        improved = False
        for i, (source,target) in enumerate(edges):
            original = current[i]
            best_path = original
            best_score = score
            for j in range(1,len(original)-2):
                a,b,c,d = original[j-1:j+3]
                axis = 1 if b[1]==c[1] else 0
                if not (a[1-axis]==b[1-axis] and c[1-axis]==d[1-axis]):
                    continue
                low, high = sorted((a[axis],d[axis]))
                if high-low < 2*clearance: continue
                for frac in (0, .25, .5, .75, 1):
                    value = low+clearance+(high-low-2*clearance)*frac
                    p,q=list(b),list(c); p[axis]=q[axis]=value
                    trial=simplify(original[:j]+[tuple(p),tuple(q)]+original[j+2:])
                    if any(hits_box(u,v,rect(box,clearance if n not in (source,target) else 0))
                           for u,v in segments(trial) for n,box in boxes.items()):
                        continue
                    candidate=current.copy(); candidate[i]=trial
                    key=quality_key(measure_layout(boxes,candidate))
                    if key<best_score:
                        best_score,best_path=key,trial
            if best_score<score:
                current[i]=best_path; score=best_score; improved=True
        if not improved: break
    check_routes(boxes,edges,current)
    return current


def optimize_layout(nodes, edges, lanes, node_lanes, max_candidates=12):
    from graph_analysis import separate_back_edges
    from layout_engine import assign_layers
    from lane_optimizer import optimize_lane_order, calculate_lane_cost
    from crossing_optimizer import optimize_crossings
    normal, back = separate_back_edges(nodes, edges)
    layers = assign_layers(nodes, normal)
    initial_lanes, _ = optimize_lane_order(lanes, node_lanes, edges)
    # Only enumerate all orders for small lane counts. The budget limits routing runs.
    if len(lanes) <= 6:
        lane_candidates = sorted(permutations(lanes),
            key=lambda p: calculate_lane_cost(p,node_lanes,edges))
    else:
        lane_candidates = [tuple(lanes),tuple(reversed(initial_lanes))]
        for i in range(len(initial_lanes)-1):
            p = initial_lanes.copy(); p[i],p[i+1] = p[i+1],p[i]
            lane_candidates.append(tuple(p))
    lane_candidates = list(dict.fromkeys([tuple(initial_lanes)]+lane_candidates))
    def evaluate(lane_order, orders, strategy, weights):
        boxes, lane_boxes = assign_coordinates(orders,node_lanes,lane_order)
        # Route in a different order, but restore the original edge indices.
        indices = list(range(len(edges)))
        if strategy=='reverse': indices.reverse()
        elif strategy=='span':
            indices.sort(key=lambda i: abs(boxes[edges[i][0]]['x']-boxes[edges[i][1]]['x']))
        shuffled = [edges[i] for i in indices]
        paths = route_edges(boxes,shuffled,back,**weights)
        routes = [None]*len(edges)
        for i,path in zip(indices,paths): routes[i]=path
        check_routes(boxes,edges,routes)
        assert all(lane_boxes[node_lanes[n]]['x'] <= b['x'] and
                   b['x']+b['width'] <= lane_boxes[node_lanes[n]]['x']+lane_boxes[node_lanes[n]]['width'] and
                   lane_boxes[node_lanes[n]]['y'] <= b['y'] and
                   b['y']+b['height'] <= lane_boxes[node_lanes[n]]['y']+lane_boxes[node_lanes[n]]['height']
                   for n,b in boxes.items())
        m=measure_layout(boxes,routes)
        return dict(nodes=boxes,lanes=lane_boxes,edges=list(edges),routes=routes,
                    back=back,metrics=m,lane_order=list(lane_order),strategy=strategy)
    base_orders,_,_ = optimize_crossings(layers,normal,node_lanes,initial_lanes)
    baseline = evaluate(initial_lanes,base_orders,'original',{})
    best=baseline; attempted=1; valid=1
    if max_candidates>1:
        routes=refine_routes(baseline['nodes'],edges,baseline['routes'])
        refined=dict(baseline,routes=routes,metrics=measure_layout(baseline['nodes'],routes),strategy='original + segment refinement')
        attempted+=1; valid+=1
        if quality_key(refined['metrics'])<quality_key(best['metrics']): best=refined
    # First try route order/penalty alternatives, then alternative lane orders,
    # then a small set of within-lane swaps on the baseline order.
    def candidates():
        yield initial_lanes,base_orders,'reverse',{}
        yield initial_lanes,base_orders,'span',{}
        yield initial_lanes,base_orders,'original',dict(contact_cost=96,overlap_cost=6)
        for order in lane_candidates[1:]:
            orders,_,_=optimize_crossings(layers,normal,node_lanes,order)
            yield order,orders,'original',{}
        for level,row in base_orders.items():
            for i in range(len(row)-1):
                if node_lanes[row[i]]==node_lanes[row[i+1]]:
                    orders={k:v.copy() for k,v in base_orders.items()}
                    orders[level][i],orders[level][i+1]=orders[level][i+1],orders[level][i]
                    yield initial_lanes,orders,'original',{}
    for order,orders,strategy,weights in candidates():
        if attempted>=max_candidates: break
        attempted+=1
        try:
            result=evaluate(order,orders,strategy,weights)
        except (ValueError,AssertionError) as e:
            print(f'Candidate {attempted} rejected: {e}')
            continue
        valid+=1
        routes=refine_routes(result['nodes'],edges,result['routes'])
        result=dict(result,routes=routes,metrics=measure_layout(result['nodes'],routes),strategy=result['strategy']+' + segment refinement')
        if quality_key(result['metrics']) < quality_key(best['metrics']): best=result
    return baseline,best,attempted,valid


def main():
    nodes=list('ABCDEFGHIJ')
    lanes=['Service','User','System']
    node_lanes={'A':'User','B':'System','C':'System','D':'System','E':'Service','F':'System','G':'System','H':'Service','I':'System','J':'User'}
    edges=[('A','B'),('B','C'),('B','D'),('B','E'),('C','G'),('D','F'),('E','H'),('F','I'),('G','I'),('H','I'),('I','J'),('J','B')]
    start=perf_counter()
    base,best,n,valid=optimize_layout(nodes,edges,lanes,node_lanes)
    print('Candidates tried:',n,'Valid:',valid)
    print('Baseline lanes:',base['lane_order'])
    print('Best lanes:',best['lane_order'],'Routing:',best['strategy'])
    for name,value in base['metrics'].items():
        print(f'{name}: {value} -> {best["metrics"][name]}')
    print(f'Elapsed: {perf_counter()-start:.2f}s')
    assert quality_key(best['metrics']) <= quality_key(base['metrics'])
    assert best['edges']==edges and set(best['nodes'])==set(nodes)
    export_svg(best['nodes'],best['lanes'],edges,best['back'],best['routes'],'quality_preview.svg')
    print('Quality comparison passed! Saved: quality_preview.svg')

if __name__=='__main__': main()

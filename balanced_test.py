"""Run with python stress_test.py; optional --case larger_graph --budget 3."""
import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path
from time import perf_counter
from balanced_layout import optimize_layout, balanced_key
from routing_preview import export_svg
from edge_router import check_routes
from metrics import measure_layout
from graph_analysis import separate_back_edges
from layout_engine import assign_layers


def cases():
    def make(name, nodes, edges, lanes, memberships, budget=8):
        return name, list(nodes), list(edges), lanes, dict(zip(nodes,memberships)), budget
    yield make('sequential','ABCDE',zip('ABCD','BCDE'),['L2','L1'],['L1','L2','L1','L2','L1'])
    yield make('branch_merge','ABCDEF',[('A','B'),('B','C'),('B','D'),('C','E'),('D','E'),('E','F')],['L1','L2','L3'],['L1','L2','L3','L1','L2','L1'])
    yield make('multiple_loops','ABCDEFGH',list(zip('ABCDEFG','BCDEFGH'))+[('D','B'),('G','E'),('H','A')],['L3','L1','L2'],['L1','L2','L3','L2','L1','L3','L2','L1'])
    yield make('parallel_branches','ABCDEFGHIJ',[('A','B'),('B','C'),('B','D'),('B','E'),('C','F'),('D','G'),('E','H'),('F','I'),('G','I'),('H','I'),('I','J')],['L2','L3','L1'],['L1','L2','L1','L2','L3','L3','L2','L1','L2','L1'])
    yield make('long_edges','ABCDEFGH',list(zip('ABCDEFG','BCDEFGH'))+[('A','F'),('B','G'),('C','H')],['L1','L3','L2'],['L1','L2','L1','L3','L2','L3','L2','L1'])
    yield make('disconnected','ABCDEFG',[('A','B'),('B','C'),('D','E'),('E','F')],['L2','L1'],['L1','L2','L1','L2','L1','L2','L1'])
    yield make('self_loop','ABC',[('A','B'),('B','B'),('B','C')],['L1','L2'],['L1','L2','L1'])
    yield make('parallel_edges','ABC',[('A','B'),('A','B'),('B','C'),('C','A')],['L2','L1'],['L1','L2','L1'])
    yield make('no_edges','ABC',[],['L1','L2','Unused'],['L1','L2','L1'])
    nodes=[f'N{i:02}' for i in range(24)]
    edges=[(nodes[i],nodes[i+4]) for i in range(20)] + [(nodes[a],nodes[b]) for a,b in [(0,9),(3,14),(6,19),(8,13),(23,7)]]
    yield make('larger_graph',nodes,edges,['L3','L1','L4','L2'],[f'L{(i+i//4)%4+1}' for i in range(24)],3)


def validate(nodes,edges,lanes,membership,result):
    boxes,lane_boxes,routes=result['nodes'],result['lanes'],result['routes']
    assert set(boxes)==set(nodes), 'Node IDs changed'
    assert result['edges']==edges, 'Edge list changed'
    assert len(routes)==len(edges), 'Route count changed'
    assert Counter(result['lane_order'])==Counter(lanes) and set(lane_boxes)==set(lanes), 'Lane IDs changed'
    normal,back=separate_back_edges(nodes,edges)
    assert Counter(normal)+Counter(back)==Counter(edges)
    assign_layers(nodes,normal)
    assert Counter(result['back'])==Counter(back)
    for b in list(boxes.values())+list(lane_boxes.values()):
        assert all(math.isfinite(b[k]) for k in ('x','y','width','height'))
        assert b['width']>0 and b['height']>0
    for node,b in boxes.items():
        l=lane_boxes[membership[node]]
        assert l['x']<=b['x'] and b['x']+b['width']<=l['x']+l['width'], node
        assert l['y']+36<=b['y'] and b['y']+b['height']<=l['y']+l['height'], node
    for route in routes:
        assert all(math.isfinite(v) for point in route for v in point)
    check_routes(boxes,edges,routes)
    m=measure_layout(boxes,routes)
    assert m==result['metrics'], 'Reported metrics disagree with geometry'
    assert m['node_overlaps']==0 and m['node_penetrations']==0, 'Invalid geometry'
    return m


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case',choices=[c[0] for c in cases()])
    parser.add_argument('--budget',type=int)
    parser.add_argument('--output',type=Path,default=Path('balanced_results'))
    args=parser.parse_args()
    if args.budget is not None and args.budget<1: parser.error('budget must be >= 1')
    args.output.mkdir(parents=True,exist_ok=True)
    results=[]
    for name,nodes,edges,lanes,membership,budget in cases():
        if args.case and name!=args.case: continue
        budget=args.budget if args.budget is not None else (12 if name == 'larger_graph' else budget)
        row=dict(case=name,nodes=len(nodes),edges=len(edges),lanes=len(lanes),budget=budget)
        print(f'\n=== {name} ({len(nodes)} nodes, {len(edges)} edges) ===',flush=True)
        start=perf_counter()
        try:
            base,best,tried,valid=optimize_layout(nodes,edges,lanes,membership,max_candidates=budget)
            b=validate(nodes,edges,lanes,membership,base)
            a=validate(nodes,edges,lanes,membership,best)
            assert a['shared_length'] <= b['shared_length'] + 1e-7, 'Shared length increased'
            key=lambda m: balanced_key(m,b['shared_length'])
            assert key(a)<=key(b), 'Balanced optimization regressed'
            for metric in b: row['before_'+metric],row['after_'+metric]=b[metric],a[metric]
            row.update(attempted=tried,valid=valid,strict_improvement=key(a)<key(b))
            export_svg(best['nodes'],best['lanes'],best['edges'],best['back'],best['routes'],args.output/f'{name}.svg')
            row.update(status='PASS',error='')
            print(f'Crossings: {b["crossings"]} -> {a["crossings"]}; shared length: {b["shared_length"]} -> {a["shared_length"]}; candidates: {valid}/{tried}',flush=True)
        except Exception as exc:
            row.update(status='FAIL',error=f'{type(exc).__name__}: {exc}')
            print(row['error'],flush=True)
        row['seconds']=round(perf_counter()-start,4)
        results.append(row)
        print(f'{row["status"]} ({row["seconds"]:.2f}s)',flush=True)
    fields=list(dict.fromkeys(k for row in results for k in row))
    with (args.output/'report.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(results)
    (args.output/'report.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    passed=sum(r['status']=='PASS' for r in results)
    improved=sum(r['status']=='PASS' and r.get('strict_improvement',False) for r in results)
    print(f'\nPassed: {passed}/{len(results)}; strict quality improvements: {improved}/{len(results)}')
    print('Reports:',args.output.resolve())
    return 0 if passed==len(results) else 1


if __name__=='__main__':
    raise SystemExit(main())

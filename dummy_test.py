"""Compare balanced vs. dummy-guided layout; outputs separate reports."""
import argparse
import csv
import json
from pathlib import Path
from time import perf_counter
from balanced_test import cases, validate
from balanced_layout import balanced_key
from dummy_layout import optimize_with_dummies
from routing_preview import export_svg


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case',choices=[c[0] for c in cases()])
    p.add_argument('--budget',type=int,default=4,help='Extra routed dummy candidates per case')
    p.add_argument('--output',type=Path,default=Path('dummy_results'))
    a=p.parse_args()
    if a.budget<0: p.error('--budget must be nonnegative')
    a.output.mkdir(parents=True,exist_ok=True)
    reports=[]
    for name,nodes,edges,lanes,membership,budget in cases():
        if a.case and a.case!=name: continue
        print(f'\n=== {name} ===',flush=True)
        start=perf_counter(); row={'case':name,'nodes':len(nodes),'edges':len(edges)}
        try:
            base,old,best,info=optimize_with_dummies(nodes,edges,lanes,membership,balanced_budget=12 if name=='larger_graph' else budget,dummy_budget=a.budget)
            b,o,m=[validate(nodes,edges,lanes,membership,r) for r in (base,old,best)]
            key=lambda v: balanced_key(v,b['shared_length'])
            assert key(m)<=key(o) and m['shared_length']<=b['shared_length']+1e-7
            row.update(info)
            for k in m: row['balanced_'+k]=o[k];row['final_'+k]=m[k]
            row.update(status='PASS',improved=key(m)<key(o))
            export_svg(best['nodes'],best['lanes'],best['edges'],best['back'],best['routes'],a.output/f'{name}.svg')
            print(f"Long edges: {info['long_edges']}; dummy nodes: {info['dummy_nodes']}; extra candidates: {info['dummy_valid']}/{info['dummy_tried']}",flush=True)
            print(f"Crossings: {o['crossings']} -> {m['crossings']}; shared length: {o['shared_length']:.2f} -> {m['shared_length']:.2f}; selected: {info['selected']}",flush=True)
        except Exception as exc:
            row.update(status='FAIL',error=f'{type(exc).__name__}: {exc}');print(row['error'],flush=True)
        row['seconds']=round(perf_counter()-start,4);reports.append(row)
        print(f"{row['status']} ({row['seconds']:.2f}s)",flush=True)
    fields=list(dict.fromkeys(k for r in reports for k in r))
    with (a.output/'report.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(reports)
    (a.output/'report.json').write_text(json.dumps(reports,indent=2),encoding='utf-8')
    passed=sum(r['status']=='PASS' for r in reports)
    print(f"\nPassed: {passed}/{len(reports)}; improvements over balanced: {sum(r.get('improved',False) for r in reports)}",flush=True)
    return 0 if passed==len(reports) else 1

if __name__=='__main__':
    raise SystemExit(main())

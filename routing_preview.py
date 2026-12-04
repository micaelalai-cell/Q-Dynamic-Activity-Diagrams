"""Integrate the experimental layout modules and export orthogonal routes."""
from pathlib import Path
from html import escape
from edge_router import route_edges, check_routes, segments, interaction


def export_svg(nodes, lanes, edges, back, routes, filename):
    width = max([b['x'] + b['width'] for b in lanes.values()] + [x for route in routes for x,y in route]) + 20
    height = max([b['y'] + b['height'] for b in lanes.values()] + [y for route in routes for x,y in route]) + 20
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           '<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="8" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#475569"/></marker></defs>']
    for lane,b in lanes.items():
        x,y,w,h = (b[k] for k in ('x','y','width','height'))
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f1f5f9" stroke="#94a3b8"/>')
        svg.append(f'<path d="M{x},{y+36} H{x+w}" stroke="#94a3b8"/>')
        svg.append(f'<text x="{x+w/2}" y="{y+23}" text-anchor="middle" font-size="13">{escape(lane)}</text>')
    for i, (edge, route) in enumerate(zip(edges,routes)):
        points=' '.join(f'{x},{y}' for x,y in route)
        style='stroke-dasharray="5 4"' if edge in back else ''
        svg.append(f'<polyline id="edge-{i}" points="{points}" fill="none" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow)" {style}><title>{escape(edge[0])} → {escape(edge[1])}</title></polyline>')
    for node,b in nodes.items():
        x,y,w,h=(b[k] for k in ('x','y','width','height'))
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="white" stroke="#475569"/>')
        svg.append(f'<text x="{x+w/2}" y="{y+h/2+4}" text-anchor="middle" font-size="13">{escape(node)}</text>')
    svg.append('</svg>')
    Path(filename).write_text('\n'.join(svg),encoding='utf-8')


def route_and_preview(node_boxes,lane_boxes,edges,back):
    routes=route_edges(node_boxes,edges,back)
    check_routes(node_boxes,edges,routes)
    overlap=0
    for i,route in enumerate(routes):
        for other in routes[:i]:
            for a,b in segments(route):
                for c,d in segments(other):
                    overlap+=interaction(a,b,c,d)[1]
    print('Routes:',len(routes))
    print('Node penetration: 0 (validated)')
    print('Shared segment length:',round(overlap,2))
    print('Route checks passed!')
    export_svg(node_boxes,lane_boxes,edges,back,routes,'routing_preview.svg')
    print('Saved: routing_preview.svg')
    return routes


def main():
    from graph_analysis import separate_back_edges
    from layout_engine import assign_layers
    from lane_optimizer import optimize_lane_order
    from crossing_optimizer import optimize_crossings
    from coordinate_assignment import assign_coordinates
    nodes=list('ABCDEFGHIJ')
    lanes=['Service','User','System']
    node_lanes={'A':'User','B':'System','C':'System','D':'System','E':'Service','F':'System','G':'System','H':'Service','I':'System','J':'User'}
    edges=[('A','B'),('B','C'),('B','D'),('B','E'),('C','G'),('D','F'),('E','H'),('F','I'),('G','I'),('H','I'),('I','J'),('J','B')]
    normal,back=separate_back_edges(nodes,edges)
    layers=assign_layers(nodes,normal)
    lane_order,lane_cost=optimize_lane_order(lanes,node_lanes,edges)
    orders,before,after=optimize_crossings(layers,normal,node_lanes,lane_order)
    boxes,lane_boxes=assign_coordinates(orders,node_lanes,lane_order)
    print('Lane order:',lane_order)
    print('Adjacent-layer crossings:',before,'->',after)
    print('Back edges:',back)
    route_and_preview(boxes,lane_boxes,edges,back)

if __name__=='__main__':
    main()

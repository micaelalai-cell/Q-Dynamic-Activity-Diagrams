from pathlib import Path
from html import escape
from itertools import combinations

from graph_analysis import separate_back_edges
from layout_engine import assign_layers
from lane_optimizer import optimize_lane_order
from crossing_optimizer import optimize_crossings
from coordinate_assignment import assign_coordinates


def export_svg(nodes, lanes, edges, back_edges, filename):
    width = max(b['x'] + b['width'] for b in lanes.values())
    height = max(b['height'] for b in lanes.values())
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width + 65}" height="{height + 15}">',
        '<defs><marker id="arrow" markerWidth="8" markerHeight="8" '
        'refX="7" refY="4" orient="auto">'
        '<path d="M0,0 L8,4 L0,8 Z" fill="#475569"/>'
        '</marker></defs>'
    ]

    for lane, b in lanes.items():
        x, w, h = b['x'], b['width'], b['height']
        svg.append(f'<rect x="{x}" y="0" width="{w}" height="{h}" '
                   'fill="#f1f5f9" stroke="#94a3b8"/>')
        svg.append(f'<path d="M{x},36 H{x+w}" stroke="#94a3b8"/>')
        svg.append(f'<text x="{x+w/2}" y="23" text-anchor="middle" '
                   f'font-size="13">{escape(lane)}</text>')

    for index, (source, target) in enumerate(edges):
        a, b = nodes[source], nodes[target]
        sx = a['x'] + a['width'] / 2
        sy = a['y'] + a['height']
        tx = b['x'] + b['width'] / 2
        ty = b['y']

        if (source, target) in back_edges:
            outer = width + 24
            path = f'M{sx},{sy} V{sy+16} H{outer} V{ty-16} H{tx} V{ty}'
            style = 'stroke-dasharray="5 4"'
        else:
            mid = (sy + ty) / 2
            path = f'M{sx},{sy} V{mid} H{tx} V{ty}'
            style = ''

        svg.append(f'<path d="{path}" fill="none" stroke="#475569" '
                   f'stroke-width="1.5" marker-end="url(#arrow)" {style}/>')

    for node, b in nodes.items():
        x, y, w, h = (b[k] for k in ('x', 'y', 'width', 'height'))
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
                   'rx="4" fill="white" stroke="#475569"/>')
        svg.append(f'<text x="{x+w/2}" y="{y+h/2+4}" text-anchor="middle" '
                   f'font-size="13">{escape(node)}</text>')

    svg.append('</svg>')
    Path(filename).write_text('\n'.join(svg), encoding='utf-8')


def main():
    nodes = list('ABCDEFGHIJ')
    lanes = ['Service', 'User', 'System']
    node_lanes = {
        'A': 'User', 'B': 'System', 'C': 'System',
        'D': 'System', 'E': 'Service', 'F': 'System',
        'G': 'System', 'H': 'Service', 'I': 'System',
        'J': 'User'
    }
    edges = [
        ('A', 'B'), ('B', 'C'), ('B', 'D'), ('B', 'E'),
        ('C', 'G'), ('D', 'F'), ('E', 'H'),
        ('F', 'I'), ('G', 'I'), ('H', 'I'), ('I', 'J'), ('J', 'B')
    ]
    normal, back = separate_back_edges(nodes, edges)
    layers = assign_layers(nodes, normal)
    lane_order, lane_cost = optimize_lane_order(lanes, node_lanes, edges)
    orders, before, after = optimize_crossings(layers, normal, node_lanes, lane_order)
    node_boxes, lane_boxes = assign_coordinates(orders, node_lanes, lane_order)
    assert set(node_boxes) == set(nodes)
    for n, b in node_boxes.items():
        lane = lane_boxes[node_lanes[n]]
        assert lane['x'] <= b['x']
        assert b['x'] + b['width'] <= lane['x'] + lane['width']
        assert 36 <= b['y'] and b['y'] + b['height'] <= lane['height']
    for a, b in combinations(node_boxes.values(), 2):
        assert (a['x'] + a['width'] <= b['x'] or b['x'] + b['width'] <= a['x']
                or a['y'] + a['height'] <= b['y'] or b['y'] + b['height'] <= a['y'])
    print('Lane order:', lane_order)
    print('Lane cost:', lane_cost)
    print('Crossings:', before, '->', after)
    print('Back edges:', back)
    print('Nodes:', len(node_boxes))
    print('Edges:', len(edges))
    print('Coordinate checks passed!')
    export_svg(node_boxes, lane_boxes, edges, back, 'layout_preview.svg')
    print('Saved: layout_preview.svg')


if __name__ == '__main__':
    main()

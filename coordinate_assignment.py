def assign_coordinates(layer_orders, node_lanes, lane_order, node_sizes=None):
    padding = 24
    header = 36
    horizontal_gap = 24
    vertical_gap = 70
    sizes = node_sizes or {}

    def size(node):
        return sizes.get(node, (100, 40))

    levels = sorted(layer_orders)
    groups = {
        (level, lane): [
            node for node in layer_orders[level]
            if node_lanes[node] == lane
        ]
        for level in levels for lane in lane_order
    }

    def group_width(nodes):
        return (sum(size(n)[0] for n in nodes)
                + horizontal_gap * max(0, len(nodes) - 1))

    lane_widths = {
        lane: max([100] + [
            group_width(groups[level, lane]) for level in levels
        ]) + 2 * padding
        for lane in lane_order
    }

    row_heights = {
        level: max((size(n)[1] for n in layer_orders[level]), default=0)
        for level in levels
    }

    total_height = (header + 2 * padding + sum(row_heights.values())
                    + vertical_gap * max(0, len(levels) - 1))

    lane_boxes = {}
    x = 0
    for lane in lane_order:
        lane_boxes[lane] = {
            'x': x, 'y': 0,
            'width': lane_widths[lane], 'height': total_height
        }
        x += lane_widths[lane]

    node_boxes = {}
    y = header + padding
    for level in levels:
        for lane in lane_order:
            group = groups[level, lane]
            box = lane_boxes[lane]
            x = box['x'] + (box['width'] - group_width(group)) / 2
            for node in group:
                w, h = size(node)
                node_boxes[node] = {
                    'x': x,
                    'y': y + (row_heights[level] - h) / 2,
                    'width': w, 'height': h
                }
                x += w + horizontal_gap
        y += row_heights[level] + vertical_gap

    return node_boxes, lane_boxes


from itertools import combinations


def count_crossings(layer_orders, edges):
    """計算相鄰層級之間的成對邊交叉數。"""

    positions = {
        node: (layer, index)
        for layer, order in layer_orders.items()
        for index, node in enumerate(order)
    }

    by_layer = {}

    for source, target in edges:
        source_layer, source_pos = positions[source]
        target_layer, target_pos = positions[target]

        if target_layer == source_layer + 1:
            by_layer.setdefault(source_layer, []).append(
                (source_pos, target_pos)
            )

    crossings = 0

    for group in by_layer.values():
        for (x1, y1), (x2, y2) in combinations(group, 2):
            if (x1 - x2) * (y1 - y2) < 0:
                crossings += 1

    return crossings


def optimize_crossings(
    layers,
    edges,
    node_lanes,
    lane_order,
    sweeps=8
):
    """在固定泳道順序下最佳化每層節點的排列。"""

    lane_rank = {
        lane: index
        for index, lane in enumerate(lane_order)
    }

    orders = {}

    # 將節點依照層級分組
    for node, layer in layers.items():
        orders.setdefault(layer, []).append(node)

    # 初始排列遵守泳道順序
    for order in orders.values():
        order.sort(
            key=lambda node: lane_rank[node_lanes[node]]
        )

    initial_cost = count_crossings(orders, edges)

    best_orders = {
        layer: order.copy()
        for layer, order in orders.items()
    }

    best_cost = initial_cost

    levels = sorted(orders)

    incoming = {node: [] for node in layers}
    outgoing = {node: [] for node in layers}

    # 建立相鄰層級的連線資訊
    for source, target in edges:
        if layers[target] == layers[source] + 1:
            incoming[target].append(source)
            outgoing[source].append(target)

    def reorder(layer, reference_layer, neighbors):

        if reference_layer not in orders:
            return

        positions = {
            node: index
            for index, node in enumerate(
                orders[reference_layer]
            )
        }

        old_positions = {
            node: index
            for index, node in enumerate(orders[layer])
        }

        def sorting_key(node):
            connected = neighbors[node]

            if connected:
                barycenter = (
                    sum(positions[n] for n in connected)
                    / len(connected)
                )
            else:
                barycenter = old_positions[node]

            # 泳道順序優先，重心其次
            return (
                lane_rank[node_lanes[node]],
                barycenter,
                old_positions[node]
            )

        orders[layer].sort(key=sorting_key)

    # 反覆進行由上往下、由下往上的排序
    for _ in range(sweeps):

        # Downward sweep
        for layer in levels:
            reorder(layer, layer - 1, incoming)

        cost = count_crossings(orders, edges)

        if cost < best_cost:
            best_cost = cost
            best_orders = {
                layer: order.copy()
                for layer, order in orders.items()
            }

        # Upward sweep
        for layer in reversed(levels):
            reorder(layer, layer + 1, outgoing)

        cost = count_crossings(orders, edges)

        if cost < best_cost:
            best_cost = cost
            best_orders = {
                layer: order.copy()
                for layer, order in orders.items()
            }

        if best_cost == 0:
            break

    return best_orders, initial_cost, best_cost


if __name__ == "__main__":

    layers = {
        "A": 0,
        "B": 0,
        "C": 0,
        "D": 1,
        "E": 1,
        "F": 1
    }

    # Test 1: 單一泳道
    edges = [
        ("A", "F"),
        ("B", "E"),
        ("C", "D")
    ]

    node_lanes = {
        node: "L1" for node in layers
    }

    result, before, after = optimize_crossings(
        layers, edges, node_lanes, ["L1"]
    )

    print("=== Test 1: Single Lane ===")
    print("Original crossings:", before)
    print("Optimized crossings:", after)
    print("Optimized order:", result)

    assert before == 3
    assert after == 0

    # Test 2: 多泳道限制
    edges = [
        ("A", "E"),
        ("B", "D"),
        ("C", "F")
    ]

    node_lanes = {
        "A": "L1",
        "B": "L1",
        "C": "L2",
        "D": "L1",
        "E": "L1",
        "F": "L2"
    }

    result, before, after = optimize_crossings(
        layers, edges, node_lanes, ["L1", "L2"]
    )

    print("\n=== Test 2: Multiple Lanes ===")
    print("Original crossings:", before)
    print("Optimized crossings:", after)
    print("Optimized order:", result)

    assert before == 1
    assert after == 0

    # 確保泳道順序沒有被破壞
    for order in result.values():
        lane_positions = [
            ["L1", "L2"].index(node_lanes[node])
            for node in order
        ]

        assert lane_positions == sorted(lane_positions)

    print("\nAll tests passed!")

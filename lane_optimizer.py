
from itertools import permutations


def calculate_lane_cost(lane_order, node_lanes, edges):
    # 建立每條泳道的位置索引
    positions = {
        lane: index
        for index, lane in enumerate(lane_order)
    }

    cost = 0

    for source, target in edges:
        source_lane = node_lanes[source]
        target_lane = node_lanes[target]

        # 累加泳道之間的距離
        cost += abs(
            positions[source_lane]
            - positions[target_lane]
        )

    return cost


def optimize_lane_order(lanes, node_lanes, edges):
    best_order = list(lanes)

    best_cost = calculate_lane_cost(
        best_order, node_lanes, edges
    )

    # 少量泳道：窮舉搜尋
    if len(lanes) <= 7:

        for candidate in permutations(lanes):
            cost = calculate_lane_cost(
                candidate, node_lanes, edges
            )

            if cost < best_cost:
                best_order = list(candidate)
                best_cost = cost

    # 大量泳道：局部搜尋
    else:
        improved = True

        while improved:
            improved = False

            for i in range(len(best_order) - 1):
                candidate = best_order.copy()

                # 交換相鄰的兩條泳道
                candidate[i], candidate[i + 1] = (
                    candidate[i + 1],
                    candidate[i]
                )

                cost = calculate_lane_cost(
                    candidate, node_lanes, edges
                )

                if cost < best_cost:
                    best_order = candidate
                    best_cost = cost
                    improved = True

    return best_order, best_cost


if __name__ == "__main__":
    lanes = ["A", "C", "B", "D"]

    node_lanes = {
        "N1": "A",
        "N2": "B",
        "N3": "C",
        "N4": "D"
    }

    edges = [
        ("N1", "N2"),
        ("N2", "N3"),
        ("N3", "N4")
    ]

    original_cost = calculate_lane_cost(
        lanes, node_lanes, edges
    )

    best_order, best_cost = optimize_lane_order(
        lanes, node_lanes, edges
    )

    print("=== Swimlane Optimization ===")
    print("Original order:", lanes)
    print("Original cost:", original_cost)

    print("\nOptimized order:", best_order)
    print("Optimized cost:", best_cost)

    if original_cost > 0:
        improvement = (
            (original_cost - best_cost)
            / original_cost * 100
        )
        print(f"Improvement: {improvement:.2f}%")

    # 驗證此範例的最佳成本
    assert best_cost == 3

    # 確認沒有遺失或新增泳道
    assert sorted(best_order) == sorted(lanes)

    print("\nTest passed!")


from collections import deque


def assign_layers(nodes, edges):
    adjacency = {node: [] for node in nodes}
    in_degree = {node: 0 for node in nodes}
    layers = {node: 0 for node in nodes}

    for source, target in edges:
        adjacency[source].append(target)
        in_degree[target] += 1

    queue = deque(
        node for node in nodes
        if in_degree[node] == 0
    )

    processed = 0

    while queue:
        current = queue.popleft()
        processed += 1

        for target in adjacency[current]:
            layers[target] = max(
                layers[target],
                layers[current] + 1
            )

            in_degree[target] -= 1

            if in_degree[target] == 0:
                queue.append(target)

    if processed != len(nodes):
        raise ValueError("Graph contains a cycle")

    return layers


if __name__ == "__main__":
    nodes = ["A", "B", "C", "D", "E"]

    edges = [
        ("A", "B"),
        ("B", "C"),
        ("B", "D"),
        ("C", "E"),
        ("D", "E")
    ]

    result = assign_layers(nodes, edges)

    for node, layer in result.items():
        print(f"Node {node}: Layer {layer}")

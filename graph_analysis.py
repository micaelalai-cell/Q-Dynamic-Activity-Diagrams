
def separate_back_edges(nodes, edges):
    # 建立鄰接串列
    adjacency = {node: [] for node in nodes}

    for source, target in edges:
        adjacency[source].append(target)

    # 0 = White：尚未拜訪
    # 1 = Gray：正在搜尋
    # 2 = Black：搜尋完成
    color = {node: 0 for node in nodes}

    back_edges = set()

    def dfs(node):
        color[node] = 1

        for target in adjacency[node]:
            if color[target] == 0:
                dfs(target)

            elif color[target] == 1:
                # 發現回邊
                back_edges.add((node, target))

        color[node] = 2

    # 搜尋所有節點，包含不相連的圖形
    for node in nodes:
        if color[node] == 0:
            dfs(node)

    # 分離一般邊與回邊
    normal_edges = [
        edge for edge in edges
        if edge not in back_edges
    ]

    loop_edges = [
        edge for edge in edges
        if edge in back_edges
    ]

    return normal_edges, loop_edges


if __name__ == "__main__":
    nodes = ["A", "B", "C", "D", "E"]

    edges = [
        ("A", "B"),
        ("B", "C"),
        ("B", "D"),
        ("C", "E"),
        ("D", "E"),
        ("E", "B")
    ]

    normal, loops = separate_back_edges(nodes, edges)

    print("Normal edges:")
    for edge in normal:
        print(edge)

    print("\nBack edges:")
    for edge in loops:
        print(edge)

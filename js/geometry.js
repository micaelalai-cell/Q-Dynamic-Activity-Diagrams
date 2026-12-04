
class Geometry {

    static samePoint(a, b) {
        return Math.abs(a.x - b.x) < 1e-6 &&
               Math.abs(a.y - b.y) < 1e-6;
    }

    static segmentDirection(a, b) {

        if (Math.abs(a.x - b.x) < 1e-6) {
            return "vertical";
        }

        if (Math.abs(a.y - b.y) < 1e-6) {
            return "horizontal";
        }

        return "diagonal";
    }

    // 取得完整箭頭路徑
    static getEdgePoints(edge) {

        return [
            { ...edge.sourcePort },

            ...(edge.waypoints ?? [])
                .map(p => ({ ...p })),

            { ...edge.targetPort }
        ];
    }

    // 將斜線修正為正交路徑
    static normalizePath(points) {

        const result = [];

        for (const point of points) {

            const current = { ...point };

            const previous = result.at(-1);

            if (
                previous &&
                this.samePoint(previous, current)
            ) {
                continue;
            }

            if (
                previous &&
                this.segmentDirection(
                    previous,
                    current
                ) === "diagonal"
            ) {

                result.push({
                    x: current.x,
                    y: previous.y
                });
            }

            result.push(current);
        }

        return result;
    }

    // 移除重複點及不必要的共線轉折點
    static simplifyPath(points) {

        const result = [];

        for (const point of points) {

            const p = { ...point };

            if (
                result.length &&
                this.samePoint(result.at(-1), p)
            ) {
                continue;
            }

            result.push(p);

            while (result.length >= 3) {

                const a = result.at(-3);
                const b = result.at(-2);
                const c = result.at(-1);

                const d1 = this.segmentDirection(a, b);
                const d2 = this.segmentDirection(b, c);

                const dot =
                    (b.x - a.x) * (c.x - b.x) +
                    (b.y - a.y) * (c.y - b.y);

                if (
                    d1 === d2 &&
                    d1 !== "diagonal" &&
                    dot >= 0
                ) {

                    result.splice(
                        result.length - 2,
                        1
                    );

                } else {

                    break;
                }
            }
        }

        return result;
    }

    // 更新節點移動後的箭頭
    static updateEdgePath(
        edge,
        originalEdge,
        nodeId,
        dx,
        dy
    ) {

        const sourcePort = {
            ...originalEdge.sourcePort
        };

        const targetPort = {
            ...originalEdge.targetPort
        };

        const waypoints =
            (originalEdge.waypoints ?? [])
                .map(p => ({ ...p }));

        const sourceMoved =
            edge.source === nodeId;

        const targetMoved =
            edge.target === nodeId;

        if (sourceMoved) {

            sourcePort.x += dx;
            sourcePort.y += dy;
        }

        if (targetMoved) {

            targetPort.x += dx;
            targetPort.y += dy;
        }

        // 自我迴圈
        if (sourceMoved && targetMoved) {

            for (const point of waypoints) {

                point.x += dx;
                point.y += dy;
            }
        }

        else if (waypoints.length >= 2) {

            if (sourceMoved) {

                const direction =
                    this.segmentDirection(
                        originalEdge.sourcePort,
                        originalEdge.waypoints[0]
                    );

                if (direction === "vertical") {

                    waypoints[0].x = sourcePort.x;

                } else {

                    waypoints[0].y = sourcePort.y;
                }
            }

            if (targetMoved) {

                const last = waypoints.length - 1;

                const direction =
                    this.segmentDirection(
                        originalEdge.waypoints[last],
                        originalEdge.targetPort
                    );

                if (direction === "vertical") {

                    waypoints[last].x = targetPort.x;

                } else {

                    waypoints[last].y = targetPort.y;
                }
            }
        }

        const points = this.simplifyPath(
            this.normalizePath([
                sourcePort,
                ...waypoints,
                targetPort
            ])
        );

        edge.sourcePort = sourcePort;

        edge.targetPort = targetPort;

        edge.waypoints = points.slice(1, -1);
    }

    // 節點拖曳
    static moveNode(
        data,
        nodeId,
        newX,
        newY,
        baseline = data
    ) {

        const node = data.nodes.find(
            n => n.id === nodeId
        );

        const originalNode = baseline.nodes.find(
            n => n.id === nodeId
        );

        if (!node || !originalNode) {
            return false;
        }

        if (node.x === newX && node.y === newY) {
            return false;
        }

        const dx = newX - originalNode.x;
        const dy = newY - originalNode.y;

        const originalEdges = new Map(

            baseline.edges.map(edge => [

                edge.id,

                structuredClone(edge)

            ])
        );

        // 在副本上嘗試更新，成功後才提交
        const candidate = structuredClone(data);

        const candidateNode = candidate.nodes.find(
            n => n.id === nodeId
        );

        candidateNode.x = newX;
        candidateNode.y = newY;

        for (const edge of candidate.edges) {

            if (
                edge.source === nodeId ||
                edge.target === nodeId
            ) {

                this.updateEdgePath(
                    edge,
                    originalEdges.get(edge.id),
                    nodeId,
                    dx,
                    dy
                );

                const repaired = LocalRouting.repair(
                    edge,
                    candidate.nodes
                );

                if (!repaired) {

                    console.warn(
                        `Unable to repair edge ${edge.id}`
                    );

                    return false;
                }
            }
        }

        node.x = newX;
        node.y = newY;

        for (const edge of data.edges) {

            if (
                edge.source === nodeId ||
                edge.target === nodeId
            ) {

                const updated = candidate.edges.find(
                    e => e.id === edge.id
                );

                edge.sourcePort = updated.sourcePort;
                edge.targetPort = updated.targetPort;
                edge.waypoints = updated.waypoints;
            }
        }

        data.layoutStatus = "manual";

        delete data.layoutMetrics;

        return true;
    }

    // 轉折點拖曳
    static moveWaypoint(edge, index, x, y) {

        const points = this.getEdgePoints(edge);

        const i = index + 1;

        if (
            i <= 0 ||
            i >= points.length - 1
        ) {
            return edge.waypoints ?? [];
        }

        const previous = points[i - 1];
        const current = points[i];
        const next = points[i + 1];

        const previousDirection =
            this.segmentDirection(previous, current);

        const nextDirection =
            this.segmentDirection(current, next);

        current.x = x;
        current.y = y;

        // 保留起始端點
        if (i === 1) {

            if (previousDirection === "vertical") {

                current.x = previous.x;

            } else {

                current.y = previous.y;
            }
        }

        // 更新相鄰轉折點
        else {

            if (previousDirection === "vertical") {

                previous.x = current.x;

            } else {

                previous.y = current.y;
            }
        }

        // 保留目標端點
        if (i === points.length - 2) {

            if (nextDirection === "vertical") {

                current.x = next.x;

            } else {

                current.y = next.y;
            }
        }

        else {

            if (nextDirection === "vertical") {

                next.x = current.x;

            } else {

                next.y = current.y;
            }
        }

        return this.simplifyPath(
            this.normalizePath(points)
        ).slice(1, -1);
    }

    // 線段拖曳
    static moveEdgeSegment(
        edge,
        index,
        dx,
        dy
    ) {

        const points = this.getEdgePoints(edge);

        // 不直接移動固定端點
        if (
            index < 1 ||
            index >= points.length - 2
        ) {
            return edge.waypoints ?? [];
        }

        const a = points[index];
        const b = points[index + 1];

        const direction =
            this.segmentDirection(a, b);

        // 水平線段：上下移動
        if (direction === "horizontal") {

            a.y += dy;
            b.y += dy;
        }

        // 垂直線段：左右移動
        else if (direction === "vertical") {

            a.x += dx;
            b.x += dx;
        }

        else {

            return edge.waypoints ?? [];
        }

        return this.simplifyPath(
            this.normalizePath(points)
        ).slice(1, -1);
    }
}

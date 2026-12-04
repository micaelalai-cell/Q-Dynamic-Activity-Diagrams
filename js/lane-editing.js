
class LaneEditing {

    constructor(svg, renderer, getData) {
        this.svg = svg;
        this.renderer = renderer;
        this.getData = getData;
        this.dragging = null;

        // 使用捕獲階段，避免與節點及箭頭操作衝突
        svg.addEventListener(
            "pointerdown",
            event => this.onPointerDown(event),
            true
        );

        svg.addEventListener(
            "pointermove",
            event => this.onPointerMove(event),
            true
        );

        svg.addEventListener(
            "pointerup",
            event => this.onPointerUp(event),
            true
        );

        svg.addEventListener(
            "pointercancel",
            event => this.cancelDrag(event),
            true
        );

        svg.addEventListener(
            "lostpointercapture",
            event => this.cancelDrag(event),
            true
        );
    }

    // 顯示操作狀態
    setStatus(message) {
        document.getElementById("status").textContent =
            message;
    }

    // 將瀏覽器座標轉換成 SVG 座標
    getSVGPoint(event) {
        const point = this.svg.createSVGPoint();

        point.x = event.clientX;
        point.y = event.clientY;

        return point.matrixTransform(
            this.svg.getScreenCTM().inverse()
        );
    }

    // ==========================================
    // 泳道重新排列
    // ==========================================

    static reorderSwimlanes(data, orderedIds) {

        const originalLanes = data.lanes;
        const laneMap = new Map(
            originalLanes.map(lane => [lane.id, lane])
        );

        // 檢查泳道 ID 是否完整且沒有重複
        if (
            orderedIds.length !== originalLanes.length ||
            new Set(orderedIds).size !== orderedIds.length ||
            orderedIds.some(id => !laneMap.has(id))
        ) {
            return false;
        }

        if (originalLanes.length === 0) {
            return false;
        }

        const currentOrder = [...originalLanes]
            .sort((a, b) => a.order - b.order)
            .map(lane => lane.id);

        if (
            JSON.stringify(currentOrder) ===
            JSON.stringify(orderedIds)
        ) {
            return true;
        }

        // 在副本上執行修改
        const candidate = structuredClone(data);

        const candidateLaneMap = new Map(
            candidate.lanes.map(lane => [lane.id, lane])
        );

        // 記錄每個泳道的水平位移量
        const laneOffsets = new Map();

        let currentX = Math.min(
            ...originalLanes.map(lane => lane.x)
        );

        // 更新泳道位置及 order
        const reorderedLanes = orderedIds.map(
            (id, index) => {

                const lane = candidateLaneMap.get(id);

                const dx = currentX - lane.x;

                laneOffsets.set(id, dx);

                lane.x = currentX;
                lane.order = index;

                currentX += lane.width;

                return lane;
            }
        );

        candidate.lanes = reorderedLanes;

        // ==========================================
        // 更新泳道內部節點
        // ==========================================

        const nodeOffsets = new Map();

        for (const node of candidate.nodes) {

            const dx =
                laneOffsets.get(node.laneId) ?? 0;

            node.x += dx;

            nodeOffsets.set(node.id, dx);

            // 保留原本的 laneId
        }

        // ==========================================
        // 更新箭頭路徑
        // ==========================================

        for (const edge of candidate.edges) {

            const sourceDx =
                nodeOffsets.get(edge.source) ?? 0;

            const targetDx =
                nodeOffsets.get(edge.target) ?? 0;

            if (sourceDx === 0 && targetDx === 0) {
                continue;
            }

            const originalEdge = structuredClone(edge);

            // 更新箭頭的絕對端點座標
            edge.sourcePort.x += sourceDx;
            edge.targetPort.x += targetDx;

            const waypoints =
                (edge.waypoints ?? [])
                    .map(point => ({ ...point }));

            // ----------------------------------
            // 情況一：兩個端點位移相同
            // ----------------------------------

            if (sourceDx === targetDx) {

                for (const point of waypoints) {
                    point.x += sourceDx;
                }
            }

            // ----------------------------------
            // 情況二：跨泳道箭頭
            // ----------------------------------

            else {

                if (waypoints.length >= 2) {

                    const firstDirection =
                        Geometry.segmentDirection(
                            originalEdge.sourcePort,
                            originalEdge.waypoints[0]
                        );

                    const lastIndex =
                        waypoints.length - 1;

                    const lastDirection =
                        Geometry.segmentDirection(
                            originalEdge.waypoints[lastIndex],
                            originalEdge.targetPort
                        );

                    // 維持起始端點附近的垂直線段
                    if (firstDirection === "vertical") {

                        waypoints[0].x =
                            edge.sourcePort.x;
                    }

                    // 維持目標端點附近的垂直線段
                    if (lastDirection === "vertical") {

                        waypoints[lastIndex].x =
                            edge.targetPort.x;
                    }
                }
            }

            // 修正斜線並簡化路徑
            const points = Geometry.simplifyPath(
                Geometry.normalizePath([
                    edge.sourcePort,
                    ...waypoints,
                    edge.targetPort
                ])
            );

            edge.waypoints = points.slice(1, -1);

            // 檢查是否穿越自身起始或目標節點
            const repaired = LocalRouting.repair(
                edge,
                candidate.nodes
            );

            if (!repaired) {

                console.warn(
                    `Cannot reorder lanes: edge ${edge.id}`
                );

                return false;
            }
        }

        // 更新畫布大小
        if (!this.updateCanvas(candidate)) {
            return false;
        }

        // ==========================================
        // 提交修改後的資料
        // ==========================================

        data.lanes = candidate.lanes;
        data.nodes = candidate.nodes;
        data.edges = candidate.edges;
        data.layoutInfo = candidate.layoutInfo;

        data.layoutStatus = "manual";

        delete data.layoutMetrics;

        return true;
    }

    // ==========================================
    // 更新畫布尺寸
    // ==========================================

    static updateCanvas(data) {

        let maxX = data.layoutInfo.canvas.width;
        let maxY = data.layoutInfo.canvas.height;

        for (const lane of data.lanes) {

            maxX = Math.max(
                maxX,
                lane.x + lane.width + 20
            );

            maxY = Math.max(
                maxY,
                lane.y + lane.height + 20
            );
        }

        for (const node of data.nodes) {

            maxX = Math.max(
                maxX,
                node.x + node.width + 20
            );

            maxY = Math.max(
                maxY,
                node.y + node.height + 20
            );
        }

        for (const edge of data.edges) {

            const points =
                Geometry.getEdgePoints(edge);

            for (const point of points) {

                // 現有 Renderer 使用左上角原點，
                // 暫時拒絕超出負座標的路徑。
                if (point.x < 0 || point.y < 0) {
                    return false;
                }

                maxX = Math.max(maxX, point.x + 20);
                maxY = Math.max(maxY, point.y + 20);
            }
        }

        data.layoutInfo.canvas.width =
            Math.ceil(maxX);

        data.layoutInfo.canvas.height =
            Math.ceil(maxY);

        return true;
    }

    // ==========================================
    // 滑鼠操作
    // ==========================================

    onPointerDown(event) {

        if (
            event.button !== 0 ||
            this.dragging
        ) {
            return;
        }

        // 只有泳道標題可以啟動泳道拖曳
        const header = event.target.closest(
            ".lane-header, .lane-label"
        );

        if (!header) {
            return;
        }

        const group = header.closest(
            "[data-lane-id]"
        );

        if (!group) {
            return;
        }

        const data = this.getData();

        if (!data || data.lanes.length < 2) {
            return;
        }

        const laneId = group.dataset.laneId;

        const lane = data.lanes.find(
            item => item.id === laneId
        );

        if (!lane) {
            return;
        }

        const point = this.getSVGPoint(event);

        this.dragging = {
            laneId,
            pointerId: event.pointerId,
            startX: point.x,
            targetLaneId: laneId
        };

        this.renderer.selectedEdgeId = null;
        this.renderer.render(data);

        this.svg.setPointerCapture(
            event.pointerId
        );

        this.highlightLane(laneId, "dragging-lane");

        this.setStatus(
            `Moving lane: ${laneId}`
        );

        event.preventDefault();
        event.stopImmediatePropagation();
    }

    onPointerMove(event) {

        if (
            !this.dragging ||
            event.pointerId !== this.dragging.pointerId
        ) {
            return;
        }

        event.stopImmediatePropagation();

        const data = this.getData();

        if (!data) {
            return;
        }

        const point = this.getSVGPoint(event);

        const orderedLanes = [...data.lanes]
            .sort((a, b) => a.order - b.order);

        // 找出滑鼠目前所在的泳道
        let target = orderedLanes.find(
            lane =>
                point.x >= lane.x &&
                point.x < lane.x + lane.width
        );

        // 超出最左或最右泳道時，
        // 使用邊界的泳道作為目標
        if (!target) {

            target =
                point.x < orderedLanes[0].x
                    ? orderedLanes[0]
                    : orderedLanes.at(-1);
        }

        this.dragging.targetLaneId = target.id;

        this.clearHighlights();

        this.highlightLane(
            this.dragging.laneId,
            "dragging-lane"
        );

        this.highlightLane(
            target.id,
            "drop-target-lane"
        );

        this.setStatus(
            `Moving ${this.dragging.laneId}` +
            ` to ${target.id}`
        );
    }

    onPointerUp(event) {

        if (
            !this.dragging ||
            event.pointerId !== this.dragging.pointerId
        ) {
            return;
        }

        event.stopImmediatePropagation();

        const data = this.getData();

        const point = this.getSVGPoint(event);

        const {
            laneId,
            targetLaneId,
            startX
        } = this.dragging;

        this.dragging = null;

        if (
            this.svg.hasPointerCapture(
                event.pointerId
            )
        ) {
            this.svg.releasePointerCapture(
                event.pointerId
            );
        }

        this.clearHighlights();

        if (!data) {
            return;
        }

        // 避免單純點擊標題就重新排列
        if (
            Math.abs(point.x - startX) < 5 ||
            laneId === targetLaneId
        ) {

            this.setStatus("Lane order unchanged");

            return;
        }

        const orderedIds = [...data.lanes]
            .sort((a, b) => a.order - b.order)
            .map(lane => lane.id);

        const fromIndex =
            orderedIds.indexOf(laneId);

        const toIndex =
            orderedIds.indexOf(targetLaneId);

        if (fromIndex < 0 || toIndex < 0) {
            return;
        }

        // 移除原位置
        orderedIds.splice(fromIndex, 1);

        // 插入目標位置
        orderedIds.splice(toIndex, 0, laneId);

        const success =
            LaneEditing.reorderSwimlanes(
                data,
                orderedIds
            );

        if (!success) {

            this.setStatus(
                "Unable to reorder lanes safely"
            );

            return;
        }

        this.renderer.render(data);

        this.setStatus(
            `Lane order: ${orderedIds.join(" → ")}`
        );
    }

    // 標示泳道
    highlightLane(id, className) {

        const groups = this.svg.querySelectorAll(
            "[data-lane-id]"
        );

        for (const group of groups) {

            if (group.dataset.laneId === id) {

                group.classList.add(className);
            }
        }
    }

    // 清除標示
    clearHighlights() {

        const groups = this.svg.querySelectorAll(
            "[data-lane-id]"
        );

        for (const group of groups) {

            group.classList.remove(
                "dragging-lane",
                "drop-target-lane"
            );
        }
    }

    // 取消拖曳
    cancelDrag(event) {

        if (
            !this.dragging ||
            event.pointerId !== this.dragging.pointerId
        ) {
            return;
        }

        this.dragging = null;

        this.clearHighlights();

        if (
            this.svg.hasPointerCapture(
                event.pointerId
            )
        ) {
            this.svg.releasePointerCapture(
                event.pointerId
            );
        }

        this.setStatus("Lane dragging cancelled");
    }
}

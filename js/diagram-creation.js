
class DiagramCreation {

    constructor(svg, renderer, getData) {
        this.svg = svg;
        this.renderer = renderer;
        this.getData = getData;

        this.mode = null;
        this.sourceId = null;

        this.dialog = document.getElementById(
            "node-dialog"
        );

        document.getElementById("add-node-button")
            .addEventListener("click", () => {
                this.openNodeDialog();
            });

        document.getElementById("add-edge-button")
            .addEventListener("click", () => {
                this.startEdgeCreation();
            });

        document.getElementById("cancel-button")
            .addEventListener("click", () => {
                this.cancel();
            });

        document.getElementById("close-node-dialog")
            .addEventListener("click", () => {
                this.dialog.close();
            });

        document.getElementById("node-form")
            .addEventListener("submit", event => {
                event.preventDefault();
                this.submitNode();
            });

        // 優先處理新增連線事件，
        // 避免同時觸發節點拖曳。
        svg.addEventListener(
            "pointerdown",
            event => this.onPointerDown(event),
            true
        );

        document.addEventListener("keydown", event => {
            if (
                event.key === "Escape" &&
                this.mode === "edge"
            ) {
                this.cancel();
            }
        });
    }

    setStatus(message) {
        document.getElementById("status")
            .textContent = message;
    }

    // 產生唯一且穩定的 ID
    static generateId(prefix, records) {

        const existingIds = new Set(
            records.map(record => record.id)
        );

        let index = 1;
        let id;

        do {
            id = `${prefix}_${index}`;
            index++;
        } while (existingIds.has(id));

        return id;
    }

    // 檢查矩形是否重疊
    static rectanglesOverlap(a, b, gap = 8) {

        return (
            a.x < b.x + b.width + gap &&
            a.x + a.width + gap > b.x &&
            a.y < b.y + b.height + gap &&
            a.y + a.height + gap > b.y
        );
    }

    // 尋找泳道內可放置節點的空間
    static findNodePosition(data, lane, width, height) {

        const margin = 8;

        const minX = lane
            ? lane.x + margin
            : margin;

        const minY = lane
            ? lane.y + 35 + margin
            : margin;

        const maxX = lane
            ? lane.x + lane.width - width - margin
            : data.layoutInfo.canvas.width - width - margin;

        const maxY = lane
            ? lane.y + lane.height - height - margin
            : data.layoutInfo.canvas.height - height - margin;

        const step = 10;

        for (let y = minY; y <= maxY; y += step) {

            for (let x = minX; x <= maxX; x += step) {

                const candidate = {
                    x,
                    y,
                    width,
                    height
                };

                const overlap = data.nodes.some(node =>
                    this.rectanglesOverlap(candidate, node)
                );

                if (!overlap) {
                    return { x, y };
                }
            }
        }

        return null;
    }

    // 顯示新增節點視窗
    openNodeDialog() {

        const data = this.getData();

        if (!data) {
            this.setStatus("Load a diagram first");
            return;
        }

        this.cancel(false);

        const laneSelect =
            document.getElementById("node-lane");

        laneSelect.replaceChildren();

        if (data.lanes.length === 0) {

            const option =
                document.createElement("option");

            option.value = "";
            option.textContent = "No swimlane";

            laneSelect.appendChild(option);

        } else {

            const lanes = [...data.lanes].sort(
                (a, b) => a.order - b.order
            );

            for (const lane of lanes) {

                const option =
                    document.createElement("option");

                option.value = lane.id;

                option.textContent =
                    lane.label ?? lane.id;

                laneSelect.appendChild(option);
            }
        }

        document.getElementById("node-label").value = "";

        document.getElementById("node-type").value =
            "action";

        document.getElementById("node-error")
            .textContent = "";

        this.dialog.showModal();
    }

    // 取得表單資料
    submitNode() {

        const label = document.getElementById(
            "node-label"
        ).value.trim();

        const type = document.getElementById(
            "node-type"
        ).value;

        const laneId = document.getElementById(
            "node-lane"
        ).value || null;

        const result = this.addNode({
            label,
            type,
            laneId
        });

        if (!result.ok) {

            document.getElementById("node-error")
                .textContent = result.message;

            return;
        }

        this.dialog.close();

        this.setStatus(
            `Added node: ${result.id}`
        );
    }

    // 新增節點至 Diagram Model
    addNode(nodeData) {

        const data = this.getData();

        if (!data) {
            return {
                ok: false,
                message: "No diagram loaded"
            };
        }

        const lane = data.lanes.find(
            item => item.id === nodeData.laneId
        );

        if (data.lanes.length && !lane) {
            return {
                ok: false,
                message: "Invalid swimlane"
            };
        }

        const width = 100;
        const height = 40;

        const position =
            DiagramCreation.findNodePosition(
                data,
                lane,
                width,
                height
            );

        if (!position) {
            return {
                ok: false,
                message: "No available space in this lane"
            };
        }

        const id = DiagramCreation.generateId(
            "node",
            data.nodes
        );

        const node = {
            id,
            type: nodeData.type || "action",
            label: nodeData.label || id,
            laneId: lane ? lane.id : null,
            x: position.x,
            y: position.y,
            width,
            height
        };

        const candidate = structuredClone(data);

        candidate.nodes.push(node);

        if (!LaneEditing.updateCanvas(candidate)) {
            return {
                ok: false,
                message: "Invalid canvas bounds"
            };
        }

        data.nodes = candidate.nodes;
        data.layoutInfo = candidate.layoutInfo;

        data.layoutStatus = "manual";

        delete data.layoutMetrics;

        this.renderer.selectedEdgeId = null;
        this.renderer.render(data);

        return {
            ok: true,
            id
        };
    }

    // 開始新增連線模式
    startEdgeCreation() {

        const data = this.getData();

        if (!data || data.nodes.length === 0) {
            this.setStatus("No nodes available");
            return;
        }

        this.cancel(false);

        this.mode = "edge";
        this.sourceId = null;

        this.renderer.selectedEdgeId = null;
        this.renderer.render(data);

        this.setStatus("Select source node");
    }

    // 選取起始及目標節點
    onPointerDown(event) {

        if (
            this.mode !== "edge" ||
            event.button !== 0
        ) {
            return;
        }

        // 新增連線模式下，停止其他拖曳事件
        event.preventDefault();
        event.stopImmediatePropagation();

        const group = event.target.closest(
            "[data-node-id]"
        );

        if (!group) {
            this.setStatus(
                this.sourceId
                    ? "Select target node"
                    : "Select source node"
            );
            return;
        }

        const nodeId = group.dataset.nodeId;

        if (this.sourceId === null) {

            this.sourceId = nodeId;

            this.setStatus(
                `Source: ${nodeId} | Select target node`
            );

            return;
        }

        const result = this.addEdge(
            this.sourceId,
            nodeId
        );

        if (!result.ok) {
            this.setStatus(result.message);
            return;
        }

        this.mode = null;
        this.sourceId = null;

        this.setStatus(
            `Added edge: ${result.id}`
        );
    }

    // 取得節點四個邊界的候選連接點
    static getPorts(node) {

        return {
            top: {
                x: node.x + node.width / 2,
                y: node.y
            },

            bottom: {
                x: node.x + node.width / 2,
                y: node.y + node.height
            },

            left: {
                x: node.x,
                y: node.y + node.height / 2
            },

            right: {
                x: node.x + node.width,
                y: node.y + node.height / 2
            }
        };
    }

    // 計算箭頭總長度
    static pathLength(edge) {

        const points = Geometry.getEdgePoints(edge);

        let length = 0;

        for (let i = 1; i < points.length; i++) {

            length += Math.abs(
                points[i].x - points[i - 1].x
            );

            length += Math.abs(
                points[i].y - points[i - 1].y
            );
        }

        return length;
    }

    // 檢查箭頭線段是否穿越矩形內部
    static segmentHitsNode(a, b, node) {

        const eps = 1e-6;

        if (Math.abs(a.x - b.x) < eps) {

            return (
                a.x > node.x + eps &&
                a.x < node.x + node.width - eps &&
                Math.max(a.y, b.y) > node.y + eps &&
                Math.min(a.y, b.y) <
                    node.y + node.height - eps
            );
        }

        if (Math.abs(a.y - b.y) < eps) {

            return (
                a.y > node.y + eps &&
                a.y < node.y + node.height - eps &&
                Math.max(a.x, b.x) > node.x + eps &&
                Math.min(a.x, b.x) <
                    node.x + node.width - eps
            );
        }

        return true;
    }

    // 計算穿越非端點節點的次數
    static countObstacles(edge, nodes) {

        const points = Geometry.getEdgePoints(edge);

        let count = 0;

        for (const node of nodes) {

            if (
                node.id === edge.source ||
                node.id === edge.target
            ) {
                continue;
            }

            for (let i = 1; i < points.length; i++) {

                if (
                    this.segmentHitsNode(
                        points[i - 1],
                        points[i],
                        node
                    )
                ) {
                    count++;
                    break;
                }
            }
        }

        return count;
    }

    // 建立基本正交箭頭
    static createEdgeRoute(data, source, target, id) {

        const sourcePorts = this.getPorts(source);
        const targetPorts = this.getPorts(target);

        const candidates = [];

        const portPairs = [
            ["bottom", "top"],
            ["right", "left"],
            ["left", "right"],
            ["top", "bottom"],
            ["right", "top"],
            ["bottom", "left"],
            ["left", "top"],
            ["bottom", "right"],
            ["top", "right"],
            ["top", "left"],
            ["right", "bottom"],
            ["left", "bottom"],
            ["right", "right"],
            ["left", "left"],
            ["top", "top"],
            ["bottom", "bottom"]
        ];

        for (const [sourceSide, targetSide] of portPairs) {

            const sourcePort = {
                ...sourcePorts[sourceSide]
            };

            const targetPort = {
                ...targetPorts[targetSide]
            };

            // 自我迴圈不能使用同一個連接點
            if (
                source.id === target.id &&
                Geometry.samePoint(sourcePort, targetPort)
            ) {
                continue;
            }

            const edge = {
                id,
                source: source.id,
                target: target.id,
                sourcePort,
                targetPort,
                waypoints: [],
                isBackEdge: false
            };

            const success = LocalRouting.repair(
                edge,
                data.nodes
            );

            if (!success) {
                continue;
            }

            const points = Geometry.simplifyPath(
                Geometry.getEdgePoints(edge)
            );

            edge.waypoints = points.slice(1, -1);

            // 目前畫布原點固定為 (0, 0)
            if (
                points.some(p => p.x < 0 || p.y < 0)
            ) {
                continue;
            }

            const obstacles = this.countObstacles(
                edge,
                data.nodes
            );

            // 不接受穿越其他節點的候選路徑
            if (obstacles > 0) {
                continue;
            }

            const cost =
                this.pathLength(edge) +
                edge.waypoints.length * 10;

            candidates.push({
                edge,
                cost
            });
        }

        candidates.sort(
            (a, b) => a.cost - b.cost
        );

        return candidates.length
            ? candidates[0].edge
            : null;
    }

    // 新增箭頭至 Diagram Model
    addEdge(sourceId, targetId) {

        const data = this.getData();

        if (!data) {
            return {
                ok: false,
                message: "No diagram loaded"
            };
        }

        const source = data.nodes.find(
            node => node.id === sourceId
        );

        const target = data.nodes.find(
            node => node.id === targetId
        );

        if (!source || !target) {
            return {
                ok: false,
                message: "Invalid source or target node"
            };
        }

        const id = DiagramCreation.generateId(
            "edge",
            data.edges
        );

        const edge = DiagramCreation.createEdgeRoute(
            data,
            source,
            target,
            id
        );

        if (!edge) {
            return {
                ok: false,
                message:
                    "No valid route found. Move nodes or select another target."
            };
        }

        const candidate = structuredClone(data);

        candidate.edges.push(edge);

        if (!LaneEditing.updateCanvas(candidate)) {
            return {
                ok: false,
                message: "Invalid canvas bounds"
            };
        }

        data.edges = candidate.edges;
        data.layoutInfo = candidate.layoutInfo;

        data.layoutStatus = "manual";

        delete data.layoutMetrics;

        this.renderer.selectedEdgeId = id;

        this.renderer.render(data);

        return {
            ok: true,
            id
        };
    }

    // 取消新增操作
    cancel(showMessage = true) {

        this.mode = null;
        this.sourceId = null;

        if (this.dialog.open) {
            this.dialog.close();
        }

        if (showMessage) {
            this.setStatus("Ready");
        }
    }
}

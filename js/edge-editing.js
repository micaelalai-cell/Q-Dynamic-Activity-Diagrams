
class EdgeEditing {

    constructor(svg, renderer, getData) {

        this.svg = svg;

        this.renderer = renderer;

        this.getData = getData;

        this.dragging = null;

        svg.addEventListener(
            "pointerdown",
            event => this.onPointerDown(event)
        );

        svg.addEventListener(
            "pointermove",
            event => this.onPointerMove(event)
        );

        svg.addEventListener(
            "pointerup",
            event => this.onPointerUp(event)
        );

        svg.addEventListener(
            "pointercancel",
            event => this.onPointerUp(event)
        );

        svg.addEventListener(
            "lostpointercapture",
            event => {

                if (
                    this.dragging &&
                    this.dragging.pointerId ===
                        event.pointerId
                ) {

                    this.dragging = null;
                }
            }
        );
    }

    getSVGPoint(event) {

        const point = this.svg.createSVGPoint();

        point.x = event.clientX;

        point.y = event.clientY;

        return point.matrixTransform(
            this.svg.getScreenCTM().inverse()
        );
    }

    setStatus(message) {

        document.getElementById(
            "status"
        ).textContent = message;
    }

    // 開始操作
    onPointerDown(event) {

        if (
            event.button !== 0 ||
            this.dragging
        ) {
            return;
        }

        const data = this.getData();

        if (!data) {
            return;
        }

        const point =
            this.getSVGPoint(event);

        // ============================
        // Waypoint Dragging
        // ============================

        const waypointHandle =
            event.target.closest(
                "[data-waypoint-index]"
            );

        if (waypointHandle) {

            const edgeId =
                waypointHandle.dataset.edgeId;

            const index = Number(
                waypointHandle.dataset.waypointIndex
            );

            const edge = data.edges.find(
                e => e.id === edgeId
            );

            if (
                !edge ||
                !edge.waypoints[index]
            ) {
                return;
            }

            this.dragging = {

                type: "waypoint",

                edgeId,

                index,

                pointerId: event.pointerId,

                offsetX:
                    point.x -
                    edge.waypoints[index].x,

                offsetY:
                    point.y -
                    edge.waypoints[index].y,

                baseline: structuredClone(edge)
            };

            this.svg.setPointerCapture(
                event.pointerId
            );

            event.preventDefault();

            return;
        }

        // ============================
        // Segment Dragging
        // ============================

        const segmentHandle =
            event.target.closest(
                "[data-segment-index]"
            );

        if (segmentHandle) {

            const edgeId =
                segmentHandle.dataset.edgeId;

            const index = Number(
                segmentHandle.dataset.segmentIndex
            );

            const edge = data.edges.find(
                e => e.id === edgeId
            );

            if (!edge) {
                return;
            }

            const points =
                Geometry.getEdgePoints(edge);

            if (
                index < 1 ||
                index >= points.length - 2
            ) {
                return;
            }

            this.dragging = {

                type: "segment",

                edgeId,

                index,

                pointerId: event.pointerId,

                startX: point.x,

                startY: point.y,

                baseline: structuredClone(edge)
            };

            this.svg.setPointerCapture(
                event.pointerId
            );

            event.preventDefault();

            return;
        }

        // ============================
        // Node Dragging
        // ============================

        if (
            event.target.closest("[data-node-id]")
        ) {
            return;
        }

        // ============================
        // Edge Selection
        // ============================

        const edgeElement =
            event.target.closest("[data-edge-id]");

        this.renderer.selectedEdgeId = edgeElement

            ? edgeElement.dataset.edgeId

            : null;

        this.renderer.render(data);

        if (edgeElement) {

            this.setStatus(
                `Selected edge: ` +
                this.renderer.selectedEdgeId
            );

        } else {

            this.setStatus("Ready");
        }
    }

    // 拖曳過程
    onPointerMove(event) {

        if (
            !this.dragging ||
            event.pointerId !==
                this.dragging.pointerId
        ) {
            return;
        }

        const data = this.getData();

        if (!data) {
            return;
        }

        const edge = data.edges.find(
            e => e.id === this.dragging.edgeId
        );

        if (!edge) {
            return;
        }

        const point =
            this.getSVGPoint(event);

        // 使用起始快照避免累積誤差
        const candidate = structuredClone(
            this.dragging.baseline
        );

        // ============================
        // Waypoint Editing
        // ============================

        if (
            this.dragging.type === "waypoint"
        ) {

            const newX =
                point.x -
                this.dragging.offsetX;

            const newY =
                point.y -
                this.dragging.offsetY;

            candidate.waypoints =
                Geometry.moveWaypoint(

                    candidate,

                    this.dragging.index,

                    newX,

                    newY
                );
        }

        // ============================
        // Segment Editing
        // ============================

        else if (
            this.dragging.type === "segment"
        ) {

            const dx =
                point.x -
                this.dragging.startX;

            const dy =
                point.y -
                this.dragging.startY;

            candidate.waypoints =
                Geometry.moveEdgeSegment(

                    candidate,

                    this.dragging.index,

                    dx,

                    dy
                );
        }

        // ============================
        // Path Validation
        // ============================

        const checked =
            structuredClone(candidate);

        const valid = LocalRouting.repair(
            checked,
            data.nodes
        );

        const unchanged =

            JSON.stringify(checked.waypoints) ===

            JSON.stringify(candidate.waypoints);

        // 不合法的路徑不提交
        if (!valid || !unchanged) {

            this.setStatus(
                "Invalid path: adjust the route"
            );

            return;
        }

        // 確認路徑是否真的改變
        if (

            JSON.stringify(edge.waypoints) ===

            JSON.stringify(candidate.waypoints)

        ) {

            this.setStatus(
                `Editing edge ${edge.id}`
            );

            return;
        }

        // ============================
        // Update Diagram Model
        // ============================

        edge.waypoints =
            candidate.waypoints;

        data.layoutStatus = "manual";

        delete data.layoutMetrics;

        this.renderer.render(data);

        const mode =

            this.dragging.type === "waypoint"

                ? "Waypoint"

                : "Segment";

        this.setStatus(

            `${mode} editing: ${edge.id} | ` +

            `X: ${point.x.toFixed(1)}, ` +

            `Y: ${point.y.toFixed(1)}`
        );
    }

    // 結束拖曳
    onPointerUp(event) {

        if (
            !this.dragging ||
            event.pointerId !==
                this.dragging.pointerId
        ) {
            return;
        }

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
    }
}

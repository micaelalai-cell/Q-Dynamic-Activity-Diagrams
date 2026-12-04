
const SVG_NS = "http://www.w3.org/2000/svg";

class SVGRenderer {

    constructor(svg) {

        this.svg = svg;

        this.selectedEdgeId = null;
    }

    createElement(tag, attributes = {}) {

        const element = document.createElementNS(
            SVG_NS,
            tag
        );

        for (
            const [key, value]
            of Object.entries(attributes)
        ) {

            element.setAttribute(key, value);
        }

        return element;
    }

    render(data) {

        this.svg.replaceChildren();

        const canvas = data.layoutInfo.canvas;

        this.svg.setAttribute(
            "width",
            canvas.width
        );

        this.svg.setAttribute(
            "height",
            canvas.height
        );

        this.svg.setAttribute(
            "viewBox",
            `0 0 ${canvas.width} ${canvas.height}`
        );

        this.createArrowMarker(
            "arrowhead",
            "#475569"
        );

        this.createArrowMarker(
            "selected-arrowhead",
            "#2563eb"
        );

        data.lanes.forEach(
            lane => this.renderLane(lane)
        );

        data.edges.forEach(
            edge => this.renderEdge(edge)
        );

        data.nodes.forEach(
            node => this.renderNode(node)
        );

        this.renderSegmentHandles(data);

        this.renderWaypointHandles(data);
    }

    // 建立箭頭尖端
    createArrowMarker(id, color) {

        const defs = this.createElement("defs");

        const marker = this.createElement("marker", {

            id,

            markerWidth: 8,

            markerHeight: 8,

            refX: 8,

            refY: 4,

            viewBox: "0 0 8 8",

            orient: "auto"
        });

        const arrow = this.createElement("path", {

            d: "M 0 0 L 8 4 L 0 8 Z",

            fill: color
        });

        marker.appendChild(arrow);

        defs.appendChild(marker);

        this.svg.appendChild(defs);
    }

    // 繪製泳道
    renderLane(lane) {

        const group = this.createElement("g", {

            "data-lane-id": lane.id
        });

        const rect = this.createElement("rect", {

            x: lane.x,

            y: lane.y,

            width: lane.width,

            height: lane.height,

            class: "lane"
        });

        const header = this.createElement("rect", {

            x: lane.x,

            y: lane.y,

            width: lane.width,

            height: 35,

            class: "lane-header"
        });

        const label = this.createElement("text", {

            x: lane.x + lane.width / 2,

            y: lane.y + 23,

            class: "lane-label"
        });

        label.textContent =
            lane.label ?? lane.id;

        group.append(
            rect,
            header,
            label
        );

        this.svg.appendChild(group);
    }

    // 繪製節點
    renderNode(node) {

        const group = this.createElement("g", {

            "data-node-id": node.id
        });

        const rect = this.createElement("rect", {

            x: node.x,

            y: node.y,

            width: node.width,

            height: node.height,

            class: "node"
        });

        const label = this.createElement("text", {

            x: node.x + node.width / 2,

            y: node.y + node.height / 2,

            class: "node-label"
        });

        label.textContent =
            node.label ?? node.id;

        group.append(rect, label);

        this.svg.appendChild(group);
    }

    // 繪製箭頭
    renderEdge(edge) {

        const points =
            Geometry.getEdgePoints(edge);

        const pointString = points

            .map(p => `${p.x},${p.y}`)

            .join(" ");

        const selected =
            edge.id === this.selectedEdgeId;

        const hitArea =
            this.createElement("polyline", {

                points: pointString,

                class: "edge-hit-area",

                "data-edge-id": edge.id
            });

        const polyline =
            this.createElement("polyline", {

                points: pointString,

                class: selected
                    ? "edge selected-edge"
                    : "edge",

                "marker-end": selected
                    ? "url(#selected-arrowhead)"
                    : "url(#arrowhead)",

                "data-edge-id": edge.id
            });

        this.svg.append(
            hitArea,
            polyline
        );
    }

    // 圓形轉折點控制器
    renderWaypointHandles(data) {

        const edge = data.edges.find(
            e => e.id === this.selectedEdgeId
        );

        if (!edge) {
            return;
        }

        (edge.waypoints ?? []).forEach(

            (point, index) => {

                const handle =
                    this.createElement("circle", {

                        cx: point.x,

                        cy: point.y,

                        r: 5,

                        class: "waypoint-handle",

                        "data-edge-id": edge.id,

                        "data-waypoint-index": index
                    });

                this.svg.appendChild(handle);
            }
        );
    }

    // 方形線段控制器
    renderSegmentHandles(data) {

        const edge = data.edges.find(
            e => e.id === this.selectedEdgeId
        );

        if (!edge) {
            return;
        }

        const points =
            Geometry.getEdgePoints(edge);

        // 只顯示中間線段的控制點
        for (
            let i = 1;
            i < points.length - 2;
            i++
        ) {

            const a = points[i];

            const b = points[i + 1];

            const direction =
                Geometry.segmentDirection(a, b);

            if (direction === "diagonal") {
                continue;
            }

            const length =
                Math.abs(a.x - b.x) +
                Math.abs(a.y - b.y);

            if (length < 20) {
                continue;
            }

            const centerX = (a.x + b.x) / 2;

            const centerY = (a.y + b.y) / 2;

            const handle =
                this.createElement("rect", {

                    x: centerX - 4.5,

                    y: centerY - 4.5,

                    width: 9,

                    height: 9,

                    rx: 1,

                    class: direction === "horizontal"
                        ? "segment-handle horizontal-segment"
                        : "segment-handle vertical-segment",

                    "data-edge-id": edge.id,

                    "data-segment-index": i
                });

            this.svg.appendChild(handle);
        }
    }
}

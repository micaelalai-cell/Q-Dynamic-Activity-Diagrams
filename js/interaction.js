
class InteractionController {

    constructor(svg, renderer, getData) {
        this.svg = svg;
        this.renderer = renderer;
        this.getData = getData;

        this.dragging = null;

        svg.addEventListener("pointerdown",
            event => this.onPointerDown(event));

        svg.addEventListener("pointermove",
            event => this.onPointerMove(event));

        svg.addEventListener("pointerup",
            event => this.onPointerUp(event));

        svg.addEventListener("pointercancel",
            event => this.onPointerUp(event));

        svg.addEventListener("lostpointercapture",
            () => this.dragging = null);
    }

    getSVGPoint(event) {
        const point = this.svg.createSVGPoint();

        point.x = event.clientX;
        point.y = event.clientY;

        return point.matrixTransform(
            this.svg.getScreenCTM().inverse()
        );
    }

    onPointerDown(event) {
        if (event.button !== 0 || this.dragging) {
            return;
        }

        const group = event.target.closest("[data-node-id]");

        if (!group) {
            return;
        }

        const data = this.getData();

        if (!data) {
            return;
        }

        const nodeId = group.dataset.nodeId;
        const node = data.nodes.find(n => n.id === nodeId);

        if (!node) {
            return;
        }

        const point = this.getSVGPoint(event);

        this.dragging = {
            nodeId: nodeId,
            pointerId: event.pointerId,
            offsetX: point.x - node.x,
            offsetY: point.y - node.y,
            baseline: structuredClone(data)
        };

        this.svg.setPointerCapture(event.pointerId);

        event.preventDefault();
    }

    onPointerMove(event) {
        if (!this.dragging ||
            event.pointerId !== this.dragging.pointerId) {
            return;
        }

        const data = this.getData();
        const point = this.getSVGPoint(event);

        const node = data.nodes.find(
            n => n.id === this.dragging.nodeId
        );

        let newX = point.x - this.dragging.offsetX;
        let newY = point.y - this.dragging.offsetY;

        const lane = data.lanes.find(
            l => l.id === node.laneId
        );

        if (lane) {
            newX = Math.max(
                lane.x,
                Math.min(
                    newX,
                    lane.x + lane.width - node.width
                )
            );

            newY = Math.max(
                lane.y + 35,
                Math.min(
                    newY,
                    lane.y + lane.height - node.height
                )
            );
        }

        Geometry.moveNode(
            data,
            node.id,
            newX,
            newY,
            this.dragging.baseline
        );

        this.renderer.render(data);

        document.getElementById("status").textContent =
            `Editing node ${node.id} | ` +
            `X: ${node.x.toFixed(1)}, ` +
            `Y: ${node.y.toFixed(1)}`;
    }

    onPointerUp(event) {
        if (!this.dragging ||
            event.pointerId !== this.dragging.pointerId) {
            return;
        }

        this.dragging = null;

        if (this.svg.hasPointerCapture(event.pointerId)) {
            this.svg.releasePointerCapture(event.pointerId);
        }
    }
}

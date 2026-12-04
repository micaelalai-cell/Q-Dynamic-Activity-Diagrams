
class DataInterface {

    // 建立獨立資料副本
    static clone(data) {
        return structuredClone(data);
    }

    // 基本資料一致性檢查
    static validateDiagram(data) {

        const errors = [];

        const finite = value =>
            typeof value === "number" &&
            Number.isFinite(value);

        const validPoint = point =>
            point &&
            finite(point.x) &&
            finite(point.y);

        if (!data || typeof data !== "object") {
            return {
                valid: false,
                errors: ["Invalid diagram object"]
            };
        }

        // 檢查主要集合
        for (const key of [
            "lanes",
            "nodes",
            "edges"
        ]) {

            if (!Array.isArray(data[key])) {
                errors.push(
                    `${key} must be an array`
                );
            }
        }

        if (errors.length) {
            return {
                valid: false,
                errors
            };
        }

        // 檢查資料格式與 ID 唯一性
        const checkIds = (records, name) => {

            const ids = new Set();

            for (const record of records) {

                if (
                    !record ||
                    typeof record.id !== "string" ||
                    !record.id.trim()
                ) {

                    errors.push(
                        `Invalid ${name} ID`
                    );

                    continue;
                }

                if (ids.has(record.id)) {

                    errors.push(
                        `Duplicate ${name} ID: ${record.id}`
                    );
                }

                ids.add(record.id);
            }

            return ids;
        };

        const laneIds = checkIds(
            data.lanes,
            "lane"
        );

        const nodeIds = checkIds(
            data.nodes,
            "node"
        );

        checkIds(data.edges, "edge");

        if (errors.length) {
            return {
                valid: false,
                errors
            };
        }

        // 只接受具有完整排版資料的活動圖
        if (
            !["auto", "manual"].includes(
                data.layoutStatus
            )
        ) {

            errors.push(
                "Diagram must be laid out before editing"
            );
        }

        // 檢查矩形座標及尺寸
        const checkRectangle = (record, name) => {

            if (
                !finite(record.x) ||
                !finite(record.y) ||
                !finite(record.width) ||
                !finite(record.height) ||
                record.width <= 0 ||
                record.height <= 0
            ) {

                errors.push(
                    `Invalid ${name} geometry: ${record.id}`
                );

                return false;
            }

            if (record.x < 0 || record.y < 0) {

                errors.push(
                    `Negative coordinates: ${record.id}`
                );
            }

            return true;
        };

        // 檢查泳道資料
        const orders = new Set();

        for (const lane of data.lanes) {

            checkRectangle(lane, "lane");

            if (
                !Number.isInteger(lane.order) ||
                lane.order < 0 ||
                lane.order >= data.lanes.length ||
                orders.has(lane.order)
            ) {

                errors.push(
                    `Invalid lane order: ${lane.id}`
                );
            }

            orders.add(lane.order);
        }

        // 檢查節點
        for (const node of data.nodes) {

            checkRectangle(node, "node");

            if (
                laneIds.size > 0 &&
                !laneIds.has(node.laneId)
            ) {

                errors.push(
                    `Invalid laneId: ${node.id}`
                );
            }

            if (
                laneIds.size === 0 &&
                node.laneId != null
            ) {

                errors.push(
                    `Unexpected laneId: ${node.id}`
                );
            }
        }

        const nodeMap = new Map(
            data.nodes.map(node => [
                node.id,
                node
            ])
        );

        // 檢查端點是否位於節點邊界
        const onBoundary = (point, node) => {

            const eps = 1e-5;

            const insideX =
                point.x >= node.x - eps &&
                point.x <= node.x + node.width + eps;

            const insideY =
                point.y >= node.y - eps &&
                point.y <= node.y + node.height + eps;

            const onVertical =
                Math.abs(point.x - node.x) < eps ||
                Math.abs(
                    point.x - node.x - node.width
                ) < eps;

            const onHorizontal =
                Math.abs(point.y - node.y) < eps ||
                Math.abs(
                    point.y - node.y - node.height
                ) < eps;

            return (
                insideX &&
                insideY &&
                (onVertical || onHorizontal)
            );
        };

        // 檢查連線
        for (const edge of data.edges) {

            if (
                !nodeIds.has(edge.source) ||
                !nodeIds.has(edge.target)
            ) {

                errors.push(
                    `Invalid edge endpoints: ${edge.id}`
                );

                continue;
            }

            if (
                !validPoint(edge.sourcePort) ||
                !validPoint(edge.targetPort)
            ) {

                errors.push(
                    `Invalid ports: ${edge.id}`
                );

                continue;
            }

            if (
                !Array.isArray(edge.waypoints) ||
                !edge.waypoints.every(validPoint)
            ) {

                errors.push(
                    `Invalid waypoints: ${edge.id}`
                );

                continue;
            }

            const source = nodeMap.get(edge.source);
            const target = nodeMap.get(edge.target);

            if (!onBoundary(edge.sourcePort, source)) {

                errors.push(
                    `Source port disconnected: ${edge.id}`
                );
            }

            if (!onBoundary(edge.targetPort, target)) {

                errors.push(
                    `Target port disconnected: ${edge.id}`
                );
            }

            // 檢查正交路徑
            const points = [
                edge.sourcePort,
                ...edge.waypoints,
                edge.targetPort
            ];

            for (let i = 1; i < points.length; i++) {

                const a = points[i - 1];
                const b = points[i];

                if (
                    Math.abs(a.x - b.x) > 1e-5 &&
                    Math.abs(a.y - b.y) > 1e-5
                ) {

                    errors.push(
                        `Non-orthogonal edge: ${edge.id}`
                    );

                    break;
                }
            }

            if (
                points.some(
                    p => p.x < 0 || p.y < 0
                )
            ) {

                errors.push(
                    `Negative edge coordinates: ${edge.id}`
                );
            }
        }

        // 檢查畫布資訊
        const canvas = data.layoutInfo?.canvas;

        if (
            !canvas ||
            !finite(canvas.width) ||
            !finite(canvas.height) ||
            canvas.width <= 0 ||
            canvas.height <= 0
        ) {

            errors.push("Invalid canvas size");
        }

        return {
            valid: errors.length === 0,
            errors
        };
    }

    // 取得完整、可交換的 JSON 資料
    static getDiagram(data) {

        const result = this.validateDiagram(data);

        if (!result.valid) {

            throw new Error(
                result.errors.join("; ")
            );
        }

        // 保留所有欄位及額外語意資訊
        const snapshot = this.clone(data);

        // 手動編輯後的舊指標不再有效
        if (snapshot.layoutStatus === "manual") {

            delete snapshot.layoutMetrics;
        }

        // 確保輸出的畫布涵蓋所有圖形
        if (!LaneEditing.updateCanvas(snapshot)) {

            throw new Error(
                "Invalid canvas bounds"
            );
        }

        return snapshot;
    }

    // 轉成 JSON 字串
    static serialize(data) {

        const snapshot = this.getDiagram(data);

        return JSON.stringify(
            snapshot,
            null,
            2
        );
    }

    // 解析 JSON 字串
    static deserialize(jsonText) {

        const data = JSON.parse(jsonText);

        const result = this.validateDiagram(data);

        if (!result.valid) {

            throw new Error(
                result.errors.join("; ")
            );
        }

        return this.clone(data);
    }

    // 匯出 JSON 檔案
    static exportJSON(data) {

        const jsonText = this.serialize(data);

        const blob = new Blob(
            [jsonText],
            {
                type: "application/json;charset=utf-8"
            }
        );

        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");

        const diagramId = String(
            data.diagramId ?? "activity-diagram"
        ).replace(/[^a-zA-Z0-9_-]/g, "_");

        link.href = url;

        link.download =
            `${diagramId}_edited.json`;

        document.body.appendChild(link);

        link.click();

        link.remove();

        setTimeout(
            () => URL.revokeObjectURL(url),
            1000
        );
    }
}

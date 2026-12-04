
class LayoutClient {

    constructor() {

        this.toolbar =
            document.getElementById("toolbar");

        this.status =
            document.getElementById("status");

        this.busy = false;

        this.createControls();
    }

    setStatus(message) {

        this.status.textContent = message;
    }

    // 建立排版工具列
    createControls() {

        this.modeSelect =
            document.createElement("select");

        this.modeSelect.id = "layout-mode";

        this.modeSelect.style.padding = "8px";

        const modes = [
            ["fast", "Fast"],
            ["balanced", "Balanced"],
            ["quality", "Quality"]
        ];

        for (const [value, label] of modes) {

            const option =
                document.createElement("option");

            option.value = value;
            option.textContent = label;

            this.modeSelect.appendChild(option);
        }

        this.modeSelect.value = "balanced";

        this.autoButton =
            document.createElement("button");

        this.autoButton.textContent = "Auto Layout";

        this.relayoutButton =
            document.createElement("button");

        this.relayoutButton.textContent = "Re-layout";

        this.toolbar.insertBefore(
            this.modeSelect,
            this.status
        );

        this.toolbar.insertBefore(
            this.autoButton,
            this.status
        );

        this.toolbar.insertBefore(
            this.relayoutButton,
            this.status
        );

        this.autoButton.addEventListener(
            "click",
            () => this.layoutExample()
        );

        this.relayoutButton.addEventListener(
            "click",
            () => this.relayoutCurrent()
        );
    }

    // 排版請求期間暫停編輯
    setBusy(value) {

        this.busy = value;

        const svg =
            document.getElementById("diagram");

        if (value) {

            this.previousPointerEvents =
                svg.style.pointerEvents;

            svg.style.pointerEvents = "none";

            this.previousControls = new Map();

            for (const control of
                this.toolbar.querySelectorAll(
                    "button, select"
                )
            ) {

                this.previousControls.set(
                    control,
                    control.disabled
                );

                control.disabled = true;
            }

        } else {

            svg.style.pointerEvents =
                this.previousPointerEvents ?? "";

            for (const [control, disabled] of
                this.previousControls ?? []
            ) {

                control.disabled = disabled;
            }
        }
    }

    // 呼叫 Flask API
    async requestLayout(graph, force = false) {

        const response = await fetch(
            "/api/layout",
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    graph: graph,
                    mode: this.modeSelect.value,
                    force: force
                })
            }
        );

        const result = await response.json();

        if (!response.ok) {

            throw new Error(
                result.error ||
                `HTTP ${response.status}`
            );
        }

        return result;
    }

    // 排版尚未配置座標的原始範例
    async layoutExample() {

        if (this.busy) {
            return;
        }

        try {

            const current =
                window.ActivityDiagramEditor
                    .getDiagram();

            if (current.layoutStatus === "manual") {

                const confirmed = window.confirm(
                    "Replace current edits with " +
                    "a newly laid-out example?"
                );

                if (!confirmed) {
                    return;
                }
            }

        } catch (error) {

            // 目前沒有活動圖時，
            // 仍允許載入原始範例
        }

        this.setBusy(true);

        try {

            this.setStatus(
                "Running automatic layout..."
            );

            const response = await fetch(
                "data/api_example.json",
                { cache: "no-store" }
            );

            if (!response.ok) {

                throw new Error(
                    `HTTP ${response.status}`
                );
            }

            const graph = await response.json();

            const start = performance.now();

            const result =
                await this.requestLayout(
                    graph,
                    false
                );

            // 顯示組員一回傳的排版結果
            window.ActivityDiagramEditor
                .loadDiagram(result);

            const seconds =
                (performance.now() - start) / 1000;

            this.setStatus(
                `Auto layout completed | ` +
                `Mode: ${this.modeSelect.value} | ` +
                `${seconds.toFixed(2)} s`
            );

            console.log(
                "Layout result:",
                result
            );

        } catch (error) {

            console.error(error);

            this.setStatus(
                `Layout error: ${error.message}`
            );

        } finally {

            this.setBusy(false);
        }
    }

    // 重新排列目前正在編輯的活動圖
    async relayoutCurrent() {

        if (this.busy) {
            return;
        }

        let graph;

        try {

            graph =
                window.ActivityDiagramEditor
                    .getDiagram();

        } catch (error) {

            this.setStatus(error.message);

            return;
        }

        const confirmed = window.confirm(
            "Re-layout the current diagram? " +
            "Manual positions and routes " +
            "will be overwritten."
        );

        if (!confirmed) {

            this.setStatus(
                "Re-layout cancelled"
            );

            return;
        }

        this.setBusy(true);

        try {

            this.setStatus(
                "Re-layout in progress..."
            );

            const start = performance.now();

            // 使用者已明確同意重新排版
            const result =
                await this.requestLayout(
                    graph,
                    true
                );

            window.ActivityDiagramEditor
                .loadDiagram(result);

            const seconds =
                (performance.now() - start) / 1000;

            this.setStatus(
                `Re-layout completed | ` +
                `Mode: ${this.modeSelect.value} | ` +
                `${seconds.toFixed(2)} s`
            );

            console.log(
                "Re-layout result:",
                result
            );

        } catch (error) {

            console.error(error);

            this.setStatus(
                `Re-layout error: ${error.message}`
            );

        } finally {

            this.setBusy(false);
        }
    }
}

// 初始化排版介面
const layoutClient = new LayoutClient();

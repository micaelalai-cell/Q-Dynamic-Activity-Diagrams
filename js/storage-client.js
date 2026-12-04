
class StorageClient {

    constructor() {

        this.toolbar =
            document.getElementById("toolbar");

        this.status =
            document.getElementById("status");

        this.busy = false;

        this.createControls();
    }

    // ======================================
    // 狀態顯示
    // ======================================

    setStatus(message) {

        this.status.textContent = message;
    }

    // ======================================
    // 建立工具列
    // ======================================

    createControls() {

        this.saveButton =
            document.createElement("button");

        this.saveButton.id = "save-diagram-button";

        this.saveButton.textContent =
            "Save Diagram";

        this.openButton =
            document.createElement("button");

        this.openButton.id = "open-diagram-button";

        this.openButton.textContent =
            "Open Diagram";

        this.toolbar.insertBefore(
            this.saveButton,
            this.status
        );

        this.toolbar.insertBefore(
            this.openButton,
            this.status
        );

        this.saveButton.addEventListener(
            "click",
            () => this.saveCurrent()
        );

        this.openButton.addEventListener(
            "click",
            () => this.openSaved()
        );
    }

    // ======================================
    // 操作鎖定
    // ======================================

    canStart() {

        return (
            !this.busy &&
            !layoutClient.busy &&
            !document.getElementById(
                "load-button"
            ).disabled
        );
    }

    setBusy(value) {

        this.busy = value;

        const svg =
            document.getElementById("diagram");

        if (value) {

            // 結束目前的拖曳及新增模式
            clearInteractionState();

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

    // ======================================
    // 驗證 Diagram ID
    // ======================================

    validId(id) {

        return (
            typeof id === "string" &&
            /^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/
                .test(id)
        );
    }

    // ======================================
    // 儲存請求
    // ======================================

    async requestSave(
        diagram,
        overwrite = false
    ) {

        const response = await fetch(
            "/api/diagrams",
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({

                    diagram,

                    overwrite
                })
            }
        );

        const result = await response.json();

        return {
            response,
            result
        };
    }

    // ======================================
    // 儲存目前活動圖
    // ======================================

    async saveCurrent() {

        if (!this.canStart()) {
            return;
        }

        let diagram;

        try {

            // 取得完整資料副本
            diagram =
                ActivityDiagramEditor.getDiagram();

        } catch (error) {

            this.setStatus(
                `Save error: ${error.message}`
            );

            return;
        }

        const input = window.prompt(

            "Enter diagram ID:",

            diagram.diagramId ?? "activity-demo"
        );

        if (input === null) {

            this.setStatus("Save cancelled");

            return;
        }

        const diagramId = input.trim();

        if (!this.validId(diagramId)) {

            this.setStatus(
                "Invalid ID. Use letters, numbers, . _ -"
            );

            return;
        }

        // 允許以新的 ID 另存活動圖
        diagram.diagramId = diagramId;

        this.setBusy(true);

        try {

            this.setStatus(
                `Saving ${diagramId}...`
            );

            let { response, result } =
                await this.requestSave(
                    diagram,
                    false
                );

            // 若相同 ID 已存在
            if (response.status === 409) {

                const confirmed = window.confirm(
                    `Diagram "${diagramId}" already exists. ` +
                    "Overwrite it?"
                );

                if (!confirmed) {

                    this.setStatus("Save cancelled");

                    return;
                }

                ({ response, result } =
                    await this.requestSave(
                        diagram,
                        true
                    ));
            }

            if (!response.ok) {

                throw new Error(
                    result.error ||
                    `HTTP ${response.status}`
                );
            }

            // 儲存成功後更新目前活動圖 ID
            // 保留所有節點及箭頭座標
            ActivityDiagramEditor.loadDiagram(
                diagram
            );

            this.setStatus(

                `Saved: ${diagramId} | ` +

                `${diagram.nodes.length} nodes, ` +

                `${diagram.edges.length} edges`
            );

            console.log(
                "Saved diagram:",
                result
            );

        } catch (error) {

            console.error(error);

            this.setStatus(
                `Save error: ${error.message}`
            );

        } finally {

            this.setBusy(false);
        }
    }

    // ======================================
    // 讀取請求
    // ======================================

    async requestOpen(diagramId) {

        const response = await fetch(

            `/api/diagrams/${encodeURIComponent(diagramId)}`,

            {
                method: "GET",
                cache: "no-store"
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

    // ======================================
    // 開啟已儲存活動圖
    // ======================================

    async openSaved() {

        if (!this.canStart()) {
            return;
        }

        let defaultId = "api-demo";

        try {

            const current =
                ActivityDiagramEditor.getDiagram();

            defaultId =
                current.diagramId ?? defaultId;

        } catch (error) {

            // 尚未載入活動圖時使用預設 ID
        }

        const input = window.prompt(

            "Enter saved diagram ID:",

            defaultId
        );

        if (input === null) {

            this.setStatus("Open cancelled");

            return;
        }

        const diagramId = input.trim();

        if (!this.validId(diagramId)) {

            this.setStatus("Invalid diagram ID");

            return;
        }

        const confirmed = window.confirm(

            `Open "${diagramId}"? ` +

            "Current unsaved changes may be lost."
        );

        if (!confirmed) {

            this.setStatus("Open cancelled");

            return;
        }

        this.setBusy(true);

        try {

            this.setStatus(
                `Opening ${diagramId}...`
            );

            const diagram =
                await this.requestOpen(
                    diagramId
                );

            // 使用前端原有的資料載入介面
            // 不執行自動排版
            ActivityDiagramEditor.loadDiagram(
                diagram
            );

            this.setStatus(

                `Opened: ${diagramId} | ` +

                `${diagram.lanes.length} lanes, ` +

                `${diagram.nodes.length} nodes, ` +

                `${diagram.edges.length} edges | ` +

                diagram.layoutStatus
            );

            console.log(
                "Opened diagram:",
                diagram
            );

        } catch (error) {

            console.error(error);

            this.setStatus(
                `Open error: ${error.message}`
            );

        } finally {

            this.setBusy(false);
        }
    }
}

// ==========================================
// 初始化儲存介面
// ==========================================

const storageClient = new StorageClient();

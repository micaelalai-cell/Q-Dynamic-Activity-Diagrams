
const svg = document.getElementById("diagram");

const statusElement =
    document.getElementById("status");

const loadButton =
    document.getElementById("load-button");

const renderer = new SVGRenderer(svg);

// Single Source of Truth
let diagramData = null;

// ==========================================
// 初始化各互動控制器
// ==========================================

// 新增節點及連線
const diagramCreation = new DiagramCreation(
    svg,
    renderer,
    () => diagramData
);

// 節點拖曳
const interaction = new InteractionController(
    svg,
    renderer,
    () => diagramData
);

// 箭頭編輯
const edgeEditing = new EdgeEditing(
    svg,
    renderer,
    () => diagramData
);

// 泳道重新排列
const laneEditing = new LaneEditing(
    svg,
    renderer,
    () => diagramData
);

// ==========================================
// 工具列
// ==========================================

const toolbar = document.getElementById(
    "toolbar"
);

function createToolbarButton(id, label) {

    const button = document.createElement(
        "button"
    );

    button.id = id;
    button.textContent = label;

    toolbar.insertBefore(
        button,
        statusElement
    );

    return button;
}

// 原本 Load Diagram 改為 Reset Diagram
loadButton.textContent = "Reset Diagram";

// 新增匯入及匯出按鈕
const importButton = createToolbarButton(
    "import-button",
    "Import JSON"
);

const exportButton = createToolbarButton(
    "export-button",
    "Export JSON"
);

// 隱藏的檔案選擇器
const fileInput = document.createElement(
    "input"
);

fileInput.type = "file";
fileInput.accept = ".json,application/json";
fileInput.hidden = true;

document.body.appendChild(fileInput);

// ==========================================
// 狀態管理
// ==========================================

function setStatus(message) {

    statusElement.textContent = message;
}

function clearInteractionState() {

    diagramCreation.cancel(false);

    for (const controller of [
        interaction,
        edgeEditing,
        laneEditing
    ]) {

        const pointerId =
            controller.dragging?.pointerId;

        controller.dragging = null;

        if (
            pointerId !== undefined &&
            svg.hasPointerCapture(pointerId)
        ) {

            svg.releasePointerCapture(
                pointerId
            );
        }
    }

    renderer.selectedEdgeId = null;
}

function showDiagramStatus(prefix = "Loaded") {

    if (!diagramData) {
        setStatus("No diagram loaded");
        return;
    }

    setStatus(
        `${prefix}: ` +
        `${diagramData.lanes.length} lanes, ` +
        `${diagramData.nodes.length} nodes, ` +
        `${diagramData.edges.length} edges | ` +
        `${diagramData.layoutStatus}`
    );
}

// ==========================================
// 共用資料交換 API
// ==========================================

// 載入完整活動圖
function loadDiagram(data) {

    const validation =
        DataInterface.validateDiagram(data);

    if (!validation.valid) {

        throw new Error(
            validation.errors.join("; ")
        );
    }

    // 保護原始傳入資料
    const candidate = DataInterface.clone(data);

    // 只補足必要的畫布範圍，
    // 不修改任何節點或箭頭座標
    if (!LaneEditing.updateCanvas(candidate)) {

        throw new Error(
            "Invalid canvas bounds"
        );
    }

    clearInteractionState();

    diagramData = candidate;

    // 直接顯示保存的排版結果
    renderer.render(diagramData);

    showDiagramStatus("Loaded");

    return true;
}

// 取得完整活動圖副本
function getDiagram() {

    if (!diagramData) {

        throw new Error(
            "No diagram loaded"
        );
    }

    return DataInterface.getDiagram(
        diagramData
    );
}

// 驗證目前活動圖
function validateDiagram() {

    return DataInterface.validateDiagram(
        diagramData
    );
}

// 將 API 提供給其他模組
window.ActivityDiagramEditor = {

    loadDiagram,

    getDiagram,

    validateDiagram
};

// ==========================================
// 載入原始排版範例
// ==========================================

async function loadExampleDiagram(
    askConfirmation = false
) {

    if (
        askConfirmation &&
        diagramData?.layoutStatus === "manual"
    ) {

        const confirmed = window.confirm(
            "Reset the diagram? " +
            "Current edits will be lost."
        );

        if (!confirmed) {
            return;
        }
    }

    loadButton.disabled = true;
    importButton.disabled = true;
    exportButton.disabled = true;

    try {

        setStatus("Loading...");

        const response = await fetch(
            "data/api_layout_result.json",
            {
                cache: "no-store"
            }
        );

        if (!response.ok) {

            throw new Error(
                `HTTP ${response.status}`
            );
        }

        const data = await response.json();

        loadDiagram(data);

    } catch (error) {

        console.error(error);

        setStatus(
            `Error: ${error.message}`
        );

    } finally {

        loadButton.disabled = false;
        importButton.disabled = false;
        exportButton.disabled = false;
    }
}

// ==========================================
// 匯出 JSON
// ==========================================

function exportDiagram() {

    try {

        DataInterface.exportJSON(
            getDiagram()
        );

        showDiagramStatus("Export prepared");

    } catch (error) {

        console.error(error);

        setStatus(
            `Export error: ${error.message}`
        );
    }
}

// ==========================================
// 匯入 JSON
// ==========================================

async function importDiagram(file) {

    if (!file) {
        return;
    }

    try {

        const text = await file.text();

        const data = DataInterface.deserialize(
            text
        );

        if (
            diagramData?.layoutStatus === "manual"
        ) {

            const confirmed = window.confirm(
                "Replace the current diagram?"
            );

            if (!confirmed) {
                return;
            }
        }

        // 不重新執行自動排版
        loadDiagram(data);

        showDiagramStatus("Imported");

    } catch (error) {

        console.error(error);

        setStatus(
            `Import error: ${error.message}`
        );
    }
}

// ==========================================
// 註冊按鈕事件
// ==========================================

loadButton.addEventListener(
    "click",
    () => loadExampleDiagram(true)
);

exportButton.addEventListener(
    "click",
    exportDiagram
);

importButton.addEventListener(
    "click",
    () => fileInput.click()
);

fileInput.addEventListener(
    "change",
    async () => {

        const file = fileInput.files[0];

        await importDiagram(file);

        fileInput.value = "";
    }
);

// 網頁啟動時載入原始活動圖
loadExampleDiagram();

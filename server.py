
from pathlib import Path
from threading import Lock
import re

from flask import (
    Flask,
    jsonify,
    request,
    send_from_directory
)

# ==========================================
# 專案路徑
# ==========================================

ROOT = Path(__file__).resolve().parent

SAVE_DIR = ROOT / "saved_diagrams"

SAVE_DIR.mkdir(parents=True, exist_ok=True)

# 載入其他組員的模組

# 組員一：智慧排版

from layout_api import auto_layout

# 組員三：資料儲存

from storage import (
    save_diagram,
    load_diagram,
    validate_diagram
)

# ==========================================
# Flask 設定
# ==========================================

app = Flask(__name__, static_folder=None)

app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

storage_lock = Lock()

ID_PATTERN = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$"
)


def valid_id(diagram_id):

    return (
        isinstance(diagram_id, str)
        and ID_PATTERN.fullmatch(diagram_id) is not None
    )


# ==========================================
# 網頁及靜態檔案
# ==========================================

@app.get("/")
def index():

    return send_from_directory(
        ROOT,
        "index.html"
    )


@app.get("/js/<path:filename>")
def javascript(filename):

    return send_from_directory(
        ROOT / "js",
        filename
    )


@app.get("/css/<path:filename>")
def stylesheet(filename):

    return send_from_directory(
        ROOT / "css",
        filename
    )


@app.get("/data/<path:filename>")
def data_file(filename):

    return send_from_directory(
        ROOT / "data",
        filename
    )


# ==========================================
# 組員一：智慧排版 API
# ==========================================

@app.post("/api/layout")
def layout():

    body = request.get_json(silent=True)

    if not isinstance(body, dict):

        return jsonify({
            "error": "Expected a JSON object"
        }), 400

    graph = body.get("graph")

    mode = body.get("mode", "balanced")

    force = body.get("force", False)

    if not isinstance(graph, dict):

        return jsonify({
            "error": "Invalid graph"
        }), 400

    if mode not in ("fast", "balanced", "quality"):

        return jsonify({
            "error": "Invalid layout mode"
        }), 400

    if not isinstance(force, bool):

        return jsonify({
            "error": "force must be a boolean"
        }), 400

    try:

        result = auto_layout(
            graph,
            mode=mode,
            force=force
        )

        return jsonify(result)

    except ValueError as error:

        return jsonify({
            "error": str(error)
        }), 400

    except Exception:

        app.logger.exception("Layout failed")

        return jsonify({
            "error": "Layout engine failed"
        }), 500


# ==========================================
# 組員三：儲存活動圖 API
# ==========================================

@app.post("/api/diagrams")
def save():

    body = request.get_json(silent=True)

    if not isinstance(body, dict):

        return jsonify({
            "error": "Expected a JSON object"
        }), 400

    diagram = body.get("diagram")

    overwrite = body.get("overwrite", False)

    if not isinstance(diagram, dict):

        return jsonify({
            "error": "Invalid diagram"
        }), 400

    if not isinstance(overwrite, bool):

        return jsonify({
            "error": "overwrite must be a boolean"
        }), 400

    diagram_id = diagram.get("diagramId")

    if not valid_id(diagram_id):

        return jsonify({
            "error": "Invalid diagram ID"
        }), 400

    try:

        # 使用組員三的驗證函式
        validate_diagram(diagram)

        # 此編輯器只儲存已排版的活動圖
        if diagram.get("layoutStatus") not in (
            "auto",
            "manual"
        ):

            return jsonify({
                "error": "Diagram must be laid out"
            }), 400

        with storage_lock:

            destination = SAVE_DIR / (
                diagram_id + ".json"
            )

            exists = destination.exists()

            # 防止未經確認的覆蓋
            if exists and not overwrite:

                return jsonify({
                    "error": "Diagram already exists",
                    "diagramId": diagram_id
                }), 409

            # 呼叫組員三原本的儲存程式
            save_diagram(
                diagram,
                directory=SAVE_DIR
            )

        return jsonify({

            "success": True,

            "diagramId": diagram_id,

            "message": "Diagram saved",

            "overwritten": exists

        }), 200 if exists else 201

    except (ValueError, TypeError) as error:

        return jsonify({
            "error": str(error)
        }), 400

    except Exception:

        app.logger.exception("Save failed")

        return jsonify({
            "error": "Unable to save diagram"
        }), 500


# ==========================================
# 組員三：讀取活動圖 API
# ==========================================

@app.get("/api/diagrams/<diagram_id>")
def open_diagram(diagram_id):

    if not valid_id(diagram_id):

        return jsonify({
            "error": "Invalid diagram ID"
        }), 400

    try:

        # 呼叫組員三的讀取函式
        diagram = load_diagram(
            diagram_id,
            directory=SAVE_DIR
        )

        if diagram is None:

            return jsonify({
                "error": "Diagram not found"
            }), 404

        # 直接回傳保存的 JSON
        # 不呼叫 auto_layout()
        return jsonify(diagram)

    except ValueError as error:

        app.logger.warning(
            "Invalid saved diagram: %s",
            error
        )

        return jsonify({
            "error": "Saved diagram is invalid"
        }), 422

    except Exception:

        app.logger.exception("Load failed")

        return jsonify({
            "error": "Unable to load diagram"
        }), 500


# ==========================================
# HTTP 錯誤處理
# ==========================================

@app.errorhandler(413)
def request_too_large(error):

    return jsonify({
        "error": "Request exceeds 2 MB"
    }), 413


# ==========================================
# 啟動 Flask
# ==========================================

if __name__ == "__main__":

    print("Activity Diagram Editor")
    print("Saved diagrams:", SAVE_DIR)

    app.run(
        host="127.0.0.1",
        port=8000,
        debug=False
    )

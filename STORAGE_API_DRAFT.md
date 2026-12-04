# Q 組資料儲存原型（非正式協議）

本資料夾提供 Python 標準函式庫實作的資料儲存原型。沿用組員一目前 API 產生的 `diagramId`、`layoutStatus`、`lanes`、`nodes`、`edges`、`layoutInfo`、`layoutMetrics`，保存完整 JSON，不刪除額外欄位。

## 執行測試

在資料夾根目錄執行：

```bash
python -m unittest discover -s tests -v
```

## 使用範例

```python
import json
from storage import save_diagram, load_diagram

diagram = json.load(open('fixtures/api_layout_result.json', encoding='utf-8'))
save_diagram(diagram)
restored = load_diagram('api-demo')
assert restored == diagram
```

## 尚待團隊協商

- 此程式**不是**正式團隊已批准的 JSON Schema/API，且不直接依賴或修改組員一的排版程式。
- 目前只實作檔案式保存與讀取、基本資料完整性檢查。儲存不觸發排版；只有初次建立圖形時，主程式才應呼叫 `auto_layout()`。
- 組員二應負責在任何手動改動後設定 `layoutStatus='manual'` 並更新／移除過期 `layoutMetrics`；此儲存模組不擅自修改使用者資料。
- 需確認新增節點時的尺寸、箭頭 ports/waypoints 更新方式、lanes 座標與排序的一致性、檔案版本與衝突處理。
- `diagramId` 目前只允許 ASCII 字母數字、點、底線、連字號作為安全檔名；此限制是原型新增的本地儲存規範，尚未與全組確認。
- 編輯後的幾何品質評估與 GUI 端到端測試需取得組員二的實作後才能進行。

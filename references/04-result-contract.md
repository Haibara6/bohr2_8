# result.json 装配规则

## 1. 必填字段

```json
{
  "case_id": "来自 /input/case.json 的 case_id",
  "status": "success | partial | failed",
  "artifacts": [
    {"path": "slides.pptx", "kind": "presentation", "description": "可编辑演示源文件"},
    {"path": "slides.pdf", "kind": "render", "description": "渲染预览"},
    {"path": "evidence_map.json", "kind": "evidence", "description": "页级证据映射"},
    {"path": "outline.json", "kind": "outline", "description": "页级大纲"},
    {"path": "notes.md", "kind": "notes", "description": "讲解备注"}
  ],
  "sources": {
    "paper": "论文/材料文件名",
    "template": "模板文件名",
    "tools": ["python-pptx", "office-renderer", "pdf-text-tool"]
  },
  "uncertainty": [
    {"item": "图/数字/公式定位", "reason": "为何未核实", "page": "受影响页面"}
  ],
  "change_log": [
    {"what": "偏离论文或模板的改动", "why": "原因", "where": "页面/字段"}
  ],
  "output_contract": {}
}
```

## 2. output_contract 字段

- 从 `/input/case.json` 或 `task.md` 读取 output_contract，**逐字段原样填入** `output_contract` 对象，缺一不可。
- 若合同要求特定文件名（如 `slides.pptx`、`deck.pptx`、`answer.json`），以合同为准，并在 `artifacts` 中如实反映实际路径。
- 合同与本文冲突时，以合同为准，并在 `change_log` 记录冲突与处理。

## 3. status 语义

- `success`：全部必需产物产出且自检通过。
- `partial`：产出部分产物，或某些图/数字/公式未能核实；必须列出已完成文件与缺口。
- `failed`：无法产出主结果；仍写入已完成的中间文件与失败原因，不删除。

## 4. 诚实性要求

- 不编造缺失的工具状态、运行日志、分数或科学数据。
- `uncertainty` 逐条写：哪些事实未核实、为何（图裁不出、PDF 加密、公式为图片等）。
- `change_log` 记录每一处人工/自动改动，供复核者重放。

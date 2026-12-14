---
name: weekly-skill
description: 把一篇科研论文或研究材料转成可讲、可核验、可编辑的学术汇报 PPT。提取研究问题/方法/结果/局限形成主线，设计一页一主张的页结构与图表引用，按给定模板生成可编辑演示文件与讲解备注，为每页保留论文图/表/章节/页定位，渲染检查后写出 result.json。当任务要求"论文转 PPT、学术汇报、组会/答辩 slides、按模板做演示"时使用；不用于纯文本摘要、文献翻译、论文润色或数值复现。
---

# 论文转学术 PPT（可核验、可编辑）

把论文改写成学术演示是一次**结构重写**，不是把段落切成行。判断是否做对只看三件事：

1. 主线与论文自身的贡献一致，而不是按摘要/正文顺序搬运；
2. 每一页内容能回溯到论文中的图、表、章节、页码或数据；
3. 成品在给定模板与软件环境中能打开、放映、编辑，并按记录复跑出同一版式。

## 铁律（任何阶段都不得违反）

1. **事实守恒**：页面上的数字、单位、方法名、指标、结论必须与论文逐字一致。不确定就标注"待核/原文如此"，禁止补造数值或状态。
2. **示意图 ≠ 数据图**：先给每个图/表分类（数据图 / 示意图 / 表 / 公式），示意图不得当作实验数据展示，他人结果不得当作本文结果。
3. **一页一主张**：每页只承载一个能被论文某处支持的 claim；要点 2–4 条短语，不整段照抄。
4. **证据可回溯**：每页写明对应论文的图/表/章节/页码定位（locator）。
5. **模板优先**：保留模板母版、占位符、配色、页脚与字体；只填充内容，不覆盖主题，不删母版。
6. **备注与页面分离**：讲解备注写"过渡、强调点、被问到时的补充证据"，不重复页面文字。
7. **先落盘再打磨**：预算有限（64 次模型请求、900 秒、单次回复 ≤16384 token）。每完成一个中间产物就写盘，随后增量改进；任何阶段失败都保留已完成的诚实部分成果。

## 输入与输出

- **输入**：`/input/case.json`（案例元数据、约束、output_contract、材料路径）、`/input/task.md`（任务说明）、论文 PDF/材料、模板文件。运行时可用工具与依赖见 `environment/resources.yaml`，**先读它**，不要假设工具名。
- **依赖**：Python ≥3.8 + `python-pptx`（≥0.6.21）+ `lxml` + `Pillow`（构建 PPTX）；PDF 文本/渲染工具按 resources.yaml（pdftotext / pdf-render-tool / ocr-tool）；office-renderer 或 LibreOffice headless（导出 PDF）。缺 python-pptx 时 `pip install python-pptx`。
- **工作目录**：`/app/work`（中间文件、抽取的图）。
- **最终输出**：`/app/output/`，必须包含：
  - `result.json` —— 结构化结果（含 `case_id` 与 output_contract 的全部字段，见下）；
  - `slides.pptx`（或案例指定格式）—— 可编辑演示源文件；
  - `slides.pdf` 与每页 `preview/*.png` —— 渲染预览，证明能打开放映；
  - `evidence_map.json`（或 `.md`）—— 页级证据映射；
  - `outline.json` —— 页级大纲（金标准，可复跑）；
  - `notes.md` —— 讲解备注全文；
  - 可选 `fact_inventory.json`、`change_log.md`、`render_report.md`。

## 七阶段流水线

按顺序执行；每阶段结束写盘一个中间文件，下一阶段可回退修正。

### 阶段 0 · 环境与合同确认
1. 读 `/input/case.json`、`/input/task.md`；再找 `resources.yaml`（常见于 `/app/environment/resources.yaml` 或 `/input/`，以实际为准）确认可用工具与依赖，**不要假设工具名**。
2. 确认并记录：`case_id`、论文/材料路径（以 case.json 为准，不依据文件名猜）、模板路径、听众、时长、页数上限、output_contract 字段、可用工具（python / pptx 库 / office-renderer / pdf-text-tool / ocr-tool 等）。
3. 若 output_contract 与本文约定冲突，**以 case.json/task.md 中的 output_contract 为准**，并把冲突写进 change_log。
4. 建 `/app/work` 与 `/app/output` 目录。

### 阶段 1 · 论文读取与事实清单
1. 用 PDF 文本工具解析论文（扫描件先 OCR；公式为图片时保留原式与定位，不强行转写）。
2. 产出 `fact_inventory.json`：标题、研究问题、方法、数据集/对象、关键结果（数字+单位+条件）、图/表清单（编号、题注、数据图还是示意图、在文中的页码）、限制、结论。每个条目带定位（节/页/图号）。
3. 全文只作为事实来源，不依据错误的领域标签补造数据。

### 阶段 2 · 主线提取（叙事骨架）
1. 写一句"本文贡献"：解决什么问题 → 用什么方法 → 得到什么关键结果 → 什么限制。
2. 写出叙事弧：问题 → 方法 → 证据 → 结论 → 局限，把每个要素映射到论文具体位置。
3. 按听众/时长/页数上限分配页预算：标题 1 页、问题 1–2 页、方法 1–2 页、结果 3–6 页、结论与局限 1 页。只保留主线必需页。

### 阶段 3 · 页级大纲（金标准）
产出 `outline.json`（schema 见 `assets/page_outline.schema.json`）。每页包含：`page_no`、`layout`、`title`（一句主张）、`bullets`（2–4 条短语）、`figures`（引用图/表，含 `kind` 与 `locator`）、`evidence`（图/表/章节/页定位）、`notes`（讲解词，按 `references/06-speaker-notes.md` 的三段式写）。写完自检：每页一个主张；每个图号在 fact_inventory 中存在；数字/单位与论文一致。

### 阶段 4 · 生成可编辑演示
1. 先区分输入是**纯模板**（只有母版/版式，无内容页）还是**起始 deck**（已有若干内容页需要改编）：打开文件看有没有内容页。纯模板直接新建；起始 deck 按 case.json 要求保留必须保留的页、改写需改编页的占位符，删除多余页后再补新页。
2. 运行 `python scripts/build_slides.py --outline outline.json --template <模板> --out slides.pptx`；若起始 deck 的内容页应整体替换，加 `--clear`（清空内容页、保留母版）再生成。
3. 脚本只填充占位符、保留母版；对长标题/要点自动降字号到下限并记录溢出警告，防止溢出。
4. 图优先嵌入从 PDF 裁出的真实图（用 pdf-render-tool 按页码/bbox 出 PNG）；裁不出时放一个带图号与"待插入"说明的可编辑占位框，**不要**用文字冒充图。
5. 确定性工作交给脚本（构建、验证、渲染），不消耗模型调用；把模型调用留给"读论文、提主线、写大纲、写备注"。

### 阶段 5 · 渲染与版式检查
1. 用 office-renderer（或 LibreOffice headless）把 `slides.pptx` 转 `slides.pdf`，再出 `preview/*.png`。
2. 检查：页数 ≤ 上限；无文本溢出；字体未替换；模板配色/页脚仍在；每页图号与实际嵌入图一致。问题记录进 `render_report.md` 并回修大纲后重跑阶段 4–5。

### 阶段 6 · 证据映射与自检
1. 生成 `evidence_map.json`：每页 → 论文图/表/章节/页码 → 支撑该页 claim 的确切证据；逐条核对未改写事实。
2. 运行 `python scripts/validate_evidence.py --outline outline.json --inventory fact_inventory.json --page-limit N`；脚本会机械检查图号存在性、页数、示意图误用，并对"页面数字在清单中找不到"给出警告（数字改写的高危信号）。
3. 对"图号不存在、数字不一致、示意图当数据、他人结果当本文"逐项人工复核并修复；修复后重跑验证直到通过。

### 阶段 7 · 结果装配
1. 写 `result.json`：包含 `case_id` + output_contract 的**全部字段** + 本文规定的通用字段（`status`、`sources`、`uncertainty`、`change_log`、`artifacts`）。模板见 `assets/result.template.json`。
2. `status` 诚实标注：`success` / `partial` / `failed`；`uncertainty` 写明哪些数字、图、公式未核实；`change_log` 记录每一处偏离论文或模板的改动。
3. 若中途失败，仍写 result.json（`status: partial/failed`）并列出已完成文件与缺口，不得删除已产出的诚实中间结果。

## 异常处理（见 `references/05-failure-handling.md`）
- PDF 加密/无法解析 → OCR 或 pdftotext 失败就报告，不编造正文。
- 公式为图片 → 保留原式图片与定位，不转写。
- 图无法提取 → 占位框 + 图号 + 定位，并写入 uncertainty。
- 模板占位符不足/页数超限 → 合并次要要点、降字号到下限，仍超限则只保留主线页并记录。
- 字体缺失 → 用模板内嵌或系统最接近字体，导出后检查并记录替换。

## 最小调用示例（示意输出，非正式案例）

输入 `outline.json` 片段：
```json
{"case_id":"example","pages":[{"page_no":2,"layout":"content","title":"图 3 显示 … 显著优于 …","bullets":["组 A 平均 12.3±0.4（p<0.01）","组 B 平均 8.1±0.3"],"figures":[{"ref":"Fig. 3","kind":"data","locator":"§3.2 / p.5"}],"evidence":[{"type":"figure","ref":"Fig. 3","locator":"§3.2 / p.5"}],"notes":"过渡：上一页提出问题，这一页给核心证据。强调 p 值与误差来源；若被问样本量，翻到 Table 1。"}]}
```
命令：`python scripts/build_slides.py --outline outline.json --template tpl.pptx --out slides.pptx`，再渲染为 PDF，最后 `python scripts/validate_evidence.py ...` 通过后写 `result.json`。示意输出中的数值仅为说明格式，不代表任何真实论文。

## 关键自问清单（提交前逐条过，对应评分六要素）

| 要素 | 自问 |
|-|-|
| 主线 | 主线是不是论文自己的贡献，而不是摘要顺序搬运？问题→方法→证据→结论→局限齐了吗？ |
| 页结构 | 一页一主张吗？要点 2–4 条短语、无整段照抄吗？页数在限制内吗？ |
| 图表引用 | 每个图号都在论文里存在吗？数据图/示意图分类对吗？有没有把示意图当数据、把他人结果当本文？ |
| 讲解逻辑 | 备注是"过渡+强调+应对提问"，还是在复读页面文字？ |
| 模板约束 | 母版、配色、页脚还在吗？有没有文本溢出、字号低于下限？ |
| 导出渲染 | PDF/PNG 渲染出来了吗？页数一致、字体没崩吗？ |

另加两条硬性：页面数字/单位与论文逐字一致；result.json 里 output_contract 每个字段都填了、status/uncertainty 诚实。

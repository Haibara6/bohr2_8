# 论文转学术 PPT Skill

把一篇科研论文转成**可讲、可核验、可编辑**的学术汇报 PPT。核心不是把段落切成行，而是一次结构重写：提取研究主线 → 设计页级主张与图表引用 → 按给定模板生成可编辑演示与讲解备注 → 为每页保留论文图/表/章节定位 → 渲染检查 → 输出 `result.json`。

## 目录结构

```
SKILL.md                        # Skill 入口（Agent 可执行指令 + 七阶段流水线）
README.md                       # 本文档：使用与方法说明
SUBMISSION.md                   # 提交说明（好任务/好作品/好效果）
GITHUB_URL.txt                  # 作品 GitHub 链接
references/                     # 详细方法（需要时加载）
  ├── 02-evidence-rules.md      # 事实清单、图/表四分类、证据映射与数字守恒规则
  ├── 03-layout-and-template.md # 模板优先、信息密度、防溢出、字体跨机一致性
  ├── 04-result-contract.md     # result.json 字段与 output_contract 装配
  ├── 05-failure-handling.md    # 异常识别/处置/记录表
  └── 06-speaker-notes.md       # 讲解备注三段式（过渡+强调+应对提问）
assets/
  ├── page_outline.schema.json  # 页级大纲 JSON Schema（金标准）
  └── result.template.json      # result.json 模板
scripts/
  ├── build_slides.py           # outline.json + 模板 → 可编辑 PPTX（保留母版、防溢出、备注）
  └── validate_evidence.py      # 图号存在性/页数/示意图误用/数字守恒机械校验
```

## 依赖与版本

| 依赖 | 版本 | 用途 |
|-|-|-|
| Python | ≥3.8 | 运行脚本 |
| python-pptx | ≥0.6.21 | 构建 PPTX（缺则 `pip install python-pptx`） |
| lxml、Pillow | 任意兼容版 | python-pptx 依赖 |
| PDF 文本/渲染/OCR | 按运行时 `environment/resources.yaml` | 解析论文、裁图 |
| office-renderer 或 LibreOffice headless | — | PPTX→PDF→PNG 渲染 |

## 完整调用步骤

1. **读环境**：`/input/case.json`、`/input/task.md`、`environment/resources.yaml`，确认 case_id、论文/模板路径、听众/时长/页数、output_contract、可用工具。
2. **建事实清单**：解析论文，产出 `fact_inventory.json`（问题/方法/结果/图表面/限制，每条带定位）。
3. **提主线**：写"问题→方法→证据→结论→局限"叙事弧，按约束分配页预算。
4. **写页级大纲**：产出 `outline.json`（一页一主张、要点短语、图号+证据定位、三段式备注）。
5. **构建**：`python scripts/build_slides.py --outline outline.json --template <模板> --out slides.pptx`（起始 deck 需整体替换时加 `--clear`）。
6. **渲染检查**：office-renderer 导出 `slides.pdf` 与 `preview/*.png`，检查页数/溢出/字体/模板。
7. **证据自检**：`python scripts/validate_evidence.py --outline outline.json --inventory fact_inventory.json --page-limit N`，修复图号/数字/示意图问题。
8. **装配结果**：写 `result.json`（case_id + output_contract 全部字段 + status/sources/uncertainty/change_log/artifacts）。

## 输入输出

- **输入**：`/input/case.json`、`/input/task.md`、论文 PDF/材料、模板文件。
- **输出**（`/app/output/`）：`slides.pptx`、`slides.pdf`、`preview/*.png`、`evidence_map.json`、`outline.json`、`notes.md`、`result.json`（可选 `fact_inventory.json`、`render_report.md`、`change_log.md`）。

## 关键方法

- **页级大纲作为金标准**：先生成可复核的 `outline.json`（主张、要点、图号、证据、备注），再用确定性脚本转 PPTX，使成品可复跑、可逐页回溯。
- **证据映射**：每页 `evidence` 指向论文图/表/章节/页码；`support_level` 分 direct/inferred/partial。
- **图/表四分类**：数据图/示意图/表/公式，禁止示意图当数据、他人结果当本文。
- **数字守恒**：数字+单位+显著性逐字核对；脚本对"页面数字不在论文清单中"告警。
- **模板优先**：只填占位符、保留母版/配色/页脚；防溢出降字号到下限并记录。
- **备注分离**：讲解备注写"过渡+强调+应对提问"，不复读页面文字。

## 适用场景与限制

**适用**：有明确论文/研究材料 + 演示模板 + 听众/时长/页数约束的场景（组会、答辩、会议报告）。

**限制**：
- 不生成论文结论，不润色文字，不做科研绘图美化，不做数值复现。
- 数字/单位的语义正确性依赖论文事实清单的准确性，脚本只做机械告警，最终由人工复核。
- 图裁取依赖运行时 PDF 渲染工具；裁不出时以带图号的可编辑占位框降级，并写入 uncertainty。

## 失败处理与自查

异常处置表见 `references/05-failure-handling.md`。提交前逐条过 `SKILL.md` 末尾的"评分六要素自问清单"，重点核对：主线是论文自己的贡献；每页可回溯到论文图/表/章节；数字/单位逐字一致；模板母版还在；备注是在"讲"不是复读；PDF/PNG 渲染成功；result.json 合同字段齐全。

## 维护信息

- 脚本是纯文本、无外部服务依赖；`build_slides.py` 与 `validate_evidence.py` 各自独立可运行，接口见各自 `--help`。
- 版本：v1（2026-12）。改进方向：更细的图裁取 bbox 定位、公式 OCR 校验、按领域模板的版式库。

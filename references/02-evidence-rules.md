# 证据映射与事实守恒规则

## 1. 事实清单（fact_inventory.json）字段

读取论文后先建立事实清单，每个事实必须带定位。建议结构：

```json
{
  "title": "论文标题",
  "research_question": {"text": "一句话问题", "locator": "Abstract / §1"},
  "contribution": {"text": "本文贡献一句话", "locator": "§1 / Conclusion"},
  "methods": [{"text": "方法/对象/数据集", "locator": "§2 / §3"}],
  "key_results": [{"text": "数字+单位+条件", "locator": "Fig.3 / §3.2 / p.5", "kind": "data"}],
  "figures_tables": [
    {"ref": "Fig. 3", "kind": "data|schematic|table|formula", "caption": "题注摘要", "locator": "§3.2 / p.5"}
  ],
  "limitations": [{"text": "限制", "locator": "Discussion"}],
  "conclusion": {"text": "结论", "locator": "Conclusion"}
}
```

## 2. 图/表四分类（不可混淆）

- `data`：实验/观测/计算结果图（含误差棒、数值轴、统计量）。
- `schematic`：原理图、流程示意、概念图，**不承载数值结论**。
- `table`：数值或信息表，逐格引用时保留单位与显著性。
- `formula`：公式，保留原式与编号，不转写为近似的文字。

规则：页面若以某图作为主张的支撑，该图必须是 `data` 或 `table`；用 `schematic` 支撑数值主张是硬错误。

## 3. 定位（locator）写法

统一用 `§节号 / 页号`、`Fig.N`、`Table N`、`Eq.N` 之一或组合，例如 `§3.2 / p.5`、`Fig. 3 (p.5)`。不要写"见前文""某处"这类无法复核的指代。页码以 PDF 实际页码为准。

## 4. 数字与单位守恒

- 搬运数字必须连同**单位、误差、显著性、条件**一起，缺一则标"待核"。
- 不改写数量级：`12.3±0.4` 不得写成 `12.3` 或 `12.30`；`p<0.01` 不得写成 `显著` 后丢失阈值。
- 比较类结论必须保留比较对象与方向：谁比谁、高/低多少、在什么条件下。
- 引用他人结果或综述结论时，写明是"作者引用/他人结果"，不得当本文结论。

## 5. 页级证据映射（evidence_map.json）

每页一个条目：

```json
{
  "page_no": 3,
  "claim": "本页主张（一句话）",
  "evidence": [
    {"type": "figure|table|section|page|formula", "ref": "Fig. 3", "locator": "§3.2 / p.5"}
  ],
  "support_level": "direct|inferred|partial",
  "uncertainty": "若无法完全支撑，写明缺什么"
}
```

`support_level` 三档：`direct`（原文直接支持）、`inferred`（由原文合理推出，需标注推理）、`partial`（只能部分支持，写明缺口）。不允许存在没有任何 evidence 的页面；`partial` 页面必须在 notes 与 result.json 的 uncertainty 中说明。

## 6. 自检规则

- 页面引用的每个 `Fig.N / Table N / Eq.N` 必须出现在 fact_inventory 的 figures_tables 中，否则视为"引用不存在的图"。
- 页面出现的每个数字，追溯到 fact_inventory 的 key_results 或 figures_tables；找不到来源的数字要么删掉，要么标"待核"。
- `schematic` 只能出现在方法/流程页，不能出现在结果页作为数据证据。

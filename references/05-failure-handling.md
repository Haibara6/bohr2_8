# 异常识别与处置

每类异常都按"识别 → 处置 → 记录"三步处理；处置不了就诚实降级，不编造。

| 异常 | 识别 | 处置 | 记录位置 |
|-|-|-|-|
| PDF 加密/损坏 | 文本工具报错或返回乱码 | 尝试 pdftotext/OCR；仍失败则 report `failed` 并停止编造正文 | result.json.uncertainty |
| 扫描件无文本层 | 文本工具返回空 | 用 ocr-tool 识别；公式/特殊符号标"OCR 待核" | fact_inventory |
| 公式为图片 | 文本缺失公式 | 保留原式图片 + 定位，不转写 | uncertainty |
| 图无法从 PDF 裁出 | pdf-render-tool 失败 | 放带图号+定位的可编辑占位框，不冒充 | render_report.md |
| 模板占位符不足 | 无 title/body 占位符 | 用 add_textbox 在留白区建框，沿用主题色/字体 | change_log |
| 文本溢出 | 渲染后越界 | 缩短要点→减要点→降字号（≥下限）→拆页 | render_report.md |
| 页数超限 | 大纲页数 > 上限 | 只保留主线必需页，次要细节并页/删页 | change_log |
| 字体缺失/替换 | 导出 PDF 后字形变化 | 换通用字体重导，记录替换项 | render_report.md |
| python-pptx 缺失 | `import pptx` 失败 | 先 `pip install python-pptx`；仍失败用纯标准库 OOXML 最小实现（脚本内 fallback） | change_log |
| 渲染器缺失 | 无 office-renderer | 用 LibreOffice `--headless --convert-to pdf` 兜底 | render_report.md |

## 降级总原则

- 任何单点失败不阻塞其余产物：已产出的 outline/evidence_map/notes 照常写盘。
- `status` 反映真实完成度：主结果缺 = `failed`，部分缺 = `partial`。
- 失败信息要具体（命令、退出码、缺失文件路径），便于复核者定位。

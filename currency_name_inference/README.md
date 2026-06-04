# Currency Name Inference

这个目录是独立推理工具，不接入主报告流程。

用途：

- 等页面 JS 加载完成后，遍历当前 DOM 的全部文本节点。
- 读取详情 JSON 中除御魂外的数值字段。
- 用“页面中文名称 + 数量”和“JSON 路径/id + 数量”做比对。
- 只有数量唯一匹配时才输出 `confirmed_labels`。
- 数量撞车时输出到 `ambiguous_matches`，不自动写死。
- `currency_xxxx` 会额外汇总到可写入底层配置的 `python_mapping`。

## 一条命令爬取并推理

安装 Playwright 后运行：

```powershell
python -m pip install playwright
python -m playwright install chromium
python -m currency_name_inference.crawl_rendered_page "https://yys.cbg.163.com/cgi/mweb/equip/..." --json-file equip_desc.json --out rendered_dom.json --infer-out tmp_currency_names.json
```

脚本会打开官网页面，等待 JS 渲染完成，然后遍历每个 DOM 元素、每个文本节点，并额外提取 `section > ul > li[id]` 这种结构。

## 手动导出渲染 DOM

也可以在浏览器中打开藏宝阁页面，等 JS 加载和页面渲染完成后，在控制台执行：

```js
// currency_name_inference/rendered_dom_capture.js
```

把控制台输出保存为 `rendered_dom.json`。

第二步：运行推理：

```powershell
python -m currency_name_inference --rendered-dom-json rendered_dom.json --json-file equip_desc.json --out tmp_currency_names.json
```

输出里的 `python_mapping` 可以人工确认后写入：

```text
cbg_reader/analysis/config/currencies.py
```

主项目只读取 `KNOWN_CURRENCY_LABELS`，不会在用户点击“分析数据”时执行这里的推理。

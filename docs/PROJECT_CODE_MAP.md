# 项目代码地图

统计时间：2026-06-04。统计范围排除了构建产物、缓存、日志、临时抓取文件和浏览器本地状态目录。

## 总览

- 统计文件：93 个
- 统计行数：12,806 行
- 后端 `cbg_reader`：34 个文件，3,812 行
- 前端 `frontend`：38 个文件，6,127 行，包含 `package-lock.json`
- 测试 `tests`：9 个文件，1,450 行
- DOM/货币名称推理工具 `currency_name_inference`：5 个文件，925 行
- 文档 `docs`：4 个文件，371 行
- 其他配置/脚本：3 个文件，121 行

## 修改入口

- 读取藏宝阁公开数据：先看 `cbg_reader/reader.py`，接口入口在 `cbg_reader/server.py`。
- 资产、式神、皮肤、契灵、头像框、徽章、阴阳术养成：入口是 `cbg_reader/analysis/role.py`，具体逻辑按领域拆在 `cbg_reader/analysis/*.py`。
- 御魂、速度、头尾脚、PVE、跑分：入口是 `cbg_reader/yuhun.py`，细分逻辑在 `cbg_reader/analysis/yuhun/`。
- 前端展示：页面总入口是 `frontend/src/pages/ReportPage.tsx`，业务组件在 `frontend/src/components/`。
- 前端类型：接口字段变动先改 `frontend/src/types/report.ts`。
- 展示视图模型：后端分析完不要直接给前端，统一从 `cbg_reader/analysis/presenter.py` 和 `cbg_reader/analysis/yuhun/presenter.py` 输出。
- 配置类规则：不要散落硬编码，优先放到 `cbg_reader/analysis/config/`。
- 本地速度梯队计算：`frontend/src/workers/speed.worker.ts` 和 `frontend/src/components/yuhun/SpeedTierPanel.tsx`。
- 官网渲染 DOM 反推 id 名称：`currency_name_inference/` 是独立工具，不要和主业务强耦合。

## 当前 AI 思路

- 主报告尽量轻量：先返回 quick report，让页面先出现；详情、PVE 和速度模型再补齐。
- 大 JSON 不直接全量渲染：后端只输出用户要看的 view model，御魂全量明细保留分页接口。
- 业务规则可配置：式神图鉴、皮肤分类、PVE 套装、资产排序、货币 id 名称都应放配置层。
- 前端只负责展示和轻量交互：复杂解析在后端，速度梯队这类可本地计算的任务用 Web Worker。
- 新功能建议流程：先加后端分析与测试，再在 presenter 输出稳定字段，最后接前端类型和组件。

## 文件行数与职责

| 文件 | 行数 | 职责 |
| --- | ---: | --- |
| `cbg_reader/__init__.py` | 3 | 后端包初始化。 |
| `cbg_reader/__main__.py` | 16 | `python -m cbg_reader` 入口。 |
| `cbg_reader/analysis/__init__.py` | 3 | 分析包初始化。 |
| `cbg_reader/analysis/assets.py` | 325 | 资产解析、资产排序、抽卡能力与文本资产补充。 |
| `cbg_reader/analysis/common.py` | 11 | 通用类型转换小工具。 |
| `cbg_reader/analysis/config/__init__.py` | 8 | 配置包导出。 |
| `cbg_reader/analysis/config/assets.py` | 34 | 资产展示优先级与分类配置。 |
| `cbg_reader/analysis/config/currencies.py` | 17 | currency id 到中文资产名的固定映射。 |
| `cbg_reader/analysis/config/frames.py` | 42 | 头像框价值规则配置。 |
| `cbg_reader/analysis/config/heroes.py` | 16 | 式神图鉴、稀有度和碎片规则配置。 |
| `cbg_reader/analysis/config/honors.py` | 10 | 徽章价值规则配置。 |
| `cbg_reader/analysis/config/pve.py` | 64 | PVE 指标、角色基础面板和套装组合配置。 |
| `cbg_reader/analysis/config/skins.py` | 16 | 皮肤分类与官方配置入口。 |
| `cbg_reader/analysis/config/yinyangshu.py` | 15 | 阴阳师与阴阳术皮肤配置。 |
| `cbg_reader/analysis/frames.py` | 53 | 头像框拥有数量与高价值头像框识别。 |
| `cbg_reader/analysis/heroes.py` | 201 | 式神拥有、满技能、图鉴缺失、碎片可合成和达摩统计。 |
| `cbg_reader/analysis/honors.py` | 37 | 徽章拥有与高价值徽章识别。 |
| `cbg_reader/analysis/hunlings.py` | 32 | 契灵数量、星级、等级、闪光与术印整理。 |
| `cbg_reader/analysis/overview.py` | 15 | 角色概览基础字段整理。 |
| `cbg_reader/analysis/page_text.py` | 302 | 页面文本节点提取与 JSON 字段证据匹配。 |
| `cbg_reader/analysis/presenter.py` | 207 | 将后端领域分析转换成前端 report view。 |
| `cbg_reader/analysis/role.py` | 39 | 角色各业务域分析入口。 |
| `cbg_reader/analysis/skins.py` | 121 | 皮肤拥有、缺失、分类摘要和特殊皮肤券统计。 |
| `cbg_reader/analysis/yinyangshu.py` | 147 | 阴阳师等级、技能等级和阴阳术皮肤拥有统计。 |
| `cbg_reader/analysis/yuhun/__init__.py` | 3 | 御魂展示包导出。 |
| `cbg_reader/analysis/yuhun/constants.py` | 46 | 御魂属性名、位置名和强化原始码配置。 |
| `cbg_reader/analysis/yuhun/damage.py` | 421 | PVE 输出面板组合搜索与面板计算。 |
| `cbg_reader/analysis/yuhun/items.py` | 169 | 单个御魂标准化、属性还原、强化历史解析。 |
| `cbg_reader/analysis/yuhun/presenter.py` | 151 | 御魂前端视图、满速看板、头尾脚和跑分摘要。 |
| `cbg_reader/analysis/yuhun/speed.py` | 113 | 满速、一速二速三速、头尾脚和速度梯队计算。 |
| `cbg_reader/game_config.py` | 33 | 官方 game config 加载和 JS 配置解析。 |
| `cbg_reader/reader.py` | 756 | 公开链接校验、详情读取、缓存、并发去重和商品基础信息。 |
| `cbg_reader/server.py` | 298 | HTTP API、静态前端、Gzip、分页与健康检查。 |
| `cbg_reader/yuhun.py` | 88 | 御魂分析总入口，串联 items、speed、damage。 |
| `currency_name_inference/__init__.py` | 23 | DOM 推理工具包初始化。 |
| `currency_name_inference/__main__.py` | 34 | 推理工具命令行入口。 |
| `currency_name_inference/crawl_rendered_page.py` | 277 | 使用 Playwright 抓取渲染后 DOM 并导出资产区域。 |
| `currency_name_inference/infer.py` | 564 | 从 DOM、JSON 数值和节点路径推断 id 到中文名称。 |
| `currency_name_inference/README.md` | 27 | 推理工具使用说明。 |
| `docs/CONFIGURATION_GUIDE.md` | 105 | 配置扩展指南。 |
| `docs/FRONTEND_OPTIMIZATION_PLAN.md` | 99 | 前端优化计划。 |
| `docs/OPTIMIZATION_PLAN.md` | 155 | 项目整体优化计划。 |
| `docs/TRADE_HISTORY_LOGIN.md` | 12 | 历史交易登录功能暂停说明。 |
| `frontend/package.json` | 30 | 前端依赖与脚本。 |
| `frontend/package-lock.json` | 3229 | 前端依赖锁定文件。 |
| `frontend/src/api/client.ts` | 16 | 前端 API 请求封装。 |
| `frontend/src/app/App.tsx` | 4 | React App 根组件。 |
| `frontend/src/components/assets/AssetList.tsx` | 104 | 资产卡片、抽卡能力和资产分类展示。 |
| `frontend/src/components/common/SectionCard.tsx` | 15 | 通用业务区块卡片。 |
| `frontend/src/components/common/SummaryCardGrid.tsx` | 17 | 通用指标网格。 |
| `frontend/src/components/heroes/HeroGallerySummary.tsx` | 78 | 式神、图鉴缺失和未收录券展示。 |
| `frontend/src/components/layout/ParseForm.tsx` | 32 | 藏宝阁链接输入表单。 |
| `frontend/src/components/overview/KeyMetricsStrip.tsx` | 76 | 顶部关键指标条。 |
| `frontend/src/components/overview/ListingOverview.tsx` | 109 | 商品价格、降价、还价范围和概览展示。 |
| `frontend/src/components/overview/OtherCollection.tsx` | 113 | 契灵与阴阳术养成展示。 |
| `frontend/src/components/skins/SkinGapSummary.tsx` | 106 | 皮肤摘要、缺失/拥有策略和头像框展示。 |
| `frontend/src/components/ui/Badge.tsx` | 18 | 通用徽标。 |
| `frontend/src/components/ui/Button.tsx` | 42 | 通用按钮。 |
| `frontend/src/components/ui/Dialog.tsx` | 62 | 通用弹窗。 |
| `frontend/src/components/ui/EmptyState.tsx` | 21 | 空状态展示。 |
| `frontend/src/components/ui/MetricCard.tsx` | 45 | 通用指标卡。 |
| `frontend/src/components/ui/Panel.tsx` | 20 | 通用面板。 |
| `frontend/src/components/ui/ScrollPanel.tsx` | 15 | 滚动面板。 |
| `frontend/src/components/ui/Skeleton.tsx` | 17 | 加载骨架屏。 |
| `frontend/src/components/ui/Tabs.tsx` | 41 | 通用 Tab。 |
| `frontend/src/components/ui/Tooltip.tsx` | 19 | 通用提示。 |
| `frontend/src/components/yuhun/FullSpeedByPosition.tsx` | 33 | 满速御魂按号位卡片展示与高亮。 |
| `frontend/src/components/yuhun/PveDataPanel.tsx` | 277 | PVE 指标、搭配方案和御魂属性弹窗。 |
| `frontend/src/components/yuhun/SpeedTierPanel.tsx` | 172 | 速度梯队交互、Worker 调用和服务端兜底。 |
| `frontend/src/components/yuhun/YuhunScorePanel.tsx` | 39 | 御魂分类跑分卡片展示。 |
| `frontend/src/lib/cn.ts` | 3 | className 拼接工具。 |
| `frontend/src/lib/format.ts` | 21 | 数字与货币格式化。 |
| `frontend/src/main.tsx` | 9 | React 挂载入口。 |
| `frontend/src/pages/ReportPage.tsx` | 199 | 报告页面总装、懒加载流程和导航。 |
| `frontend/src/styles.css` | 683 | Tailwind 组件层样式与页面视觉。 |
| `frontend/src/types/report.ts` | 311 | 前端 report view 类型定义。 |
| `frontend/src/workers/speed.worker.ts` | 97 | 浏览器本地速度梯队计算。 |
| `frontend/tsconfig.app.json` | 20 | 前端应用 TS 配置。 |
| `frontend/tsconfig.json` | 7 | 前端 TS 引用配置。 |
| `frontend/tsconfig.node.json` | 11 | Vite/Node TS 配置。 |
| `frontend/vite.config.ts` | 16 | Vite 构建与代理配置。 |
| `README.md` | 54 | 项目启动、架构、API 和检查说明。 |
| `scripts/fetch_trade_history_local.py` | 27 | 已暂停历史交易调试脚本。 |
| `scripts/verify_project.py` | 40 | 项目检查脚本。 |
| `tests/test_analysis_config.py` | 49 | 配置完整性测试。 |
| `tests/test_assets.py` | 64 | 资产分析测试。 |
| `tests/test_currency_name_inference.py` | 150 | DOM 货币名称推理测试。 |
| `tests/test_page_text.py` | 46 | 页面文本证据测试。 |
| `tests/test_presenter.py` | 204 | 前端 view model 输出测试。 |
| `tests/test_reader.py` | 259 | 链接读取、缓存和商品基础信息测试。 |
| `tests/test_role_analysis.py` | 227 | 角色业务域分析测试。 |
| `tests/test_server.py` | 136 | API、静态文件和 CLI 测试。 |
| `tests/test_yuhun.py` | 315 | 御魂、速度和 PVE 计算测试。 |


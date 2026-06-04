# 修改指南地图

这份地图用于后续继续加需求时快速定位修改入口。原则是：先改后端分析和视图模型，再接前端类型与组件，最后构建并跑测试。

## 常见需求入口

| 需求 | 后端入口 | 前端入口 | 样式入口 | 测试入口 |
| --- | --- | --- | --- | --- |
| 商品价格、还价、降价、公示期 | `cbg_reader/analysis/overview.py`、`cbg_reader/reader.py` | `frontend/src/components/overview/ListingOverview.tsx` | `frontend/src/styles.css` 的 `.overview-*`、`.price-*` | `tests/test_reader.py`、`tests/test_presenter.py` |
| 资产、抽卡能力、核心资产 | `cbg_reader/analysis/assets.py`、`cbg_reader/analysis/config/assets.py` | `frontend/src/components/assets/AssetList.tsx` | `frontend/src/styles.css` 的 `.asset-*` | `tests/test_assets.py`、`tests/test_presenter.py` |
| 式神、图鉴、碎片、达摩 | `cbg_reader/analysis/heroes.py`、`cbg_reader/analysis/config/heroes.py` | `frontend/src/components/heroes/HeroGallerySummary.tsx` | `frontend/src/styles.css` 的 `.hero-*` | `tests/test_role_analysis.py`、`tests/test_presenter.py` |
| 皮肤、特殊皮肤券、头像框 | `cbg_reader/analysis/skins.py`、`cbg_reader/analysis/frames.py` | `frontend/src/components/skins/SkinGapSummary.tsx` | `frontend/src/styles.css` 的 `.skin-*` | `tests/test_role_analysis.py`、`tests/test_analysis_config.py` |
| 御魂满速、头尾脚、速度梯队 | `cbg_reader/analysis/yuhun/` | `frontend/src/components/yuhun/` | `frontend/src/styles.css` 的 `.full-speed-*`、`.tier-*` | `tests/test_yuhun.py` |
| PVE 输出面板 | `cbg_reader/analysis/yuhun/damage.py`、`cbg_reader/analysis/config/pve.py` | `frontend/src/components/yuhun/PveDataPanel.tsx` | `frontend/src/styles.css` 的 `.pve-*`、`.damage-*` | `tests/test_yuhun.py` |
| 契灵与阴阳术养成 | `cbg_reader/analysis/hunlings.py`、`cbg_reader/analysis/yinyangshu.py` | `frontend/src/components/overview/OtherCollection.tsx` | `frontend/src/styles.css` 的 `.hunling-*`、`.yinyangshu-*` | `tests/test_role_analysis.py` |

## 字段流转顺序

1. `cbg_reader/reader.py` 读取公开藏宝阁数据。
2. `cbg_reader/analysis/role.py` 串联各业务域分析。
3. `cbg_reader/analysis/presenter.py` 输出前端可读的 `report_view`。
4. `frontend/src/types/report.ts` 声明前端类型。
5. `frontend/src/pages/ReportPage.tsx` 负责懒加载和页面装配。
6. `frontend/src/components/**` 按业务域展示。

不要让前端直接依赖原始 JSON 字段；新字段优先在 presenter 里整理成稳定、可读、可测试的结构。

## 前端布局修改规则

- 页面级结构：改 `frontend/src/pages/ReportPage.tsx`。
- 单个业务块内容：改对应组件，例如资产改 `AssetList.tsx`。
- 视觉尺寸、并排、滚动、覆盖层：集中改 `frontend/src/styles.css`，使用业务前缀类名，例如 `.asset-*`、`.skin-*`。
- 通用组件只做低风险能力扩展，不要为了某一个业务块强改 `Panel`、`MetricCard`、`SummaryCardGrid` 的默认样式。
- 展开类交互如果会影响布局，优先给卡片外层加固定槽位，再让展开卡片绝对定位覆盖，避免整页被顶开。

## 本次资产区结构

- `AssetList` 只负责资产区装配。
- `DrawPowerPanel` 展示抽卡能力指标。
- `FeaturedAssetsPanel` 展示核心资产。
- `AssetCategoryCard` 展示资产分类细览。
- `.asset-compact-row` 控制抽卡能力和核心资产并排 flex。
- `.asset-draw-*` 和 `.asset-card` 控制压缩后的卡片尺寸。

## 验证命令

```powershell
cd frontend
npm run build
cd ..
python -m unittest discover -s tests
python -m cbg_reader.server
```

浏览器打开 `http://127.0.0.1:8000/`，重点核查：

- 页面能正常出现，不是空白页。
- 输入商品链接后先展示加载进度，再逐步补齐详情。
- 当前修改的业务块样式符合预期。
- 大列表、展开层、滚动区域不会把整个页面撑乱。

## 提交前检查

- 不提交 `.local/`、日志、Cookie、临时爬虫输出、`rendered_dom.json`、`currency_name_result.json`。
- 构建产物在 `cbg_reader/static/app/assets/` 中会更新旧 hash 文件，旧文件删除、新文件新增是正常现象。
- 如果改了后端输出字段，同步更新 `frontend/src/types/report.ts` 和 `tests/test_presenter.py`。
- 如果新增配置规则，优先补 `tests/test_analysis_config.py`。

# 阴阳师藏宝阁公开数据分析器

读取 `yys.cbg.163.com` 公开展示的藏宝阁角色数据，并生成适合用户阅读的账号报告。项目只处理公开商品数据，不接收账号、密码、验证码、Cookie 或其他登录凭据。

## 启动

生产模式由 Python 服务托管已构建的 React 页面：

```powershell
python -m cbg_reader.server
```

浏览器打开 `http://127.0.0.1:8000/`。

自动打开浏览器：

```powershell
python -m cbg_reader.server --open
```

前端开发模式：

```powershell
cd frontend
npm install
npm run dev
```

Vite 会把 `/api` 和 `/health` 转发到 `http://127.0.0.1:8000`。

## 架构

- `cbg_reader/reader.py`：公开链接校验、网易公开数据读取、短期缓存和并发去重。
- `cbg_reader/analysis/`：角色总览、资产、式神、皮肤、契灵、头像框、徽章、阴阳术、御魂等领域分析。
- `cbg_reader/analysis/config/`：规则配置，例如资产展示顺序、图鉴范围、皮肤分类、PVE 指标角色和高价值收藏规则。
- `cbg_reader/analysis/yuhun/`：御魂标准化、属性解析、一速、头尾脚、速度梯队、PVE 输出面板和御魂跑分。
- `cbg_reader/analysis/presenter.py`：把后端领域模型转换为前端和 AI 都能读取的报告视图。
- `cbg_reader/server.py`：API 路由、分页工具接口、Gzip 压缩、React 静态资源托管。
- `frontend/src/components/`：按业务域拆分的 React 展示组件。
- `frontend/src/workers/`：浏览器本地计算速度梯队的 Web Worker。

## 当前展示规则

- 历史成交和历史交易参考功能已停用，前端不展示，后端不再保留读取模块。
- 还价范围按“当前价格的 80% 至 当前价格 - 1”计算，所有金额向上取整到整数元。
- 资产直接展示“资产名称: 数量”，并优先展示勾玉、魂玉、符咒、金币、体力等关键资源。
- 未收录券只展示合计数量，不罗列具体券。
- 皮肤栏只展示皮肤摘要和高价值头像框，普通头像框不展示；徽章界面暂时取消。
- 契灵直接卡片化展示，并标注官方配置中可识别的术印/技能说明。
- 阴阳术养成只展示阴阳师人物等级与每个技能的当前等级；被动技能只标注“被动”，不判断技能是否满级。
- 满速御魂看板会高亮速度大于 `17.000` 的御魂，并提供输出、速度、命中抵抗、生存四类御魂跑分摘要。
- 项目文件职责、代码行数和后续修改入口见 `docs/PROJECT_CODE_MAP.md`。
- 后续继续加需求时的修改顺序、前后端入口和验收命令见 `docs/MODIFICATION_GUIDE_MAP.md`。
- PVE 数据随报告生成，点击具体号位御魂可以查看完整属性。
- 速度梯队在浏览器本地计算，1/2/3 个梯队都会自动撑满展示区域。

## API

- `POST /api/report`：返回前端报告主视图，包含账号概览、资产、式神、皮肤、御魂、PVE、速度模型和养成数据。
- `POST /api/report/ai-context`：返回面向 AI/skill 的结构化上下文，后续可用于“帮我分析账号”“看看平均输出”等场景。
- `POST /api/report/speed-model`：读取轻量御魂速度模型，交给浏览器本地计算速度梯队。
- `POST /api/report/speed-tiers`：服务端速度梯队兜底计算接口。
- `POST /api/report/yuhun-items`：御魂明细分页工具接口，当前前端不展示入口。
- `POST /api/report/pve-data`：PVE 数据兜底接口；主报告已经包含 PVE 数据。
- `POST /api/parse`：兼容旧版的完整公开数据接口，支持 `compact` 参数。

请求体至少包含公开藏宝阁链接：

```json
{
  "url": "https://yys.cbg.163.com/cgi/mweb/equip/..."
}
```

## 大账号策略

账号报告会复用短期缓存，并对同一链接并发去重。主报告只返回用户需要展示和 AI 需要理解的结构化数据；御魂全量明细仍保留分页工具接口，避免大账号一次性把所有御魂明细铺到页面上。

速度梯队在浏览器 Web Worker 中计算，减少服务端重复计算。PVE 数据只纳入公开可见的六星 `+15` 御魂，要求暴击率达到 `100%`，并以 `总攻击 × 暴击伤害` 作为稳定横向比较指标。

## 构建与检查

完整检查：

```powershell
python scripts/verify_project.py
```

快速检查且不刷新前端生产构建：

```powershell
python scripts/verify_project.py --skip-build
```

手动检查：

```powershell
cd frontend
npm run lint
npm test
npm run build

cd ..
python -m compileall -q cbg_reader tests scripts
python -m unittest discover -s tests -v
python -m tabnanny cbg_reader tests scripts
```

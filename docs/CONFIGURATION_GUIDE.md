# 配置维护指南

项目原则：业务规则优先配置化，算法只负责通用计算。以后新增式神、御魂、皮肤、PVE 指标、资产优先级、高价值收藏时，优先改 `cbg_reader/analysis/config/`，不要把新规则散写到分析函数或前端组件里。

## 配置目录

```text
cbg_reader/analysis/config/
  assets.py      资产名称、展示顺序、抽卡能力相关资源
  heroes.py      式神稀有度、图鉴范围、碎片合成、未收录券识别
  skins.py       皮肤分类、展示模式、特殊皮肤券排除规则
  pve.py         PVE 角色面板、输出套装、首领套装、速度门槛
  frames.py      高价值头像框识别
  honors.py      高价值徽章识别
  yinyangshu.py  阴阳师等级与阴阳术技能养成展示规则
```

官方动态目录，例如式神名、御魂名、皮肤名，仍然来自藏宝阁公开 JSON 和 `game_auto_config.js`。本目录只放本项目自己的产品规则：展示顺序、筛选范围、价值判断、排除项、阈值和指标 profile。

## 资产

文件：`cbg_reader/analysis/config/assets.py`

维护内容：

- `ASSET_SPECS`：资产识别、展示名称、树路径、是否展示、排序权重。
- `BUFF_FIELDS`：御魂加成、觉醒加成、金币加成、经验加成等 buff 字段名。

新增或调整资产时：

1. 在 `ASSET_SPECS` 增加一行。
2. 排序权重越小越靠前。
3. 勾玉、魂玉、符咒、金币、体力应保持靠前。
4. 御札等低优先级资产应靠后。
5. 前端只展示“资产名称: 数量”，不要恢复多级菜单。

建议验证：

```powershell
python -m unittest tests.test_assets tests.test_presenter tests.test_analysis_config
```

## 式神与图鉴

文件：`cbg_reader/analysis/config/heroes.py`

维护内容：

- `RARITY_NAMES`：稀有度映射。
- `GALLERY_RARITIES`：图鉴缺失统计范围，目前只统计 `UR / SP / SSR`。
- `FRAGMENT_REQUIREMENTS`：碎片合成阈值。
- `DAMO_NAMES`：达摩识别，御行达摩需要单独统计。
- `UNCOLLECTED_TICKET_PATTERNS`：500 天、999 天、SSR/SP 未收录券识别。

新增式神时优先确认官方目录是否能自动提供名称和稀有度。如果官方目录已经包含，通常不需要改算法。只有当合成阈值、稀有度范围、未收录券识别规则变化时才改配置。

建议验证：

```powershell
python -m unittest tests.test_role_analysis tests.test_presenter tests.test_analysis_config
```

## 皮肤

文件：`cbg_reader/analysis/config/skins.py`

维护内容：

- `SKIN_CATEGORY_SPECS`：庭院皮肤、召唤屋皮肤、式神录皮肤、战斗主题、阴阳术主题等分类。
- `COLLECTION_CATEGORY_SPECS`：典藏、臻藏等收藏皮肤分类。
- `SPECIAL_CARD_EXCLUSIONS`：特殊皮肤券排除项。
- `SUMMARY_ITEM_LIMIT`：摘要展示数量。

规则：

1. 拥有很多时展示缺少哪些。
2. 拥有很少时展示已拥有哪些。
3. 不把全部皮肤原样罗列给用户。
4. 新增官方皮肤分类时，优先补 `SKIN_CATEGORY_SPECS`。

建议验证：

```powershell
python -m unittest tests.test_role_analysis tests.test_analysis_config
```

## PVE 指标

文件：`cbg_reader/analysis/config/pve.py`

维护内容：

- `PVE_HEROES`：指标角色的基础面板。
- `OUTPUT_SUITS`：输出四件套候选。
- `BOSS_SUITS`：首领两件套候选。
- `TWO_PIECE_BONUSES`：两件套属性加成。
- `PVE_PROFILES`：每个指标的完整配置。

新增 PVE 指标时，新增一个 profile：

```python
{
    "key": "profile_key",
    "label": "页面展示名称",
    "hero": PVE_HEROES["hero_key"],
    "output_suits": ("套装A", "套装B"),
    "boss_suits": ("首领套A",),
    "speed_requirement": 152.0,
}
```

规则：

1. 面板公式默认是 `总攻击 × 暴击伤害`。
2. 只比较满暴条件下的可用组合。
3. 御魂战斗内触发的额外增伤不计入面板。
4. 需要速度门槛时放在 `speed_requirement`，不要在算法里写死。
5. 新增输出套装时同步维护 `TWO_PIECE_BONUSES`。

建议验证：

```powershell
python -m unittest tests.test_yuhun tests.test_analysis_config
```

## 御魂与速度规则

当前御魂名称、位置、属性主要来自公开数据和标准化流程。业务规则应放在：

- `cbg_reader/analysis/yuhun/`：通用标准化、速度梯队、PVE 计算。
- `cbg_reader/analysis/config/pve.py`：PVE 套装和角色配置。

维护原则：

1. 满速、头、尾、脚、一速梯队统一只看存在的 `+15` 有效御魂。
2. 二速必须剔除一速使用的御魂，三速必须剔除一速和二速使用的御魂。
3. 新增套装时先确认官方配置是否已有套装名。
4. 新增 PVE 套装规则时改 `pve.py`，不要改前端。
5. 前端只负责展示，不负责定义御魂业务规则。

建议验证：

```powershell
python -m unittest tests.test_yuhun tests.test_presenter
```

## 高价值头像框、徽章、阴阳术养成

文件：

- `frames.py`
- `honors.py`
- `yinyangshu.py`

维护内容：

- 高价值头像框识别词或 ID。
- 高价值徽章识别词或 ID。
- 阴阳师人物等级、阴阳术技能等级、满级/满技能摘要。

规则：

1. 高价值规则用配置列表维护。
2. 不要在展示组件里判断“某某头像框值钱”。
3. 阴阳术养成读取的是 `heroes` 里的阴阳师人物与 `skinfo` 技能数据，不读取皮肤目录。
4. 阴阳术主题皮肤属于 `skins.py` 的“阴阳术主题”皮肤分类，不要和阴阳术养成混用。
5. 公开 JSON 没有的数据要标注不可用，不要推测。

建议验证：

```powershell
python -m unittest tests.test_analysis_config tests.test_presenter tests.test_role_analysis
```

## 前端新增展示模块

前端目录约定：

```text
frontend/src/components/ui/          通用 UI 组件
frontend/src/components/overview/    价格、历史成交、上架状态
frontend/src/components/assets/      资产
frontend/src/components/heroes/      式神与图鉴
frontend/src/components/skins/       皮肤
frontend/src/components/yuhun/       御魂、速度、PVE
frontend/src/components/collections/ 头像框、徽章、契灵、阴阳术
frontend/src/types/report.ts         前端展示模型类型
```

新增展示字段时：

1. 后端先在 presenter 层输出稳定展示模型。
2. 前端先补 `types/report.ts` 类型。
3. 业务组件只消费展示模型，不直接解析原始 JSON。
4. 长列表必须分页、虚拟滚动或固定高度滚动。
5. 弹窗、提示、骨架屏优先使用 `components/ui/`。

## 完整检查

改配置或算法后建议运行：

```powershell
python scripts/verify_project.py --skip-build
```

涉及前端源码或准备上线时运行：

```powershell
npm run build
python scripts/verify_project.py
```

如果只是新增配置项，也要补对应单测，避免未来官方新增内容时悄悄失效。

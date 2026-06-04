import { Coins, Gem, Sparkles, Ticket } from "lucide-react";
import type { AssetCategory, CountItem, DrawPower } from "../../types/report";
import { Badge } from "../ui/Badge";
import { Panel, PanelHeader } from "../ui/Panel";

export function AssetList({
  categories = [],
  drawPower,
  items,
}: {
  categories?: AssetCategory[];
  items: CountItem[];
  drawPower?: DrawPower;
}) {
  const featuredItems = items.slice(0, 6);
  const otherItems = items.slice(6);

  return (
    <div className="asset-dashboard">
      {drawPower && (
        <Panel className="asset-draw-panel">
          <PanelHeader
            title="抽卡能力指标"
            subtitle="勾玉按 100 勾玉 = 1 抽向下取整，再加神秘符咒和现世符咒。"
            action={<Badge tone="success">核心资源</Badge>}
          />
          <div className="asset-draw-score">
            <Sparkles className="h-7 w-7 text-cinnabar" />
            <strong>{drawPower.total ?? 0}</strong>
            <span>可抽次数</span>
          </div>
          <div className="asset-draw-formula">
            <span>勾玉折算 <b>{drawPower.goyu_draws ?? 0}</b></span>
            <span>神秘符咒 <b>{drawPower.mystery_amulet ?? 0}</b></span>
            <span>现世符咒 <b>{drawPower.ar_amulet ?? 0}</b></span>
          </div>
        </Panel>
      )}

      <Panel className="asset-featured-panel">
        <PanelHeader title="核心资产" subtitle="优先展示勾玉、魂玉、符咒、金币、体力等常用资源。" />
        <div className="asset-featured-grid">
          {featuredItems.map((item, index) => (
            <AssetCard item={item} index={index} key={item.key ?? item.label} />
          ))}
        </div>
      </Panel>

      {categories.length > 0 && (
        <Panel className="asset-other-panel">
          <PanelHeader
            title="资产分类细览"
            subtitle="按货币资产、皮肤道具、曜之阁、六星结界卡、加成时间和其余资产汇总，包含公开 JSON 与详情页摘要字符串识别。"
            action={<Badge tone="muted">{categories.length} 类</Badge>}
          />
          <div className="asset-category-grid">
            {categories.map((category) => (
              <article className="asset-category-card" key={category.key}>
                <header>
                  <strong>{category.label}</strong>
                  <Badge tone={category.non_zero_count ? "success" : "muted"}>{category.non_zero_count} 项</Badge>
                </header>
                {category.items.length ? (
                  <div className="asset-chip-grid">
                    {category.items.map((item) => (
                      <AssetChip item={item} key={item.key ?? item.label} />
                    ))}
                  </div>
                ) : (
                  <p>公开数据中暂未识别到这一类资产。</p>
                )}
              </article>
            ))}
          </div>
        </Panel>
      )}

      {!categories.length && otherItems.length > 0 && (
        <Panel className="asset-other-panel">
          <PanelHeader title="其他资产" subtitle="保持“资产名称: 数量”的简洁展示，不再做多级菜单。" />
          <div className="asset-chip-grid">
            {otherItems.map((item) => (
              <AssetChip item={item} key={item.key ?? item.label} />
            ))}
          </div>
        </Panel>
      )}
    </div>
  );
}

function AssetCard({ item, index }: { item: CountItem; index: number }) {
  const Icon = index === 0 ? Gem : index <= 2 ? Ticket : Coins;
  return (
    <article className="asset-card">
      <div>
        <Icon className="h-5 w-5" />
        <span>{item.label}</span>
      </div>
      <strong>{item.value ?? item.count}</strong>
    </article>
  );
}

function AssetChip({ item }: { item: CountItem }) {
  return (
    <span>
      <b>{item.label}</b>: {item.value ?? item.count}
    </span>
  );
}

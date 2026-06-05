import { Coins, Gem, Sparkles, Ticket } from "lucide-react";
import type { AssetCategory, CountItem, DrawPower, SpecialSkinCard } from "../../types/report";
import { Badge } from "../ui/Badge";
import { Panel, PanelHeader } from "../ui/Panel";

const FEATURED_ASSET_LIMIT = 8;
const HIDDEN_CATEGORY_KEYS = new Set(["skin_tools", "yaozhige"]);

export function AssetList({
  categories = [],
  drawPower,
  items,
  specialSkinCards = [],
}: {
  categories?: AssetCategory[];
  items: CountItem[];
  drawPower?: DrawPower;
  specialSkinCards?: SpecialSkinCard[];
}) {
  const featuredItems = items.filter(isDisplayableAssetItem).slice(0, FEATURED_ASSET_LIMIT).map(normalizeAssetItem);
  const featuredKeys = new Set(featuredItems.map(assetIdentity));
  const displayCategories = normalizeCategories(categories, featuredKeys);

  return (
    <div className="asset-dashboard">
      <div className="asset-compact-row">
        {drawPower && <DrawPowerPanel drawPower={drawPower} />}
        <FeaturedAssetsPanel items={featuredItems} />
      </div>

      {(displayCategories.length > 0 || specialSkinCards.length > 0) && (
        <Panel className="asset-other-panel">
          <PanelHeader
            title="资产分类细览"
            subtitle="只保留可读名称的资产项；没有中文名称、只暴露后端 id 的临时资产暂不展示。"
            action={<Badge tone="muted">{displayCategories.length + (specialSkinCards.length ? 1 : 0)} 类</Badge>}
          />
          <div className="asset-category-grid">
            {displayCategories.map((category) => (
              <AssetCategoryCard category={category} key={category.key} />
            ))}
            {specialSkinCards.length > 0 && (
              <article className="asset-category-card asset-special-skin-card">
                <header>
                  <strong>特殊皮肤券</strong>
                  <Badge tone="success">{specialSkinCards.length} 类</Badge>
                </header>
                <div className="asset-chip-grid">
                  {specialSkinCards.map((item) => (
                    <span key={`${item.source}-${item.id}`}>
                      <b>{item.name ?? item.id}</b>: {item.count}
                    </span>
                  ))}
                </div>
              </article>
            )}
          </div>
        </Panel>
      )}
    </div>
  );
}

function DrawPowerPanel({ drawPower }: { drawPower: DrawPower }) {
  return (
    <Panel className="asset-draw-panel">
      <PanelHeader
        title="抽卡能力指标"
        subtitle="勾玉折算后叠加神秘符咒和现世符咒。"
        action={<Badge tone="success">核心资源</Badge>}
      />
      <div className="asset-draw-score">
        <Sparkles className="h-7 w-7 text-cinnabar" />
        <strong>{drawPower.total ?? 0}</strong>
        <span>可抽次数</span>
      </div>
      <div className="asset-draw-formula">
        <span>勾玉 <b>{drawPower.goyu_draws ?? 0}</b></span>
        <span>神秘 <b>{drawPower.mystery_amulet ?? 0}</b></span>
        <span>现世 <b>{drawPower.ar_amulet ?? 0}</b></span>
      </div>
    </Panel>
  );
}

function FeaturedAssetsPanel({ items }: { items: CountItem[] }) {
  return (
    <Panel className="asset-featured-panel">
      <PanelHeader title="核心资产" subtitle="优先展示勾玉、魂玉、符咒、金币、体力等常用资源。" />
      <div className="asset-featured-grid">
        {items.map((item, index) => (
          <AssetCard item={item} index={index} key={item.key ?? item.label} />
        ))}
      </div>
    </Panel>
  );
}

function AssetCategoryCard({ category }: { category: AssetCategory }) {
  const isYaozhige = category.key === "yaozhige";
  const yaozhigeOpen = isYaozhige && category.items.some((item) => `${item.label}${item.value ?? ""}`.includes("开启"));
  return (
    <article className="asset-category-card">
      <header>
        <strong>{category.label}</strong>
        <Badge tone={category.non_zero_count ? "success" : "muted"}>{category.non_zero_count} 项</Badge>
      </header>
      {category.items.length ? (
        <div className="asset-chip-grid">
          {category.items.map((item) => (
            <AssetChip item={item} labelOnly={yaozhigeOpen} key={item.key ?? item.label} />
          ))}
        </div>
      ) : (
        <p>公开数据中暂未识别到这一类资产。</p>
      )}
    </article>
  );
}

function AssetCard({ item, index }: { item: CountItem; index: number }) {
  const Icon = index === 0 ? Gem : index <= 3 ? Ticket : Coins;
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

function AssetChip({ item, labelOnly = false }: { item: CountItem; labelOnly?: boolean }) {
  if (labelOnly) {
    return <span><b>{item.label}</b></span>;
  }
  return (
    <span>
      <b>{item.label}</b>: {item.value ?? item.count}
    </span>
  );
}

function normalizeCategories(categories: AssetCategory[], featuredKeys: Set<string>) {
  const currency = categories.find((category) => category.key === "currency");
  const misc = categories.find((category) => category.key === "misc_assets");
  const mergedCurrencyItems = dedupeItems([
    ...(currency?.items ?? []),
    ...(misc?.items ?? []),
  ].filter(isDisplayableAssetItem).map(normalizeAssetItem)).filter((item) => !featuredKeys.has(assetIdentity(item)));

  return categories
    .filter((category) => !HIDDEN_CATEGORY_KEYS.has(category.key) && category.key !== "misc_assets")
    .map((category) => {
      const items = category.key === "currency"
        ? mergedCurrencyItems
        : category.items.filter(isDisplayableAssetItem).map(normalizeAssetItem);
      return {
        ...category,
        label: category.key === "currency" ? "其他货币资产" : category.label,
        items,
        item_count: items.length,
        non_zero_count: items.filter((item) => Number(item.count ?? 0) !== 0 || item.value).length,
      };
    })
    .filter((category) => category.items.length > 0);
}

function dedupeItems(items: CountItem[]) {
  const seen = new Set<string>();
  const result: CountItem[] = [];
  for (const item of items) {
    const key = item.key ?? item.label;
    if (seen.has(key)) continue;
    seen.add(key);
    result.push(item);
  }
  return result;
}

function normalizeAssetItem(item: CountItem): CountItem {
  const label = item.key === "gouyu_card" || item.label === "勾玉卡" ? "永久勾玉卡" : item.label;
  return label === item.label ? item : { ...item, label };
}

function assetIdentity(item: CountItem) {
  return item.key || item.label;
}

function isDisplayableAssetItem(item: CountItem) {
  const label = String(item.label ?? "");
  const key = String(item.key ?? "");
  if (!label || label === key) return false;
  if (/^currency_\d+$/.test(label)) return false;
  if (/^其余资产[\s_-]*\d+$/.test(label)) return false;
  if (/^[a-z_]+\./.test(label)) return false;
  return true;
}

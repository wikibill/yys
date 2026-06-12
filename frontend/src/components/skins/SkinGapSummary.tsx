import { Images, WandSparkles } from "lucide-react";
import type { ReportView } from "../../types/report";
import { SummaryCardGrid } from "../common/SummaryCardGrid";
import { Badge } from "../ui/Badge";
import { Panel, PanelHeader } from "../ui/Panel";

type SkinCategory = ReportView["skins"]["categories"][number];
type SpecialSkinCard = ReportView["skins"]["special_skin_cards"][number];
type ValuableFrame = ReportView["frames"]["valuable"][number];

export function SkinGapSummary({
  frames,
  skins,
}: {
  skins: ReportView["skins"];
  frames: ReportView["frames"];
}) {
  return (
    <div className="skin-dashboard">
      <SummaryCardGrid
        items={[
          { label: "式神皮肤", value: skins.owned_count, accent: "warm" },
          {
            label: "式神皮肤图鉴",
            value: `${skins.comparable_owned_count} / ${skins.catalog_count}`,
            accent: skins.complete ? "success" : "risk",
          },
          { label: "典藏与臻藏", value: skins.collection_skin_count, accent: "price" },
          { label: "风姿度", value: skins.fengzidu, accent: "pve" },
          { label: "高价值头像框", value: frames.valuable.length, accent: "speed" },
        ]}
      />

      <Panel className="skin-hero-panel">
        <PanelHeader
          title="皮肤收集总览"
          subtitle="分类卡片直接展示完整数据；内容较多时在卡片内部滑动查看，不再额外展开。"
          action={<Badge tone={skins.complete ? "success" : "warm"}>{skins.complete ? "式神皮肤已齐" : `缺少 ${skins.missing_count} 个`}</Badge>}
        />
        <div className="skin-hero-content">
          <div>
            <Images className="h-7 w-7 text-cinnabar" />
            <strong>{skins.comparable_owned_count} / {skins.catalog_count}</strong>
            <span>式神皮肤图鉴</span>
          </div>
          <p>
            已拥有式神皮肤 {skins.owned_count} 个，典藏与臻藏 {skins.collection_skin_count} 个，风姿度 {skins.fengzidu}。
            高价值头像框 {frames.valuable.length} 个，分类明细都可在下方卡片内滑动查看。
          </p>
        </div>
      </Panel>

      <div className="skin-category-grid">
        {skins.special_skin_cards.length > 0 && (
          <div className="skin-category-slot">
            <SpecialSkinCardPanel cards={skins.special_skin_cards} />
          </div>
        )}
        {skins.categories.map((category) => (
          <div className="skin-category-slot" key={category.key}>
            <SkinCategoryCard category={category} />
          </div>
        ))}
        <div className="skin-category-slot">
          <FrameCategoryCard frames={frames.valuable} />
        </div>
      </div>
    </div>
  );
}

function SkinCategoryCard({ category }: { category: SkinCategory }) {
  const items = fullSkinItems(category);
  return (
    <article className="skin-category-card">
      <header>
        <div>
          <span className="skin-category-icon">
            <WandSparkles className="h-4 w-4" />
            {category.display_mode === "missing" ? "缺口摘要" : "拥有摘要"}
          </span>
          <h3>{category.label}</h3>
        </div>
        <Badge tone={category.complete ? "success" : "warm"}>{category.owned_count} / {category.catalog_count}</Badge>
      </header>
      <p>{category.complete ? "已经全部拥有" : `缺少 ${category.missing_count} 个`}</p>
      {items.length > 0 ? (
        <>
          <small>{category.display_mode === "missing" ? "尚未拥有" : "已经拥有"}</small>
          <div className="skin-chip-grid">
            {items.map((skin) => (
              <span className="skin-item-chip" key={skin.id}>
                <b>{skin.name ?? skin.id}</b>
                <em>{skin.id}</em>
              </span>
            ))}
          </div>
        </>
      ) : (
        <small>{category.complete ? "这一类已经齐全" : "暂无可展示摘要"}</small>
      )}
    </article>
  );
}

function SpecialSkinCardPanel({ cards }: { cards: SpecialSkinCard[] }) {
  return (
    <article className="skin-category-card skin-special-card-panel">
      <header>
        <div>
          <span className="skin-category-icon">
            <WandSparkles className="h-4 w-4" />
            特殊皮肤券
          </span>
          <h3>典藏与特殊皮肤券</h3>
        </div>
        <Badge tone="success">{cards.length} 类</Badge>
      </header>
      <p>藏宝阁公开数据中识别到的可兑换或保留皮肤券。</p>
      <small>已经拥有</small>
      <div className="skin-chip-grid">
        {cards.map((card) => (
          <span className="skin-item-chip" key={`${card.source}-${card.id}`}>
            <b>{card.name ?? card.id}</b>
            <em>{card.count > 1 ? `x ${card.count}` : card.id}</em>
          </span>
        ))}
      </div>
    </article>
  );
}

function FrameCategoryCard({ frames }: { frames: ValuableFrame[] }) {
  return (
    <article className="skin-category-card skin-frame-category-card">
      <header>
        <div>
          <span className="skin-category-icon">
            <Images className="h-4 w-4" />
            高价值摘要
          </span>
          <h3>高价值头像框</h3>
        </div>
        <Badge tone={frames.length ? "success" : "muted"}>{frames.length} 个</Badge>
      </header>
      <p>{frames.length ? `识别到 ${frames.length} 个高价值头像框` : "暂无高价值头像框"}</p>
      {frames.length > 0 ? (
        <>
          <small>已经拥有</small>
          <div className="skin-chip-grid">
            {frames.map((frame) => (
              <span className="skin-item-chip" key={frame.id}>
                <b>{frame.name}</b>
                <em>{frame.count > 1 ? `x ${frame.count}` : frame.id}</em>
              </span>
            ))}
          </div>
        </>
      ) : (
        <small>公开数据中没有识别到高价值头像框。</small>
      )}
    </article>
  );
}

function fullSkinItems(category: SkinCategory) {
  if (category.display_mode === "missing") {
    return category.missing?.length ? category.missing : category.display_items;
  }
  return category.owned?.length ? category.owned : category.display_items;
}

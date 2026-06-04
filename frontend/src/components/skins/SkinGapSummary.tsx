import { Images, Ticket, WandSparkles } from "lucide-react";
import type { ReportView } from "../../types/report";
import { SummaryCardGrid } from "../common/SummaryCardGrid";
import { Badge } from "../ui/Badge";
import { EmptyState } from "../ui/EmptyState";
import { Panel, PanelHeader } from "../ui/Panel";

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
          { label: "式神皮肤图鉴", value: `${skins.comparable_owned_count} / ${skins.catalog_count}`, accent: skins.complete ? "success" : "risk" },
          { label: "典藏与臻藏", value: skins.collection_skin_count, accent: "price" },
          { label: "风姿度", value: skins.fengzidu, accent: "pve" },
          { label: "高价值头像框", value: frames.valuable.length, accent: "speed" },
        ]}
      />

      <Panel className="skin-hero-panel">
        <PanelHeader
          title="皮肤收集总览"
          subtitle="缺口少时展示缺少项，拥有少时展示拥有项。这里只展示摘要，不把完整目录铺满页面。"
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
            高价值头像框 {frames.valuable.length} 个，其余普通头像框暂不展示。
          </p>
        </div>
      </Panel>

      <div className="skin-category-grid">
        {skins.categories.map((category) => (
          <article className="skin-category-card" key={category.key}>
            <header>
              <div>
                <span className="skin-category-icon"><WandSparkles className="h-4 w-4" />{category.display_mode === "missing" ? "缺口摘要" : "拥有摘要"}</span>
                <h3>{category.label}</h3>
              </div>
              <Badge tone={category.complete ? "success" : "warm"}>{category.owned_count} / {category.catalog_count}</Badge>
            </header>
            <p>{category.complete ? "已经全部拥有" : `缺少 ${category.missing_count} 个`}</p>
            {category.display_items.length > 0 ? (
              <>
                <small>{category.display_mode === "missing" ? "尚未拥有" : "已经拥有"}</small>
                <div className="skin-chip-grid">
                  {category.display_items.map((skin) => <span key={skin.id}>{skin.name ?? skin.id}</span>)}
                </div>
                {category.remaining_count > 0 && (
                  <small>另有 {category.remaining_count} 项未展示，当前保留摘要视图。</small>
                )}
              </>
            ) : (
              <small>{category.complete ? "这一类已经齐全" : "暂无可展示摘要"}</small>
            )}
          </article>
        ))}
      </div>

      <Panel className="skin-special-panel">
        <PanelHeader
          title="高价值头像框"
          subtitle="头像框归入皮肤收藏区域，只展示高价值头像框。"
          action={<Badge tone={frames.valuable.length ? "success" : "muted"}>{frames.valuable.length} 个</Badge>}
        />
        {frames.valuable.length ? (
          <div className="skin-special-grid">
            {frames.valuable.map((item) => (
              <article className="skin-special-card" key={item.id}>
                <Images className="h-5 w-5" />
                <strong>{item.name}</strong>
                <span>× {item.count}</span>
              </article>
            ))}
          </div>
        ) : (
          <EmptyState title="暂无高价值头像框" description="公开数据中没有识别到高价值头像框。" />
        )}
      </Panel>

      {skins.special_skin_cards.length > 0 ? (
        <Panel className="skin-special-panel">
          <PanelHeader title="特殊皮肤券" subtitle="藏宝阁公开数据中可识别的特殊皮肤兑换资源。" action={<Badge tone="success">{skins.special_skin_cards.length} 类</Badge>} />
          <div className="skin-special-grid">
            {skins.special_skin_cards.map((item) => (
              <article className="skin-special-card" key={`${item.source}-${item.id}`}>
                <Ticket className="h-5 w-5" />
                <strong>{item.name ?? item.id}</strong>
                <span>× {item.count}</span>
              </article>
            ))}
          </div>
        </Panel>
      ) : (
        <EmptyState title="暂无特殊皮肤券" description="公开数据中没有识别到特殊皮肤兑换资源。" />
      )}
    </div>
  );
}
